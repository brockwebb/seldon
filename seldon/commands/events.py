"""`seldon events` — event-log maintenance and recoverability auditing.

Three commands, all built around one invariant: **the event log is append-only
and immutable.** Nothing here ever rewrites a line.

- ``migrate-legacy-ids`` — append a ``legacy_event_id_assigned`` record for each
  pre-envelope record that has no ``event_id``, freezing its deterministic
  derived id in the log.
- ``audit`` — read-only survey of one or many projects' logs for the same
  defect.
- ``replay-check`` — replay each log into a throwaway database and diff the
  result against the live graph. This is the measurement behind the
  Recoverability guarantee.
"""
from __future__ import annotations

from pathlib import Path
from typing import List

import click

from seldon.config import get_neo4j_driver, load_project_config, resolve_cli_actor
from seldon.core.events import append_event, event_count, make_event, read_events
from seldon.core.legacy_events import (
    LEGACY_ASSIGNMENT_EVENT_TYPE,
    assignment_records,
    is_legacy_record,
    make_assignment_payload,
    raw_records,
    scan_legacy_records,
    verify_assignments,
)
from seldon.core.projects import (
    DEFAULT_SCAN_DEPTH,
    PROJECT_ROOTS_ENV_VAR,
    ProjectRef,
    resolve_projects,
)


@click.group("events")
def events_group():
    """Inspect and repair the JSONL event log."""


# ---------------------------------------------------------------------------
# Shared option sets
# ---------------------------------------------------------------------------

def _scope_options(f):
    """Attach the project-scope options shared by `audit` and `replay-check`."""
    f = click.option(
        "--project-dir", "project_dirs", multiple=True,
        type=click.Path(exists=True, file_okay=False),
        help="Audit this project. Repeatable. Suppresses root scanning.",
    )(f)
    f = click.option(
        "--roots", "roots", multiple=True,
        type=click.Path(exists=True, file_okay=False),
        help="Directory to scan for projects. Repeatable. Defaults to "
             f"${PROJECT_ROOTS_ENV_VAR}, then to the current project alone.",
    )(f)
    f = click.option(
        "--depth", default=DEFAULT_SCAN_DEPTH, show_default=True, type=int,
        help="Maximum directory levels below each root to scan.",
    )(f)
    return f


def _log_status(ref: ProjectRef) -> dict:
    """Read one project's log and classify its legacy-id health.

    Args:
        ref: The project to inspect.

    Returns:
        A dict with keys ``events``, ``legacy``, ``assigned``, ``unassigned``,
        ``tamper`` and ``error``. ``error`` is populated instead of raising when
        the log is unreadable, so a fleet audit reports every project.
    """
    status = {
        "events": 0, "legacy": 0, "assigned": 0, "unassigned": 0,
        "tamper": [], "error": None,
    }
    if ref.not_a_project:
        status["error"] = ref.not_a_project
        return status
    if ref.config_error:
        status["error"] = f"seldon.yaml unreadable — {ref.config_error}"
        return status
    if not ref.event_log.exists():
        status["error"] = "no seldon_events.jsonl"
        return status
    try:
        events = read_events(ref.path)
    except Exception as exc:
        status["error"] = f"{type(exc).__name__}: {exc}"
        return status

    legacy_rows = scan_legacy_records(events)
    assigned = assignment_records(events)
    status["events"] = len(events)
    status["legacy"] = len(legacy_rows)
    status["assigned"] = len([r for r in legacy_rows if r["ordinal"] in assigned])
    status["unassigned"] = len([r for r in legacy_rows if r["ordinal"] not in assigned])
    status["tamper"] = verify_assignments(events)
    return status


# ---------------------------------------------------------------------------
# migrate-legacy-ids
# ---------------------------------------------------------------------------

@events_group.command("migrate-legacy-ids")
@click.option("--dry-run", is_flag=True, default=False,
              help="Report the plan without appending anything. The dry run "
                   "derives exactly the ids the live run would append, so its "
                   "report predicts the live outcome exactly.")
@click.option("--project-dir", "project_dir_opt", default=None,
              type=click.Path(exists=True, file_okay=False),
              help="Project root to migrate. Defaults to the current directory.")
@click.option("--actor", default=resolve_cli_actor, show_default="SELDON_ACTOR, cc or human",
              help="Who acts (default: SELDON_ACTOR, else cc in a Claude Code session, else human; "
                   "seldon.config.resolve_cli_actor, SEL-142)")
@click.option("--authority", default="accepted", show_default=True)
def migrate_legacy_ids(dry_run, project_dir_opt, actor, authority):
    """Assign deterministic ids to pre-envelope event-log records.

    Early Seldon wrote flat records with no ``event_id``. `read_events`
    de-duplicates on that field, so two such records looked like a collision and
    the whole log became unreadable — full replay was impossible and
    Recoverability, a declared guaranteed property, was broken.

    This command **appends** one ``legacy_event_id_assigned`` record per legacy
    line, carrying that line's ordinal, its full sha256 content digest, and the
    id derived from them. It never edits a line. The id recipe and the argument
    that a derived id cannot collide with a real uuid4 are in
    `seldon.core.legacy_events`.

    The appended records are **not** a lookup table `read_events` depends on:
    the reader re-derives every id from the line's own content on every read, so
    the log is readable whether or not this command has run. What the records
    add is *tamper evidence* — `seldon verify` re-derives each id and reports a
    mismatch, which can only mean an append-only line was edited.

    Idempotent. A record that already has an assignment is skipped, so a re-run
    appends nothing.
    """
    project_dir = Path(project_dir_opt) if project_dir_opt else Path.cwd()
    from seldon.core.events import store_path
    log_path = store_path(project_dir)

    if not log_path.exists():
        click.echo(f"No event log at {log_path}. Nothing to migrate.")
        return

    records = raw_records(log_path)
    events = read_events(project_dir)
    already = assignment_records(events)

    plan = []
    for ordinal, record in enumerate(records, start=1):
        if not is_legacy_record(record):
            continue
        payload = make_assignment_payload(ordinal, record)
        plan.append((ordinal, payload, ordinal in already))

    total_legacy = len(plan)
    pending = [p for p in plan if not p[2]]

    click.echo(f"Event log: {log_path}")
    click.echo(f"  records parsed        {len(records)}")
    click.echo(f"  legacy (no event_id)  {total_legacy}")
    click.echo(f"  already assigned      {total_legacy - len(pending)}")
    click.echo(f"  to assign             {len(pending)}")

    if total_legacy == 0:
        click.echo("\nNo legacy records. Nothing to do.")
        return

    click.echo()
    for ordinal, payload, done in plan:
        mark = "=" if done else "+"
        click.echo(
            f"  {mark} ordinal {ordinal:>6}  {payload['legacy_event_type']:<24} "
            f"{payload['assigned_event_id']}"
        )

    if not pending:
        click.echo("\nEvery legacy record already has an assignment record. No-op.")
        return

    if dry_run:
        click.echo(f"\nDry run — {len(pending)} record(s) would be appended. Nothing written.")
        return

    for ordinal, payload, _done in pending:
        append_event(
            project_dir,
            make_event(
                event_type=LEGACY_ASSIGNMENT_EVENT_TYPE,
                actor=actor,
                authority=authority,
                payload=payload,
            ),
        )

    click.echo(f"\nAppended {len(pending)} {LEGACY_ASSIGNMENT_EVENT_TYPE} record(s).")

    # Prove the repair on the way out: re-read and re-verify.
    events = read_events(project_dir)
    problems = verify_assignments(events)
    click.echo(f"Log now reads back cleanly: {len(events)} events "
               f"({event_count(project_dir)} lines).")
    if problems:
        click.echo("\nAssignment verification FAILED:", err=True)
        for p in problems:
            click.echo(f"  {p}", err=True)
        raise SystemExit(2)
    click.echo("Assignment verification passed.")


# ---------------------------------------------------------------------------
# audit
# ---------------------------------------------------------------------------

@events_group.command("audit")
@_scope_options
def events_audit(project_dirs, roots, depth):
    """Survey event logs for missing ``event_id`` values. Read-only.

    Reports, per project: total events, how many are legacy records, how many
    already carry an assignment record, and any tamper finding. Nothing is
    written to any project — a defect in someone else's project is theirs to
    migrate, not this command's to fix.
    """
    projects, notes = resolve_projects(project_dirs, roots, depth=depth)
    for note in notes:
        click.echo(f"  {note}")
    click.echo()

    if not projects:
        click.echo("No projects to audit.")
        return

    width = max(len(p.name) for p in projects)
    click.echo(f"  {'project'.ljust(width)}  {'database':<38} "
               f"{'events':>7} {'legacy':>7} {'assigned':>9} {'unassigned':>11}")
    click.echo(f"  {'-' * width}  {'-' * 38} {'-' * 7} {'-' * 7} {'-' * 9} {'-' * 11}")

    defective: List[str] = []
    broken: List[str] = []
    for ref in projects:
        st = _log_status(ref)
        db = ref.database or "(unset)"
        if st["error"]:
            click.echo(f"  {ref.name.ljust(width)}  {db:<38} {st['error']}")
            broken.append(ref.name)
            continue
        click.echo(
            f"  {ref.name.ljust(width)}  {db:<38} "
            f"{st['events']:>7} {st['legacy']:>7} {st['assigned']:>9} {st['unassigned']:>11}"
        )
        if st["unassigned"]:
            defective.append(ref.name)
        for problem in st["tamper"]:
            click.echo(f"      TAMPER: {problem}")

    click.echo()
    if defective:
        click.echo(
            f"  {len(defective)} project(s) hold legacy records with no assignment "
            f"record: {', '.join(defective)}"
        )
        click.echo("  Run `seldon events migrate-legacy-ids` inside each one.")
    else:
        click.echo("  No unassigned legacy records found.")
    if broken:
        click.echo(f"  {len(broken)} project(s) could not be read: {', '.join(broken)}")


# ---------------------------------------------------------------------------
# replay-check
# ---------------------------------------------------------------------------

@events_group.command("replay-check")
@_scope_options
@click.option("--verbose", is_flag=True, default=False,
              help="List every differing artifact and relationship, not just counts.")
def events_replay_check(project_dirs, roots, depth, verbose):
    """Replay each project's event log and diff it against its live graph.

    This is the measurement behind the Recoverability guarantee: if the graph is
    a projection of the log, replaying the log must reproduce the graph.

    The replay runs into a throwaway database that is created for the run and
    dropped afterwards. **No project database is ever written to** — each live
    graph is read only, to fingerprint it.

    A mismatch is usually not a replay bug. It means something wrote to the
    graph without writing an event, so that state cannot be rebuilt. Diagnose
    the un-evented write; do not reconcile by editing either side.
    """
    projects, notes = resolve_projects(project_dirs, roots, depth=depth)
    for note in notes:
        click.echo(f"  {note}")
    click.echo()

    if not projects:
        click.echo("No projects to check.")
        return

    from seldon.core.replay_check import replay_check

    failures = 0
    for ref in projects:
        click.echo(f"  {ref.name}  [{ref.database or '(unset)'}]")
        if ref.not_a_project:
            click.echo(f"      SKIP — {ref.not_a_project}")
            continue
        if ref.config_error:
            click.echo(f"      SKIP — seldon.yaml unreadable: {ref.config_error}")
            failures += 1
            continue
        if not ref.database:
            click.echo("      SKIP — seldon.yaml names no neo4j.database")
            failures += 1
            continue
        if not ref.event_log.exists():
            click.echo("      SKIP — no seldon_events.jsonl")
            continue
        try:
            config = load_project_config(ref.path)
            driver = get_neo4j_driver(config)
        except Exception as exc:
            click.echo(f"      SKIP — cannot connect: {type(exc).__name__}: {exc}")
            failures += 1
            continue
        try:
            cmp = replay_check(ref.path, driver, ref.database)
        finally:
            driver.close()

        if cmp.matches:
            # Artifact-scoped, matching what `matches` actually compared — a
            # raw node total would over-report on a database that also holds
            # non-Seldon content.
            ok_nodes, ok_edges = cmp._artifact_counts(cmp.live)
            click.echo(
                f"      OK — {cmp.events_replayed} events replayed; "
                f"{ok_nodes} artifacts / {ok_edges} "
                f"relationships reproduced exactly"
            )
            continue

        failures += 1
        for line in cmp.summary_lines():
            # `note:` lines are context, not findings — labelling them MISMATCH
            # is the same cry-wolf problem the artifact-scoped counts fixed.
            prefix = "  " if line.startswith("note:") else "MISMATCH: "
            click.echo(f"      {prefix}{line}")
        if verbose:
            for aid in cmp.missing_artifacts:
                click.echo(f"        live-only artifact {aid} "
                           f"({cmp.live.types.get(aid)}, state={cmp.live.states.get(aid)})")
            for aid in cmp.extra_artifacts:
                click.echo(f"        replay-only artifact {aid} "
                           f"({cmp.replayed.types.get(aid)})")
            for aid, live_state, replay_state in cmp.state_mismatches:
                click.echo(f"        state {aid} ({cmp.live.types.get(aid)}): "
                           f"live={live_state!r} replayed={replay_state!r}")
            for f, r, t, n in cmp.missing_edges:
                click.echo(f"        live-only edge {f} -[{r}]-> {t} x{n}")
            for f, r, t, n in cmp.extra_edges:
                click.echo(f"        replay-only edge {f} -[{r}]-> {t} x{n}")

    click.echo()
    if failures:
        click.echo(f"  {failures} project(s) did not reproduce cleanly.")
        raise SystemExit(2)
    click.echo("  All checked projects reproduce from their event log.")


@events_group.command("uncreated")
@click.option("--project-dir", "project_dir_opt", default=None, type=click.Path(exists=True, file_okay=False),
              help="Project root (default: the current directory).")
@click.option("--type", "artifact_type", default="ResearchTask", show_default=True, help="The artifact type to list.")
def events_uncreated(project_dir_opt, artifact_type):
    """List the artifacts of a type that the store never creates, and their repair (SEL-323). Read-only.

    `seldon rebuild` would lose each one. They come from lines lost with a worktree whose store git ignored, or from a
    write past the event path. `seldon artifact adopt` writes the missing creations from the live graph; this prints the
    full ids it takes, with the other uncreated nodes their edges need in the same call. A creation that a linked
    worktree still holds is listed apart: its session's finish carries it.
    """
    import shlex

    from seldon.core import event_ref as ER
    from seldon.core.adopt_node import uncreated

    project_dir = Path(project_dir_opt).resolve() if project_dir_opt else Path.cwd()
    config = load_project_config(project_dir)
    events = read_events(project_dir)
    driver = get_neo4j_driver(config)
    try:
        with driver.session(database=config["neo4j"]["database"]) as session:
            out = uncreated(events, session, ER.creations_in_worktrees(project_dir), artifact_type)
    finally:
        driver.close()

    def show(title: str, rows: list) -> None:
        click.echo(f"{title}: {len(rows)}")
        for r in rows:
            where = r.get("worktree") or r.get("why")
            click.echo(f"  {r['id']}  {r['type'] or '-'}  state={r['state'] or '-'}  events={r['events']}  "
                       f"launches={r['launches']}  {r['source_file'] or r['name'] or '(no name or file held)'}"
                       + (f"  [{where}]" if where else ""))

    show(f"{artifact_type} with no creating event, in the live graph", out["adoptable"])
    click.echo(f"  of these, launched: {sum(1 for r in out['adoptable'] if r['launches'])}")
    show("Needed in the same call (an edge ends there, and the store does not create it either)", out["ends"])
    show("Its creation is still in a linked worktree's store; not to be adopted", out["in_worktree"])
    show("Named by events and absent from the live graph: nothing to adopt from", out["gone"])
    show("An edge ends there and `adopt` cannot write it", out["unservable"])
    ids = [r["id"] for r in out["adoptable"] + out["ends"]]
    if ids:
        click.echo(f"\nseldon artifact adopt --project {shlex.quote(str(project_dir))} --dry-run "
                   f"--reason 'the creating events were lost (seldon events uncreated)' \\\n  " + " \\\n  ".join(ids))


@events_group.command("seal")
@click.option("--project-dir", "project_dir_opt", default=None,
              help="Project root (default: the current directory).")
@click.option("--push", is_flag=True, default=False,
              help="Also push refs/seldon/events to the store's remote (event_store.remote).")
def events_seal(project_dir_opt, push):
    """Seal the event store's new lines to `refs/seldon/events` (SEL-096, AD-040-R2).

    Only under `event_store.placement: common_dir`, where the pass seals the store at every point it once committed
    it; this is the same seal by hand. The seal is plumbing alone (no working tree, index or hook) and refuses a store
    that is not an append to what the ref holds. Under the default `working_tree` placement the store is a tracked
    file and is committed, not sealed, so this refuses.
    """
    from seldon.core import event_ref as ER
    from seldon.core.events import store_in_tree

    project_dir = Path(project_dir_opt) if project_dir_opt else Path.cwd()
    if store_in_tree(project_dir):
        raise click.ClickException(
            "event_store.placement is working_tree (the default): the store is a tracked file, committed by the "
            "pass, and has no ref to seal to (AD-040-R5)")
    try:
        out = ER.seal(project_dir)
    except ER.SealRefused as exc:
        raise click.ClickException(str(exc))
    if out["sealed"]:
        click.echo(f"sealed {out['lines']} line(s), {out['bytes']} byte(s) -> {ER.REF} {out['commit']}")
    else:
        click.echo(f"nothing to seal ({out['reason']}); {ER.REF} {out['commit'] or '(none)'}")
    if push:
        pushed = ER.push(project_dir)
        click.echo(f"push: {pushed['reason'] or 'pushed'} {pushed.get('stderr', '')}".rstrip())
        if pushed["reason"] in ("push_failed", "no_remote"):
            raise SystemExit(1)


@events_group.command("cut-over")
@click.option("--project-dir", "project_dir_opt", default=None,
              help="Project root (default: the current directory).")
@click.option("--back", is_flag=True, default=False,
              help="Reverse it (AD-040 section 8): the ref's blob is the store in the working tree again, as it was "
                   "before the cut-over. A store that was tracked is committed, also where an ignore rule matches it; "
                   "one that git ignored is put on disk and in no commit.")
@click.option("--dry-run", is_flag=True, default=False, help="Print the steps and change nothing.")
def events_cut_over(project_dir_opt, back, dry_run):
    """Move the event store to git's common directory and its ref (SEL-103, AD-040-R5), or back with `--back`.

    Under the pass lease, with no dispatched session in flight and a clean tree on the configured branch: seal
    `seldon_events.jsonl` (tracked, or ignored by git: SEL-323) to `refs/seldon/events`, copy it byte for byte to
    `<git common dir>/seldon/events.jsonl`, and in ONE commit set `event_store.placement: common_dir`, remove the file
    from the tree and drop its `merge=union` line; then declare the fetch refspec and push the branch and the ref.
    Refuses, naming why, in a project with no `dispatch:` block (its store stays tracked; `--dry-run` refuses too), on a
    held lease, a session in flight, a dirty tree, another branch, or a store that is not an
    append to the existing ref. An ignored store is in no commit until this pushes the ref with every line of it;
    `--dry-run` says which case it is.
    `--back` writes the ref's blob as `seldon_events.jsonl` and commits the placement `working_tree`; the ref is kept.
    A store that was tracked before the cut-over is in that commit with its union line restored, also where an ignore
    rule matches it. One that git ignored is put back on disk and in no commit.
    """
    from seldon.core import event_ref as ER

    project_dir = Path(project_dir_opt) if project_dir_opt else Path.cwd()
    if dry_run:
        try:
            steps = ER.cut_over_plan(project_dir, back=back)
        except ER.CutOverRefused as exc:
            raise click.ClickException(f"cut-over refused: {exc}")
        click.echo(f"dry run: `seldon events cut-over{' --back' if back else ''}` would, in {project_dir}:")
        for i, step in enumerate(steps, 1):
            click.echo(f"  {i}. {step}")
        return
    try:
        out = ER.cut_over(project_dir, back=back)
    except ER.CutOverRefused as exc:
        raise click.ClickException(f"cut-over refused: {exc}")
    verb = "returned to the tracked file" if back else "cut over to the common directory"
    click.echo(f"event store {verb}: commit {out['commit']}")
    click.echo(f"  {ER.REF} {out['ref']}: {out['lines']} line(s), {out['bytes']} byte(s)")
    if out["stragglers"]:
        click.echo(f"  straggler append(s) carried: {out['stragglers']} byte(s)")
    click.echo(f"  refspec: {out['refspec']}")
    touching = out.get("kept_branches_touching_store") or []
    if touching:
        click.echo(f"  {len(touching)} kept branch(es) changed the store since their merge base; a rebase of one onto "
                   f"this commit stops on a modify/delete of the store, resolved by `git rm` of it (its lines are "
                   f"already in the store; AD-040 ADDENDUM 02 section 3): {', '.join(touching)}")
    failed = []
    for name, pushed in (("branch", out["push_branch"]), ("ref", out["push_ref"])):
        click.echo(f"  push {name}: {pushed['reason'] or 'pushed'} {pushed.get('stderr', '')}".rstrip())
        if pushed["reason"] in ("push_failed", "no_remote"):
            failed.append(name)
    if failed:
        click.echo("  the commit is made; push it by hand: `git push <remote> <branch>` and "
                   "`seldon events seal --push`", err=True)
        raise SystemExit(1)
