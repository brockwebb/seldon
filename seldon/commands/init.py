from __future__ import annotations

import os
import shlex
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import click
import yaml

from seldon.config import get_neo4j_driver, slugify
from seldon.core import tracked_dirs
from seldon.core.graph import create_indexes
from seldon.core.handoff import (
    DEFAULT_REQUIRE_DESIGN_NOTE,
    DEFAULT_SESSION_WINDOW_HOURS,
)
from seldon.paths import (
    DEFAULT_VOCABULARIES,
    ONTOLOGY_PATH_ENV,
    ontology_source_candidates,
    resolve_ontology_source,
)
from seldon.templates import loader as template_loader


DEFAULT_TEMPLATE = "blank"

#: Inheritance mode written into a new project's shared_ontology block. Projects
#: hold read-only replicas; all writes go to the master (AD-017).
SHARED_ONTOLOGY_INHERITANCE = "read-only"


def _apply_template(
    driver, database: str, project_dir: Path, template: Dict[str, Any]
) -> int:
    """Seed the graph with the template's bootstrap tasks. Returns count seeded."""
    from seldon.domain.loader import load_domain_config
    from seldon.core.artifacts import commit_writes, plan_artifact

    domain_yaml = Path(__file__).parent.parent / "domain" / "research.yaml"
    domain_config = load_domain_config(domain_yaml)

    tasks = template.get("bootstrap_tasks", [])
    writes = []
    for task in tasks:
        props = {"description": task["description"]}
        if task.get("name"):
            props["name"] = task["name"]
        _, write = plan_artifact(
            project_dir=project_dir,
            domain_config=domain_config,
            artifact_type="ResearchTask",
            properties=props,
            actor="seldon",
            authority="accepted",
        )
        writes.append(write)
    # One ledger write (SEL-397): the log holds every bootstrap task or none, so a step cut off here and run again
    # neither seeds a task twice nor loses one.
    if writes:
        commit_writes(project_dir, driver, database, writes)
    return len(tasks)


#: Bolt endpoint used when NEO4J_URI is unset. `seldon init` previously hardcoded
#: this string in two places and ignored NEO4J_URI entirely, so it could neither
#: target a non-default server nor be pointed away from one in a test. Matches the
#: resolution already used by seldon/commands/ontology.py.
DEFAULT_NEO4J_URI = "bolt://localhost:7687"


def _resolve_neo4j_uri() -> str:
    """Return the Bolt URI for this invocation.

    Returns:
        ``$NEO4J_URI`` when set and non-empty, otherwise DEFAULT_NEO4J_URI.
    """
    return os.getenv("NEO4J_URI") or DEFAULT_NEO4J_URI


def _database_has_artifacts(driver, database: str) -> bool:
    """Return True if the database contains any Artifact nodes."""
    with driver.session(database=database) as session:
        record = session.run(
            "MATCH (n:Artifact) RETURN count(n) AS n LIMIT 1"
        ).single()
    return bool(record and record["n"] > 0)


def _database_is_set_up(driver, database: str) -> bool:
    """True when `database` is in use: it holds the sync point the database step writes last, or any artifact.

    False means it does not exist or holds neither. A graph that cannot be read raises, so "unreachable" is never taken
    for "never set up" (SEL-397).
    """
    from neo4j.exceptions import Neo4jError
    from seldon.commands.ontology import _is_missing_database_error

    try:
        with driver.session(database=database) as session:
            return bool(session.run(
                "RETURN EXISTS { MATCH (:_SeldonMeta {key: 'sync_point'}) } OR EXISTS { MATCH (:Artifact) } AS used"
            ).single()["used"])
    except Neo4jError as exc:
        if _is_missing_database_error(exc):
            return False
        raise


@dataclass(frozen=True)
class GraphAndLog:
    """The artifacts of a project's graph beside those of its event log (SEL-402). The graph is a projection of the
    log (AD-001), so the log says whose graph it is and whether it is whole."""
    shared: int     # in both
    foreign: int    # in the graph, and never in this log
    missing: int    # in the log, and not in the graph
    logged: int     # in the log
    in_use: bool    # the log has ever held one, withdrawn or not: it is not seeded again

    @property
    def is_anothers(self) -> bool:
        """The graph holds artifacts and this project's log holds none of them."""
        return bool(self.foreign and not self.shared)

    def short_of_the_log(self, database: str) -> str | None:
        """What to say of a graph that lacks artifacts the log holds, or None. `seldon rebuild` empties the graph
        before it replays the log, so it is not named where that would delete artifacts the log cannot give back."""
        if not self.missing:
            return None
        said = f"Neo4j database '{database}' lacks {self.missing} of the {self.logged} artifacts the event log holds."
        if self.foreign:
            return (f"{said} It also holds {self.foreign} that are not in this project's log, so do not make it again "
                    f"from the log: that would delete them.")
        return f"{said} Run `seldon rebuild` to put them in the graph."


def _compare_with_log(driver, database: str, project_dir: Path) -> GraphAndLog:
    """Compare the graph's artifacts with the log's. Reads only.

    Inherited types (`OntologyTerm`) are left out: they come from the shared ontology and no project's log holds them.
    """
    from seldon.core.events import read_events
    from seldon.core.replay_check import INHERITED_ARTIFACT_TYPES
    from seldon.core.sync import withdrawn_ids

    # The graph first: a writer appends to the log before it projects, so nothing read here is missing from the log.
    with driver.session(database=database) as session:
        graph = [r["id"] for r in session.run(
            "MATCH (n:Artifact) WHERE none(l IN labels(n) WHERE l IN $inherited) RETURN n.artifact_id AS id",
            inherited=sorted(INHERITED_ARTIFACT_TYPES))]
    events = read_events(project_dir)
    withdrawn = withdrawn_ids(events)
    created = [e for e in events if e["event_type"] == "artifact_created"]
    ever = {e["payload"]["artifact_id"] for e in created}
    # A withdrawn line (AD-040-R4) is one a rebuild skips, so the graph does not lack its artifact.
    logged = {e["payload"]["artifact_id"] for e in created if e.get("event_id") not in withdrawn}
    shared = sum(1 for i in graph if i in ever)
    return GraphAndLog(shared, len(graph) - shared, len(logged - set(graph)), len(logged), bool(ever))


class DatabaseNotEmpty(Exception):
    """A new project's database already holds artifacts, and `--force` was not given."""


def _not_empty(database: str, force_option: str = "--force") -> str:
    """The refusal of a graph in use (AD-026), the same for a first init and a later one."""
    return (f"Neo4j database '{database}' already contains artifacts.\n"
            f"  This usually means another project is using the same database name,\n"
            f"  or a prior init left state behind. To proceed anyway, rerun with {force_option}.\n"
            f"  To start fresh, drop the database manually and re-run init.")


#: What `finish_database` found and did.
DATABASE_DONE, DATABASE_PRESENT, DATABASE_FAILED = "done", "present", "failed"
DATABASE_ANOTHERS = "another's"


@dataclass(frozen=True)
class DatabaseStep:
    """The database step's outcome: `done` (it ran), `present` (this project's database was set up before, nothing was
    done; `detail` says so, or what the graph lacks), `another's` (it holds artifacts and none of them is in this
    project's log, nothing was done) or `failed` (`detail` says why)."""
    status: str
    detail: str
    ontology: str | None = None


def _set_up_database(
    project_dir: Path, config: Dict[str, Any], template: Dict[str, Any], force: bool = False,
) -> DatabaseStep:
    """Create the project's database, its indexes and the template's tasks, and write the sync point.

    Safe to run again after any failure: each write but the seeding is idempotent, the seeding is one ledger write made
    only when the event log holds no artifact, and the sync point, which says the step is complete, comes last.

    Raises:
        DatabaseNotEmpty: the database holds artifacts and `force` is not set.
        Exception: whatever the driver or the event log raised; the step is then not complete.
    """
    database = config["neo4j"]["database"]
    # With no password set, the first use below raises, naming the variables to set (SEL-383).
    driver = get_neo4j_driver(config)
    try:
        with driver.session(database="system") as session:
            session.run(f"CREATE DATABASE `{database}` IF NOT EXISTS WAIT")

        # Emptiness guard: refuse to attach to a database that already has
        # artifacts, unless --force is given. Protects against slug collisions
        # across directories silently sharing a graph.
        if _database_has_artifacts(driver, database) and not force:
            raise DatabaseNotEmpty(database)

        with driver.session(database=database) as session:
            create_indexes(session)

        found = _compare_with_log(driver, database, project_dir)
        seeded = 0 if found.in_use else _apply_template(driver, database, project_dir, template)

        with driver.session(database=database) as session:
            session.run(
                "MERGE (m:_SeldonMeta {key: 'sync_point'}) "
                "ON CREATE SET m.last_event_id = null, m.created_at = $now",
                now=datetime.now(timezone.utc).isoformat(),
            )

        ontology = None
        if "shared_ontology" in config:
            try:
                from seldon.commands.ontology import _do_sync
                result = _do_sync(driver, database, project_dir, config)
                ontology = f"Shared ontology synced (epoch {result['epoch']}, {result['terms']} terms)."
            except Exception as e:
                ontology = f"Warning: ontology sync failed (master may not be populated): {e}"
    finally:
        driver.close()

    if found.in_use:
        detail = (f"Neo4j database '{database}' ready; no task was seeded, because the event log already holds "
                  f"artifacts.")
        short = found.short_of_the_log(database)
        if short:
            detail += f" {short}"
    else:
        detail = (f"Neo4j database '{database}' ready (template '{template['name']}', {seeded} bootstrap task"
                  f"{'s' if seeded != 1 else ''} seeded).")
    return DatabaseStep(DATABASE_DONE, detail, ontology)


def _already_there(
    project_dir: Path, config: Dict[str, Any], force: bool, force_option: str = "--force",
) -> DatabaseStep | None:
    """The outcome when the database step is not to be run, or None when it is: the database was never set up, or it is
    another project's and `force` is given. Reads only."""
    database = config["neo4j"]["database"]
    driver = get_neo4j_driver(config)
    try:
        if not _database_is_set_up(driver, database):
            return None
        found = _compare_with_log(driver, database, project_dir)
    finally:
        driver.close()
    if found.is_anothers:
        return None if force else DatabaseStep(DATABASE_ANOTHERS, _not_empty(database, force_option))
    return DatabaseStep(DATABASE_PRESENT, found.short_of_the_log(database)
                        or f"Neo4j database '{database}' was set up before.")


def finish_database(project_dir: Path, force: bool = False, force_option: str = "--force") -> DatabaseStep:
    """Run the database step alone for a project whose `seldon.yaml` is there and whose database was never set up
    (SEL-397), with the address, the database and the template `seldon.yaml` holds.

    A database that was set up is left as it is, with `force` too. So is another project's, known by comparing the
    graph with this project's log (SEL-402), unless `force` is given. One that cannot be read is `failed`, and nothing
    is written. `force_option` is the caller's own name for `force`, for the refusal to give.
    """
    from seldon.config import load_project_config

    try:
        config = load_project_config(project_dir)
        neo4j = config.get("neo4j") if isinstance(config, dict) else None
        if not (isinstance(neo4j, dict) and neo4j.get("uri") and neo4j.get("database")):
            return DatabaseStep(DATABASE_FAILED, "seldon.yaml names no neo4j.uri and neo4j.database")
        there = _already_there(project_dir, config, force, force_option)
        if there is not None:
            return there
        template = template_loader.load_template(
            (config.get("project") or {}).get("template") or DEFAULT_TEMPLATE)
        try:
            return _set_up_database(project_dir, config, template, force)
        except DatabaseNotEmpty:    # another process wrote to it after it was read: say whose it is now
            return _already_there(project_dir, config, force, force_option) or DatabaseStep(
                DATABASE_FAILED, f"Neo4j database '{neo4j['database']}' is being changed by another process")
    except Exception as e:
        return DatabaseStep(DATABASE_FAILED, f"{e}")


def _print_templates() -> None:
    click.echo("Available project templates:")
    for name in template_loader.list_templates():
        try:
            tpl = template_loader.load_template(name)
            desc = tpl.get("description", "").strip()
        except template_loader.TemplateValidationError as e:
            desc = f"(invalid: {e})"
        click.echo(f"  {name:<12}  {desc}")


@click.command("init")
@click.argument("project_name", required=False)
@click.option(
    "--template",
    "template_name",
    default=DEFAULT_TEMPLATE,
    show_default=True,
    help="Project template to apply at init (see --list-templates).",
)
@click.option(
    "--list-templates",
    "list_templates",
    is_flag=True,
    help="List available templates and exit.",
)
@click.option(
    "--force",
    is_flag=True,
    help="Proceed even if the target Neo4j database already contains artifacts.",
)
def init_command(
    project_name: str | None,
    template_name: str,
    list_templates: bool,
    force: bool,
):
    """Initialize a new Seldon project in the current directory.

    Run again in a project whose database was never set up (no password was set, or Neo4j was down), it runs the
    database step alone, with the address, database and template seldon.yaml holds. A database that holds another
    project's artifacts is refused, unless --force is given."""
    if list_templates:
        _print_templates()
        return

    if not project_name:
        click.echo(
            "Error: project_name is required. "
            "Use `seldon init <name>` or `seldon init --list-templates` to see options.",
            err=True,
        )
        raise SystemExit(2)

    # Validate template BEFORE any filesystem or Neo4j side effects.
    try:
        template = template_loader.load_template(template_name)
    except (
        template_loader.TemplateNotFoundError,
        template_loader.TemplateValidationError,
    ) as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)

    initialize_project(Path.cwd(), project_name, template_name, template, force)


def initialize_project(
    project_dir: Path,
    project_name: str,
    template_name: str,
    template: Dict[str, Any],
    force: bool = False,
    database: str | None = None,
) -> DatabaseStep:
    """Write seldon.yaml, the event log, `.seldon/`, `.env` and the .gitignore stanza in
    `project_dir`, then create and seed its Neo4j database. The body of `seldon init`, callable so
    `seldon project new` (SEL-019) composes it rather than re-implementing it.

    Args:
        database: the Neo4j database name; `seldon-<slug>` when None (the name `seldon init`
            has always written).

    Returns:
        The database step's outcome. When it is `failed` the files are written, the warning names the command to run
        again, and the caller decides what that means (`seldon init` ends with exit 0).

    With seldon.yaml already present, only the database step can be left to do: `finish_database` does it when the
    database was never set up, or is another project's and `force` is given. The other arguments are not used.

    Raises:
        SystemExit: seldon.yaml already present and its database set up, or not readable; no ontology tree; or, without
            `force`, a first init's database that is not empty or a later one's that is another project's. Each is
            reported first.
    """
    from dotenv import load_dotenv

    project_dir = Path(project_dir)
    config_path = project_dir / "seldon.yaml"
    if config_path.exists():
        step = finish_database(project_dir, force)
        if step.status == DATABASE_PRESENT:
            click.echo("seldon.yaml already exists. Aborting.")
            click.echo(f"  {step.detail}")
            raise SystemExit(1)
        if step.status == DATABASE_ANOTHERS:
            click.echo(f"Error: {step.detail}", err=True)
            raise SystemExit(1)
        if step.status == DATABASE_FAILED:
            click.echo(f"Error: seldon.yaml already exists, and its database could not be read or set up: "
                       f"{step.detail}", err=True)
            raise SystemExit(1)
        click.echo("seldon.yaml already exists; its database step was not done, so only that step was run.")
        click.echo(f"  {step.detail}")
        if step.ontology:
            click.echo(f"  {step.ontology}")
        return step

    load_dotenv(project_dir / ".env", override=False)
    slug = slugify(project_name)
    database = database or f"seldon-{slug}"
    events_path = "seldon_events.jsonl"
    # Resolved once: the same URI is written into seldon.yaml and connected to,
    # so a project can never be configured for one server and initialised against
    # another. Read after load_dotenv so a project-local .env can set it.
    neo4j_uri = _resolve_neo4j_uri()

    # 1. Create seldon.yaml
    #
    # The shared-ontology default is derived from the installed package location
    # (see seldon.paths). A missing ontology tree is reported and the
    # shared_ontology block is omitted, rather than written as a path that
    # cannot resolve — a config pointing at nothing degrades silently in every
    # downstream command that reads it.
    try:
        ontology_source_path = resolve_ontology_source()
    except (FileNotFoundError, NotADirectoryError) as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)

    config = {
        "project": {
            "name": project_name,
            "slug": slug,
            "domain": "research",
            "template": template_name,
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        },
        "neo4j": {
            "uri": neo4j_uri,
            "database": database,
        },
        "event_store": {
            "path": events_path,
        },
        # Written at init so `seldon handoff` reads its window and its AD-030-R9
        # gate from config rather than from a literal in the source.
        "handoff": {
            "session_window_hours": DEFAULT_SESSION_WINDOW_HOURS,
            "require_design_note": DEFAULT_REQUIRE_DESIGN_NOTE,
        },
    }
    if ontology_source_path is None:
        click.echo(
            "WARNING: no shared ontology tree found next to the installed seldon "
            f"package (looked in: {', '.join(str(c) for c in ontology_source_candidates())}).\n"
            "  seldon.yaml is being written WITHOUT a shared_ontology block.\n"
            f"  Set {ONTOLOGY_PATH_ENV}=/path/to/ontology and re-run `seldon init`, "
            "or add the block by hand, to enable `seldon ontology sync`.",
            err=True,
        )
    else:
        config["shared_ontology"] = {
            "source": str(ontology_source_path),
            "vocabularies": list(DEFAULT_VOCABULARIES),
            "inheritance": SHARED_ONTOLOGY_INHERITANCE,
        }
    with open(config_path, "w") as f:
        yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

    # 2. Create empty event log
    events_file = project_dir / events_path
    if not events_file.exists():
        events_file.touch()

    # 3. Create .seldon/ directory for session state
    seldon_dir = project_dir / ".seldon"
    seldon_dir.mkdir(exist_ok=True)

    # 4. Create .env template if not present
    env_file = project_dir / ".env"
    if not env_file.exists():
        env_file.write_text(
            "# Neo4j credentials\n"
            "# NEO4J_USERNAME=neo4j\n"
            "# NEO4J_PASSWORD=\n"
        )

    # 5. .gitignore: credentials out, records in (AD-039). The stanza tracks cc_tasks/ and
    #    handoffs/ and ignores only data blobs under them; existing lines are kept, and one that
    #    still ignores either directory is reported, not rewritten. `.seldon/` (step 3's session
    #    state) is ignored here too, or the first dispatcher pass dirties the tree (SEL-020).
    from seldon.core.project_new import SESSION_STATE_LINE
    gitignore_added = tracked_dirs.ensure_stanza(project_dir / ".gitignore",
                                                 extra_lines=(".env", SESSION_STATE_LINE))
    try:
        gitignore_findings = tracked_dirs.ignored(project_dir)
    except tracked_dirs.TrackedDirsError:
        # Not a git repository yet: the stanza is written for when it becomes one.
        gitignore_findings = []

    # 6. Connect to Neo4j and set up project database
    try:
        step = _set_up_database(project_dir, config, template, force)
        neo4j_status = step.detail
    except DatabaseNotEmpty:
        # Roll back the on-disk state we just wrote so the user can retry cleanly.
        try:
            config_path.unlink()
        except OSError:
            pass
        click.echo(f"Error: {_not_empty(database)}", err=True)
        raise SystemExit(1)
    except Exception as e:
        step = DatabaseStep(DATABASE_FAILED, f"{e}")
        neo4j_status = (f"Warning: Neo4j setup failed: {e}\n"
                        f"  The database was not set up. Once that is put right, run this again in {project_dir}: "
                        f"seldon init {shlex.quote(project_name)}{' --force' if force else ''}")

    click.echo(f"Initialized Seldon project: {project_name}")
    click.echo(f"  Slug:       {slug}")
    click.echo(f"  Template:   {template_name}")
    click.echo(f"  Database:   {database}")
    click.echo(f"  Events:     {events_path}")
    click.echo("  Config:     seldon.yaml")
    click.echo(f"  {neo4j_status}")
    if step.ontology:
        click.echo(f"  {step.ontology}")
    written = [ln for ln in gitignore_added if not ln.startswith("#")]
    if written:
        click.echo(f"  .gitignore: added {', '.join(written)} "
                   "(.env ignored; cc_tasks/ and handoffs/ tracked, AD-039)")
    else:
        click.echo("  .gitignore: already ignores .env and carries the AD-039 stanza")
    for f in gitignore_findings:
        click.echo(f"  WARNING: {tracked_dirs.describe(f)}", err=True)
    # SEL-096 (AD-040-R3): the fetch refspec for the store's ref, `refs/seldon/*`, on a repository with a remote.
    from seldon.core.project_new import refspec_step
    ref_step = refspec_step(project_dir)
    click.echo(f"  Store ref:  {ref_step.detail}", err=ref_step.status == "refused")
    # AD-033-R13 (SEL-033): init writes no register (its template has none), and says so. `seldon project new`
    # declares one after this step.
    from seldon.core import decisions as dr
    if dr.register_notice(config) is not None:
        click.echo(f"  WARNING: {dr.NO_REGISTER_NOTICE}; {dr.NO_REGISTER_REMEDY}", err=True)
    return step
