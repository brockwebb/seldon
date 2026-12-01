"""CLI commands for Issue artifact management."""

from __future__ import annotations

from pathlib import Path

import click

from seldon.config import (
    get_current_session, get_neo4j_driver, load_project_config, resolve_cli_actor,
)
from seldon.core.artifacts import (
    commit_writes, plan_artifact, plan_link, plan_state_change, plan_update_artifact,
)
from seldon.core.graph import get_artifact, resolve_any_artifact_by_name, retired_state
from seldon.core.issue_utils import (
    ISSUE_ENUMS, eisenhower_quadrant, validate_issue_enum,
)
from seldon.core import review_findings as RF
from seldon.domain.loader import load_domain_config, validate_relationship


def _get_domain_config(config: dict):
    domain_name = config["project"].get("domain", "research")
    domain_yaml = Path(__file__).parent.parent / "domain" / f"{domain_name}.yaml"
    return load_domain_config(domain_yaml)


def _resolve_artifact(driver, database, identifier: str) -> dict | None:
    """Resolve an artifact by UUID or name. A name resolves to the live artifact, else to a retired one (SEL-071,
    REVIEW-002 F-14): an Issue may well concern a superseded section; the caller says its state."""
    with driver.session(database=database) as session:
        node = get_artifact(session, identifier)
        if node is not None:
            return node
        try:
            return resolve_any_artifact_by_name(session, identifier)
        except ValueError:
            return None


@click.group("issue")
def issue_group():
    """Manage Issue artifacts — document quality problems and review findings (SEL-021)."""
    pass


# SEL-021 (factory F-010): the review-finding options `create` and `update` share. The links resolve and validate
# before the first append, and go down in the same append as the Issue (or its update).
_REVIEW_OPTIONS = (
    click.option("--found-in", default=None,
                 help=f"Where the finding was raised: {RF.FOUND_IN_GRAMMAR}. Required with --type {RF.ISSUE_TYPE}"),
    click.option("--severity", default=None, help="The finding's severity as the review states it"),
    click.option("--disposition", default=None,
                 help="What became of the finding: " + ", ".join(ISSUE_ENUMS["disposition"])
                      + "; anything but fixed needs --disposition-evidence"),
    click.option("--disposition-evidence", default=None,
                 help="Why it was not fixed, and where that is recorded"),
    click.option("--remediated-by", multiple=True,
                 help="The ResearchTask that fixes it (id, prefix or task name); repeatable"),
    click.option("--verified-by", multiple=True,
                 help=f"The test that shows the fix holds, {RF.TEST_REF_GRAMMAR}; repeatable"),
    click.option("--changes", multiple=True,
                 help="A decision its outcome altered (register id `<repo>:<id>`, or an AD name); repeatable"),
)


def _review_options(fn):
    for option in reversed(_REVIEW_OPTIONS):
        fn = option(fn)
    return fn


@issue_group.command("create")
@click.option("--description", required=True, help="What the issue is")
@click.option("--type", "issue_type", required=True, help="Category: " + ", ".join(ISSUE_ENUMS["issue_type"]))
@click.option("--importance", required=True, help="high, medium, low")
@click.option("--urgency", required=True, help="high, medium, low")
@click.option("--detection", required=True, help="How found: " + ", ".join(ISSUE_ENUMS["detection_method"]))
@click.option("--target", required=True, help="What to fix: " + ", ".join(ISSUE_ENUMS["target"]))
@click.option("--affects", default=None, help="Comma-separated artifact IDs/names this issue affects")
@click.option("--name", default=None,
              help="A short name, which `seldon go` and the graph print beside the id")
@_review_options
def issue_create(description, issue_type, importance, urgency, detection, target, affects, name,
                 found_in, severity, disposition, disposition_evidence, remediated_by, verified_by, changes):
    """Create a new Issue. A review finding is one (`--type review_finding --found-in ...`, factory F-010)."""
    try:
        validate_issue_enum("issue_type", issue_type)
        validate_issue_enum("importance", importance)
        validate_issue_enum("urgency", urgency)
        validate_issue_enum("detection_method", detection)
        validate_issue_enum("target", target)
        review = RF.review_properties(issue_type=issue_type, found_in=found_in, severity=severity,
                                      disposition=disposition, disposition_evidence=disposition_evidence)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)

    config = load_project_config()
    project_dir = Path.cwd()
    driver = get_neo4j_driver(config)
    domain_config = _get_domain_config(config)
    database = config["neo4j"]["database"]
    session_id = get_current_session(project_dir)
    # Who ran this, from the process environment: a CC session is `cc`, a terminal is `human`
    # (ai-readiness-kg/cc_tasks/2026-09-17_dispatcher_notifies.md decision 2).
    actor = resolve_cli_actor()

    try:
        # Every link is resolved and validated before the first append: a refused link writes
        # nothing, not an Issue with its links missing (Issue 7af77cb8;
        # ai-readiness-kg/cc_tasks/2026-09-16_session_id_names_the_process.md decision 4).
        targets = []
        refs = [r.strip() for r in (affects or "").split(",") if r.strip()]
        for ref in refs:
            target_node = _resolve_artifact(driver, database, ref)
            if target_node is None:
                raise ValueError(f"artifact '{ref}' not found for AFFECTS; nothing written")
            state = retired_state(target_node)
            if state:
                click.echo(f"Note: AFFECTS '{ref}' resolves to a {state} "
                           f"{target_node.get('artifact_type', 'artifact')} "
                           f"({str(target_node['artifact_id'])[:8]}); no live artifact holds the name.")
            try:
                validate_relationship(domain_config, "affects", "Issue",
                                      target_node["artifact_type"])
            except ValueError as exc:
                raise ValueError(f"AFFECTS '{ref}': {exc}; nothing written") from exc
            targets.append(target_node)

        # The Issue and its AFFECTS links go down in one ledger append (SEL-007).
        issue_id, creation = plan_artifact(
            project_dir=project_dir,
            domain_config=domain_config, artifact_type="Issue",
            properties={
                # `name` only when given: an Issue created without one keeps the shape every
                # Issue had before the option existed. A job that opens Issues gives one, so
                # `seldon go` does not print `None` for it (ai-readiness-kg/cc_tasks/
                # 2026-10-09_main_green_dispatch_stuck_without_a_path.md decision 6).
                **({"name": name} if name else {}),
                "description": description,
                "issue_type": issue_type,
                "importance": importance,
                "urgency": urgency,
                "detection_method": detection,
                "target": target,
                **review,
            },
            actor=actor, authority="accepted",
            session_id=session_id,
        )
        trace_writes, trace_labels = RF.plan_trace_writes(
            project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
            issue_id=issue_id, remediated_by=list(remediated_by), verified_by=list(verified_by),
            changes=list(changes), actor=actor, session_id=session_id)

        writes = [creation]
        links_created = []
        for target_node in targets:
            writes.append(plan_link(
                driver=driver, database=database,
                domain_config=domain_config,
                from_id=issue_id, to_id=target_node["artifact_id"],
                from_type="Issue", to_type=target_node["artifact_type"],
                rel_type="affects", actor=actor, authority="accepted",
                session_id=session_id,
            ))
            links_created.append(f"AFFECTS {target_node.get('name', target_node['artifact_id'][:8])}")
        writes.extend(trace_writes)
        links_created.extend(trace_labels)
        commit_writes(project_dir, driver, database, writes)

        quadrant = eisenhower_quadrant(importance, urgency)
        click.echo(f"Created Issue: {issue_id}")
        if name:
            click.echo(f"  name: {name}")
        click.echo(f"  description: {description}")
        click.echo(f"  type: {issue_type}")
        click.echo(f"  quadrant: {quadrant} (importance={importance}, urgency={urgency})")
        click.echo(f"  detection: {detection}")
        click.echo(f"  target: {target}")
        for key, value in review.items():
            click.echo(f"  {key}: {value}")
        click.echo("  state: open")
        if links_created:
            click.echo(f"  links: {', '.join(links_created)}")

    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)
    finally:
        driver.close()


# ── Importance/urgency sort key ──────────────────────────────────────────────

_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _sort_key(issue: dict) -> tuple:
    """Sort issues: importance desc, then urgency desc."""
    return (
        _PRIORITY_ORDER.get(issue.get("importance", "low"), 3),
        _PRIORITY_ORDER.get(issue.get("urgency", "low"), 3),
    )


@issue_group.command("list")
@click.option("--open", "open_only", is_flag=True, help="Show issues in open/in_progress/blocked states")
@click.option("--state", default=None, help="Filter by specific state")
@click.option("--importance", default=None, help="Filter by importance (high/medium/low)")
@click.option("--urgency", default=None, help="Filter by urgency (high/medium/low)")
@click.option("--type", "issue_type", default=None, help="Filter by issue_type")
@click.option("--json", "as_json", is_flag=True,
              help="machine-readable: a JSON list of the matching Issues' properties")
def issue_list(open_only, state, importance, urgency, issue_type, as_json):
    """List Issue artifacts."""
    config = load_project_config()
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]

    OPEN_STATES = ["open", "in_progress", "blocked"]

    with driver.session(database=database) as session:
        if open_only:
            records = session.run(
                "MATCH (i:Issue) WHERE i.state IN $states RETURN i",
                states=OPEN_STATES,
            ).data()
        elif state:
            records = session.run(
                "MATCH (i:Issue {state: $state}) RETURN i",
                state=state,
            ).data()
        else:
            records = session.run("MATCH (i:Issue) RETURN i").data()

    driver.close()

    issues = [dict(r["i"]) for r in records]

    # Apply client-side filters
    if importance:
        issues = [i for i in issues if i.get("importance") == importance]
    if urgency:
        issues = [i for i in issues if i.get("urgency") == urgency]
    if issue_type:
        issues = [i for i in issues if i.get("issue_type") == issue_type]

    issues.sort(key=_sort_key)

    if as_json:
        import json
        click.echo(json.dumps(issues, default=str))
        return

    if not issues:
        click.echo("No issues found.")
        return

    click.echo(f"{'ID':10} {'STATE':12} {'IMP':6} {'URG':6} {'QUADRANT':10} {'TYPE':25} DESCRIPTION")
    click.echo("-" * 100)
    for i in issues:
        iid = i.get("artifact_id", "?")[:8]
        st = (i.get("state") or "?")[:11]
        imp = (i.get("importance") or "?")[:5]
        urg = (i.get("urgency") or "?")[:5]
        quad = eisenhower_quadrant(
            i.get("importance", ""), i.get("urgency", "")
        )[:9]
        itype = (i.get("issue_type") or "?")[:24]
        desc = (i.get("description") or "")[:40]
        click.echo(f"{iid:<10} {st:<12} {imp:<6} {urg:<6} {quad:<10} {itype:<25} {desc}")


@issue_group.command("update")
@click.argument("issue_id")
@click.option("--state", default=None, help="New state to transition to")
@click.option("--urgency", default=None, help="Update urgency (high/medium/low)")
@click.option("--resolution-notes", default=None, help="Notes on how the issue was resolved")
@click.option("--description", default=None,
              help="Replace the description (a job recording a recurrence on the Issue it "
                   "opened, rather than opening another)")
@_review_options
def issue_update(issue_id, state, urgency, resolution_notes, description,
                 found_in, severity, disposition, disposition_evidence, remediated_by, verified_by, changes):
    """Update an Issue — transition state, change urgency, restate the description, or record a review
    finding's disposition and its trace links (SEL-021)."""
    review_given = any(v is not None for v in (found_in, severity, disposition, disposition_evidence))
    links_given = bool(remediated_by or verified_by or changes)
    if (state is None and urgency is None and resolution_notes is None and description is None
            and not review_given and not links_given):
        click.echo("Error: provide --state, --urgency, --resolution-notes, --description or a review-finding "
                   "option (--found-in, --severity, --disposition, --disposition-evidence, --remediated-by, "
                   "--verified-by, --changes)", err=True)
        raise SystemExit(1)

    config = load_project_config()
    project_dir = Path.cwd()
    driver = get_neo4j_driver(config)
    domain_config = _get_domain_config(config)
    database = config["neo4j"]["database"]
    session_id = get_current_session(project_dir)
    # Who ran this, from the process environment: a CC session is `cc`, a terminal is `human`
    # (ai-readiness-kg/cc_tasks/2026-09-17_dispatcher_notifies.md decision 2).
    actor = resolve_cli_actor()

    with driver.session(database=database) as sess:
        node = get_artifact(sess, issue_id)

    if node is None:
        click.echo(f"Error: Issue '{issue_id}' not found", err=True)
        driver.close()
        raise SystemExit(1)

    try:
        # Every write is planned (and so validated) before the first is appended,
        # and they go down in one ledger write: a refused transition no longer
        # leaves the property update behind (SEL-007).
        writes = []
        props = {}
        if urgency:
            validate_issue_enum("urgency", urgency)
            props["urgency"] = urgency
        if resolution_notes:
            props["resolution_notes"] = resolution_notes
        if description:
            props["description"] = description
        if review_given:
            props.update(RF.review_properties(
                issue_type=node.get("issue_type"), found_in=found_in, severity=severity,
                disposition=disposition, disposition_evidence=disposition_evidence, existing=node))
        trace_writes, trace_labels = RF.plan_trace_writes(
            project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
            issue_id=node["artifact_id"], remediated_by=list(remediated_by), verified_by=list(verified_by),
            changes=list(changes), actor=actor, session_id=session_id)
        if props:
            writes.append(plan_update_artifact(
                project_dir=project_dir, driver=driver, database=database,
                artifact_id=issue_id, properties=props,
                actor=actor, authority="accepted",
                session_id=session_id,
            ))

        old_state = node["state"]
        if state:
            writes.append(plan_state_change(
                domain_config=domain_config, artifact_id=issue_id,
                artifact_type="Issue", current_state=old_state, new_state=state,
                actor=actor, authority="accepted",
                session_id=session_id,
            ))
        writes.extend(trace_writes)

        commit_writes(project_dir, driver, database, writes)

        click.echo(f"Updated Issue: {issue_id[:8]}...")
        if state:
            click.echo(f"  state: {old_state} → {state}")

        if urgency:
            new_quad = eisenhower_quadrant(node.get("importance", ""), urgency)
            click.echo(f"  urgency: {node.get('urgency', '?')} → {urgency} (quadrant: {new_quad})")
        if resolution_notes:
            click.echo(f"  resolution_notes: {resolution_notes}")
        if description:
            click.echo(f"  description: {description}")
        for key in ("found_in", "severity", "disposition", "disposition_evidence"):
            if key in props:
                click.echo(f"  {key}: {props[key]}")
        if trace_labels:
            click.echo(f"  links: {', '.join(trace_labels)}")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)
    finally:
        driver.close()


@issue_group.command("dedupe-links")
@click.argument("issue_ids", nargs=-1, required=True)
def issue_dedupe_links(issue_ids):
    """Collapse a trace edge (REMEDIATED_BY, VERIFIED_BY, CHANGES) an Issue holds more than once to one copy (SEL-085).

    Each repeat is written to the event store as a `link_removed` then one `link_created`, so a replay agrees with the
    graph. An Issue with no repeated edge writes nothing. Every id is checked before the first write."""
    config = load_project_config()
    project_dir = Path.cwd()
    driver = get_neo4j_driver(config)
    domain_config = _get_domain_config(config)
    database = config["neo4j"]["database"]
    session_id = get_current_session(project_dir)
    actor = resolve_cli_actor()
    try:
        nodes = []
        with driver.session(database=database) as sess:
            for issue_id in issue_ids:
                node = get_artifact(sess, issue_id)
                if node is None or node.get("artifact_type") != "Issue":
                    click.echo(f"Error: Issue '{issue_id}' not found", err=True)
                    raise SystemExit(1)
                nodes.append(node)
        writes, report = [], []
        for node in nodes:
            planned, labels = RF.plan_duplicate_link_collapse(
                driver=driver, database=database, domain_config=domain_config, issue_id=node["artifact_id"],
                actor=actor, session_id=session_id)
            writes.extend(planned)
            report.append((node["artifact_id"], labels))
        if writes:
            commit_writes(project_dir, driver, database, writes)
        for issue_id, labels in report:
            click.echo(f"Issue {issue_id[:8]}: " + (", ".join(labels) if labels else "no repeated edge"))
    finally:
        driver.close()


@issue_group.command("show")
@click.argument("issue_id")
def issue_show(issue_id):
    """Show full detail for an Issue including relationships."""
    config = load_project_config()
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]

    with driver.session(database=database) as session:
        node = get_artifact(session, issue_id)
        if node is None:
            click.echo(f"Error: Issue '{issue_id}' not found", err=True)
            driver.close()
            raise SystemExit(1)

        affects_records = session.run(
            "MATCH (i:Artifact:Issue {artifact_id: $id})-[:AFFECTS]->(t:Artifact) "
            "RETURN t",
            id=issue_id,
        ).data()
        affects = [dict(r["t"]) for r in affects_records]

        blocked_by_records = session.run(
            "MATCH (i:Artifact:Issue {artifact_id: $id})-[:BLOCKED_BY]->(t:Artifact) "
            "RETURN t",
            id=issue_id,
        ).data()
        blocked_by = [dict(r["t"]) for r in blocked_by_records]

        related_records = session.run(
            "MATCH (i:Artifact:Issue {artifact_id: $id})-[:RELATED_ISSUE]-(t:Artifact) "
            "RETURN DISTINCT t",
            id=issue_id,
        ).data()
        related = [dict(r["t"]) for r in related_records]

        resolved_by_records = session.run(
            "MATCH (i:Artifact:Issue {artifact_id: $id})-[:RESOLVED_BY]->(t:Artifact) "
            "RETURN t",
            id=issue_id,
        ).data()
        resolved_by = [dict(r["t"]) for r in resolved_by_records]

        # SEL-021: a review finding's trace, by relationship.
        trace = session.run(
            "MATCH (i:Artifact:Issue {artifact_id: $id})-[r:REMEDIATED_BY|VERIFIED_BY|CHANGES]->(t:Artifact) "
            "RETURN type(r) AS rel, t ORDER BY rel",
            id=issue_id,
        ).data()

    driver.close()

    imp = node.get("importance", "?")
    urg = node.get("urgency", "?")
    quadrant = eisenhower_quadrant(imp, urg)

    click.echo(f"\nIssue: {issue_id}")
    click.echo(f"  description:      {node.get('description', '(none)')}")
    click.echo(f"  issue_type:       {node.get('issue_type', '?')}")
    click.echo(f"  state:            {node.get('state', '?')}")
    click.echo(f"  importance:       {imp}")
    click.echo(f"  urgency:          {urg}")
    click.echo(f"  quadrant:         {quadrant}")
    click.echo(f"  detection_method: {node.get('detection_method', '?')}")
    click.echo(f"  target:           {node.get('target', '?')}")
    click.echo(f"  created_at:       {node.get('created_at', '?')}")
    if node.get("resolution_notes"):
        click.echo(f"  resolution_notes: {node['resolution_notes']}")
    for key in ("found_in", "severity", "disposition", "disposition_evidence"):
        if node.get(key):
            click.echo(f"  {key + ':':<18}{node[key]}")

    if affects:
        click.echo(f"\n  Affects ({len(affects)}):")
        for a in affects:
            atype = a.get("artifact_type", "?")
            aname = a.get("name") or a.get("artifact_id", "?")[:8]
            click.echo(f"    → [{atype}] {aname}")
    else:
        click.echo("\n  Affects: none")

    if blocked_by:
        click.echo(f"\n  Blocked by ({len(blocked_by)}):")
        for b in blocked_by:
            click.echo(f"    ← [Issue] {b.get('artifact_id', '?')[:8]}... {b.get('description', '')[:40]}")

    if related:
        click.echo(f"\n  Related issues ({len(related)}):")
        for r in related:
            click.echo(f"    ↔ [Issue] {r.get('artifact_id', '?')[:8]}... {r.get('description', '')[:40]}")

    if resolved_by:
        click.echo(f"\n  Resolved by ({len(resolved_by)}):")
        for rb in resolved_by:
            rbtype = rb.get("artifact_type", "?")
            click.echo(f"    → [{rbtype}] {rb.get('artifact_id', '?')[:8]}... {rb.get('description', '')[:40]}")

    if trace:
        click.echo(f"\n  Trace ({len(trace)}):")
        for row in trace:
            t = dict(row["t"])
            label = t.get("test_node") or t.get("name") or t.get("artifact_id", "?")[:8]
            click.echo(f"    → {row['rel']} [{t.get('artifact_type', '?')}] {label} ({t.get('state', '?')})")


@issue_group.command("orphans")
@click.option("--json", "as_json", is_flag=True, help="machine-readable: a JSON list of the orphans")
def issue_orphans(as_json):
    """List review findings with neither a finished fix and a test nor an evidenced disposition (SEL-021).

    A `review_finding` Issue passes when it is REMEDIATED_BY a completed (or verified) ResearchTask AND has a
    VERIFIED_BY test, or when its disposition is not `fixed` and its disposition_evidence is not empty. Exits 1
    when any finding is listed, 0 when none is.
    """
    config = load_project_config()
    driver = get_neo4j_driver(config)
    try:
        rows = RF.orphans(driver, config["neo4j"]["database"])
    finally:
        driver.close()
    if as_json:
        import json
        click.echo(json.dumps(rows, default=str))
    else:
        click.echo(RF.format_orphans(rows))
    if rows:
        raise SystemExit(1)


@issue_group.command("summary")
def issue_summary():
    """Show issue landscape — counts by state, quadrant, type, detection method."""
    config = load_project_config()
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]

    with driver.session(database=database) as session:
        records = session.run("MATCH (i:Issue) RETURN i").data()

    driver.close()

    issues = [dict(r["i"]) for r in records]

    if not issues:
        click.echo("No issues in this project.")
        return

    # Count by state
    state_counts: dict[str, int] = {}
    quadrant_counts: dict[str, int] = {}
    type_counts: dict[str, int] = {}
    detection_counts: dict[str, int] = {}

    for i in issues:
        st = i.get("state", "?")
        state_counts[st] = state_counts.get(st, 0) + 1

        quad = eisenhower_quadrant(i.get("importance", ""), i.get("urgency", ""))
        quadrant_counts[quad] = quadrant_counts.get(quad, 0) + 1

        itype = i.get("issue_type", "?")
        type_counts[itype] = type_counts.get(itype, 0) + 1

        det = i.get("detection_method", "?")
        detection_counts[det] = detection_counts.get(det, 0) + 1

    click.echo(f"Issue Summary ({len(issues)} total)\n")

    click.echo("By state:")
    for st in ["open", "in_progress", "blocked", "resolved", "verified", "wont_fix"]:
        count = state_counts.get(st, 0)
        if count:
            click.echo(f"  {st:<14} {count}")

    click.echo("\nBy Eisenhower quadrant:")
    # Sort by priority order
    quad_order = ["DO NOW", "DO SOON", "ACT SOON", "SCHEDULE", "PLAN", "BACKLOG", "BATCH", "DEFER", "ELIMINATE"]
    for q in quad_order:
        count = quadrant_counts.get(q, 0)
        if count:
            click.echo(f"  {q:<14} {count}")

    click.echo("\nBy issue type:")
    for itype, count in sorted(type_counts.items(), key=lambda x: -x[1]):
        click.echo(f"  {itype:<30} {count}")

    click.echo("\nBy detection method:")
    for det, count in sorted(detection_counts.items(), key=lambda x: -x[1]):
        click.echo(f"  {det:<20} {count}")
