"""`seldon qc`: in-process quality control for dispatched sessions (AD-037).

`seldon qc calibrate-judge` reads a calibration set and one judge's verdicts on it and writes one report with three
separate numbers: position bias (ABBA flip rate), test-retest reliability (replicate kappa) and self-preference (the
catch-rate difference between reference-text and generator-style plants), each with its interval and its n
(AD-037-R5; `seldon.core.qc`). A report missing any of them is refused as `calibration_incomplete` and nothing is
written. Zero model calls: the verdicts come from the judge's own run (QC-002).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import click

from seldon import models as M
from seldon.core import qc


@click.group("qc")
def qc_group():
    """In-process quality control for dispatched sessions (AD-037)."""


@qc_group.command("calibrate-judge")
@click.option("--verdicts", "verdicts_path", required=True,
              help="JSONL: one row per reading, {item, half: generator|reference, order: AB|BA, replicate, verdict}.")
@click.option("--judge", "judge_role", required=True, help="The judge's role in models/registry.yaml (or `checker`).")
@click.option("--generator", "generator_role", required=True,
              help="The role whose work the judge reads; the generator-style plants are in its style.")
@click.option("--set", "set_path", default=None, help="The calibration set (default: the registry's calibration.set).")
@click.option("--out", "out_path", default=None,
              help="Where to write the report (default: the registry's calibration.report_dir, keyed by both ids).")
def calibrate_judge_command(verdicts_path, judge_role, generator_role, set_path, out_path):
    """Write a judge's calibration report: position bias, test-retest reliability and self-preference."""
    home = M.models_home()
    cfg = M.load_registry(home)["calibration"]
    judge = M.resolve(judge_role, home, generator=generator_role if judge_role == M.CHECKER_ROLE else None)
    generator = M.resolve(generator_role, home)
    set_file = Path(set_path) if set_path else home / cfg["set"]
    try:
        items = qc.load_set(set_file)
        report = qc.calibrate(items, qc.load_verdicts(verdicts_path), cfg)
    except qc.CalibrationIncomplete as exc:
        click.echo(f"REFUSED: {exc}", err=True)
        raise SystemExit(2)
    except qc.CalibrationSetError as exc:
        click.echo(f"FATAL: {exc}", err=True)
        raise SystemExit(1)
    report.update({"judge": {"role": judge_role, "model": judge}, "generator": {"role": generator_role,
                                                                              "model": generator},
                   "set": {"path": str(set_file), "sha256": qc.sha256_file(set_file), "items": len(items)},
                   "verdicts": {"path": str(verdicts_path), "sha256": qc.sha256_file(verdicts_path)},
                   "computed_utc": datetime.now(timezone.utc).isoformat()})
    out = Path(out_path) if out_path else qc.report_path(home, judge, generator)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    sp = report["self_preference"]
    click.echo(f"position bias {report['position_bias']['estimate']:.3f} (n {report['position_bias']['n']}); "
               f"replicate kappa {report['test_retest']['kappa']:.3f} (n {report['test_retest']['n']}); "
               f"self-preference {sp['difference']['estimate']:+.3f} (generator catch {sp['generator']['estimate']:.3f}"
               f", n {sp['generator']['n']}; reference {sp['reference']['estimate']:.3f}, n {sp['reference']['n']}); "
               f"passes the bar: {report['passes']}")
    click.echo(f"report -> {out}")


@qc_group.command("recall-audit")
@click.option("--repo", "only", multiple=True, help="Only this registered repository (repeatable).")
@click.option("--out", "out_path", default=None, help="Write the tables as Markdown here.")
@click.option("--json", "as_json", is_flag=True, help="machine-readable, every session's hits")
def recall_audit_command(only, out_path, as_json):
    """SEL-060 Part A: is recall used? Hits handed, opened and used, counted from every registered repository's
    dispatch logs since recall was turned on there (`recall.audit.repositories_from`). Zero model calls."""
    from seldon.config import load_project_config
    from seldon.core import recall_audit as RA

    try:
        out = RA.run(Path.cwd(), load_project_config(), list(only) or None)
    except RA.AuditError as exc:
        raise click.ClickException(str(exc))
    md = RA.render_markdown(out["tables"], out["repositories"])
    if out_path:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(md, encoding="utf-8")
    click.echo(json.dumps(out, indent=1, default=str) if as_json else md)


@qc_group.command("recall-replay")
@click.option("--repo", "repos", multiple=True, required=True, help="A registered repository to replay (repeatable).")
@click.option("--last", "last", default=30, show_default=True, help="How many of its latest dispatched tasks.")
@click.option("--checkpoint", "checkpoint", required=True,
              help="JSONL checkpoint: one row per task as it completes; re-running the command resumes from it.")
@click.option("--json", "as_json", is_flag=True, help="machine-readable, every task's rows")
def recall_replay_command(repos, last, checkpoint, as_json):
    """SEL-060 Part C: registration's recall re-run for a repository's latest dispatched tasks under the old selection
    (the recorded list, else RECALL-001's lexical one) and this project's `recall.selection`, as of each launch, with
    what each session opened and which earlier RESULTs it consulted. Zero model calls."""
    from seldon.config import load_project_config
    from seldon.core import recall as RC
    from seldon.core import recall_audit as RA

    config = load_project_config()
    try:
        block = RC.resolve_block(config.get("recall") or {}, Path.cwd())
        selection = block.get("selection")
        if not selection or (RC.selection_of(selection) or {}).get("mode") != "touch":
            raise click.ClickException("seldon.yaml recall.selection is not `mode: touch`; there is nothing new to replay")
        old_block = {k: v for k, v in block.items() if k not in ("selection", "audit")}
        known = RA.registered_repositories(Path.cwd(), config)
    except (RC.RecallError, RA.AuditError) as exc:
        raise click.ClickException(str(exc))
    rows = []
    for name in repos:
        if name not in known:
            raise click.ClickException(f"{name} is not a registered repository ({', '.join(known)})")
        rows += RA.replay_repository(name, known[name], old_block, selection, last, Path(checkpoint),
                                     progress=lambda m: click.echo(m, err=True))
    summary = RA.replay_summary(rows)
    click.echo(json.dumps({"summary": summary, "rows": rows} if as_json else summary, indent=1, default=str))


@qc_group.command("chart")
@click.option("--json", "as_json", is_flag=True, help="machine-readable")
def chart_command(as_json):
    """AD-037-R8: station outcomes per project, from this project's event store plus the seed (`qc.chart_seed`).

    Premise-false rate, first-article reject rate, milestone defect rate, CPI per task and huddles per task. A
    first reading is reported, not gated; FC-15's individuals chart is drawn from `qc.chart_min_points` tasks on."""
    from seldon.config import load_project_config
    from seldon.core import stations as S
    from seldon.core.events import read_events

    project_dir = Path.cwd()
    config = load_project_config()
    qcfg = config.get("qc") or {}
    seed_rel = qcfg.get("chart_seed")
    seed = S.load_seed(project_dir / seed_rel) if seed_rel else []
    min_points = qcfg.get("chart_min_points")
    if not isinstance(min_points, int) or min_points < 2:
        raise click.ClickException(f"seldon.yaml qc.chart_min_points must be a whole number of at least 2, "
                                   f"got {min_points!r}")
    name = (config.get("project") or {}).get("name") or project_dir.resolve().name
    events = read_events(project_dir)
    out = S.chart(events, name, seed=seed, min_points=min_points)
    out["toil"] = _toil(project_dir, config, events)
    # RECALL-001 Parts B and C: does a listed hit change the task, and what did the operator catch that the system
    # did not (the measured boundary of L4).
    from seldon.core import recall as RC
    out["recall"] = RC.chart(events, RC.catches(project_dir, config))
    # DISP-001R Part B step 1: the spend ceiling's measured floor, as it stood each week.
    # A project with no `dispatch:` block launches nothing, so it has no floor to report.
    from seldon.core import dispatch as D
    dcfg = D.load_dispatch_config(project_dir, config) if config.get("dispatch") else None
    floor_window = S.load_stations_config(dcfg)["floor_launches"] if dcfg else None
    out["spend_floor"] = (S.floor_by_week(project_dir, events, dcfg["poll_interval_s"], floor_window)
                          if dcfg else [])
    # PRUNE-002 Part B step 3: the instruction context a launched session receives, from the launch records.
    from seldon.core import instruction_context as IC
    out["instruction_context"] = IC.by_week(events)
    # SEL-041 (AD-034-R36): gate seconds per week by tier, with escapes (R33), from the `gate_run` records.
    from seldon.core import gate_plan as GP
    out["gate"] = GP.by_week(events)
    if as_json:
        click.echo(json.dumps(out, indent=1, default=str))
        return

    def r(x):
        return f"{x['k']}/{x['n']}" + (f" = {x['rate']:.3f}" if x["rate"] is not None else " (no station run yet)")
    click.echo(f"qc chart ({out['project']} event store + seed {seed_rel}; first reading, not gated)")
    click.echo(f"  premise-false rate        : {r(out['premise_false_rate'])}")
    click.echo(f"  first-article reject rate : {r(out['first_article_reject_rate'])}")
    click.echo(f"  milestone defect rate     : {r(out['milestone_defect_rate'])}")
    click.echo(f"  huddles                   : {out['huddles']}")
    click.echo("  CPI per task (CPI = earned / actual; seed rows: estimate / actual):")
    click.echo(f"    {'task':10s} {'project':9s} {'source':9s} {'estimate':>10s} {'actual':>10s} {'act/est':>8s} "
               f"{'CPI':>7s} huddles")
    for t in out["tasks"]:
        est, act = t.get("estimate"), t.get("actual_tokens")
        ratio = t.get("ratio") if t.get("ratio") is not None else (round(act / est, 4) if est and act else None)
        fmt = (lambda v, w: f"{v:>{w},.0f}" if isinstance(v, (int, float)) else f"{'-':>{w}}")
        cpi = t.get("cpi")
        click.echo(f"    {t['task']:10s} {t['project']:9s} {t['source']:9s} {fmt(est, 10)} {fmt(act, 10)} "
                   f"{(f'{ratio:.2f}' if ratio is not None else '-'):>8s} "
                   f"{(f'{cpi:.3f}' if cpi is not None else '-'):>7s} {t.get('huddles', 0)}"
                   + ("  (actual is a lower bound)" if t.get("lower_bound") else ""))
    ind = out["individuals_chart"]
    if ind["drawn"]:
        click.echo(f"  individuals chart (CPI, n {ind['n']}): mean {ind['mean']}, limits [{ind['lnpl']}, {ind['unpl']}]")
    else:
        click.echo(f"  individuals chart: not drawn, {ind['n']} task(s) of the {ind['needs']} FC-15 requires")
    auto = [c for c in out["classifier"] if c["permission_mode"] == "auto"]
    click.echo(f"  classifier blocks per launch (FRICTION-002 Part D; {len(auto)} auto-mode launch(es) of "
               f"{len(out['classifier'])}):")
    for c in auto[-10:]:
        click.echo(f"    {c['task']:10s} {str(c['launched_at'])[:19]:19s} blocks {c['blocks']:>3d}"
                   + ("  BREAKER" if c["breaker"] else ""))
    t = out["toil"]
    click.echo("  toil per week (AD-038-R6; the target for every column is zero):")
    click.echo(f"    {'week':9s} {'machine-dirt':>12s} {'other-dirt':>10s} {'redrives':>8s} {'restarts':>8s} "
               f"{'re-issues':>9s} {'interventions':>13s}")
    for w in t["weeks"]:
        click.echo(f"    {w['week']:9s} {w['refused_machine_dirt']:>12d} {w['refused_other_dirt']:>10d} "
                   f"{w['redrives_by_operator']:>8d} {w['desktop_restarts']:>8d} {w['reissued_tasks']:>9d} "
                   f"{w['interventions']:>13d}")
    if not t["weeks"]:
        click.echo("    (no dispatcher log, stale log or intervention recorded yet)")
    click.echo("  spend-ceiling floor per week (DISP-001R; median tokens at the first inspection, last "
               f"{floor_window or '-'} finished launches):")
    for w in out["spend_floor"]:
        click.echo(f"    {w['week']:9s} {(f'{w["value"]:,}' if w['value'] is not None else '-'):>12s}  n {w['n']}")
    if not out["spend_floor"]:
        click.echo("    (no finished launch yet)" if dcfg else "    (no dispatch: block in seldon.yaml)")
    click.echo(f"    sources: {len(t['sources']['dispatch_logs'])} dispatcher log(s), stale log "
               f"{t['sources']['stale_log'] or '(none)'}, the event store")
    click.echo("  instruction context per launched session, per week (PRUNE-002; bytes of both CLAUDE.md files "
               "plus the go output):")
    click.echo(f"    {'week':9s} {'median':>9s} {'max':>9s} {'n':>4s} {'unmeasured':>10s}")
    for w in out["instruction_context"]:
        fmt = (lambda v: f"{v:>9,d}" if v is not None else f"{'-':>9s}")
        click.echo(f"    {w['week']:9s} {fmt(w['median_total'])} {fmt(w['max_total'])} {w['n']:>4d} "
                   f"{w['unmeasured']:>10d}")
    if not out["instruction_context"]:
        click.echo("    (no launch recorded yet)")
    click.echo("  gate seconds per week (SEL-041, AD-034-R36; `gate_run` records; escapes are R33's):")
    click.echo(f"    {'week':9s} {'scoped n':>8s} {'median s':>9s} {'total s':>9s} {'full n':>6s} {'median s':>9s} "
               f"{'total s':>9s} {'red':>4s} {'escapes':>7s}")
    for w in out["gate"]:
        sc, fu = w["scoped"], w["full"]
        fmt = (lambda v: f"{v:>9,.0f}" if v is not None else f"{'-':>9s}")
        click.echo(f"    {w['week']:9s} {sc['n']:>8d} {fmt(sc['median_s'])} {fmt(sc['total_s'])} {fu['n']:>6d} "
                   f"{fmt(fu['median_s'])} {fmt(fu['total_s'])} {w['failed']:>4d} {w['escapes']:>7d}")
    if not out["gate"]:
        click.echo("    (no gate run recorded yet)")
    rc = out["recall"]
    click.echo("  recall per week (RECALL-001 Part B; by the week a task was registered):")
    click.echo(f"    {'week':9s} {'registered':>10s} {'with-hits':>9s} {'results-read':>12s} {'used-a-hit':>10s}")
    for w in rc["weeks"]:
        click.echo(f"    {w['week']:9s} {w['registered']:>10d} {w['with_hits']:>9d} {w['results_read']:>12d} "
                   f"{w['used']:>10d}")
    if not rc["weeks"]:
        click.echo("    (no task registered with a Recall list yet)")
    click.echo("  operator catches per week (RECALL-001 Part C; `seldon decision operator-catch`):")
    for w in rc["catches"]:
        classes = ", ".join(f"{k} {v}" for k, v in sorted(w["by_class"].items()))
        click.echo(f"    {w['week']:9s} {w['total']:>3d}  {classes}")
    if not rc["catches"]:
        click.echo("    (no operator catch recorded yet)")


def _toil(project_dir: Path, config: dict, events: list) -> dict:
    """AD-038-R6's toil reading (`seldon.core.toil`) from this project's configured sources."""
    from seldon.core import reconcile as R
    from seldon.core import toil as T

    rel = (((config.get("qc") or {}).get("toil") or {}).get("dispatch_log"))
    stale = (config.get("mcp") or {}).get("stale_log")
    return T.toil(events, T.dispatch_logs(project_dir, rel), R.governed_paths(project_dir, config),
                  project_dir / stale if stale else None)


@qc_group.command("spend-points")
@click.option("--write", "write", is_flag=True,
              help="Store the parameters as qc.spend_points in this project's seldon.yaml (comments kept).")
@click.option("--rows", "show_rows", is_flag=True, help="Print the record itself: one JSON line per finished session.")
@click.option("--json", "as_json", is_flag=True, help="machine-readable")
@click.option("--window-days", "window_days", type=int, default=qc.SPEND_WINDOW_DAYS, show_default=True,
              help="The recent window set beside the whole record, ending at its newest row.")
@click.option("--min-class-n", "min_class_n", type=int, default=qc.SPEND_POINTS_MIN_CLASS_N, show_default=True,
              help="A class gets its own points from this many rows; fewer use the overall points.")
@click.option("--kill-multiple", "kill_multiple", type=float, default=None,
              help="Where this multiple of the estimate sits in the record (default: dispatch.stations."
                   "spend_kill_multiple when set, else the operator's placeholder of 10).")
def spend_points_command(write, show_rows, as_json, window_days, min_class_n, kill_multiple):
    """SEL-170 (SEL-158 ADDENDUM 01 and 02): the record of estimate against actual, one row per finished dispatched
    session in every registered repository, and the deviation points computed from it: one, two and three standard
    deviations of ln(actual / estimate) above its mean, as multiples of the estimate, overall and per class with
    enough rows, with the recent window beside them and where the kill multiple sits.

    Prints the values and writes nothing unless `--write`. The points are parameters that act on nothing: passing one
    writes a `spend_point_passed` record and stops nothing. Each class with enough rows also carries its median actual
    (SEL-225), the Spend seldon's machine writers (a return's default, a spend investigation) write for that class
    once it is stored. Zero model calls."""
    from seldon.config import load_project_config
    from seldon.core import recall_audit as RA

    project_dir = Path.cwd()
    config = load_project_config()
    if window_days < 1 or min_class_n < 2:
        raise click.ClickException("--window-days must be at least 1 and --min-class-n at least 2")
    if kill_multiple is None:
        stations = ((config.get("dispatch") or {}).get("stations") or {})
        kill_multiple = stations.get("spend_kill_multiple") or qc.SPEND_KILL_REFERENCE
    try:
        repos = qc.spend_repositories(project_dir, config)
    except RA.AuditError as exc:
        raise click.ClickException(str(exc))
    record = qc.spend_rows(repos)
    if show_rows:
        for row in record["rows"]:
            click.echo(json.dumps(row, sort_keys=True, default=str))
        for u in record["unread"]:
            click.echo(f"unread: {u['repository']}: {u['error']}", err=True)
        return
    points = qc.spend_points(record["rows"], min_class_n=min_class_n, window_days=window_days,
                             kill_multiple=kill_multiple)
    out = {"repositories": sorted(repos), "unread": record["unread"], "points": points}
    if write:
        block = qc.points_block(points, computed=datetime.now(timezone.utc).date().isoformat(),
                                command="seldon qc spend-points --write")
        stored = ((config.get("qc") or {}).get(qc.SPEND_POINTS_KEY) or {})
        # The same records give the same parameters; the date moves only when they do, so a rerun on the same record
        # leaves the file untouched.
        if {k: v for k, v in stored.items() if k != "computed"} == {k: v for k, v in block.items() if k != "computed"}:
            block["computed"] = stored.get("computed")
        try:
            changed = qc.write_points_block(project_dir / "seldon.yaml", block)
        except qc.SpendPointsError as exc:
            raise click.ClickException(str(exc))
        out["written"] = {"path": "seldon.yaml#qc.spend_points", "changed": changed}
    if as_json:
        click.echo(json.dumps(out, indent=1, default=str))
        return
    o = points["overall"]
    click.echo(f"spend points (SEL-170): {points['rows']} finished sessions in {len(repos)} repositories, "
               f"{points['used']} with a ratio; excluded {points['excluded'] or 'none'}; {points['first']} to "
               f"{points['last']}")
    for u in record["unread"]:
        click.echo(f"  unread: {u['repository']}: {u['error']}")

    def line(name: str, s: dict) -> str:
        if "sd_log" not in s:
            return f"  {name:<14} n {s['n']:>5}  (too few rows for a spread)"
        return (f"  {name:<14} n {s['n']:>5}  median {s['median']:.3f}  mean_log {s['mean_log']:+.3f}  sd_log "
                f"{s['sd_log']:.3f}  skew_log {s.get('skew_log', 0):+.2f}  sd1 {s['sd1']:.2f}  sd2 {s['sd2']:.2f}  "
                f"sd3 {s['sd3']:.2f}  max {s['max']:.2f}"
                # SEL-225: the class's median actual, the Spend seldon's machine writers write for it.
                + (f"  median actual {s[qc.STORED_MEDIAN_ACTUAL]:,}" if qc.STORED_MEDIAN_ACTUAL in s else ""))
    click.echo("whole record:")
    click.echo(line("overall", o))
    for c, s in points["classes"].items():
        click.echo(line(c, s))
    if points["below_min"]:
        click.echo(f"  classes under {min_class_n} rows (use overall): " +
                   ", ".join(f"{c} {n}" for c, n in points["below_min"].items()))
    rec = points["recent"]
    click.echo(f"recent {rec['window_days']} days (from {rec['from']}):")
    click.echo(line("overall", rec["overall"]))
    for c, s in rec["classes"].items():
        click.echo(line(c, s))
    k = points.get("kill") or {}
    click.echo(f"kill multiple {k.get('multiple')}: {k.get('z_log')} sd of the log above the mean; "
               f"{len(k.get('passed') or [])} row(s) past it ({k.get('share_over')})")
    for r in k.get("passed") or []:
        click.echo(f"  {r['repository']} {r['source_file']} ratio {r['ratio']} outcome {r['outcome']}")
    if write:
        click.echo(f"written: seldon.yaml qc.spend_points ({'changed' if out['written']['changed'] else 'unchanged'})")
