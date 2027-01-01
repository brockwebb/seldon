"""`seldon gate plan|run`: the project's gate, scoped to what the branch changed (SEL-041, AD-034-R29 to R37).

    seldon gate plan [--base main] [--full] [--json]   print the tier, the reason, the slices matched, the selected
                                                       tests and commands (reads only)
    seldon gate run  [--base main] [--full]            run them and write the `gate_run` record (R33); exit 0 on a
                                                       pass, 1 on a red or timed-out gate
    seldon gate alone FILES [--tip] [--base]           SEL-214: run a red's failed files alone on the tip and on main's
                                                       base, in throwaway checkouts, and print the class (no record)
    seldon gate main                                   SEL-055 (R38): the scheduled full gate on main's head, now, in
                                                       a fresh checkout; exit 0 on a pass, 1 on a red or timed-out gate

Run from the checkout to gate (a task's worktree, or the primary). The record goes to the primary checkout's event
store, where the merge round reads it as evidence (R34). The full tier is `dispatch.gate_command`; `--full` asks for it
(R29). A project that declares nothing is planned with `seldon/core/gate_defaults.yaml` (SEL-293, R37).

SEL-055 (AD-034-R39): while main's newest scheduled run is red, `plan` and `run` apply the closure the merge round
applies (the red run's failed files run too), so a record a session makes with `seldon gate run` stands as evidence.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import click

from seldon.config import load_project_config, resolve_cli_actor
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import stations as Q
from seldon.core import worktree as WT
from seldon.core.events import read_events


@click.group("gate")
def gate_group():
    """The project's gate: scoped to what a change touched, full at declared points (AD-034 ADDENDUM 12)."""


def _context(base: str | None, task: str | None, full: bool) -> dict:
    tree = Path.cwd().resolve()
    primary = WT.anchor(tree)
    config = load_project_config()
    if not config.get("dispatch"):
        raise click.ClickException("seldon.yaml has no `dispatch:` block: there is no gate_command to plan against")
    try:
        cfg = D.load_dispatch_config(tree, config)
    except D.DispatchConfigError as exc:
        raise click.ClickException(f"the dispatch block does not load: {exc}") from exc
    events = read_events(primary)
    task_id, source = None, None
    if task:
        hit = [e for e in events if e.get("event_type") == D.EVENT_LAUNCHED
               and (((e.get("payload") or {}).get("task_id") or "").startswith(task)
                    or Path((e.get("payload") or {}).get("source_file") or "").stem == task)]
        if not hit:
            raise click.ClickException(f"no dispatch launch names task {task!r} in {primary}'s event store")
        lp = hit[-1]["payload"]
        task_id, source = lp["task_id"], lp.get("source_file")
    else:
        from seldon.core import stations as S
        launch = S.launch_for_session(events, os.environ.get("SELDON_SESSION_ID"))
        if launch is not None:
            task_id, source = launch["payload"]["task_id"], launch["payload"].get("source_file")
    text = None
    if source and (tree / source).is_file():
        text = (tree / source).read_text(encoding="utf-8", errors="surrogateescape")
    branch = WT.git(tree, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() or None
    gcfg = cfg[GP.CONFIG_KEY]
    try:
        plan = GP.plan(tree, gcfg, base=base or cfg["branch"], gate_command=cfg["gate_command"], events=events,
                       full=full, task_text=text, branch=branch, exclude=cfg.get("worktree_links") or (),
                       closure=GP.main_red(events) if GP.declared(gcfg) else None, primary=primary)
    except GP.GateConfigError as exc:
        raise click.ClickException(str(exc)) from exc
    stem = Path(source).stem if source else (branch or "gate").replace("/", "_")
    return {"tree": tree, "primary": primary, "cfg": cfg, "gcfg": gcfg, "events": events, "plan": plan,
            "task_id": task_id, "branch": branch, "stem": stem}


def _print_plan(plan: dict) -> None:
    click.echo(f"gate plan against {plan['base']} (fork {str(plan['fork'])[:8]}, tree {str(plan['tree'])[:8]}"
               f"{', DIRTY' if plan['dirty'] else ''}): {GP.summary(plan)}")
    for r in plan["reasons"][1:]:
        click.echo(f"  also full: {r}")
    for name, paths in sorted(plan["slices"].items()):
        click.echo(f"  slice {name}: {len(paths)} path(s): {', '.join(paths[:5])}{' ...' if len(paths) > 5 else ''}")
    if plan["unmatched"]:
        click.echo(f"  unmatched: {', '.join(plan['unmatched'][:10])}")
    if plan["tier"] == GP.TIER_SCOPED:
        for t in plan["tests"]:
            click.echo(f"  test {t}")
        for m in plan["markers"]:
            click.echo(f"  marker {m}")
        for c in plan["commands"]:
            click.echo(f"  command {c}")
        always = plan["always"]
        own = always.get(GP.OWN_RED) or []
        if always["changed_tests"] or always["last_failed"] or own:
            click.echo(f"  always run (R31): changed {always['changed_tests']}; first in the budget: last failed "
                       f"{always['last_failed']}" + (f", this branch's own red {own}" if own else ""))
        if always.get("deleted_tests"):
            click.echo(f"  always run (R31, SEL-264): readers and importers of deleted test files "
                       f"{always['deleted_tests']}")
    red = plan.get("main_red")
    if red:
        click.echo(f"  main is red (scheduled run {str(red['event_id'])[:8]}, {red['outcome']}): closure applied as "
                   f"{red['applied']}" + (f": {', '.join(plan['always'].get('main_red') or [])}"
                                         if red["applied"] == "failed_files" else "") + " (AD-034-R39)")


@gate_group.command("plan")
@click.option("--base", default=None, help="the branch the change is measured against (default: dispatch.branch)")
@click.option("--full", is_flag=True, help="ask for the full tier (AD-034-R29)")
@click.option("--task", default=None, help="task id or stem whose header may ask for the full tier")
@click.option("--json", "as_json", is_flag=True, help="the whole plan as JSON")
def plan_command(base, full, task, as_json):
    """Print what the gate would run for this checkout, and why. Reads only."""
    ctx = _context(base, task, full)
    if as_json:
        click.echo(GP.as_json(ctx["plan"]))
        return
    _print_plan(ctx["plan"])


@gate_group.command("run")
@click.option("--base", default=None, help="the branch the change is measured against (default: dispatch.branch)")
@click.option("--full", is_flag=True, help="run the full tier, `dispatch.gate_command` (AD-034-R29)")
@click.option("--task", default=None, help="task id or stem the record names (default: this session's launch); a "
              "Stop gate check naming it is not merge evidence (SEL-128)")
def run_command(base, full, task):
    """Run the plan and write its `gate_run` record to the primary's event store. Exit 0 pass, 1 red or timed out."""
    ctx = _context(base, task, full)
    plan, cfg = ctx["plan"], ctx["cfg"]
    _print_plan(plan)
    log = D.config_path(ctx["primary"], cfg["log_dir"]) / f"{ctx['stem']}.gate.log"
    try:
        result = GP.run(ctx["tree"], plan, ctx["gcfg"], gate_command=cfg["gate_command"],
                        timeout_s=cfg["gate_timeout_s"], log_path=log, primary=ctx["primary"],
                        **Q.interpreter_kw(Q.load_stations_config(cfg, ctx["primary"])))
    except GP.GateConfigError as exc:
        raise click.ClickException(str(exc)) from exc
    payload = GP.record_payload(plan, result, call_site="cli", events=ctx["events"], task_id=ctx["task_id"],
                                branch=ctx["branch"], log_rel=D.config_rel(ctx["primary"], log))
    ev = GP.emit(ctx["primary"], payload, actor=resolve_cli_actor())
    click.echo(f"gate {plan['tier']} {result['outcome']} in {result['seconds']:.1f} s "
               f"(tests run {result['tests_run']}; record {ev['event_id'][:8]}; log {payload['log_path']})")
    if payload["escapes"]:
        click.echo(f"  ESCAPES (failed here, not selected by the last scoped gate on this change set): "
                   f"{', '.join(payload['escapes'])}")
    if not result["ok"]:
        if result["failed_files"]:
            click.echo(f"  failed: {', '.join(result['failed_files'])}")
        sys.exit(1)


@gate_group.command("alone")
@click.argument("files", nargs=-1, required=True)
@click.option("--tip", default="HEAD", help="the commit the red gate ran on (default: this checkout's HEAD)")
@click.option("--base", default=None, help="main's base the red is compared against (default: dispatch.branch)")
@click.option("--timeout-s", type=float, default=None,
              help="each run's ceiling; default dispatch.gate.red_alone.timeout_s")
@click.option("--json", "as_json", is_flag=True, help="the two runs and the class as JSON")
def alone_command(files, tip, base, timeout_s, as_json):
    """SEL-214 (AD-034 ADDENDUM 40): run a red's failed FILES alone at --tip and at --base, each in a throwaway
    checkout, and print the class the pair gives (branch, main, flake, or none). Writes no record: the merge round
    records its own runs. Uses dispatch.gate.red_alone, or dispatch.gate.test_command with --timeout-s."""
    tree = Path.cwd().resolve()
    primary = WT.anchor(tree)
    config = load_project_config()
    if not config.get("dispatch"):
        raise click.ClickException("seldon.yaml has no `dispatch:` block: there is no test command to run")
    try:
        cfg = D.load_dispatch_config(tree, config)
    except D.DispatchConfigError as exc:
        raise click.ClickException(f"the dispatch block does not load: {exc}") from exc
    gcfg = cfg[GP.CONFIG_KEY]
    ra = gcfg.get("red_alone")
    if ra is None or timeout_s is not None:
        try:
            ra = GP.load_red_alone({"timeout_s": timeout_s if timeout_s is not None else (ra or {}).get("timeout_s"),
                                    **({"test_command": ra["test_command"]} if ra else {})},
                                   gcfg.get("test_command"))
        except GP.GateConfigError as exc:
            raise click.ClickException(f"{exc} (declare dispatch.gate.red_alone, or pass --timeout-s)") from exc
    tip_sha, base_sha = WT.rev(tree, tip), WT.rev(primary, base or cfg["branch"])
    if not tip_sha or not base_sha:
        raise click.ClickException(f"git holds no commit for --tip {tip!r} or --base {base or cfg['branch']!r}")
    log = D.config_path(primary, cfg["log_dir"]) / "gate_alone.log"
    pair = GP.alone_pair(primary, tip=tip_sha, base=base_sha, files=list(files), ra=ra, gcfg=gcfg, log_path=log,
                         links=list(cfg.get("worktree_links") or []),
                         **Q.interpreter_kw(Q.load_stations_config(cfg, primary)))
    ac = GP.alone_class(list(files), tip=pair["tip"], base=pair["base"], absent_on_base=pair["absent_on_base"])
    if as_json:
        import json
        click.echo(json.dumps({"pair": pair, "class": ac}, indent=2, sort_keys=True))
        return
    for side in ("tip", "base"):
        r = pair[side]
        if r is None:
            click.echo(f"{side}: not run")
            continue
        click.echo(f"{side} {r['commit'][:12]}: " + (r["error"] if r.get("error") else
                   f"{r['outcome']} in {r['seconds']:.1f} s, failed {r['failed_files'] or 'none'}"))
    if pair["why"]:
        click.echo(f"  {pair['why']}")
    click.echo(f"class: {ac['class'] if ac else 'none (the records decide)'}"
               + (f"; per file {ac['per_file']}" if ac else "") + f"; log {D.config_rel(primary, log)}")


@gate_group.command("main")
def main_command():
    """SEL-055 (AD-034-R38): run the scheduled full gate on main's head now, in a fresh detached checkout, and record it
    (call site `scheduled`). The dispatcher's pass runs the same thing when it is due. A red run opens the closure of
    R39 (notify, an Issue); a pass after a red run lifts it. Exit 0 on a pass, 1 on a red or timed-out gate."""
    from seldon.commands import dispatch_gate as GATE
    from seldon.commands import dispatch_main_run as MAIN

    primary = WT.anchor(Path.cwd().resolve())
    config = load_project_config()
    if not config.get("dispatch"):
        raise click.ClickException("seldon.yaml has no `dispatch:` block: there is no gate_command to run")
    try:
        cfg = D.load_dispatch_config(primary, config)
    except D.DispatchConfigError as exc:
        raise click.ClickException(f"the dispatch block does not load: {exc}") from exc
    driver = database = domain_config = None
    try:
        from seldon.commands.dispatch import _open_project
        _, _, driver, database, domain_config, _ = _open_project()
    except Exception as exc:  # noqa: BLE001 -- said, never swallowed: the run and its record do not need the graph
        click.echo(f"gate main: the graph is not open ({type(exc).__name__}: {exc}); a red run opens no Issue and "
                   f"a passing one resolves none",
                   err=True)
    try:
        # SEL-294 (AD-034-R72): one whole run at a time on the machine, this one too.
        with MAIN.machine_slot(primary) as waited:
            out = GATE.run_scheduled(primary, cfg, "requested: seldon gate main", driver=driver, database=database,
                                     domain_config=domain_config, actor=resolve_cli_actor(),
                                     extra={"slot_wait_s": waited})
    except (GATE.ScheduledBusy, GP.GateConfigError) as exc:
        raise click.ClickException(str(exc)) from exc
    finally:
        if driver is not None:
            driver.close()
    if not out["ok"]:
        sys.exit(1)
