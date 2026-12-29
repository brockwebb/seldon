"""`seldon decision` — the decision register's one write path (AD-033-R2), CLI form.

    seldon decision propose   --from record.yaml --decided-by <who> [--date D] [--receipt R ...]
    seldon decision accept    --from record.yaml ...       (a new record, accepted when registered)
    seldon decision accept    <id> --reason <why> ...      (a proposed record accepted)
    seldon decision reject    <id> --reason <why> ...
    seldon decision deprecate <id> --reason <why> ...
    seldon decision supersede --from record.yaml ...       (a new record naming `supersedes`)
    seldon decision supersede <id> --by <id> --reason <why> ...
    seldon decision amend     <id> --reason <why> [--clause C --text T [--by <id>]] [--changes changes.yaml]
    seldon decision lesson    --statement S --applies-to K ... --source F --lines A-B --reason R --decided-by <who>
                                                           (a lesson, AD-036-R54; SEL-223R)
    seldon decision show      <id>
    seldon decision list      [--status S] [--repo R]
    seldon decision next      <prefix>                     (the next unused id, `R-` or `AD-034-R`; SEL-359)
    seldon decision check
    seldon decision project   (replay the register into `Decision` nodes; render REGISTER.md)

The MCP tools (`seldon_decision_*`) call :func:`run_write` and :func:`run_read` below, so the two
surfaces cannot drift: a refusal on one is the same refusal on the other.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import click
import yaml

from seldon.config import get_current_session, get_neo4j_driver, load_project_config
from seldon.core import decisions as dr


def _domain_config(config: dict):
    from seldon.domain.loader import load_domain_config

    name = config["project"].get("domain", "research")
    return load_domain_config(Path(__file__).parent.parent / "domain" / f"{name}.yaml")


def run_write(project_dir: Path, action: str, *, qid: Optional[str] = None,
              record: Optional[dict] = None, decided_by: str, date: Optional[str] = None,
              reason: Optional[str] = None, receipts: Optional[list[str]] = None,
              operator_stated: bool = False, superseded_by: Optional[str] = None,
              amendment: Optional[dict] = None, changes: Optional[dict] = None,
              render: bool = True) -> list[Path]:
    """Every write, CLI or MCP. Raises :class:`seldon.core.decisions.RegisterError` on refusal.

    After a write the repository's REGISTER.md is rendered again, so the rendered view never lags
    the files (the projection into the graph is `seldon decision project`, or `verify --fix`).
    """
    config = load_project_config(project_dir)
    u = dr.universe(project_dir, config)
    date = date or dr.today()
    common = dict(date=date, decided_by=decided_by, operator_stated=operator_stated,
                  receipts=receipts, reason=reason)
    if action in ("propose", "accept", "supersede") and record is not None:
        written = dr.create(u, action, record, **common)
    elif action in ("accept", "reject", "deprecate", "supersede"):
        if not qid:
            raise dr.RegisterError(f"{action} names the record it acts on")
        if not reason:
            raise dr.RegisterError(f"{action} of an existing record states its reason")
        written = dr.transition(u, action, qid, superseded_by=superseded_by, **common)
    elif action == "amend":
        if not qid or not reason:
            raise dr.RegisterError("amend names the record and states its reason")
        written = dr.amend(u, qid, amendment=amendment, changes=changes, **common)
    elif action == "propose":
        raise dr.RegisterError("propose takes the record (--from FILE)")
    else:
        raise dr.RegisterError(f"unknown action {action!r}")
    if render and u.register(u.s.repository).exists():
        dr.write_rendered(dr.universe(project_dir, config))
    return written


def run_read(project_dir: Path, action: str, *, qid: Optional[str] = None,
             status: Optional[str] = None, repo: Optional[str] = None) -> str:
    config = load_project_config(project_dir)
    if action == "check":
        findings = dr.check(project_dir, config)
        return ("register: clean" if not findings else
                f"{len(findings)} finding(s):\n  " + "\n  ".join(findings))
    u = dr.universe(project_dir, config)
    if action == "show":
        return dr.show(u, qid)
    if action == "list":
        recs = dr.list_records(u, [repo] if repo else None, status)
        lines = [f"{len(recs)} record(s)"]
        for r in recs:
            st = " ".join(str(dr._statement_of(r)).split())
            lines.append(f"  {r.id:32s} {r.status:10s} {st[:110]}")
        return "\n".join(lines)
    raise dr.RegisterError(f"unknown read {action!r}")


def _load_record(path: Optional[str]) -> Optional[dict]:
    if not path:
        return None
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise click.UsageError(f"{path} is not a YAML mapping of record fields")
    return data


def _common(fn):
    fn = click.option("--decided-by", required=True,
                      help="operator, desktop, cc:<task id>, or inherited:<repository> (AD-033-R3).")(fn)
    fn = click.option("--date", default=None, help="YYYY-MM-DD; default today.")(fn)
    fn = click.option("--reason", default=None, help="Why: finding ids, quotes, grounding.")(fn)
    fn = click.option("--receipt", "receipts", multiple=True,
                      help="Evidence for the decision or the event (repeatable).")(fn)
    fn = click.option("--operator-stated", is_flag=True, default=False,
                      help="The operator stated it in his own words; requires --receipt.")(fn)
    return fn


def _emit(written: list[Path], project_dir: Path) -> None:
    for p in written:
        try:
            click.echo(f"wrote {p.relative_to(project_dir)}")
        except ValueError:
            click.echo(f"wrote {p}")


def _fail(exc: Exception) -> None:
    click.echo(f"REFUSED: {exc}", err=True)
    raise SystemExit(1)


@click.group("decision")
def decision_group():
    """The decision register (AD-033): one write path, status derived, never edited."""


_HELP = {
    "propose": "Register a new record as proposed (it waits on a named measurement).",
    "accept": "Register a new record accepted (--from), or accept a proposed one (QID).",
    "supersede": "Register a record that supersedes others (--from), or declare QID superseded "
                 "--by an accepted record.",
    "reject": "Reject a proposed record.",
    "deprecate": "Withdraw an active record with nothing replacing it.",
}


def _create_or_transition(action: str):
    @decision_group.command(action, help=_HELP[action])
    @click.argument("qid", required=False)
    @click.option("--from", "from_file", default=None, help="YAML of the new record's fields.")
    @click.option("--by", "superseded_by", default=None, help="supersede: the record that supersedes QID.")
    @_common
    def cmd(qid, from_file, superseded_by, decided_by, date, reason, receipts, operator_stated):
        project_dir = Path.cwd()
        try:
            written = run_write(project_dir, action, qid=qid, record=_load_record(from_file),
                                decided_by=decided_by, date=date, reason=reason,
                                receipts=list(receipts), operator_stated=operator_stated,
                                superseded_by=superseded_by)
        except dr.RegisterError as exc:
            _fail(exc)
        _emit(written, project_dir)
    return cmd


for _a in ("propose", "accept", "supersede"):
    _create_or_transition(_a)


def _transition_only(action: str):
    @decision_group.command(action, help=_HELP[action])
    @click.argument("qid")
    @_common
    def cmd(qid, decided_by, date, reason, receipts, operator_stated):
        project_dir = Path.cwd()
        try:
            written = run_write(project_dir, action, qid=qid, decided_by=decided_by, date=date,
                                reason=reason, receipts=list(receipts),
                                operator_stated=operator_stated)
        except dr.RegisterError as exc:
            _fail(exc)
        _emit(written, project_dir)
    return cmd


for _a in ("reject", "deprecate"):
    _transition_only(_a)


def run_operator_catch(project_dir: Path, task: str, catch_class: str, text: str, *,
                       date: Optional[str] = None, receipts: Optional[list[str]] = None) -> list[Path]:
    """RECALL-001 Part C, CLI and MCP: record what the operator saw that the system did not, bound to the task.

    The record is `kind: catch`, `decided_by: operator`, accepted when written; it binds no task (`bind` skips it),
    it is listed by recall, and `seldon qc chart` counts it per class. `operator_stated` is set only with a receipt.

    Raises:
        seldon.core.decisions.RegisterError: The task does not resolve, or the register refuses the record.
    """
    from seldon.core import recall as RC

    config = load_project_config(project_dir)
    try:
        record = RC.operator_catch_record(project_dir, config, task, catch_class, text)
    except RC.RecallError as exc:
        raise dr.RegisterError(str(exc)) from exc
    return run_write(project_dir, "accept", record=record, decided_by="operator", date=date,
                     reason=f"operator catch in task {record['task'][:8]} (RECALL-001 Part C)",
                     receipts=receipts, operator_stated=bool(receipts))


@decision_group.command("operator-catch")
@click.argument("task")
@click.option("--class", "catch_class", required=True,
              help="The error class he caught, one lowercase identifier (e.g. numerical_instability).")
@click.option("--text", required=True, help="What he saw, in a stand-alone sentence.")
@click.option("--date", default=None, help="YYYY-MM-DD; default today.")
@click.option("--receipt", "receipts", multiple=True, help="Where he said it (sets operator_stated).")
def operator_catch_cmd(task, catch_class, text, date, receipts):
    """Record an operator catch: what he saw that the system did not, in TASK (its file, stem or id).

    RECALL-001 Part C. `seldon qc chart` reports catches per week by class: the measured boundary of L4.
    """
    project_dir = Path.cwd()
    try:
        written = run_operator_catch(project_dir, task, catch_class, text, date=date, receipts=list(receipts))
    except dr.RegisterError as exc:
        _fail(exc)
    _emit(written, project_dir)


def run_lesson(project_dir: Path, statement: str, applies_to: list[str], source: str, lines: tuple[int, int], *,
               decided_by: str, reason: str, date: Optional[str] = None,
               receipts: Optional[list[str]] = None, operator_stated: bool = False) -> list[Path]:
    """SEL-223R (AD-036-R54): record a lesson, `kind: lesson`, accepted, through the register's one write path.

    It binds no task (`bind` skips it). Which lessons reach a session, and when, is factory's context manager's
    (AD-036 ADDENDUM 31, factory DN-029), not seldon's. It is retired only by `seldon decision supersede` or
    `seldon decision deprecate`, with a reason, and stays in the record.

    Raises:
        seldon.core.decisions.RegisterError: A malformed lesson, or the register refuses the record.
    """
    if not (reason or "").strip():
        raise dr.RegisterError("a lesson states its reason (--reason): what was seen, and where")
    config = load_project_config(project_dir)
    record = dr.lesson_record(project_dir, config, statement, applies_to, source, lines)
    return run_write(project_dir, "accept", record=record, decided_by=decided_by, date=date, reason=reason,
                     receipts=receipts, operator_stated=operator_stated)


def _span(text: str) -> tuple[int, int]:
    a, sep, b = (text or "").partition("-")
    try:
        first = int(a)
        return first, int(b) if sep else first
    except ValueError as exc:
        raise click.BadParameter(f"{text!r} is not a line or a span (`12` or `12-14`)") from exc


@decision_group.command("lesson")
@click.option("--statement", required=True, help="What was learned, as a stand-alone fact with its workaround.")
@click.option("--applies-to", "applies_to", multiple=True,
              help="A key, repeatable: `session`, `path:<repository path>`, `command:<name>` or `error:<text>`.")
@click.option("--source", required=True, help="The repository file the lesson rests on.")
@click.option("--lines", "lines", required=True, help="The source's lines it rests on, `12` or `12-14`; quoted.")
@_common
def lesson_cmd(statement, applies_to, source, lines, decided_by, date, reason, receipts, operator_stated):
    """Record a lesson (AD-036-R54): a fact a later session needs, keyed to what it applies to.

    Factory's context manager selects and pushes the active ones (AD-036 ADDENDUM 31). Retire one with `supersede` or
    `deprecate`.
    """
    project_dir = Path.cwd()
    try:
        written = run_lesson(project_dir, statement, list(applies_to), source, _span(lines), decided_by=decided_by,
                             reason=reason, date=date, receipts=list(receipts), operator_stated=operator_stated)
    except dr.RegisterError as exc:
        _fail(exc)
    _emit(written, project_dir)


@decision_group.command("amend")
@click.argument("qid")
@click.option("--clause", default=None, help="Which part of the record the amendment changes.")
@click.option("--text", default=None, help="The amendment, in words.")
@click.option("--by", "by", default=None, help="The record that makes the amendment, if one does.")
@click.option("--changes", "changes_file", default=None,
              help=f"YAML mapping of field changes; amendable: {', '.join(dr.AMENDABLE)}; and "
                   f"`source: {{sha256: <hex>}}`, only to the file's current digest.")
@_common
def amend_cmd(qid, clause, text, by, changes_file, decided_by, date, reason, receipts, operator_stated):
    """Amend an active record's clause, change its amendable fields, or both."""
    project_dir = Path.cwd()
    amendment = {"clause": clause, "text": text, "by": by} if (clause or text) else None
    changes = _load_record(changes_file)
    try:
        written = run_write(project_dir, "amend", qid=qid, decided_by=decided_by, date=date,
                            reason=reason, receipts=list(receipts), operator_stated=operator_stated,
                            amendment=amendment, changes=changes)
    except dr.RegisterError as exc:
        _fail(exc)
    _emit(written, project_dir)


@decision_group.command("show")
@click.argument("qid")
def show_cmd(qid):
    """Print one record as its events say it stands now."""
    try:
        click.echo(run_read(Path.cwd(), "show", qid=qid))
    except dr.RegisterError as exc:
        _fail(exc)


@decision_group.command("list")
@click.option("--status", default=None, type=click.Choice(sorted(dr.SCHEMA.enums["DecisionStatus"])))
@click.option("--repo", default=None, help="One repository; default this one and its imports.")
def list_cmd(status, repo):
    """List records (this repository and its imports)."""
    try:
        click.echo(run_read(Path.cwd(), "list", status=status, repo=repo))
    except dr.RegisterError as exc:
        _fail(exc)


@decision_group.command("next")
@click.argument("prefix")
def next_cmd(prefix):
    """Print the next unused id under PREFIX (`R-`, `AD-034-R`), read from the register and the design notes of every
    open checkout of this repository.

    AD-033-R17. It reserves nothing: the id is taken when its record is written, and `propose`, `accept` and
    `supersede` refuse an id another open checkout took meanwhile, naming the next free one.
    """
    project_dir = Path.cwd()
    try:
        click.echo(dr.next_id(dr.universe(project_dir, load_project_config(project_dir)), prefix))
    except dr.RegisterError as exc:
        _fail(exc)


@decision_group.command("check")
@click.option("--probe", "with_probe", is_flag=True, default=False,
              help="Also re-run the conflicts probe on the register (AD-033-R9): open contradictions, "
                   "silent supersessions among active records.")
def check_cmd(with_probe):
    """The register checks `seldon verify` fails on (and, with --probe, the conflicts probe)."""
    out = run_read(Path.cwd(), "check")
    click.echo(out)
    failed = out != "register: clean"
    if with_probe:
        text, clean = run_probe(Path.cwd())
        click.echo(text)
        failed = failed or not clean
    if failed:
        raise SystemExit(1)


def run_probe(project_dir: Path) -> tuple[str, bool]:
    """The conflicts probe on the register, rendered; `(text, clean)`."""
    config = load_project_config(project_dir)
    u = dr.universe(project_dir, config)
    if not u.s.probe_findings:
        raise dr.RegisterError("seldon.yaml decisions.probe.findings names no conflicts file")
    rep = dr.conflicts_probe(u, u.s.probe_findings, u.s.probe_exclusions)
    lines = [f"conflicts probe: {rep.findings_total} findings, {len(rep.resolved)} resolved; "
             f"{rep.active_records} active records; open contradictions {len(rep.open_contradictions)}; "
             f"open silent supersessions {len(rep.open_silent_supersessions) + len(rep.unrecorded_pairs)}; "
             f"reviewed exclusions {len(rep.excluded_pairs)}"]
    lines += [f"  OPEN {x}" for x in rep.open_contradictions + rep.open_silent_supersessions]
    lines += [f"  UNRECORDED {x['record']} {x['verb']} {x['cites']}: {x['sentence']}" for x in rep.unrecorded_pairs]
    return "\n".join(lines), rep.clean


@decision_group.command("number")
def number_cmd():
    """Number the register's pending records (written on a branch) and render REGISTER.md (LOOP-001 Part B).

    The dispatcher does this at every merge, on the primary checkout under the pass lease; run it by hand only to
    retry a numbering the merge step recorded as failed, or after merging a branch outside the dispatcher. Refused in
    a linked worktree. Writes files; commit them."""
    project_dir = Path.cwd()
    try:
        out = dr.number_register(project_dir, load_project_config(project_dir))
    except dr.RegisterError as exc:
        _fail(exc)
    for r in out["numbered"]:
        click.echo(f"numbered {r['id']} {r['event']} -> seq {r['seq']} ({r['provisional_id'][:16]})")
    for r in out["already"]:
        click.echo(f"already numbered {r['id']} {r['event']} at seq {r['seq']}; pending file removed")
    if not out["numbered"] and not out["already"]:
        click.echo("nothing pending")
    elif out["rendered"]:
        click.echo(f"rendered {out['rendered']}")


@decision_group.command("project")
def project_cmd():
    """Replay the register (own and imported) into `Decision` nodes; render REGISTER.md."""
    project_dir = Path.cwd()
    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    try:
        rep = dr.project(project_dir=project_dir, config=config, driver=driver,
                         database=config["neo4j"]["database"], domain_config=_domain_config(config),
                         session_id=get_current_session(project_dir))
    except dr.RegisterError as exc:
        _fail(exc)
    finally:
        driver.close()
    click.echo(f"projection: {rep.created} created, {rep.updated} updated, {rep.unchanged} unchanged, "
               f"{rep.transitions} status transition(s); edges {rep.edges_created or 0}; "
               f"skipped (endpoint outside this graph) {rep.edges_skipped or 0}; "
               f"positional rulings demoted {rep.rulings_demoted}")
    click.echo(f"by status: {rep.by_status}")
    if rep.pending:
        click.echo(f"{rep.pending} pending record(s) not projected: the merge numbers them, then they are (SEL-052)")
    if rep.rendered:
        click.echo(f"rendered {rep.rendered}")
