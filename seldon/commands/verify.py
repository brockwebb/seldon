"""
seldon verify — project integrity checks.

Runs its checks in order: file hash integrity, ontology freshness,
glossary compliance, reference resolution, stale artifacts,
open blocking tasks, blocks and cross-project waits (AD-038-R7, R8),
unregistered files, relationship-type case,
`precedes` DAG integrity, task source-file resolution, event-log readability,
and event-log replay.
Reports issues with actionable remediation guidance.

Exit codes:
    Default mode:
        0 — all clean
        1 — warnings only (stale artifacts, open blocking tasks, missing task source files)
        2 — issues found (hash mismatch, ontology drift, unresolvable refs,
            unregistered files, non-canonical relationship types, a malformed
            `precedes` subgraph)
    Strict mode (--strict):
        0 — no Tier A violations (advisory findings may exist)
        2 — Tier A violations found (file hashes, ontology, glossary, references, unregistered files)
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import click

from seldon.config import (
    load_project_config,
    get_neo4j_driver,
    get_sections_dir,
    get_shared_ontology_sources,
    missing_shared_ontology_dir,
    ONTOLOGY_MASTER_DB,
)
from seldon.core import tracked_dirs as TD

#: The pass-ledger check's report name (Check 19).
PL_CHECK_NAME = "Pass ledger"
from seldon.core.graph import get_stale_artifacts
from seldon.core.staleness import (
    partition_stale,
    resolver_for_session,
    stale_label,
)
from seldon.domain.loader import load_domain_config
from seldon.paper.build import REFERENCE_PATTERN
from seldon.paper.glossary_check import find_vocabulary_rule_files, run_glossary_check
from seldon.paper.numbering import XREF_PATTERN


# ---------------------------------------------------------------------------
# Check 13: Governed documents (AD-030)
# ---------------------------------------------------------------------------

def check_governed(driver, database: str, project_dir: Path, config: dict) -> CheckResult:
    """Fail when a governed document's ledger hash is not what the graph holds.

    AD-030-R3 puts ingest on the commit, not on a cron: the defect window is the gap between a
    ruling being written and the next task being registered, and a daily sweep leaves that window
    open. This is the check that closes it — `--fix` runs `governed sync`, and `--strict` refuses
    a commit whose governed documents have moved without the graph following.

    A project with no governed graph passes and says so. The governed graph is opt-in per project
    (AD-030 names Seldon's own repository as the first corpus, not every repository), and a check
    that failed on its absence would make every other project adopt it by force.

    Args:
        driver: Neo4j driver.
        database: Project database name.
        project_dir: Project root.
        config: Loaded seldon.yaml.

    Returns:
        A CheckResult named "Governed docs".
    """
    from seldon.core import governed

    ledger = governed.ledger_path(project_dir, config)
    if not ledger.is_file():
        return CheckResult(
            name="Governed docs", symbol="pass",
            summary="No governed graph in this project — skipping (AD-030 is opt-in per project)",
        )

    try:
        stale = governed.out_of_date(project_dir, config, driver, database)
    except ValueError as exc:
        return CheckResult(
            name="Governed docs", symbol="fail",
            summary="The governed ledger cannot be read",
            details=[str(exc)],
        )

    # A file the ledger has never heard of is invisible to the hash comparison above: it is in
    # neither the ledger nor the graph, so nothing disagrees about it. AD-030-R1 says every
    # governed document is graph content, and this is what makes "every" mean it.
    new_files = governed.uncataloged(project_dir, config)

    if not stale and not new_files:
        view = governed.read_ledger(ledger)
        return CheckResult(
            name="Governed docs", symbol="pass",
            summary=f"All {len(view.documents())} governed documents in sync",
        )

    details = [f"{p} — run `seldon governed sync`" for p in stale[:20]]
    details += [
        f"{p} — never cataloged; run `make -C governed catalog && make -C governed sweep`"
        for p in new_files[:20]
    ]
    parts = []
    if stale:
        parts.append(f"{len(stale)} not synced into the graph")
    if new_files:
        parts.append(f"{len(new_files)} never cataloged")
    return CheckResult(
        name="Governed docs", symbol="fail",
        summary=f"Governed documents: {', '.join(parts)}",
        details=details,
        # Only the sync half is fixable here. Cataloging and ingesting a NEW file runs the Squiddy
        # pipeline, which is a different toolchain with its own gates; `--fix` says what to run
        # rather than running it, because a fix that silently invoked another repository's
        # pipeline would be the opposite of the boundary AD-030-R10 draws.
        fixable=bool(stale),
    )


def check_binding_constraints(driver, database: str, project_dir: Path, config: dict) -> CheckResult:
    """Fail when a task is constrained by a ruling that no longer binds (AD-030-R24).

    A retired ruling's text has left its document and a superseded one has been replaced. An edge
    saying a task is constrained by either asserts an obligation nothing imposes, which is the
    mirror image of the defect AD-030 was written to end — there, a ruling that existed bound
    nothing; here, a ruling that does not exist binds something.

    Two guards already stop this at the gate: `read_rulings` filters in the query and
    `match_rulings` filters in the matcher. This is the standing detector for the case they cannot
    see — on 2026-09-12 a long-lived MCP server process wrote nine such edges from the module as
    it stood before either guard shipped. A guard nothing checks is a guard that goes stale.

    Args:
        driver: Neo4j driver.
        database: Project database name.
        project_dir: Project root.
        config: Loaded seldon.yaml.

    Returns:
        A CheckResult named "Binding constraints".
    """
    from seldon.core import governed

    if not governed.ledger_path(project_dir, config).is_file():
        return CheckResult(
            name="Binding constraints", symbol="pass",
            summary="No governed graph in this project — skipping (AD-030 is opt-in per project)",
        )
    rows = governed.non_binding_constraints(driver, database)
    if not rows:
        return CheckResult(
            name="Binding constraints", symbol="pass",
            summary="Every `constrained_by` edge points at a ruling that still binds",
        )
    details = [
        f"{(r['task_name'] or r['task'])[:60]} → "
        f"{r['ruling_identifier'] or r['ruling'][:8]} [{r['state']}] in {r['source_document']}"
        for r in rows[:20]
    ]
    return CheckResult(
        name="Binding constraints", symbol="fail",
        summary=f"{len(rows)} `constrained_by` edge(s) point at a ruling that no longer binds",
        details=details,
        fixable=True,
    )


def _fix_binding_constraints(project_dir: Path, quiet: bool = False) -> None:
    """Remove the edges, through the event log so the repair is itself on the record."""
    from seldon.config import get_current_session, get_neo4j_driver, load_project_config
    from seldon.core import governed

    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    try:
        removed = governed.prune_non_binding_constraints(
            project_dir=project_dir, driver=driver,
            database=config["neo4j"]["database"],
            session_id=get_current_session(project_dir),
        )
    finally:
        driver.close()
    if not quiet:
        for row in removed:
            click.echo(f"    removed {(row['task_name'] or row['task'])[:50]} → "
                       f"{row['ruling_identifier'] or row['ruling'][:8]} [{row['state']}]")


# ---------------------------------------------------------------------------
# Check 15: the decision register (AD-033)
# ---------------------------------------------------------------------------

def check_decisions(driver, database: str, project_dir: Path, config: dict) -> CheckResult:
    """Fail on a register file the command did not write, an unregistered label, a dangling
    rationale, a hand-edited REGISTER.md, a stale projection, or a task bound to a record that
    does not bind (AD-033-R2, R4, R7).

    A project with no `decisions:` block in seldon.yaml WARNS (AD-033-R13, SEL-033): AD-033-R1 makes the
    register every task-registering repository's, and hazbrief-mcp ran twenty days with none and nothing
    said so. A warning, not a failure: declaring the register is the project's own one-block act, and a
    Tier A failure would hold every task of a project that has not made it yet.

    Returns:
        A CheckResult named "Decision register". Fixable when every finding is one the projection
        repairs (a stale node or an un-rendered REGISTER.md); a broken chain or an unregistered
        label is never fixed by a command, because the fix is a decision.
    """
    from seldon.core import decisions as dr

    try:
        s = dr.settings(project_dir, config)
    except dr.RegisterError as exc:
        return CheckResult(name="Decision register", symbol="fail", summary=str(exc))
    if s is None:
        return CheckResult(name="Decision register", symbol="warn", summary=dr.NO_REGISTER_NOTICE,
                           details=[dr.NO_REGISTER_REMEDY])
    try:
        findings = dr.check(project_dir, config)
    except (dr.RegisterError, dr.BrokenRegister) as exc:
        return CheckResult(name="Decision register", symbol="fail", summary=str(exc)[:300])
    fixable_only = all("REGISTER.md" in f for f in findings)
    pending = []
    if not any("chain" in f or "hash" in f or "bytes" in f for f in findings):
        u = dr.Universe(s)
        stale = []
        try:
            have = {}
            with driver.session(database=database) as session:
                for r in session.run("MATCH (d:Artifact:Decision) RETURN d.decision_id AS q, "
                                     "d.register_hash AS h, d.state AS st").data():
                    have[r["q"]] = (r["h"], r["st"])
            for repo in u.scope_repos():
                # SEL-042 Part D (AD-033-R14): a branch's pending records carry no record_hash until the merge numbers
                # them, and the graph is projected from numbered records only, so the projection is compared with the
                # chain alone and the pending records are reported, not read as stale (squiddy SQ-124, hazbrief
                # HB-193: `KeyError: 'record_hash'` ended verify and lost every other check's result).
                reg = u.register(repo)
                pending += [(repo, p) for p in reg.pending_files()]
                for rec in dr.fold(reg.events(include_pending=False)).values():
                    if have.get(rec.id) != (rec.last_hash, rec.status):
                        stale.append(rec.id)
        except (dr.RegisterError, dr.BrokenRegister) as exc:
            findings.append(f"projection: {exc}")
            fixable_only = False
        if stale:
            findings.append(f"projection: {len(stale)} record(s) not projected as the register "
                            f"says (first: {', '.join(stale[:5])}); run `seldon decision project`")
        # SEL-058 (AD-033-R16): fixable. `--fix` projects first, then ends each edge that still binds nothing as a
        # `link_removed` event, as it does a Ruling's (`Binding constraints`).
        # SEL-063 (AD-033 ADDENDUM 04): only an open artifact's edge, and not one to a record a pending record of this
        # checkout accepts.
        try:
            pending_accepted = dr.pending_acceptances(project_dir, config)
        except (dr.RegisterError, dr.BrokenRegister) as exc:
            findings.append(f"binding: pending records not read: {exc}")
            fixable_only = False
            pending_accepted = set()
        for row in dr.non_binding_decision_edges(driver, database, domain_config=_get_domain_config(config),
                                                 pending_accepted=pending_accepted):
            findings.append(f"binding: {row['task_name']} is bound to {row['decision_id']}, which is {row['state']} "
                            f"(only accepted records bind, AD-033-R4; `seldon verify --fix` ends the edge)")
    pending_line = _pending_line(pending)
    if not findings:
        return CheckResult(name="Decision register", symbol="pass",
                           summary="Register verifies; every label registered; projection current"
                                   + (f"; {pending_line}" if pending_line else ""),
                           details=[pending_line] if pending_line else [])
    return CheckResult(name="Decision register", symbol="fail",
                       summary=f"{len(findings)} register finding(s)",
                       details=findings[:25] + ([pending_line] if pending_line else []),
                       fixable=fixable_only)


def _pending_line(pending: list) -> str | None:
    """SEL-042 Part D (AD-033-R14): `N pending record(s), numbered at merge: <id> <event>, ...`, or None."""
    if not pending:
        return None
    import yaml
    named = []
    for _repo, path in pending:
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            named.append(f"{data.get('id', path.name)} {data.get('event', '?')}")
        except (OSError, yaml.YAMLError) as exc:
            named.append(f"{path.name} (unreadable: {type(exc).__name__})")
    return f"{len(named)} pending record(s), numbered at merge: {', '.join(named)}"


# ---------------------------------------------------------------------------
# Check 15b: requirements (AD-013-R3, SEL-033)
# ---------------------------------------------------------------------------

def check_requirements(driver, database: str, project_dir: Path, config: dict) -> CheckResult:
    """Warn on a requirement with no `verified_by` test (rejected ones excepted) and on a declared projection that
    differs from a fresh render (AD-013-R3).

    Advisory, as a stale Result is: an unverified requirement is a property of the project's history, not of the
    change in hand, so it is not Tier A. A project with no requirement and no projection passes.

    SEL-035: the unverified are counted by method (AD-013-R6); the test markers' trace is planned, not written,
    and its pending edges and findings are reported (AD-013-R5: verify reads, `seldon req trace` writes); a
    `verified` requirement with no qualifying edge is named (AD-013-R1's invariant).
    """
    from seldon.core import req_trace as RT
    from seldon.core import requirements as RQ
    from seldon.domain.loader import load_domain_config

    try:
        total = RQ.count(driver, database)
        missing = RQ.unverified(driver, database)
        stale = RQ.stale_projections(project_dir, driver, database, config)
        tr = None
        if total:
            name = (config.get("project") or {}).get("domain", "research")
            dc = load_domain_config(Path(__file__).parent.parent / "domain" / f"{name}.yaml")
            tr = RT.plan_trace(project_dir, driver, database, dc, config)
    except RQ.RequirementsError as exc:
        return CheckResult(name="Requirements", symbol="warn", summary=str(exc)[:300])
    if total == 0 and not stale:
        return CheckResult(name="Requirements", symbol="pass", summary="No requirements in the graph")
    details = []
    for method, ids in RQ.by_method(missing).items():
        what, clears = (("no test", "mark a test `@pytest.mark.verifies(\"<id>\")`, then `seldon req trace`")
                        if method == RQ.DEFAULT_METHOD else
                        ("no evidence", "`seldon req update <id> --evidence <Result or Issue id>`"))
        details.append(f"{len(ids)} of method {method} with {what} (first: {', '.join(ids[:10])}); {clears}")
    bad = [r["id"] for r in missing if r["state"] == "verified"]
    if bad:
        details.append(f"{len(bad)} verified with no qualifying verified_by edge (AD-013-R1): {', '.join(bad[:10])}")
    if tr is not None and (tr.added or tr.removed):
        details.append(f"the test markers' trace is not in the graph: {len(tr.added)} edge(s) to add, "
                       f"{len(tr.removed)} to remove; run `seldon req trace`")
    if tr is not None:
        details.extend(tr.findings[:10])
    details.extend(stale)
    if not details:
        return CheckResult(name="Requirements", symbol="pass",
                           summary=f"{total} requirement(s), each verified by its method; projections current")
    return CheckResult(name="Requirements", symbol="warn",
                       summary=f"{total} requirement(s): {len(missing)} unverified, {len(stale)} projection "
                               f"finding(s)", details=details[:25])


# ---------------------------------------------------------------------------
# Check 16: prior-art receipts (AD-036-R4)
# ---------------------------------------------------------------------------

def check_prior_art(project_dir: Path, config: dict) -> CheckResult:
    """Fail when a design note outside the AD-036 baseline has no passing prior-art verdict for
    its current bytes in the governed ledger.

    `seldon verify` is the commit gate (CLAUDE.md: run it before committing), so this is where a
    note without receipts is refused at commit. The check reads verdicts; it does not run them,
    because a verification re-runs graph searches (seconds each) and `verify` must stay cheap.
    `--fix` runs `seldon prior-art verify` on each note that has no verdict for its bytes.

    A project with no `prior_art:` block passes and says so: the gate is per project.
    """
    from seldon.core import prior_art as pa

    if not isinstance(config.get("prior_art"), dict):
        return CheckResult(name="Prior art", symbol="pass",
                           summary="No prior_art block in this project; skipping (AD-036)")
    try:
        rows = pa.gate_status(project_dir, config)
    except pa.PriorArtError as exc:
        return CheckResult(name="Prior art", symbol="fail", summary=str(exc)[:300])
    from seldon.core.governing_commit import uncommitted

    bad = [r for r in rows if not r["ok"]]
    # AD-036 ADDENDUM 05 (DESK-001): a note committed without a passing verdict is a declared
    # draft (the commit-msg hook admits it only under `draft:`; `bypassed` audits the rest). It is
    # held at registration and dispatch, so it warns here instead of failing every later task's
    # `--strict`. A note with uncommitted bytes is the change in hand and still fails.
    drafts = [r for r in bad if not uncommitted(project_dir, r["note"])]
    bad = [r for r in bad if r not in drafts]
    if not bad and not drafts:
        return CheckResult(name="Prior art", symbol="pass",
                           summary=f"{len(rows)} note(s) outside the baseline, each with a "
                                   f"passing verdict (AD-036-R4)")
    if not bad:
        return CheckResult(name="Prior art", symbol="warn",
                           summary=f"{len(drafts)} committed draft note(s) without a passing "
                                   f"verdict; tasks governed by them are held (AD-036 ADDENDUM 05)",
                           details=[f"draft: {r['note']}: {r['why']}" for r in drafts[:25]])
    fixable = all(r["why"].startswith("no prior-art verdict") for r in bad)
    return CheckResult(name="Prior art", symbol="fail",
                       summary=f"{len(bad)} design note(s) without a passing prior-art verdict "
                               f"(AD-036-R4)" + (f"; {len(drafts)} committed draft(s)" if drafts else ""),
                       details=[f"{r['note']}: {r['why']}" for r in bad[:25]]
                       + [f"draft: {r['note']}: {r['why']}" for r in drafts[:25]], fixable=fixable)


def check_own_graphs(project_dir: Path, config: dict) -> CheckResult:
    """AD-036-R27 (SEL-039): warn when the project has a `prior_art:` block and a graph directory of its own, and the
    prior-art graph arm can read none of its own graphs (a served export and a served index), so its graph searches
    never reach its own literature. A warning, never a failure, as a missing decision register is (AD-033-R13):
    building a graph's index is the project's own act. A malformed prior_art block is check 16's to fail."""
    from seldon.core import prior_art as pa

    name = "Prior-art own graphs"
    try:
        notice = pa.own_graph_notice(project_dir, config)
    except pa.PriorArtError as exc:
        return CheckResult(name=name, symbol="warn", summary=f"not checked: the prior_art block: {str(exc)[:200]}")
    if notice is None:
        return CheckResult(name=name, symbol="pass",
                           summary="the graph arm reads this project's own graphs first, or it has none "
                                   "(AD-036-R25)")
    return CheckResult(name=name, symbol="warn", summary=notice[:300], details=[notice])


def check_gate(project_dir: Path, config: dict) -> CheckResult:
    """SEL-041 (AD-034-R36): warn, never fail, when the project declares a `gate_command` the planner cannot choose tests
    from, so every merge gate runs it whole (SEL-293, `unbounded`), and when the median of its last ten scoped gates exceeds `dispatch.gate.warn_seconds`. A
    project with no `dispatch:` block has no gate and passes. A dispatch block that does not load is another check's
    to fail; here it is a warning that the gate was not read."""
    from seldon.core import dispatch as D
    from seldon.core import gate_plan as GP
    from seldon.core.events import read_events

    name = "Gate"
    if not config.get("dispatch"):
        return CheckResult(name=name, symbol="pass", summary="no dispatch block: no gate to time")
    try:
        cfg = D.load_dispatch_config(project_dir, config)
    except D.DispatchConfigError as exc:
        return CheckResult(name=name, symbol="warn", summary=f"not checked: the dispatch block: {str(exc)[:200]}")
    warns = GP.warnings(cfg[GP.CONFIG_KEY], cfg["gate_command"], read_events(project_dir),
                        lane=cfg.get("coordination_lane"))  # SEL-055 (AD-034-R40)
    if warns:
        return CheckResult(name=name, symbol="warn", summary=f"{len(warns)} gate warning(s) (AD-034-R36): "
                                                             f"{warns[0][:200]}", details=warns)
    gcfg = cfg[GP.CONFIG_KEY]
    return CheckResult(name=name, symbol="pass",
                       summary=((f"{len(gcfg['slices'])} slice(s) declared" if gcfg["slices"] else
                                 f"no slices; bounded at {gcfg['budget']['seconds']:g} test-seconds")
                                if GP.declared(gcfg) else
                                "no gate command declared") + "; no gate warning (AD-034-R36)")


def check_protected_paths(project_dir: Path, config: dict) -> CheckResult:
    """SEL-066 (AD-038-R49): warn, never fail, on a `dispatch.protected_paths` pattern that matches no tracked path. A
    misspelt pattern protects nothing and says nothing; a pattern for a file not yet written (a week's grants before
    the first week) is legitimate, so this is a warning to read, not a refusal."""
    from seldon.core import dispatch as D
    from seldon.core import lane as LN

    name = "Protected paths"
    if not config.get("dispatch"):
        return CheckResult(name=name, symbol="pass", summary="no dispatch block: no protected paths")
    try:
        cfg = D.load_dispatch_config(project_dir, config)
    except D.DispatchConfigError as exc:
        return CheckResult(name=name, symbol="warn", summary=f"not checked: the dispatch block: {str(exc)[:200]}")
    patterns = cfg.get(LN.PROTECTED_KEY) or []
    if not patterns:
        return CheckResult(name=name, symbol="pass", summary="none declared (AD-038-R49)")
    r = D.git(project_dir, "ls-files", "-z")
    if r.returncode != 0:
        return CheckResult(name=name, symbol="warn", summary=f"not checked: git ls-files: {r.stderr.strip()[:200]}")
    unmatched = LN.unmatched_protected(patterns, [t for t in r.stdout.split("\0") if t])
    if unmatched:
        details = [f"{p} matches no tracked path" for p in unmatched]
        return CheckResult(name=name, symbol="warn", summary=f"{len(unmatched)} of {len(patterns)} protected "
                                                             f"pattern(s) match no tracked path (AD-038-R49): "
                                                             f"{', '.join(unmatched)[:200]}", details=details)
    return CheckResult(name=name, symbol="pass", summary=f"{len(patterns)} protected pattern(s), each matching a "
                                                         f"tracked path (AD-038-R49)")


def _fix_prior_art(project_dir: Path, quiet: bool = False) -> None:
    """Run `seldon prior-art verify` on every gated note with no verdict for its current bytes."""
    from seldon.core import prior_art as pa

    config = load_project_config(project_dir)
    for r in pa.gate_status(project_dir, config):
        if r["ok"] or not r["why"].startswith("no prior-art verdict"):
            continue
        result = subprocess.run([sys.executable, "-m", "seldon", "prior-art", "verify", r["note"]],
                                cwd=project_dir, capture_output=True, text=True)
        if not quiet:
            click.echo("    " + (result.stdout.strip() or result.stderr.strip()).replace(
                "\n", "\n    "))


def _fix_decisions(project_dir: Path, quiet: bool = False) -> None:
    """Re-project the register and render REGISTER.md (`seldon decision project`)."""
    result = subprocess.run([sys.executable, "-m", "seldon", "decision", "project"],
                            cwd=project_dir, capture_output=True, text=True)
    if result.returncode != 0:
        raise subprocess.CalledProcessError(result.returncode, result.args, result.stdout,
                                            result.stderr)
    if not quiet:
        click.echo("    " + result.stdout.strip().replace("\n", "\n    "))
    # SEL-058 (AD-033-R16): after the projection, so an edge to a record the register still holds accepted stays.
    from seldon.config import get_current_session, get_neo4j_driver, load_project_config
    from seldon.core import decisions as dr

    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    try:
        removed = dr.prune_non_binding_decision_edges(project_dir=project_dir, driver=driver,
                                                      database=config["neo4j"]["database"],
                                                      domain_config=_get_domain_config(config),
                                                      pending_accepted=dr.pending_acceptances(project_dir, config),
                                                      session_id=get_current_session(project_dir))
    finally:
        driver.close()
    if not quiet:
        for row in removed:
            click.echo(f"    ended {(row['task_name'] or row['task'])[:50]} → {row['decision_id']} [{row['state']}]")


def _fix_governed(project_dir: Path, quiet: bool = False) -> None:
    """Run `seldon governed sync` to bring the graph level with the ledger.

    Args:
        project_dir: Project root.
        quiet: Suppress the command's own output.

    Raises:
        subprocess.CalledProcessError: If the sync fails. A fix that failed silently would leave
            the next check reporting the same thing with no explanation.
    """
    subprocess.run(
        [sys.executable, "-m", "seldon", "governed", "sync"],
        cwd=str(project_dir), check=True,
        capture_output=quiet, text=True,
    )


# ---------------------------------------------------------------------------
# Check 17: the commit hook (AD-036-R4 at the commit point; HOOK-001)
# ---------------------------------------------------------------------------

def check_commit_hook(project_dir: Path, config: dict) -> CheckResult:
    """Fail when git will not run the tracked commit gate in this checkout, or when a design note
    reached this history past it (`hook_bypassed`).

    Not Tier A. Both findings are properties of the checkout or of history, not of the change in
    hand, like "Relationship types": an agent cannot clear a past bypass by doing its task right,
    and `--strict` must not block every later task on one. Default `seldon verify` fails on them.
    `--fix` runs `seldon hooks install` for the first; a bypass is never fixed by a command,
    because the commit it names already happened. A bypass whose note now passes is `healed`
    and reported as a warning.
    """
    from seldon.core import hooks as H

    try:
        repo = H.toplevel(project_dir)
    except H.HookError:
        return CheckResult(name="Commit hook", symbol="pass",
                           summary="Not a git repository; skipping (HOOK-001)")
    try:
        st = H.status(repo)
        rows = H.bypassed(repo, config)
    except Exception as exc:                                        # noqa: BLE001
        return CheckResult(name="Commit hook", symbol="fail",
                           summary=f"cannot be checked: {type(exc).__name__}: {exc}"[:300])
    details = [f"not installed: {p}" for p in st["problems"]]
    open_rows = [r for r in rows or [] if not r["healed"]]
    healed = [r for r in rows or [] if r["healed"]]
    details += [f"{H.BYPASSED}: {r['commit'][:12]} {r['note']} (sha256 {r['sha256'][:12]}): "
                f"{r['why']}" for r in open_rows[:20]]
    details += [f"{H.BYPASSED} (healed: the note passes now): {r['commit'][:12]} {r['note']}"
                for r in healed[:20]]
    if not st["installed"] or open_rows:
        parts = []
        if not st["installed"]:
            parts.append("not installed (run `seldon hooks install`)")
        if open_rows:
            parts.append(f"{len(open_rows)} {H.BYPASSED}")
        return CheckResult(name="Commit hook", symbol="fail", summary="; ".join(parts),
                           details=details, fixable=not st["installed"] and not open_rows)
    if healed:
        return CheckResult(name="Commit hook", symbol="warn",
                           summary=f"installed; {len(healed)} {H.BYPASSED}, healed",
                           details=details)
    scope = ("no design note committed past it" if rows is not None
             else "no prior_art gate or no hook in this history, so no bypass audit")
    return CheckResult(name="Commit hook", symbol="pass",
                       summary=f"installed ({H.HOOKS_DIR}); {scope}")


# ---------------------------------------------------------------------------
# Check 18: cc_tasks/ and handoffs/ are tracked (AD-039, STD-001R)
# ---------------------------------------------------------------------------

def check_tracked_dirs(project_dir: Path, config: dict | None = None) -> CheckResult:
    """Fail when git would ignore a record under `cc_tasks/` or `handoffs/` (`tracked_dirs_ignored`).

    Tier A: the `.gitignore` is in the change in hand, and the fix is deleting the line quoted.
    Not `--fix`able: which line goes is the author's edit, and a wrong automatic rewrite of a
    `.gitignore` would start tracking what someone meant to hide.
    """
    try:
        findings = TD.ignored(project_dir)
    except TD.TrackedDirsError as exc:
        if "not a git repository" in str(exc).lower():
            return CheckResult(name=TD.CHECK_NAME, symbol="pass",
                               summary="Not a git repository; skipping (AD-039)")
        return CheckResult(name=TD.CHECK_NAME, symbol="fail",
                           summary=f"cannot be checked: {exc}"[:300])
    if findings:
        return CheckResult(name=TD.CHECK_NAME, symbol="fail",
                           summary=f"{TD.FINDING}: {len(findings)} of {', '.join(TD.TRACKED_DIRS)} "
                                   "ignored (AD-039)",
                           details=[TD.describe(f) for f in findings])
    return CheckResult(name=TD.CHECK_NAME, symbol="pass",
                       summary=f"{' and '.join(d + '/' for d in TD.TRACKED_DIRS)} tracked (AD-039)")


# ---------------------------------------------------------------------------
# Check 19: the pass ledger has one sequencer, main (squiddy DN-052 R-237, SQ-096)
# ---------------------------------------------------------------------------

def check_pass_ledger(project_dir: Path, config: dict) -> CheckResult:
    """Fail when the project's declared pass ledger has forked from main's (`pass_ledger_forked`).

    Tier A: the branch's ledger is in the change in hand, and the fix (take main's ledger, record
    the tip's pass again) is the branch author's. Not `--fix`able: which lines go is a choice about
    the record. A project that declares no `pass_ledger:` passes. The rule is the project's own
    check (`seldon.core.pass_ledger`); a check that cannot run fails.
    """
    from seldon.core import pass_ledger as PL

    try:
        decl = PL.declared(config)
    except PL.PassLedgerError as exc:
        return CheckResult(name=PL_CHECK_NAME, symbol="fail", summary=str(exc)[:300])
    if decl is None:
        return CheckResult(name=PL_CHECK_NAME, symbol="pass",
                           summary="no pass_ledger declared; skipping (squiddy DN-052 R-237)")
    try:
        rc, out = PL.run(project_dir, decl)
    except PL.PassLedgerError as exc:
        return CheckResult(name=PL_CHECK_NAME, symbol="fail",
                           summary=f"cannot be checked: {exc}"[:300])
    lines = [ln for ln in out.splitlines() if ln.strip()]
    if rc == 0:
        return CheckResult(name=PL_CHECK_NAME, symbol="pass",
                           summary=(lines[-1] if lines else f"{decl['path']}: not forked")[:300])
    # exit 1 is also what an uncaught exception gives: the refusal is named only when the check names it
    what = PL.FORKED if rc == 1 and PL.FORKED in out else f"check exited {rc}"
    return CheckResult(name=PL_CHECK_NAME, symbol="fail", summary=f"{decl['path']}: {what}",
                       details=lines[:10])


def _fix_commit_hook(project_dir: Path, quiet: bool = False) -> None:
    """Run `seldon hooks install` (per-repository config only)."""
    result = subprocess.run([sys.executable, "-m", "seldon", "hooks", "install"],
                            cwd=project_dir, capture_output=True, text=True)
    if result.returncode != 0:
        raise subprocess.CalledProcessError(result.returncode, result.args, result.stdout,
                                            result.stderr)
    if not quiet:
        click.echo("    " + result.stdout.strip().replace("\n", "\n    "))


# ---------------------------------------------------------------------------
# Result data structures
# ---------------------------------------------------------------------------

@dataclass
class CheckResult:
    """Outcome of a single verification check."""

    name: str
    symbol: str  # "pass", "warn", "fail"
    summary: str
    details: list[str] = field(default_factory=list)
    fixable: bool = False
    #: The files `--fix` brings up to date, when it reaches only some of the ones reported.
    fix_files: list[str] = field(default_factory=list)


SYMBOL_MAP = {
    "pass": "\u2713",   # ✓
    "warn": "\u26a0",   # ⚠
    "fail": "\u2717",   # ✗
}

# Checks whose failures block under --strict mode.
# Advisory checks (stale artifacts, blocking tasks) are always reported
# but never block.
#
# "Relationship types" and "Task source files" are deliberately NOT Tier A.
# Both report a property of accumulated graph history rather than of the change
# in hand: an executing agent cannot make either clean by doing its task
# correctly. --strict is the machine gate CC tasks run before a state
# transition, so putting a historical data condition in it would block every
# task in any project that adopted Seldon with a legacy graph. Default
# `seldon verify` still surfaces them (see each check for its severity).
TIER_A_CHECKS = frozenset({
    # AD-033-R2: a register file the command did not write, or a labeled decision with no
    # record, is a property of the change in hand.
    "Decision register",
    "File hashes",
    "Ontology",
    "Glossary",
    "References",
    "Unregistered files",
    # AD-030-R3. Unlike "Relationship types" and "Task source files", this IS a property of the
    # change in hand: the agent that edited a governed document is the agent that can re-run the
    # ingest, and `--fix` does it. A ruling that has been written but not ingested is invisible
    # to the next `cc register`, which is the exact window AD-030 exists to close.
    "Governed docs",
    # AD-030-R24. Binary, cheap, and zero in a clean graph: an edge asserting an obligation no
    # document imposes is not a warning to carry forward, and the fix is mechanical.
    "Binding constraints",
    # AD-036-R4: a design note added without a passing prior-art verdict is a property of the
    # change in hand; the author who wrote the note is the one who can run the search.
    "Prior art",
    # AD-039: a `.gitignore` that ignores cc_tasks/ or handoffs/ is in the change in hand, zero
    # after STD-001R's sweep, and the fix is deleting the line the finding quotes.
    TD.CHECK_NAME,
    # squiddy DN-052 R-237: a branch's forked pass ledger is in the change in hand.
    PL_CHECK_NAME,
})


# ---------------------------------------------------------------------------
# Observability emission (AD-024)
# ---------------------------------------------------------------------------

def _emit_verify_metrics(
    project_name: str,
    results: list["CheckResult"],
    strict: bool,
) -> None:
    """Emit one metric row per check to the observability substrate.

    Best-effort: any exception is swallowed. Verify must never fail
    because observability is down.

    Metric names (dot-notation per AD-024 convention):
      seldon.verify.check.status   — 0=pass, 1=warn, 2=fail
      seldon.verify.run.tier_a_fail_count
    Dimensions: {project, check_name, strict, tier_a}.
    """
    import json
    import sqlite3
    from datetime import datetime, timezone
    from pathlib import Path

    db_path = Path.home() / ".seldon-observability" / "metrics.db"
    if not db_path.parent.exists():
        return  # substrate not initialized on this host; skip silently

    status_map = {"pass": 0, "warn": 1, "fail": 2}
    ts = datetime.now(timezone.utc).isoformat()
    tier_a_fail = sum(
        1 for r in results if r.symbol == "fail" and r.name in TIER_A_CHECKS
    )

    try:
        conn = sqlite3.connect(db_path, timeout=2.0)
        try:
            for r in results:
                dims = {
                    "project": project_name,
                    "check_name": r.name,
                    "strict": strict,
                    "tier_a": r.name in TIER_A_CHECKS,
                }
                conn.execute(
                    "INSERT INTO metrics(timestamp, metric_name, metric_value, "
                    "scope, dimensions, collected_by) VALUES (?,?,?,?,?,?)",
                    (
                        ts,
                        "seldon.verify.check.status",
                        float(status_map.get(r.symbol, -1)),
                        project_name,
                        json.dumps(dims),
                        "seldon_verify_v1",
                    ),
                )
            conn.execute(
                "INSERT INTO metrics(timestamp, metric_name, metric_value, "
                "scope, dimensions, collected_by) VALUES (?,?,?,?,?,?)",
                (
                    ts,
                    "seldon.verify.run.tier_a_fail_count",
                    float(tier_a_fail),
                    project_name,
                    json.dumps({"project": project_name, "strict": strict}),
                    "seldon_verify_v1",
                ),
            )
            conn.commit()
        finally:
            conn.close()
    except Exception:
        # Never let observability break verify. Silent failure by design.
        pass


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_domain_config(config: dict):
    domain_name = config["project"].get("domain", "research")
    domain_yaml = Path(__file__).parent.parent / "domain" / f"{domain_name}.yaml"
    return load_domain_config(domain_yaml)


def _sha256(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tracked_content_dirs(project_dir: Path, config: dict = None) -> list[Path]:
    """Return content directories that should be scanned for unregistered files.

    Uses get_sections_dir from config if available, otherwise falls back
    to checking paper/sections/ and book/ under project_dir.
    """
    if config is not None:
        from seldon.config import get_sections_dir
        sections = get_sections_dir(config, project_dir)
        return [sections] if sections.exists() and sections.is_dir() else []

    candidates = [
        project_dir / "paper" / "sections",
        project_dir / "book",
    ]
    return [d for d in candidates if d.exists() and d.is_dir()]


# ---------------------------------------------------------------------------
# Check 1: File hash integrity
# ---------------------------------------------------------------------------

def _snapshot_note(n: int) -> str:
    """Informational suffix for the file-hash line (AD-027)."""
    return f"{n} snapshot artifact{'s' if n != 1 else ''}, drift not checked"


#: Said of a changed file whose recorded hash nothing in seldon writes again.
NO_COMMAND = "no command updates the hash recorded for these"

#: Said of a file that is gone, of a kind nothing in seldon retires.
NO_COMMAND_MISSING = "no command clears a missing file"


def _paper_sync_targets(driver, database: str, sections_dir: Path) -> dict[str, Path]:
    """The PaperSection each section file is synced to, as `seldon paper sync` pairs them.

    `sync_all` reads `*.md` directly in the sections folder and finds a file's artifact by the file's stem, then by its
    full path. A PaperSection outside that pairing is one the command never writes, so it is not offered to `--fix`.

    Returns:
        `artifact_id` to the file whose hash the command would write on it.
    """
    from seldon.paper.sync import get_paper_section_artifacts

    if not sections_dir.is_dir():
        return {}
    sections = get_paper_section_artifacts(driver, database)
    targets = {}
    for path in sorted(sections_dir.glob("*.md")):
        artifact = sections.get(path.stem) or sections.get(str(path))
        if artifact:
            targets[artifact["artifact_id"]] = path
    return targets


def _changed_document_remedy(node: dict, disk_hash: str, project_dir: Path, config: dict,
                             ledger: dict[str, dict] | None) -> str | None:
    """What brings a changed governed document's recorded hash level, or None when "Governed docs" reports it.

    The graph takes the hash from the governed ledger, never from the file (AD-030), so `seldon governed sync` alone
    does nothing until the ledger has read the document again.

    Args:
        node: The Document artifact.
        disk_hash: The file's hash now.
        project_dir: Project root.
        config: Loaded seldon.yaml.
        ledger: Governed id to ledger payload; None when the ledger cannot be read.
    """
    from seldon.core import governed

    if ledger is None:
        return "the governed ledger cannot be read, see Governed docs"
    if not node.get("governed_id") or not governed.ledger_path(project_dir, config).is_file():
        return NO_COMMAND
    make = f"make -C {(config.get('governed') or {}).get('graph_dir', governed.DEFAULT_GRAPH_DIR)}"
    payload = ledger.get(node["governed_id"])
    if payload is None:
        return f"run `{make} catalog && {make} sweep`, then `seldon governed sync`"
    if payload.get("content_hash") == disk_hash:
        return None
    return f"run `{make} admit ID=<the id shown>` for each, then `seldon governed sync`"


def check_file_hashes(driver, database: str, project_dir: Path, config: dict | None = None) -> CheckResult:
    """Compare on-disk SHA-256 against content_hash stored in graph, and name what updates each changed file (SEL-338).

    A changed file is listed beside the command that writes its kind of hash again, and only a file `seldon paper sync`
    would write is offered to ``--fix``. A missing file is listed with no command, because `paper sync` reads the files
    that are there, except a governed document the ledger has dropped: `seldon governed sync` retires it (SEL-357), and
    a retired Document is not compared.

    One drift is one report: a governed document the ledger has read again and the graph has not is what "Governed
    docs" compares and `seldon governed sync` fixes, so it is counted here and left to that check. A document edited
    since the ledger read it is seen by this check alone.

    Two carve-outs (AD-027):

    * Artifacts with ``snapshot: true`` record a file as it stood at registration;
      drift from the live file is the point of the artifact, so they are counted and
      reported informationally, never compared, and never offered to ``--fix``.
    * An artifact whose path resolves to a directory is a schema violation for that
      artifact (a DataFile/Script path must be a file). It is reported and the check
      continues instead of raising out of the whole verify run.

    Args:
        driver: Neo4j driver.
        database: Project database name.
        project_dir: Project root.
        config: Loaded seldon.yaml; without it the default sections and governed folders are used.
    """
    from seldon.core import governed

    config = config or {}
    with driver.session(database=database) as session:
        records = session.run(
            "MATCH (a:Artifact) "
            "WHERE a.content_hash IS NOT NULL AND (a.file_path IS NOT NULL OR a.path IS NOT NULL) "
            "AND NOT (a:Document AND coalesce(a.state, '') = 'retired') "
            "RETURN a"
        ).data()

    changed: list[tuple[dict, Path, str]] = []
    missing: list[tuple[dict, str]] = []
    directories = []
    snapshots = 0
    total = 0

    for rec in records:
        node = dict(rec["a"])
        file_path_str = node.get("file_path") or node.get("path")
        if not file_path_str:
            continue

        if node.get("snapshot") is True:
            snapshots += 1
            continue

        file_path = Path(file_path_str)
        if not file_path.is_absolute():
            file_path = project_dir / file_path

        stored_hash = node.get("content_hash", "")
        total += 1

        if not file_path.exists():
            missing.append((node, file_path.name))
            continue

        if file_path.is_dir():
            directories.append(f"{file_path_str} ({node.get('artifact_type', 'Artifact')} "
                               f"{str(node.get('artifact_id', ''))[:8]})")
            continue

        disk_hash = _sha256(file_path)
        if disk_hash != stored_hash:
            changed.append((node, file_path, disk_hash))

    kinds = {node.get("artifact_type") for node, _, _ in changed}
    synced = (_paper_sync_targets(driver, database, get_sections_dir(config, project_dir))
              if "PaperSection" in kinds else {})
    ledger: dict[str, dict] | None = {}
    ledger_has_events = False   # without any, `governed sync` refuses and clears nothing
    if "Document" in kinds | {node.get("artifact_type") for node, _ in missing}:
        try:
            view = governed.read_ledger(governed.ledger_path(project_dir, config))
            ledger = {payload["id"]: payload for payload in view.documents()}
            ledger_has_events = view.events > 0
        except ValueError:
            ledger = None   # "Governed docs" reports the line that does not read

    missing_by_remedy: dict[str, list[str]] = {}
    for node, name in missing:
        dropped = (node.get("artifact_type") == "Document" and node.get("governed_id")
                   and ledger_has_events and node["governed_id"] not in ledger)
        missing_by_remedy.setdefault("run `seldon governed sync`" if dropped else NO_COMMAND_MISSING, []).append(name)
    missing_files = [name for _, name in missing]

    by_remedy: dict[str, list[str]] = {}
    mismatched, fix_files = [], []
    left_to_governed = 0
    for node, file_path, disk_hash in changed:
        kind = node.get("artifact_type", "Artifact")
        target = synced.get(node.get("artifact_id"))
        label = file_path.name
        if target is not None and target.resolve() == file_path.resolve():
            remedy = "run `seldon paper sync`"
            fix_files.append(file_path.name)
        elif kind == "Document":
            remedy = _changed_document_remedy(node, disk_hash, project_dir, config, ledger)
            if remedy is None:
                left_to_governed += 1
                continue
            if node.get("governed_id"):
                label += f" (ID={node['governed_id']})"
        else:
            remedy = NO_COMMAND
            label += f" ({kind})"
        mismatched.append(file_path.name)
        by_remedy.setdefault(remedy, []).append(label)

    notes = []
    if left_to_governed:
        notes.append(f"{left_to_governed} changed governed document{'s' if left_to_governed != 1 else ''} "
                     f"reported by Governed docs")
    if snapshots:
        notes.append(_snapshot_note(snapshots))

    if mismatched or missing_files or directories:
        parts = [f"{len(labels)} modified: {', '.join(labels)} — {remedy}" for remedy, labels in by_remedy.items()]
        parts += [f"{len(names)} missing: {', '.join(names)} — {remedy}"
                  for remedy, names in missing_by_remedy.items()]
        if directories:
            parts.append(
                f"{len(directories)} path{'es' if len(directories) != 1 else ''} "
                f"resolve{'s' if len(directories) == 1 else ''} to a directory "
                f"(schema violation): {', '.join(directories)}"
            )
        # `; ` between groups: ` — ` stands inside each, between its files and what to do about them.
        return CheckResult(
            name="File hashes",
            symbol="fail",
            summary=" — ".join(["; ".join(parts), *notes]),
            details=mismatched + missing_files + directories,
            fixable=bool(fix_files),
            fix_files=fix_files,
        )

    in_sync = (f"{total - left_to_governed} of {total} tracked files in sync" if left_to_governed
               else f"All {total} tracked files in sync")
    return CheckResult(
        name="File hashes",
        symbol="pass",
        summary=" — ".join([in_sync, *notes]),
    )


def check_evidence_receipts(driver, database: str, project_dir: Path) -> CheckResult:
    """Each live Result's evidence receipt against the file it names (SEL-071, REVIEW-002 F-15).

    SEL-076 (REVIEW-004 F-03): only Results in a live state (`result.LIVE_RESULT_STATES`: `verified`, `published`)
    are checked, because only their verification is in force. A `stale` Result whose evidence changed or went is
    reported as a note on a passing check: it is re-verified (`stale -> verified`) on its current evidence when it is
    used again, and until then it keeps no one's `seldon verify` red.

    `seldon result verify --evidence` stores the path and the file's sha256 (`result.evidence_receipt`). A receipt
    whose file was edited or deleted since fails: the Result still reads "verified on evidence X" while X is not what
    was read. A receipt with a path and no sha256 was recorded before SEL-071 sealed them; it is counted as a warning,
    because there is nothing to compare it with. Nothing is fixable here: the remedy is a re-verification, by a person
    or a re-derivation, not a rewrite of the receipt.
    """
    from seldon.commands.result import EVIDENCE_KEY, EVIDENCE_SHA_KEY, LIVE_RESULT_STATES

    with driver.session(database=database) as session:
        records = session.run(
            "MATCH (r:Artifact:Result) WHERE r[$key] IS NOT NULL "
            "RETURN r.artifact_id AS id, r.name AS name, r.state AS state, r[$key] AS path, r[$sha] AS sha",
            key=EVIDENCE_KEY, sha=EVIDENCE_SHA_KEY,
        ).data()

    drifted, missing, unsealed, retired = [], [], [], []
    live = [rec for rec in records if rec.get("state") in LIVE_RESULT_STATES]
    for rec in records:
        label = f"{rec['path']} (Result {rec.get('name') or str(rec['id'])[:8]})"
        path = Path(project_dir) / rec["path"]
        if rec.get("state") not in LIVE_RESULT_STATES:
            if not path.is_file() or (rec.get("sha") and _sha256(path) != rec["sha"]):
                retired.append(f"{label}, {rec.get('state')}")
            continue
        if not path.is_file():
            missing.append(label)
        elif not rec.get("sha"):
            unsealed.append(label)
        elif _sha256(path) != rec["sha"]:
            drifted.append(label)
    note = (f" — note: {len(retired)} receipt(s) of Results not live (stale, not checked) no longer match: "
            f"{', '.join(retired)}") if retired else ""

    if drifted or missing:
        parts = []
        if drifted:
            parts.append(f"{len(drifted)} changed since verification: {', '.join(drifted)}")
        if missing:
            parts.append(f"{len(missing)} missing: {', '.join(missing)}")
        if unsealed:
            parts.append(f"{len(unsealed)} with no sha256 (recorded before SEL-071)")
        return CheckResult(name="Evidence receipts", symbol="fail",
                           summary=" — ".join(parts) + " — re-verify the Result on its current evidence" + note,
                           details=drifted + missing + unsealed)
    if unsealed:
        return CheckResult(name="Evidence receipts", symbol="warn",
                           summary=f"{len(unsealed)} receipt(s) with no sha256 (recorded before SEL-071): "
                                   f"{', '.join(unsealed)}" + note,
                           details=unsealed)
    return CheckResult(name="Evidence receipts", symbol="pass",
                       summary=f"All {len(live)} live evidence receipt(s) match their files" + note)


# ---------------------------------------------------------------------------
# Check 2: Ontology freshness
# ---------------------------------------------------------------------------

def check_ontology_freshness(driver, database: str, config: dict) -> CheckResult:
    """Compare master ontology epoch against local replica epoch."""
    shared_cfg = config.get("shared_ontology")
    if not shared_cfg:
        return CheckResult(
            name="Ontology",
            symbol="pass",
            summary="No shared_ontology configured — skipping",
        )

    master_db = shared_cfg.get("master_db", ONTOLOGY_MASTER_DB)

    # Query master epoch
    try:
        with driver.session(database=master_db) as session:
            result = session.run(
                "MATCH (m:_OntologyMeta) RETURN m.epoch AS epoch"
            ).single()
            master_epoch = (result["epoch"] if result else None) or 0
    except Exception as exc:
        return CheckResult(
            name="Ontology",
            symbol="warn",
            summary=f"Could not query master ontology DB — {exc}",
        )

    # Query local replica epoch
    with driver.session(database=database) as session:
        result = session.run(
            "MATCH (m:_OntologyReplicaMeta) RETURN m.last_epoch AS epoch"
        ).single()
        local_epoch = (result["epoch"] if result else None) or 0

    if master_epoch > local_epoch:
        return CheckResult(
            name="Ontology",
            symbol="fail",
            summary=f"Local epoch {local_epoch}, master epoch {master_epoch} — run `seldon ontology sync`",
            fixable=True,
        )

    return CheckResult(
        name="Ontology",
        symbol="pass",
        summary=f"Up to date (epoch {local_epoch})",
    )


# ---------------------------------------------------------------------------
# Check 3: Glossary compliance
# ---------------------------------------------------------------------------

def _find_glossary(project_dir: Path, config: dict = None) -> Path | None:
    """Locate glossary.md using config paths, then conventional fallbacks.

    Used only for backward-compatibility when shared_ontology is not configured.
    """
    if config:
        for key in ("paper", "book"):
            content_dir = config.get("paths", {}).get(key)
            if content_dir:
                candidate = project_dir / content_dir / "glossary.md"
                if candidate.exists():
                    return candidate

    for candidate in [
        project_dir / "paper" / "glossary.md",
        project_dir / "book" / "glossary.md",
    ]:
        if candidate.exists():
            return candidate

    return None


def _find_check_script(project_dir: Path, glossary_path: Path) -> Path | None:
    """Locate check_glossary.py near the glossary or at fallback locations.

    Used only for backward-compatibility when shared_ontology is not configured.
    """
    candidates = [
        glossary_path.parent / "check_glossary.py",
        project_dir / "paper" / "check_glossary.py",
        project_dir / "check_glossary.py",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def check_glossary(project_dir: Path, config: dict = None) -> CheckResult:
    """Run glossary compliance check.

    Resolution order:
    1. shared_ontology configured → read vocabulary_rules.yaml companions →
       run built-in enforcement against section files. No local glossary needed.
    2. shared_ontology not configured, local glossary.md found →
       run project-local check_glossary.py (backward compat).
    3. Neither → warn with remediation hint.
    """
    cfg = config or {}

    # --- Path 1: shared_ontology (preferred) --------------------------------
    vocab_paths = get_shared_ontology_sources(cfg, project_dir)
    if vocab_paths:
        missing = missing_shared_ontology_dir(cfg, project_dir)
        if missing:
            # No other vocabulary is read in its place: a pass would then be about rules the project did not name.
            return CheckResult(
                name="Glossary",
                symbol="warn",
                summary=(
                    f"shared_ontology.source names {missing}, which does not exist — vocabulary enforcement "
                    "skipped. Correct shared_ontology.source in seldon.yaml."
                ),
            )
        rule_paths = find_vocabulary_rule_files(vocab_paths)
        if not rule_paths:
            return CheckResult(
                name="Glossary",
                symbol="warn",
                summary=(
                    "shared_ontology configured but no vocabulary_rules.yaml found — "
                    "add one alongside each vocabulary file to enable enforcement"
                ),
            )

        sections_dir = get_sections_dir(cfg, project_dir)
        section_paths = sorted(sections_dir.glob("*.md")) if sections_dir.exists() else []

        # Write keyword index alongside sections if the directory exists
        index_out = sections_dir.parent / "keyword_index.md" if sections_dir.exists() else None

        count, messages = run_glossary_check(rule_paths, section_paths, index_out)
        rule_labels = ", ".join(p.parent.name for p in rule_paths)

        if count:
            return CheckResult(
                name="Glossary",
                symbol="fail",
                summary=f"{count} violation{'s' if count != 1 else ''} found ({rule_labels})",
                details=messages[:10],
            )
        return CheckResult(
            name="Glossary",
            symbol="pass",
            summary=f"No violations ({rule_labels})",
        )

    # --- Path 2: local glossary.md + check_glossary.py (backward compat) ---
    glossary_path = _find_glossary(project_dir, cfg)
    if glossary_path is None:
        return CheckResult(
            name="Glossary",
            symbol="warn",
            summary=(
                "No shared_ontology configured and no local glossary.md found — "
                "vocabulary enforcement skipped. "
                "Add shared_ontology to seldon.yaml to enable central enforcement."
            ),
        )

    check_script = _find_check_script(project_dir, glossary_path)
    if check_script is None:
        return CheckResult(
            name="Glossary",
            symbol="pass",
            summary="No check_glossary.py found — skipping",
        )

    try:
        result = subprocess.run(
            [sys.executable, str(check_script)],
            capture_output=True,
            text=True,
            cwd=str(project_dir),
            timeout=30,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
        return CheckResult(
            name="Glossary",
            symbol="warn",
            summary=f"Glossary check failed to run: {exc}",
        )

    rel_path = glossary_path.relative_to(project_dir)
    if result.returncode != 0:
        violations = [
            line.strip()
            for line in (result.stdout + result.stderr).splitlines()
            if line.strip()
        ]
        count = len(violations)
        return CheckResult(
            name="Glossary",
            symbol="fail",
            summary=f"{count} violation{'s' if count != 1 else ''} found ({rel_path})",
            details=violations[:10],
        )

    return CheckResult(
        name="Glossary",
        symbol="pass",
        summary=f"No violations ({rel_path})",
    )


# ---------------------------------------------------------------------------
# Check 4: Reference resolution
# ---------------------------------------------------------------------------

def check_references(driver, database: str, project_dir: Path) -> CheckResult:
    """Scan PaperSection files for unresolvable reference and XREF tokens."""
    # Get all PaperSection artifacts with file paths
    with driver.session(database=database) as session:
        records = session.run(
            "MATCH (a:Artifact:PaperSection) WHERE a.file_path IS NOT NULL RETURN a"
        ).data()

    section_files = []
    for rec in records:
        node = dict(rec["a"])
        fp = Path(node["file_path"])
        if not fp.is_absolute():
            fp = project_dir / fp
        if fp.exists():
            section_files.append(fp)

    if not section_files:
        return CheckResult(
            name="References",
            symbol="pass",
            summary="No PaperSection files to check",
        )

    # Collect all referenced names
    result_refs = set()   # (reftype, name) from REFERENCE_PATTERN
    xref_refs = set()     # (xreftype, name) from XREF_PATTERN

    for fp in section_files:
        text = fp.read_text(encoding="utf-8")
        for m in REFERENCE_PATTERN.finditer(text):
            result_refs.add((m.group(1), m.group(2)))
        for m in XREF_PATTERN.finditer(text):
            xref_refs.add((m.group(1), m.group(2)))

    total_tokens = len(result_refs) + len(xref_refs)

    # Check resolution against the graph
    unresolved = []

    with driver.session(database=database) as session:
        # Check result/figure/cite references
        reftype_to_label = {"result": "Result", "figure": "Figure", "cite": "Citation"}
        for reftype, name in result_refs:
            label = reftype_to_label.get(reftype)
            if not label:
                unresolved.append(f"{reftype}:{name} (unknown type)")
                continue
            result = session.run(
                f"MATCH (a:Artifact:{label}) WHERE a.name = $name RETURN count(a) AS n",
                name=name,
            ).single()
            if result["n"] == 0:
                unresolved.append(f"{reftype}:{name}")

        # Check XREF references (figure/table/section)
        xreftype_to_label = {
            "figure": "Figure",
            "table": "Table",
            "section": "PaperSection",
        }
        for xreftype, name in xref_refs:
            label = xreftype_to_label.get(xreftype)
            if not label:
                unresolved.append(f"{xreftype}:{name} (unknown type)")
                continue
            result = session.run(
                f"MATCH (a:Artifact:{label}) WHERE a.name = $name RETURN count(a) AS n",
                name=name,
            ).single()
            if result["n"] == 0:
                unresolved.append(f"{xreftype}:{name}")

    if unresolved:
        return CheckResult(
            name="References",
            symbol="fail",
            summary=f"{len(unresolved)} unresolvable: {', '.join(unresolved[:5])}",
            details=unresolved,
        )

    return CheckResult(
        name="References",
        symbol="pass",
        summary=f"All {total_tokens} tokens resolve",
    )


# ---------------------------------------------------------------------------
# Check 5: Stale artifacts
# ---------------------------------------------------------------------------

def _first_labels(artifacts, limit: int = 3) -> list:
    """Up to `limit` names, with an ellipsis standing for the rest."""
    names = [stale_label(a) for a in artifacts]
    return names[:limit] + (["…"] if len(names) > limit else [])


def check_stale_artifacts(driver, database: str) -> CheckResult:
    """Find artifacts in stale state and report blast radius.

    **A `stale` artifact that records a DECISION is not drift**, and the two are different
    facts. `stale` means "something this artifact was derived from moved and nobody has said
    what that means" — a drift, and a thing to fix. A withdrawal (`withdrawn_reason`) and a
    supersession with a live successor (`superseded_by`) are recorded decisions: the value
    stands as measured and the project has said, on the artifact, what replaced it or why it
    was retired.

    They share a state because the Result state machine has no `withdrawn` and no
    `superseded` (`proposed -> [verified, rejected]`, `verified -> [published, stale]`,
    `published -> [stale]`, `stale -> [verified]`) and `stale` is the reachable terminal from
    `published`. Adding a state to a machine several projects share, to name something a
    property already names, would be the heavier change; teaching this check the distinction
    is the smaller one, and it is the one every package registry makes — see the prior-art
    note on :mod:`seldon.core.staleness`. Found first by `ai-readiness-kg` DD-066, which
    withdrew five published Results deliberately and then could not get a clean
    `seldon verify`; then again on 2026-09-19, when 36 superseded ones did the same.

    Three counts are reported — stale, withdrawn by decision, superseded by decision — and
    only the FIRST makes this a warning. A `superseded_by` that does not resolve is not a
    decision and stays in the first count, with the reason on its detail line.
    """
    with driver.session(database=database) as session:
        part = partition_stale(get_stale_artifacts(session), resolver_for_session(session))

        # Counts always; NAMES only when nothing is drifting. A summary that listed 36
        # superseded names beside three drifted ones would bury the three that need a
        # reader — and the detail lines carry every name either way.
        decided_note = ""
        if part.decided:
            decided_note = (f"{len(part.withdrawn)} withdrawn by decision, "
                            f"{len(part.superseded)} superseded by decision")
        decided_details = (
            [f"{stale_label(a)} — withdrawn: {a.get('withdrawn_reason')}"
             for a in part.withdrawn[:20]]
            + [f"{stale_label(a)} — superseded by {a.get('superseded_by')}"
               for a in part.superseded[:20]])

        if not part.undecided:
            named = "; ".join(
                f"{len(group)} {word} by decision ({', '.join(_first_labels(group))})"
                for group, word in ((part.withdrawn, "withdrawn"),
                                    (part.superseded, "superseded")) if group)
            return CheckResult(
                name="Stale artifacts",
                symbol="pass",
                summary=f"None stale; {named}" if named else "None",
                details=decided_details,
            )

        details = []
        for node, reason in part.undecided:
            name = stale_label(node)
            # Count direct dependents (incoming edges)
            dep_result = session.run(
                "MATCH (dep:Artifact)-[]->(a:Artifact {artifact_id: $id}) "
                "RETURN dep.name AS name",
                id=node["artifact_id"],
            ).data()
            dep_names = [d["name"] for d in dep_result if d["name"]]
            line = f"{name} — {reason}" if reason else name
            if dep_names:
                line += f" (impacts: {', '.join(dep_names[:3])})"
            details.append(line)

    count = len(part.undecided)
    summary_items = [stale_label(a) for a, _ in part.undecided[:3]]
    summary = f"{count} stale: {', '.join(summary_items)}"
    if decided_note:
        summary += f"; {decided_note}"
    return CheckResult(
        name="Stale artifacts",
        symbol="warn",
        summary=summary,
        details=details + decided_details,
    )


# ---------------------------------------------------------------------------
# Check 6: Open blocking tasks
# ---------------------------------------------------------------------------

def check_blocking_tasks(driver, database: str) -> CheckResult:
    """Find ResearchTasks in active states that block other artifacts."""
    with driver.session(database=database) as session:
        records = session.run(
            "MATCH (t:ResearchTask)-[:BLOCKS]->(target:Artifact) "
            "WHERE t.state IN ['accepted', 'in_progress'] "
            "RETURN t, collect(target.name) AS blocked_names"
        ).data()

    if not records:
        return CheckResult(
            name="Blocking tasks",
            symbol="pass",
            summary="None",
        )

    details = []
    for rec in records:
        task = dict(rec["t"])
        desc = (task.get("description") or task.get("name") or task.get("artifact_id", "?")[:8])[:50]
        blocked = [n for n in rec["blocked_names"] if n]
        if blocked:
            details.append(f"'{desc}' blocks {', '.join(blocked)}")
        else:
            details.append(f"'{desc}'")

    count = len(records)
    return CheckResult(
        name="Blocking tasks",
        symbol="warn",
        summary=f"{count} blocking: {details[0]}" if count == 1 else f"{count} blocking tasks",
        details=details,
    )


# ---------------------------------------------------------------------------
# Check 6b: Blocks and cross-project waits (AD-038-R7, R8)
# ---------------------------------------------------------------------------

def check_blocks_and_waits(driver, database: str, project_dir: Path, config: dict) -> CheckResult:
    """Report a block nobody can lift by rule, and a cross-project wait that can never be satisfied.

    Three findings, by severity:

    * **fail** — a ``waits_on_external`` target that no longer resolves: the other graph was read and holds no such
      task, so the waiter waits forever (the cross-project twin of a dangling ``precedes`` endpoint, which
      "Precedence" fails on);
    * **warn** — a ``blocked`` task with no ``block_reason`` (AD-038-R7). Every block written since SEL-008 stores
      one; a task blocked before it did not, and the finding names the backfill command;
    * **warn** — a wait whose target ended without success (superseded, withdrawn, rejected), so it will never be
      satisfied and needs re-pointing or removing, and a wait whose other graph could not be read now.

    Not Tier A, like "Precedence": it reports accumulated graph state, which a task cannot make clean by doing its
    own work correctly.
    """
    from seldon.core import cross_project as X
    from seldon.core.precedence import short

    with driver.session(database=database) as session:
        rows = session.run(
            "MATCH (t:Artifact:ResearchTask) "
            "WHERE t.state = 'blocked' OR size(coalesce(t.waits_on_external, [])) > 0 "
            "RETURN t.artifact_id AS id, t.state AS state, t.block_reason AS block_reason, "
            "       t.waits_on_external AS waits, t.claimed_by AS claimed_by ORDER BY t.created_at"
        ).data()

    fails: list[str] = []
    warns: list[str] = []
    for r in rows:
        if r["state"] == "blocked" and not r["block_reason"]:
            warns.append(f"{short(r['id'])} is blocked with no reason recorded: "
                         f"seldon task update {short(r['id'])} --state blocked --reason \"<why>\"")
    open_waiters = [r for r in rows if r["waits"] and r["state"] not in ("completed", "verified", "superseded",
                                                                         "withdrawn", "rejected")]
    targets = sorted({q for r in open_waiters for q in r["waits"]})
    states = X.read_targets(targets, project_dir, config) if targets else {}
    for r in open_waiters:
        for q in r["waits"]:
            st = states.get(q)
            if st is None or st.error:
                warns.append(f"{short(r['id'])} waits on {short(q)}, whose graph could not be read: "
                             f"{st.error if st else 'not read'}")
            elif st.missing:
                fails.append(f"{short(r['id'])} waits on {short(q)}, which no longer resolves: the other graph "
                             f"holds no such task (seldon task unwait {short(r['id'])} {short(q)})")
            elif st.state in X.DEAD_END_STATES:
                warns.append(f"{short(r['id'])} waits on {short(q)}, which is {st.state} and will never be "
                             f"satisfied: re-point it or seldon task unwait {short(r['id'])} {short(q)}")

    details = fails + warns
    if fails:
        return CheckResult(name="Blocks and waits", symbol="fail",
                           summary=f"{len(fails)} wait(s) on a task that no longer resolves", details=details)
    if warns:
        return CheckResult(name="Blocks and waits", symbol="warn",
                           summary=f"{len(warns)} finding(s)", details=details)
    return CheckResult(name="Blocks and waits", symbol="pass",
                       summary=f"{len(rows)} blocked or waiting task(s), every block with a reason"
                       if rows else "None")


# ---------------------------------------------------------------------------
# Check 7: Unregistered files
# ---------------------------------------------------------------------------

def check_unregistered_files(
    driver, database: str, project_dir: Path, config: dict = None
) -> CheckResult:
    """Find .md files in tracked directories that have no corresponding artifact."""
    tracked_dirs = _tracked_content_dirs(project_dir, config)
    if not tracked_dirs:
        return CheckResult(
            name="Unregistered files",
            symbol="pass",
            summary="No tracked content directories found — skipping",
        )

    # Gather all .md files on disk
    disk_files: dict[str, Path] = {}
    for d in tracked_dirs:
        for md in sorted(d.glob("*.md")):
            disk_files[str(md)] = md

    if not disk_files:
        return CheckResult(
            name="Unregistered files",
            symbol="pass",
            summary="No content files found",
        )

    # Query all artifact file_path values
    with driver.session(database=database) as session:
        records = session.run(
            "MATCH (a:Artifact) WHERE a.file_path IS NOT NULL RETURN a.file_path AS fp"
        ).data()

    registered_paths = set()
    for rec in records:
        fp = rec["fp"]
        registered_paths.add(fp)
        # Also normalise to absolute
        abs_fp = Path(fp)
        if not abs_fp.is_absolute():
            abs_fp = project_dir / fp
        registered_paths.add(str(abs_fp))

    unregistered = []
    for path_str, path_obj in disk_files.items():
        if path_str not in registered_paths and str(path_obj) not in registered_paths:
            # Also check by relative path
            try:
                rel = str(path_obj.relative_to(project_dir))
            except ValueError:
                rel = ""
            if rel not in registered_paths:
                unregistered.append(path_obj)

    if unregistered:
        names = [p.name for p in unregistered]
        return CheckResult(
            name="Unregistered files",
            symbol="fail",
            summary=f"{len(unregistered)} unregistered: {', '.join(names[:5])}",
            details=[str(p) for p in unregistered],
            fixable=True,
        )

    return CheckResult(
        name="Unregistered files",
        symbol="pass",
        summary=f"All {len(disk_files)} files registered",
    )


# ---------------------------------------------------------------------------
# Check 8: Relationship-type case
# ---------------------------------------------------------------------------

#: Remediation command printed when non-canonical relationship types are found.
#: Deliberately NOT wired into `--fix`: renaming a relationship type deletes and
#: recreates edges, which is a migration, not a sync. It gets its own
#: dry-run-by-default command so the operator sees the plan before it runs.
REL_TYPE_MIGRATION_CMD = (
    "python scripts/migrations/2026-09-04_migrate_rel_type_case.py --apply"
)


def check_relationship_types(driver, database: str) -> CheckResult:
    """Fail when the graph holds relationships stored in non-canonical case.

    UPPERCASE is canonical by construction: ``seldon.core.artifacts.create_link``
    and ``remove_link`` both uppercase before writing, and event replay in
    ``seldon.core.sync`` does the same. A type stored in any other case cannot
    have come from a sanctioned write, and every type-filtered query in the
    codebase names the uppercase form — so the non-canonical twin is not merely
    untidy, it is *silently invisible*. That is why this is a ``fail`` and not a
    warning: the failure mode is a query returning a confidently wrong answer.

    It is still not Tier A. See ``TIER_A_CHECKS``.

    Uses a full relationship scan rather than ``db.relationshipTypes()``
    because Neo4j retains a type token after the last relationship carrying it
    is deleted; the metadata call would keep reporting a type this project has
    already migrated away from.

    Args:
        driver: Neo4j driver.
        database: Project database name. Scoped to this database only — the
            check never looks at any other project's graph.

    Returns:
        A CheckResult named "Relationship types".
    """
    from seldon.core.graph import find_noncanonical_rel_types

    with driver.session(database=database) as session:
        offenders = find_noncanonical_rel_types(session)

    if not offenders:
        return CheckResult(
            name="Relationship types",
            symbol="pass",
            summary="All canonical (uppercase)",
        )

    details = [
        f"{o['rel_type']} ({o['count']} relationship"
        f"{'s' if o['count'] != 1 else ''}) → should be {o['canonical']}"
        for o in offenders
    ]
    details.append(f"Migrate with: {REL_TYPE_MIGRATION_CMD}")
    total = sum(o["count"] for o in offenders)
    return CheckResult(
        name="Relationship types",
        symbol="fail",
        summary=(
            f"{len(offenders)} non-canonical type"
            f"{'s' if len(offenders) != 1 else ''} "
            f"({total} relationship{'s' if total != 1 else ''}) — "
            "invisible to type-filtered queries"
        ),
        details=details,
    )


# ---------------------------------------------------------------------------
# Check 9: Precedence DAG (AD-029)
# ---------------------------------------------------------------------------

def check_precedence(driver, database: str) -> CheckResult:
    """Fail when the `precedes` subgraph is not a well-formed DAG.

    Three ways it can be malformed, all of them meaning a write bypassed
    ``seldon.core.artifacts.create_link``, which refuses every one of them:

    * a **cycle**, which makes "what is ready?" unanswerable — every task in the
      cycle waits on itself, so none is ever ready and the briefing silently
      stops proposing work;
    * a **self-loop**, the degenerate cycle;
    * a **dangling or mistyped endpoint** — an edge to a node that carries no
      `artifact_id`, or to something that is not a ResearchTask. Its state can
      never satisfy the edge, so its successor waits forever.
    * a **straddling endpoint** — one end in the Seldon graph and one in a
      co-tenant graph sharing the database. `read_edges` binds `:Artifact` on
      both ends so that a co-tenant's own `precedes` edges are never mistaken
      for task ordering, which means a half-and-half edge is invisible to it.
      It is still illegal, so it is read separately and reported here rather
      than being quietly dropped by the label bind.

    Not Tier A. Like "Relationship types", it reports a property of accumulated
    graph state rather than of the change in hand: an operator can author a
    cycle with raw Cypher, and an executing CC task cannot make that clean by
    doing its own task correctly. Default `seldon verify` still fails on it.

    Args:
        driver: Neo4j driver.
        database: Project database name.

    Returns:
        A CheckResult named "Precedence".
    """
    from seldon.core.precedence import (
        ARTIFACT_TYPE as PRECEDES_ENDPOINT_TYPE,
        find_cycles,
        read_edges,
        read_half_artifact_edges,
        render_path,
        short,
    )

    with driver.session(database=database) as session:
        edges = read_edges(session)
        straddling = read_half_artifact_edges(session)

    if not edges and not straddling:
        return CheckResult(
            name="Precedence",
            symbol="pass",
            summary="No `precedes` edges",
        )

    details: list[str] = []

    for e in straddling:
        details.append(
            f"straddling endpoint: {short(e.from_id or '?')} "
            f"[{e.from_type or 'missing'}] → {short(e.to_id or '?')} "
            f"[{e.to_type or 'missing'}] — one end is not a Seldon artifact"
        )

    bad_endpoints = [
        e for e in edges
        if e.from_id is None
        or e.to_id is None
        or e.from_type != PRECEDES_ENDPOINT_TYPE
        or e.to_type != PRECEDES_ENDPOINT_TYPE
    ]
    for e in bad_endpoints:
        details.append(
            f"illegal endpoint: {short(e.from_id or '?')} [{e.from_type or 'missing'}] "
            f"→ {short(e.to_id or '?')} [{e.to_type or 'missing'}] "
            f"— both ends must be a {PRECEDES_ENDPOINT_TYPE}"
        )

    pairs = [e.pair for e in edges if e.from_id and e.to_id]
    self_loops = sorted({a for a, b in pairs if a == b})
    for node in self_loops:
        details.append(f"self-loop: {short(node)} precedes itself")

    cycles = [c for c in find_cycles(pairs) if len(set(c)) > 1]
    for cycle in cycles:
        details.append(f"cycle: {render_path(cycle)}")

    if not details:
        return CheckResult(
            name="Precedence",
            symbol="pass",
            summary=f"{len(edges)} edge{'s' if len(edges) != 1 else ''}, acyclic",
        )

    parts = []
    if cycles:
        parts.append(f"{len(cycles)} cycle{'s' if len(cycles) != 1 else ''}")
    if self_loops:
        parts.append(f"{len(self_loops)} self-loop{'s' if len(self_loops) != 1 else ''}")
    if bad_endpoints:
        parts.append(
            f"{len(bad_endpoints)} illegal endpoint"
            f"{'s' if len(bad_endpoints) != 1 else ''}"
        )
    if straddling:
        parts.append(
            f"{len(straddling)} straddling endpoint"
            f"{'s' if len(straddling) != 1 else ''}"
        )
    details.append(
        "Remove an edge with: seldon task unprecede <before> <after>"
    )
    return CheckResult(
        name="Precedence",
        symbol="fail",
        summary=", ".join(parts) + " — readiness is unanswerable",
        details=details,
    )


# ---------------------------------------------------------------------------
# Check 10: Task source files
# ---------------------------------------------------------------------------

#: How many missing source files to name individually before summarising the
#: rest. This check runs before every commit and its finding is permanent for
#: settled history, so an uncapped dump would train the reader to skip it.
MAX_MISSING_DETAILS = 10


#: The state machine edge that identifies an *unfinished* ResearchTask.
#:
#: `seldon/domain/research.yaml` documents `superseded` as "an honest terminal
#: for a task overtaken/obsoleted *before* it finishes — reachable only from
#: active, non-finished states. NOT reachable from completed/verified." So the
#: set of states offering `superseded` is the domain config's own declaration of
#: which states mean "still awaiting execution", and reading it here keeps this
#: check and the orphan-supersede migration on one definition.
#:
#: A leaf-node test would be wrong: `completed` has a successor (`verified`) yet
#: is finished, so "no outgoing transitions" would misclassify every completed
#: task as open.
_UNFINISHED_MARKER_STATE = "superseded"


def open_task_states(domain_config) -> set[str]:
    """Return the ResearchTask states that mean "still awaiting execution".

    Args:
        domain_config: Loaded domain configuration.

    Returns:
        Set of state names from which :data:`_UNFINISHED_MARKER_STATE` is
        reachable. Empty if the domain defines no ResearchTask machine.
    """
    machine = domain_config.state_machines.get("ResearchTask", {})
    return {
        state
        for state, nexts in machine.items()
        if _UNFINISHED_MARKER_STATE in nexts
    }


def check_task_source_files(
    driver, database: str, project_dir: Path, config: dict = None
) -> CheckResult:
    """Report ResearchTasks naming a ``source_file`` that is not on disk.

    A ResearchTask's ``source_file`` is the task's specification — the only
    place its scope, success criteria and boundaries are recorded. When the file
    is gone the graph node is a stub: it says a task existed, not what it was.

    Severity is graded by whether the task is still open, because the two cases
    are different problems:

    * An **open** task (``proposed`` / ``accepted`` / ``in_progress`` /
      ``blocked``) with no spec on disk is a live obstruction — nobody can
      execute it. That is a ``warn``, listed individually.
    * A **finished** task with no spec on disk is settled history. The work
      completed (or was rejected, superseded, withdrawn) and the graph records
      the outcome; only the spec is lost, and losing the spec of a finished task
      does not un-finish it. Counted in the summary, never a warning.

    The alternative — warning on every missing file forever — produces a check
    that can never go green, which is a check people learn to ignore. This one
    goes green once the open orphans are resolved and goes amber again the
    moment a new one appears. The forward-looking half of the defect is enforced
    where it can be: at registration, by the git-tracking guard in
    ``seldon cc register`` / ``seldon cc complete``.

    Args:
        driver: Neo4j driver.
        database: Project database name.
        project_dir: Project root; relative ``source_file`` values resolve
            against it.
        config: Loaded project config, used to find the domain's state machine.
            When None, every state is treated as open — the conservative
            reading, since it can only over-report.

    Returns:
        A CheckResult named "Task source files".
    """
    with driver.session(database=database) as session:
        records = session.run(
            "MATCH (t:Artifact:ResearchTask) WHERE t.source_file IS NOT NULL "
            "RETURN t.artifact_id AS artifact_id, t.source_file AS source_file, "
            "t.state AS state ORDER BY t.source_file"
        ).data()

    if not records:
        return CheckResult(
            name="Task source files",
            symbol="pass",
            summary="No tasks carry a source_file",
        )

    missing = []
    for rec in records:
        path = Path(rec["source_file"])
        if not path.is_absolute():
            path = project_dir / path
        if not path.is_file():
            missing.append(rec)

    if not missing:
        return CheckResult(
            name="Task source files",
            symbol="pass",
            summary=f"All {len(records)} resolve on disk",
        )

    # No config → treat every state as open. Over-reporting is the safe failure
    # here; silently passing a live obstruction is not.
    open_states = (
        open_task_states(_get_domain_config(config))
        if config
        else {r["state"] for r in missing}
    )
    open_missing = [r for r in missing if r["state"] in open_states]
    settled_missing = [r for r in missing if r["state"] not in open_states]

    settled_note = (
        f"{len(settled_missing)} settled (finished task; spec lost, outcome recorded)"
    )

    if not open_missing:
        return CheckResult(
            name="Task source files",
            symbol="pass",
            summary=(
                f"No open task is missing its spec "
                f"({len(records) - len(missing)} of {len(records)} resolve on "
                f"disk); {settled_note}"
            ),
        )

    details = [
        f"{rec['artifact_id'][:8]}... [{rec['state']}] {rec['source_file']}"
        for rec in open_missing[:MAX_MISSING_DETAILS]
    ]
    if len(open_missing) > MAX_MISSING_DETAILS:
        details.append(
            f"... and {len(open_missing) - MAX_MISSING_DETAILS} more open task(s)"
        )
    if settled_missing:
        details.append(f"Also: {settled_note}")

    return CheckResult(
        name="Task source files",
        symbol="warn",
        summary=(
            f"{len(open_missing)} open task"
            f"{'s' if len(open_missing) != 1 else ''} name a source_file that is "
            f"not on disk — unexecutable as specified"
        ),
        details=details,
    )


# ---------------------------------------------------------------------------
# Check 11: Event log
# ---------------------------------------------------------------------------

#: Command that repairs an unassigned-legacy-record finding.
LEGACY_ID_MIGRATION_CMD = "seldon events migrate-legacy-ids"


def check_event_log(project_dir: Path) -> CheckResult:
    """Fail when the event log cannot be read back, or has been tampered with.

    Recoverability rests on one thing: the log can be read, whole, from the
    first line. This check exercises exactly that, in-process and in
    milliseconds — no database, no network. It is cheap enough to run before
    every commit, which is what `seldon verify` is for.

    Three findings, in descending severity:

    1. **Unreadable.** `read_events` raised. Until 2026-09-04 this was the live
       state of `seldon-seldon-self`: nine pre-envelope records had no
       ``event_id``, the duplicate check read two ``None`` values as a
       collision, and full replay was impossible. That defect is repaired in
       the reader, so a raise here now means something new and real.
    2. **Tampered.** A ``legacy_event_id_assigned`` record froze an id derived
       from a line's content. Re-deriving it today gives a different answer,
       which can only mean the append-only log was edited.
    3. **Unassigned legacy records.** The log reads fine, but legacy records
       have no frozen assignment, so nothing would detect a later edit to them.
       A warning, not a failure: readability is already restored.

    Not Tier A — see ``TIER_A_CHECKS``. Every finding here is a property of
    accumulated log history rather than of the change in hand, and an executing
    agent cannot clear it by doing its own task correctly.

    Args:
        project_dir: Project root holding ``seldon_events.jsonl``.

    Returns:
        A CheckResult named "Event log".
    """
    from seldon.core.events import read_events
    from seldon.core.legacy_events import (
        scan_legacy_records,
        unassigned_ordinals,
        verify_assignments,
    )

    from seldon.core.events import store_in_tree, store_path

    # SEL-096 (AD-040-R3): under `event_store.placement: common_dir` the store is in git's common directory and its
    # history on `refs/seldon/events`; a repository whose origin lacks the ref, or holds it behind the local seal,
    # fails here, beside the store's own readability (one check: the store's).
    ref_findings: list = []
    if not store_in_tree(project_dir):
        from seldon.core import event_ref
        ref_findings = event_ref.origin_findings(project_dir)
    log_path = store_path(project_dir)
    if not log_path.exists():
        if ref_findings:
            return CheckResult(name="Event log", symbol="fail",
                               summary=f"No event log, and {event_ref.REF} is not on its origin",
                               details=ref_findings)
        return CheckResult(
            name="Event log",
            symbol="pass",
            summary="No event log (nothing to verify)",
        )

    try:
        events = read_events(project_dir)
    except Exception as exc:
        return CheckResult(
            name="Event log",
            symbol="fail",
            summary=f"Log cannot be read — full replay is impossible ({type(exc).__name__})",
            details=[str(exc)],
        )

    tamper = verify_assignments(events)
    if tamper:
        return CheckResult(
            name="Event log",
            symbol="fail",
            summary=(
                f"{len(tamper)} legacy id assignment"
                f"{'s' if len(tamper) != 1 else ''} no longer reconcile — "
                "the append-only log was edited"
            ),
            details=tamper,
        )

    if not store_in_tree(project_dir):
        # REVIEW-010 F-02: the seal's append-only test, read here, since the pass only prints a seal it refused.
        rewritten = event_ref.append_findings(project_dir, log_path)
        if rewritten:
            return CheckResult(name="Event log", symbol="fail",
                               summary=f"{len(events)} events readable; the store is not an append of "
                                       f"{event_ref.REF} (AD-040-R2)",
                               details=rewritten + ref_findings)

    legacy = scan_legacy_records(events)
    if ref_findings:
        # Before the legacy warning: a fail outranks a warn, and a warn would hide it.
        return CheckResult(
            name="Event log",
            symbol="fail",
            summary=f"{len(events)} events readable; the store's ref is not on its origin (AD-040-R3)",
            details=ref_findings,
        )
    pending = unassigned_ordinals(events)
    if pending:
        return CheckResult(
            name="Event log",
            symbol="warn",
            summary=(
                f"{len(events)} events readable; {len(pending)} legacy record"
                f"{'s' if len(pending) != 1 else ''} have no frozen id assignment"
            ),
            details=[
                f"Legacy records at ordinal(s): "
                f"{', '.join(str(o) for o in pending[:20])}"
                + (" ..." if len(pending) > 20 else ""),
                f"Freeze them with: {LEGACY_ID_MIGRATION_CMD}",
            ],
        )

    suffix = f", {len(legacy)} legacy record(s) with frozen ids" if legacy else ""
    return CheckResult(
        name="Event log",
        symbol="pass",
        summary=f"{len(events)} events readable{suffix}",
    )


# ---------------------------------------------------------------------------
# Check 12: Replay
# ---------------------------------------------------------------------------

def check_replay(
    driver, database: str, project_dir: Path, enabled: bool
) -> CheckResult:
    """Replay the event log into a scratch database and diff it against live.

    This is the *measurement* behind the Recoverability guarantee, as opposed to
    check 10's *precondition*: reading the log proves it is legible; replaying it
    proves it is sufficient.

    **Default scope is this project only, and the check is opt-in.** Two
    decisions, both forced by the same constraint — `seldon verify` runs before
    every commit:

    - *Opt-in.* The replay creates a Neo4j database, applies every event in the
      log one statement at a time, restores the ontology from master, and drops
      the database again. On `seldon-seldon-self` (1700+ events) that is tens of
      seconds against a default `seldon verify` of about two. A pre-commit gate
      that slow gets bypassed, and a bypassed gate checks nothing. So the
      default run reports that the check is available and skips it.
    - *This project only.* Replaying every project on the machine would multiply
      that cost by thirty and would make one project's commit gate depend on
      thirty other projects' databases being up. Worse, it would report
      failures the committer has no standing to fix. The fleet sweep is a
      separate, deliberate act: ``seldon events replay-check --roots ...``.

    A mismatch is reported, never repaired. It almost always means something
    wrote to the graph without writing an event, and that write is the thing to
    fix — not the diff.

    Args:
        driver: Neo4j driver.
        database: Live project database. Read only; the replay targets a
            scratch database that is created and dropped by this call.
        project_dir: Project root holding ``seldon_events.jsonl``.
        enabled: False for the default run, which reports the check as skipped.

    Returns:
        A CheckResult named "Replay".
    """
    if not enabled:
        return CheckResult(
            name="Replay",
            symbol="pass",
            summary="Skipped (expensive) — run `seldon verify --replay`",
        )

    from seldon.core.replay_check import replay_check

    from seldon.core.events import store_path as _store_path

    if not _store_path(project_dir).exists():
        return CheckResult(
            name="Replay", symbol="pass", summary="No event log (nothing to replay)"
        )

    comparison = replay_check(project_dir, driver, database)

    if comparison.error is not None:
        return CheckResult(
            name="Replay",
            symbol="fail",
            summary="Replay could not run",
            details=[comparison.error],
        )

    if comparison.matches:
        return CheckResult(
            name="Replay",
            symbol="pass",
            summary=(
                f"{comparison.events_replayed} events reproduce the live graph "
                f"exactly ({comparison.live.node_count} nodes, "
                f"{comparison.live.relationship_count} relationships)"
            ),
        )

    details = list(comparison.summary_lines())
    details.append(
        "A mismatch means graph state exists that the log cannot rebuild. "
        "Diagnose the write that skipped the event path; do not reconcile by hand."
    )
    details.append(
        "Full diff: `seldon events replay-check --project-dir . --verbose`"
    )
    return CheckResult(
        name="Replay",
        symbol="fail",
        summary=(
            f"Replay of {comparison.events_replayed} events does not reproduce "
            f"the live graph"
        ),
        details=details,
    )


# ---------------------------------------------------------------------------
# Fix actions
# ---------------------------------------------------------------------------

def _fix_file_hashes(project_dir: Path, quiet: bool = False) -> None:
    """Run seldon paper sync, which updates the changed paper sections; no other kind of file (SEL-338)."""
    kwargs = {}
    if quiet:
        kwargs["stdout"] = subprocess.DEVNULL
        kwargs["stderr"] = subprocess.DEVNULL
    subprocess.run(
        [sys.executable, "-m", "seldon", "paper", "sync"],
        check=True,
        cwd=str(project_dir),
        **kwargs,
    )


def _fix_ontology(project_dir: Path, quiet: bool = False) -> None:
    """Run seldon ontology sync to pull latest vocabulary."""
    kwargs = {}
    if quiet:
        kwargs["stdout"] = subprocess.DEVNULL
        kwargs["stderr"] = subprocess.DEVNULL
    subprocess.run(
        [sys.executable, "-m", "seldon", "ontology", "sync"],
        check=True,
        cwd=str(project_dir),
        **kwargs,
    )


def _fix_unregistered_files(
    driver, database: str, project_dir: Path, domain_config, unregistered_paths: list[str]
) -> int:
    """Create PaperSection artifacts for unregistered files. Returns count created."""
    from seldon.core.artifacts import create_artifact

    created = 0
    for path_str in unregistered_paths:
        path = Path(path_str)
        if not path.exists():
            continue

        name = path.stem
        title = name.replace("-", " ").replace("_", " ").title()
        content_hash = _sha256(path)

        try:
            file_path_val = str(path.relative_to(project_dir))
        except ValueError:
            file_path_val = str(path)

        create_artifact(
            project_dir=project_dir,
            driver=driver,
            database=database,
            domain_config=domain_config,
            artifact_type="PaperSection",
            properties={
                "name": name,
                "title": title,
                "file_path": file_path_val,
                "content_hash": content_hash,
            },
            actor="seldon-verify",
            authority="accepted",
        )
        created += 1

    return created


# ---------------------------------------------------------------------------
# CLI command
# ---------------------------------------------------------------------------

@click.command("verify")
@click.option("--fix", is_flag=True, default=False,
              help="Auto-resolve fixable issues (file sync, ontology sync, register files).")
@click.option("--quiet", is_flag=True, default=False,
              help="Suppress all output; communicate only via exit code.")
@click.option("--strict", is_flag=True, default=False,
              help="Exit non-zero only on Tier A (mechanical) violations. "
                   "Advisory findings are reported but do not affect exit code.")
@click.option("--replay", "replay", is_flag=True, default=False,
              help="Also replay this project's event log into a throwaway "
                   "database and diff it against the live graph. Off by "
                   "default because it costs tens of seconds and `verify` is a "
                   "pre-commit gate. For every project on the machine, use "
                   "`seldon events replay-check --roots ...` instead.")
def verify_command(fix, quiet, strict, replay):
    """Run 11 integrity checks on the current Seldon project.

    Checks file hashes, ontology freshness, glossary compliance, reference
    resolution, stale artifacts, blocking tasks, unregistered files,
    relationship-type case, task source-file resolution, event-log
    readability, and (with --replay) event-log replay fidelity.

    Exit codes: 0 = clean, 1 = warnings only, 2 = issues found.
    Use --strict to gate only on mechanical (Tier A) violations.
    """
    project_dir = Path.cwd()
    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]
    project_name = config["project"]["name"]
    domain_config = _get_domain_config(config)

    try:
        results = _run_all_checks(
            driver, database, config, project_dir, replay=replay
        )

        # Apply fixes if requested
        if fix:
            results = _apply_fixes(
                results, driver, database, project_dir, domain_config, config,
                quiet, replay=replay,
            )
    finally:
        driver.close()

    # AD-024: emit one row per check to observability substrate (best-effort)
    _emit_verify_metrics(project_name, results, strict)

    # Output
    if not quiet:
        _print_report(project_name, results, strict=strict)

    # Exit code
    if strict:
        # Only Tier A failures are blocking
        tier_a_fail = any(
            r.symbol == "fail" and r.name in TIER_A_CHECKS
            for r in results
        )
        if tier_a_fail:
            raise SystemExit(2)
        else:
            raise SystemExit(0)
    else:
        # Default behavior: any fail → 2, any warn → 1, else 0
        has_fail = any(r.symbol == "fail" for r in results)
        has_warn = any(r.symbol == "warn" for r in results)
        if has_fail:
            raise SystemExit(2)
        elif has_warn:
            raise SystemExit(1)
        else:
            raise SystemExit(0)


def _run_all_checks(
    driver, database: str, config: dict, project_dir: Path, replay: bool = False
) -> list[CheckResult]:
    """Execute all 12 checks and return results.

    Args:
        driver: Neo4j driver.
        database: Project database name.
        config: Loaded seldon.yaml.
        project_dir: Project root.
        replay: Run the expensive event-log replay check. See `check_replay`
            for why it is off by default.

    Returns:
        One CheckResult per check, in report order.
    """
    return [
        check_file_hashes(driver, database, project_dir, config),
        check_evidence_receipts(driver, database, project_dir),   # SEL-071 (REVIEW-002 F-15)
        check_ontology_freshness(driver, database, config),
        check_glossary(project_dir, config=config),
        check_references(driver, database, project_dir),
        check_stale_artifacts(driver, database),
        check_blocking_tasks(driver, database),
        check_blocks_and_waits(driver, database, project_dir, config),
        check_unregistered_files(driver, database, project_dir, config),
        check_relationship_types(driver, database),
        check_precedence(driver, database),
        check_task_source_files(driver, database, project_dir, config),
        check_event_log(project_dir),
        check_governed(driver, database, project_dir, config),
        check_binding_constraints(driver, database, project_dir, config),
        check_decisions(driver, database, project_dir, config),
        check_requirements(driver, database, project_dir, config),
        check_prior_art(project_dir, config),
        check_own_graphs(project_dir, config),
        check_gate(project_dir, config),
        check_protected_paths(project_dir, config),   # SEL-066 (AD-038-R49)
        check_commit_hook(project_dir, config),
        check_tracked_dirs(project_dir, config),
        check_pass_ledger(project_dir, config),
        check_replay(driver, database, project_dir, enabled=replay),
    ]


def _apply_fixes(
    results: list[CheckResult],
    driver,
    database: str,
    project_dir: Path,
    domain_config,
    config: dict,
    quiet: bool,
    replay: bool = False,
) -> list[CheckResult]:
    """Apply --fix actions and re-run affected checks."""
    check_names_to_fix = {
        "File hashes": _fix_file_hashes,
        "Ontology": _fix_ontology,
        "Governed docs": _fix_governed,
        "Binding constraints": _fix_binding_constraints,
        "Decision register": _fix_decisions,
        "Prior art": _fix_prior_art,
        "Commit hook": _fix_commit_hook,
    }

    for r in results:
        if r.symbol == "fail" and r.fixable and r.name in check_names_to_fix:
            if not quiet:
                only = f" ({', '.join(r.fix_files)})" if r.fix_files else ""
                click.echo(f"  Fixing: {r.name}{only}...")
            try:
                check_names_to_fix[r.name](project_dir, quiet=quiet)
            except subprocess.CalledProcessError as exc:
                if not quiet:
                    click.echo(f"  Fix failed for {r.name}: {exc}", err=True)

    # Handle unregistered files fix separately (needs driver)
    unreg = next((r for r in results if r.name == "Unregistered files"), None)
    if unreg and unreg.symbol == "fail" and unreg.fixable:
        if not quiet:
            click.echo(f"  Fixing: {unreg.name}...")
        count = _fix_unregistered_files(
            driver, database, project_dir, domain_config, unreg.details
        )
        if not quiet:
            click.echo(f"  Registered {count} file{'s' if count != 1 else ''}.")

    # Re-run checks after fixes
    return _run_all_checks(driver, database, config, project_dir, replay=replay)


def _print_report(
    project_name: str, results: list[CheckResult], strict: bool = False
) -> None:
    """Print the formatted verification report."""
    click.echo(f"\nseldon verify \u2014 {project_name}\n")

    # Find max name length for alignment
    max_name = max(len(r.name) for r in results)

    for r in results:
        sym = SYMBOL_MAP.get(r.symbol, "?")
        padded = r.name.ljust(max_name + 2)
        click.echo(f"  {sym} {padded}{r.summary}")
        for detail in r.details:
            click.echo(f"      {detail}")

    # Summary line
    issues = sum(1 for r in results if r.symbol == "fail")
    warnings = sum(1 for r in results if r.symbol == "warn")

    click.echo()
    if issues == 0 and warnings == 0:
        click.echo("  All checks passed.")
    else:
        parts = []
        if issues:
            parts.append(f"{issues} issue{'s' if issues != 1 else ''}")
        if warnings:
            parts.append(f"{warnings} warning{'s' if warnings != 1 else ''}")
        msg = ", ".join(parts) + "."
        fixable = sum(1 for r in results if r.symbol == "fail" and r.fixable)
        if fixable:
            msg += " Run `seldon verify --fix` to auto-resolve fixable issues."
        click.echo(f"  {msg}")

    if strict:
        advisory = sum(
            1 for r in results
            if r.symbol in ("fail", "warn") and r.name not in TIER_A_CHECKS
        )
        if advisory:
            click.echo(
                f"  Strict mode: {advisory} advisory finding{'s' if advisory != 1 else ''} "
                "reported but not blocking."
            )
    click.echo()
