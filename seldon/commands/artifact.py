from __future__ import annotations

import json
from pathlib import Path

import click

from seldon.config import load_project_config, get_neo4j_driver, resolve_cli_actor
from seldon.core.artifacts import create_artifact as do_create_artifact
from seldon.core.artifacts import update_artifact as do_update_artifact
from seldon.core.artifacts import terminal_states
from seldon.core.graph import get_artifacts_by_type, get_artifacts_by_state, live_namesakes
from seldon.domain.loader import load_domain_config


def _get_domain_config(config: dict):
    domain_name = config["project"].get("domain", "research")
    domain_yaml = Path(__file__).parent.parent / "domain" / f"{domain_name}.yaml"
    return load_domain_config(domain_yaml)


_BOOL_PROPERTIES = frozenset({"snapshot"})
_BOOL_LITERALS = {"true": True, "false": False, "1": True, "0": False,
                  "yes": True, "no": False}


def _parse_properties(properties: tuple) -> dict:
    """Parse KEY=VALUE tuples into a dict, with numeric coercion.

    Keys in ``_BOOL_PROPERTIES`` (currently ``snapshot``, AD-027) are parsed as
    booleans from true/false/1/0/yes/no, case-insensitive. Any other literal for
    those keys is passed through as a string so the core validator rejects it with
    a clear message instead of a silent coercion.
    """
    props = {}
    for prop in properties:
        if "=" not in prop:
            click.echo(f"Invalid property format '{prop}' — use KEY=VALUE", err=True)
            raise SystemExit(1)
        key, _, value = prop.partition("=")
        if key in _BOOL_PROPERTIES:
            props[key] = _BOOL_LITERALS.get(value.strip().lower(), value)
            continue
        try:
            props[key] = float(value) if "." in value else int(value)
        except ValueError:
            props[key] = value
    return props


def _resolve_artifact_id(session, artifact_id: str) -> str:
    """Resolve a full or prefix artifact_id to a single match. Exits on 0 or 2+ matches."""
    records = session.run(
        "MATCH (a:Artifact) WHERE a.artifact_id STARTS WITH $prefix RETURN a.artifact_id AS id",
        prefix=artifact_id,
    ).data()
    if not records:
        click.echo(f"Error: no artifact found matching '{artifact_id}'", err=True)
        raise SystemExit(1)
    if len(records) > 1:
        click.echo(
            f"Error: '{artifact_id}' matches {len(records)} artifacts — use a longer prefix:",
            err=True,
        )
        for r in records:
            click.echo(f"  {r['id']}", err=True)
        raise SystemExit(1)
    return records[0]["id"]


@click.group("artifact")
def artifact_group():
    """Manage artifacts."""
    pass


@artifact_group.command("create")
@click.argument("artifact_type")
@click.option("--property", "-p", "properties", multiple=True,
              metavar="KEY=VALUE", help="Set a property (repeatable)")
@click.option("--actor", default=resolve_cli_actor, show_default="SELDON_ACTOR, cc or human",
              help="Who acts (default: SELDON_ACTOR, else cc in a Claude Code session, else human; "
                   "seldon.config.resolve_cli_actor, SEL-142)")
@click.option("--authority", default="accepted", show_default=True,
              type=click.Choice(["proposed", "accepted"]))
@click.option("--allow-duplicate-name", is_flag=True, default=False,
              help="Create even when an artifact of this type already holds the name (a deliberate twin).")
def artifact_create(artifact_type: str, properties: tuple, actor: str, authority: str,
                    allow_duplicate_name: bool):
    """Create a new artifact of the given type.

    A `name` already held by a live artifact of the same type is refused, and the holder's id is printed on stdout so
    a script can use it instead (SEL-067, seldon 814e95d7: a re-run minted four twin Figures that then broke name
    resolution). A namesake in a terminal or retired (`superseded`, `withdrawn`) state releases the name. A Result's
    name is unique per graph in every state (AD-028), as `seldon result register` already holds it.
    """
    config = load_project_config()
    project_dir = Path.cwd()
    driver = get_neo4j_driver(config)
    domain_config = _get_domain_config(config)

    props = _parse_properties(properties)

    try:
        name = props.get("name")
        if name is not None and not allow_duplicate_name:
            holder = _name_holder(driver, config["neo4j"]["database"], domain_config, artifact_type, str(name))
            if holder is not None:
                click.echo(holder.get("artifact_id", "?"))
                click.echo(
                    f"Error: a {artifact_type} named '{name}' already exists: {holder.get('artifact_id')} "
                    f"(state {holder.get('state')}). Nothing was created. Use that id, retire it first, or pass "
                    f"--allow-duplicate-name for a deliberate twin.",
                    err=True,
                )
                raise SystemExit(1)
        artifact_id = do_create_artifact(
            project_dir=project_dir,
            driver=driver,
            database=config["neo4j"]["database"],
            domain_config=domain_config,
            artifact_type=artifact_type,
            properties=props,
            actor=actor,
            authority=authority,
        )
        click.echo(f"Created {artifact_type}: {artifact_id}")
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)
    finally:
        driver.close()


def _name_holder(driver, database: str, domain_config, artifact_type: str, name: str):
    """The live artifact of ``artifact_type`` that already holds ``name``, or None (SEL-067).

    Result: any namesake, whatever its state (AD-028's per-graph uniqueness). Other types: a namesake in a
    non-terminal state of the type's state machine, never one in ``graph.RETIRED_STATES``. A type with no state
    machine counts every non-retired namesake.
    """
    if artifact_type == "Result":
        from seldon.commands.result import find_result_by_name
        with driver.session(database=database) as session:
            return find_result_by_name(session, name)
    machine = domain_config.state_machines.get(artifact_type)
    holding = None
    if machine is not None:
        holding = sorted(set(machine) - set(terminal_states(domain_config, artifact_type)))
    with driver.session(database=database) as session:
        found = live_namesakes(session, artifact_type, name, holding)
    return found[0] if found else None


@artifact_group.command("list")
@click.option("--type", "artifact_type", default=None, help="Filter by artifact type")
@click.option("--state", default=None, help="Filter by state")
@click.option("--names-only", is_flag=True, default=False,
              help="Print one name per line (artifacts with no name are skipped).")
@click.option("--json", "as_json", is_flag=True, default=False,
              help="Print a JSON list of {artifact_id, artifact_type, name, state}.")
def artifact_list(artifact_type: str, state: str, names_only: bool, as_json: bool):
    """List artifacts, optionally filtered by type and/or state.

    The table carries each artifact's name (SEL-067, seldon 066e5b69: without it, a caller's
    `name in $(seldon artifact list ...)` guard was always false and every run minted a twin).
    """
    if names_only and as_json:
        click.echo("Error: --names-only and --json are exclusive; pick one.", err=True)
        raise SystemExit(2)
    config = load_project_config()
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]

    with driver.session(database=database) as session:
        if artifact_type:
            artifacts = get_artifacts_by_type(session, artifact_type)
        elif state:
            artifacts = get_artifacts_by_state(session, state)
        else:
            records = session.run("MATCH (a:Artifact) RETURN a ORDER BY a.artifact_type").data()
            artifacts = [dict(r["a"]) for r in records]

    driver.close()

    if as_json:
        rows = [{"artifact_id": a.get("artifact_id"), "artifact_type": a.get("artifact_type"),
                 "name": a.get("name"), "state": a.get("state")} for a in artifacts]
        click.echo(json.dumps(rows, indent=1))
        return
    if names_only:
        for a in artifacts:
            if a.get("name") is not None:
                click.echo(a["name"])
        return

    if not artifacts:
        click.echo("No artifacts found.")
        return

    click.echo(f"{'TYPE':<20} {'STATE':<15} {'ID':<37} {'NAME'}")
    click.echo("-" * 100)
    for a in artifacts:
        click.echo(
            f"{a.get('artifact_type', '?'):<20} "
            f"{a.get('state', '?'):<15} "
            f"{a.get('artifact_id', '?'):<37} "
            f"{a.get('name', '')}"
        )


@artifact_group.command("update")
@click.argument("artifact_id")
@click.option("--property", "-p", "properties", multiple=True,
              metavar="KEY=VALUE", help="Set a property (repeatable)")
@click.option("--actor", default=resolve_cli_actor, show_default="SELDON_ACTOR, cc or human",
              help="Who acts (default: SELDON_ACTOR, else cc in a Claude Code session, else human; "
                   "seldon.config.resolve_cli_actor, SEL-142)")
@click.option("--authority", default="accepted", show_default=True,
              type=click.Choice(["proposed", "accepted"]))
def artifact_update(artifact_id: str, properties: tuple, actor: str, authority: str):
    """Update properties on an existing artifact (full UUID or 8+ char prefix)."""
    if not properties:
        click.echo("Error: no properties specified — use -p KEY=VALUE", err=True)
        raise SystemExit(1)

    config = load_project_config()
    project_dir = Path.cwd()
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]

    try:
        with driver.session(database=database) as session:
            resolved_id = _resolve_artifact_id(session, artifact_id)

        props = _parse_properties(properties)
        do_update_artifact(
            project_dir=project_dir,
            driver=driver,
            database=database,
            artifact_id=resolved_id,
            properties=props,
            actor=actor,
            authority=authority,
        )
        keys = ", ".join(props.keys())
        click.echo(f"Updated {resolved_id}: set {keys}")
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)
    finally:
        driver.close()


@artifact_group.command("adopt")
@click.argument("artifact_ids", nargs=-1, required=True)
@click.option("--reason", required=True, help="Why these nodes are out of the store's path (written on every line).")
@click.option("--project", "project", default=None, type=click.Path(file_okay=False, exists=True),
              help="The project whose store and graph to read and append to (default: the working directory).")
@click.option("--dry-run", is_flag=True, default=False, help="Print the lines it would append; append nothing.")
@click.option("--actor", default=resolve_cli_actor, show_default="SELDON_ACTOR, cc or human",
              help="Who acts (seldon.config.resolve_cli_actor, SEL-142)")
def artifact_adopt(artifact_ids: tuple, reason: str, project: str | None, dry_run: bool, actor: str):
    """Write the creating event of live nodes the store never created, with their ids (SEL-236, AD-040-R4).

    Appends one `artifact_created` per node (its id, type, live state and properties), then one `link_created` per
    live edge between it and another artifact, and projects nothing: the graph already holds them. Full ids only.
    Refused whole, with nothing appended, for an id not in the live graph, a node the store already creates, or an
    edge whose other end has no creating event (adopt both in one call). A node adopted before is reported and skipped,
    so a second run appends nothing. See `seldon/core/adopt_node.py`."""
    from seldon.core.adopt_node import AdoptError, adopt
    project_dir = Path(project).resolve() if project else Path.cwd()
    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    try:
        out = adopt(project_dir, driver, config["neo4j"]["database"], list(artifact_ids), actor=actor,
                    reason=reason, dry_run=dry_run)
    except AdoptError as e:
        click.echo(f"Error: {e}; nothing was appended", err=True)
        raise SystemExit(1)
    finally:
        driver.close()
    for r in out["refusals"]:
        click.echo(f"refused {r['id']}: {r['why']}", err=True)
    if out["refusals"]:
        click.echo(f"Error: {len(out['refusals'])} refusal(s); nothing was appended", err=True)
        raise SystemExit(1)
    for aid in out["already"]:
        click.echo(f"already adopted {aid}: nothing appended for it")
    for aid, labels in out["extra_labels"].items():
        click.echo(f"note {aid}: live labels {labels} are not written by replay (it makes :Artifact:<type>)")
    if dry_run:
        for e in out["append"]:
            click.echo(json.dumps(e, sort_keys=True))
    verb = "appended" if out["written"] else "would append" if dry_run else "appended"
    creations = sum(1 for e in out["append"] if e["event_type"] == "artifact_created")
    click.echo(f"{verb} {len(out['append'])} line(s) to {project_dir.name}'s store: {creations} artifact_created, "
               f"{len(out['append']) - creations} link_created; adopted {len(out['adopted'])}, already "
               f"{len(out['already'])}")


@artifact_group.command("show")
@click.argument("artifact_id")
def artifact_show(artifact_id: str):
    """Show all properties and relationships for an artifact."""
    config = load_project_config()
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]

    try:
        with driver.session(database=database) as session:
            resolved_id = _resolve_artifact_id(session, artifact_id)

            records = session.run(
                "MATCH (a:Artifact {artifact_id: $id}) RETURN a", id=resolved_id
            ).data()
            if not records:
                click.echo(f"Error: artifact '{resolved_id}' not found", err=True)
                raise SystemExit(1)
            props = dict(records[0]["a"])

            out_rels = session.run(
                "MATCH (a:Artifact {artifact_id: $id})-[r]->(b:Artifact) "
                "RETURN type(r) AS rel, b.artifact_id AS target_id, "
                "b.artifact_type AS target_type, b.name AS target_name "
                "ORDER BY type(r), b.artifact_id",
                id=resolved_id,
            ).data()

            in_rels = session.run(
                "MATCH (b:Artifact)-[r]->(a:Artifact {artifact_id: $id}) "
                "RETURN type(r) AS rel, b.artifact_id AS source_id, "
                "b.artifact_type AS source_type, b.name AS source_name "
                "ORDER BY type(r), b.artifact_id",
                id=resolved_id,
            ).data()
    finally:
        driver.close()

    # Print properties sorted alphabetically
    click.echo(f"artifact_id: {resolved_id}")
    for key in sorted(props.keys()):
        if key == "artifact_id":
            continue
        click.echo(f"{key}: {props[key]}")

    # Print relationships
    if out_rels or in_rels:
        click.echo("")
        click.echo("Relationships:")
        for r in out_rels:
            target = r.get("target_name") or r.get("target_id", "?")
            click.echo(f"  -[{r['rel']}]-> {target} ({r.get('target_type', '?')})")
        for r in in_rels:
            source = r.get("source_name") or r.get("source_id", "?")
            click.echo(f"  <-[{r['rel']}]- {source} ({r.get('source_type', '?')})")
