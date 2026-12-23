"""`seldon prior-art`: search the prior art and verify a note's receipts (AD-036).

    seldon prior-art search --internal "<query>" [--root NAME ...] [--top N] [--note N] [--project DIR] [--json]
    seldon prior-art search --graphs "<query>" [--graph NAME ...] [--project DIR] [--json]
    seldon prior-art verify docs/design/<note>.md [--no-record] [--project DIR] [--json]

`search` prints receipts in AD-036-R1's form, ready to paste under `### Internal` or
`### External`; `verify` re-runs every receipt a note and its addenda carry and writes the verdict
to the governed ledger (R2, R4). The grammar and the matching rules are in
`seldon/core/prior_art.py`.

**Whose evidence a run is** (AD-036-R10, R11, ADDENDUM 04). A run's log lines and verdict go to the calling project:
`--project`, else the repository holding the note, else the project at or above the working directory. The run then
commits what it appended there, path-scoped and through the hooks, so a search never leaves a tracked file dirty.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import click

from seldon.config import load_project_config
from seldon.core import prior_art as pa


def _resolve(project: str | None, note: str | None, cwd: Path) -> tuple[Path, str | None]:
    """`(calling project, the note as an absolute path)`; see `pa.calling_project`."""
    project_dir = pa.calling_project(project, note, cwd)
    if note:
        n = Path(note).expanduser()
        if not n.is_absolute():
            n = (Path(project).expanduser().resolve() if project else Path(cwd).resolve()) / n
        note = str(n.resolve())
    return project_dir, note


def _commit(project_dir: Path, config: dict, before: dict, what: str) -> dict:
    outcome = pa.commit_appends(project_dir, config, before, f"record: prior-art {what} (AD-036-R11)")
    return {k: v for k, v in outcome.items() if k in ("committed", "reason", "commit", "committed_paths",
                                                       "skipped", "path", "stderr")}


def run_search(arm: str, query: str, roots: tuple = (), top: int | None = None,
               project_dir: Path | None = None, config: dict | None = None, note: str | None = None,
               cwd: Path | None = None, graphs: tuple = ()) -> dict:
    """One search, logged in the calling project and committed there. Returns {receipts, hits, meta, commit}; shared
    by the CLI and the MCP tool. `note` is the note the receipts are for: the internal arm leaves it out (QC-001
    premise 3), and the log goes to its repository (AD-036-R10). `project_dir` is an explicit project; without one
    the note's repository, else the project at or above `cwd` (default: the working directory).

    Graph arm (`graphs`; the "library" arm before AD-036-R59, a name `run_search` refuses) (AD-036-R25, R26): without
    `graphs`, the project's own graphs first, then the shared list less the
    referenced project's own; `not_searched` names what was left out and why. `graphs` names exactly the graphs to
    search instead: a graph of this project's by its name, or another project's as `<repository>/<graph>`."""
    project_dir, note = _resolve(project_dir, note, Path(cwd or Path.cwd()))
    config = config if config is not None else load_project_config(project_dir)
    s = pa.settings(project_dir, config)
    before = pa.append_state(project_dir, [s.log, pa.saved_store(s)])
    if arm == pa.LEGACY_GRAPHS_KEY:
        raise pa.PriorArtError(pa.LIBRARY_FLAG_REFUSED)
    started = time.monotonic()
    if arm == "internal":
        tool = pa.Internal(s)
        exclude = frozenset()
        if note:
            exclude = pa.note_keys(s, [Path(note)])
        res = tool.search(query, roots or None, exclude=exclude)
        n = top or s.top_n
        out = {"arm": arm, "query": query, "receipts": tool.receipts(res, n),
               "corpora": res["corpora"], "total_hits": len(res["hits"]),
               "top": [{"root": h.root, "cite": h.cite(), "lines": f"{h.start}-{h.end}",
                        "score": h.score} for h in res["hits"][:n]]}
        pa.log_query(s, {"arm": "internal", "purpose": "search", "query": query,
                         "corpora": {k: v["identity"] for k, v in res["corpora"].items()},
                         "hits": len(res["hits"]),
                         "top": [f"{h.root}:{h.cite()}" for h in res["hits"][:n]],
                         **({"notes": list(s.notes)} if s.notes else {})})
        if s.record_roots:
            # AD-036-R48 (SEL-178R): the record tier, ranked on its own and reported under its own key and heading,
            # after the design tier's, which is left exactly as it was. Absent `record_include`, no key is added.
            rec = record_search(s, query, roots, n, exclude)
            out["record"] = {k: v for k, v in rec.items() if k not in ("hits", "tool")}
    elif arm == pa.GRAPHS_ARM:
        # AD-036-R21 (SEL-036): one receipt per graph that answered. AD-036-R25 (SEL-039): the project's own graphs
        # first, then the shared list less the referenced project's own; or exactly the graphs the call names.
        tool = pa.Libraries(s, graphs or None)
        try:
            results = tool.search(query)
        finally:
            tool.close()
        answered = [r for r in results if not r.get("error")]
        if not answered:
            raise pa.PriorArtError("no graph answered: "
                                   + "; ".join(f"{r['graph']}: {r['error']}" for r in results))
        searched = []
        for res in results:
            origin = res.get("origin")
            if res.get("error"):
                searched.append({"graph": res["graph"], "origin": origin, "error": res["error"]})
                pa.log_query(s, {"arm": pa.GRAPHS_ARM, "purpose": "search", "query": query, "graph": res["graph"],
                                 "origin": origin, "error": res["error"][:300]})
                continue
            searched.append({"graph": res["graph"], "origin": origin, "release": res["release"],
                             "sha256": res["sha256"], "release_sealed": res.get("release_sealed"),
                             "total_hits": len(res["rows"]),
                             "receipt": pa.Library.receipt(res),
                             "top": [{"doc_id": h["doc_id"], "rows": [r["receipt"]["row_id"] for r in h["rows"]],
                                      "text": h["rows"][0]["text"][:200] if h["rows"] else ""}
                                     for h in res["hits"]]})
            pa.log_query(s, {"arm": pa.GRAPHS_ARM, "purpose": "search", "query": query, "graph": res["graph"],
                             "origin": origin, "release": res["release"], "sha256": res["sha256"],
                             "release_sealed": res.get("release_sealed"), "rows": len(res["rows"])})
        first = answered[0]
        # `release`, `sha256`, `total_hits` and `top` stay the FIRST answering graph's, as every caller before R21 read
        # them (since R25, the project's own graph when it answers); `graphs` carries each graph's, and `receipts` one
        # line per answering graph.
        out = {"arm": arm, "query": query, "receipts": [g["receipt"] for g in searched if "receipt" in g],
               "release": first["release"], "sha256": first["sha256"],
               "release_sealed": first.get("release_sealed"), "total_hits": len(first["rows"]),
               "top": next(g["top"] for g in searched if "receipt" in g), "graphs": searched,
               "not_searched": [{"graph": g["name"], "why": g["why"]} for g in tool.not_searched]}
    else:
        raise pa.PriorArtError(f"unknown arm {arm!r}")
    # AD-036-R62 (SEL-231): the receipts are saved, content-addressed, and a note cites the one line `saved` carries
    # in their place; the record tier's are a search of their own (they go under `### Internal` beside the design
    # tier's) and are saved under their own id.
    out["saved"] = pa.save_search(s, arm, query, out["receipts"])
    if out.get("record"):
        out["record"]["saved"] = pa.save_search(s, arm, query, out["record"]["receipts"], tier=pa.TIER_RECORD)
    out["seconds"] = round(time.monotonic() - started, 3)
    out["project"] = str(project_dir)
    # SEL-063 (AD-036-R32 as amended): what this machine narrowed, e.g. a portfolio file not on disk.
    out["notes"] = list(s.notes)
    out["commit"] = _commit(project_dir, config, before, f"{arm} search {query!r}")
    return out


def record_search(s: pa.Settings, query: str, roots: tuple = (), n: int | None = None,
                  exclude: frozenset = frozenset(), tool: pa.Internal | None = None) -> dict:
    """One search of the record tier (AD-036-R48), logged with `tier: record`: its receipts (each naming the tier),
    corpora, hit count and top `n` hits, in the design tier's shape, plus the `hits` and the `tool` for an in-process
    caller (`seldon recall`), which may pass a `tool` to reuse its loaded corpora."""
    n = n or s.top_n
    tool = tool or pa.Internal(s, pa.TIER_RECORD)
    res = tool.search(query, roots or None, exclude=exclude)
    pa.log_query(s, {"arm": "internal", "tier": pa.TIER_RECORD, "purpose": "search", "query": query,
                     "corpora": {k: v["identity"] for k, v in res["corpora"].items()},
                     "hits": len(res["hits"]), "top": [f"{h.root}:{h.cite()}" for h in res["hits"][:n]]})
    return {"tier": pa.TIER_RECORD, "receipts": tool.receipts(res, n), "corpora": res["corpora"],
            "total_hits": len(res["hits"]),
            "top": [{"root": h.root, "cite": h.cite(), "lines": f"{h.start}-{h.end}", "score": h.score}
                    for h in res["hits"][:n]],
            "hits": res["hits"], "tool": tool}


def run_verify(note: str, record: bool = True, project_dir: Path | None = None,
               config: dict | None = None, cwd: Path | None = None) -> dict:
    """Verify one note in its own repository (or `project_dir`), record the verdict unless told not to, and commit
    the log lines and the verdict there (AD-036-R10, R11). Shared by the CLI and MCP. A relative `note` is read
    against `project_dir` when one is given, else against `cwd`."""
    project_dir, path = _resolve(project_dir, note, Path(cwd or Path.cwd()))
    config = config if config is not None else load_project_config(project_dir)
    s = pa.settings(project_dir, config)
    before = pa.append_state(project_dir, pa.prior_art_paths(project_dir, config))
    v = pa.verify_note(Path(path), s)
    out = v.as_payload()
    if record:
        event = pa.record_verdict(v, project_dir, config)
        out["recorded"] = event["event_id"]
    out["project"] = str(project_dir)
    out["commit"] = _commit(project_dir, config, before, f"verify {v.note} ({v.verdict})")
    return out


def saved_lines(out: dict, arm: str | None = None) -> list[str]:
    """What a search prints after its receipts (AD-036-R62, R63): the one line a note cites in their place, and, for a
    graph search that returned rows, the read-none form to write when every row was read and none was on topic. That
    form is a template, not a receipt: its reader and its rows are the reader's to write, and it fails verify as
    printed (SEL-274, REVIEW-016 F-21). Shared by the CLI and the MCP tool."""
    saved = out.get("saved")
    if not saved:
        return []
    lines = ["", f"Saved (cite this one line in place of the receipts above; {pa.SAVED_IN}):", saved["line"]]
    if (arm or out.get("arm")) == pa.GRAPHS_ARM:
        for g in out.get("graphs") or []:
            if g.get("total_hits"):
                lines.append(f"If its rows were read and none is on topic, write instead: - {pa.READ_NONE_KIND} "
                             f"receipt: saved {saved['id']} | graph {g['graph']} | reader <who read them> | "
                             f"rows all <how many you read>")
    return lines


def _report_commit(out: dict) -> None:
    """Say, on stderr, when the run's lines were left uncommitted, and why (AD-036-R11: never silently)."""
    c = out.get("commit") or {}
    if c.get("committed") or c.get("reason") in ("nothing_to_commit", "not_a_work_tree"):
        return
    detail = f" ({c['stderr']})" if c.get("stderr") else ""
    click.echo(f"prior-art: lines in {out.get('project')} NOT committed: {c.get('reason')}{detail}"
               + ("; the dispatcher's next pass commits them" if c.get("reason") == "lease_held" else ""), err=True)


def _print_corpora(corpora: dict) -> None:
    for name, meta in corpora.items():
        note = f", {meta['untracked']} untracked read from disk" if meta["untracked"] else ""
        if meta["dirty_tracked"]:
            note += f", {meta['dirty_tracked']} modified file(s) read at the commit"
        if meta["skipped_large"]:
            note += f", {meta['skipped_large']} over the size bound skipped"
        click.echo(f"  {name}@{meta['identity'][:12]}: {meta['files']} file(s){note}")


@click.group("prior-art")
def prior_art_group():
    """Search the prior art with receipts, and verify a design note's receipts (AD-036)."""


@prior_art_group.command("search")
@click.argument("query")
@click.option("--internal", "arm", flag_value="internal", help="The operator's own repositories.")
@click.option(pa.GRAPHS_FLAG, "arm", flag_value=pa.GRAPHS_ARM,
              help="The graphs' built indexes: the project's own first, then the shared list (AD-036-R25, R59).")
# AD-036-R59: the old flag is kept only to refuse it in one line naming the new one; it is not shown in --help.
@click.option("--library", "old_library", is_flag=True, hidden=True)
@click.option("--graph", "graphs", multiple=True,
              help="Graph arm: search exactly this graph instead (repeatable): one of the project's graphs by name, "
                   "or another project's as <repository>/<graph> (AD-036-R26).")
@click.option("--root", "roots", multiple=True, help="Internal arm: only these roots.")
@click.option("--top", type=int, default=None, help="Hits to print (default: config top_n).")
@click.option("--note", default=None, help="Internal arm: the note these receipts are for; it is left out of the "
                                           "search (a note is not prior art for itself).")
@click.option("--project", "project", default=None,
              help="The project whose evidence this search is (default: the note's repository, else the project at "
                   "or above the working directory). Its log gets the line, and the commit (AD-036-R10).")
@click.option("--json", "as_json", is_flag=True, help="Print the full result as JSON.")
def search_command(query, arm, old_library, graphs, roots, top, note, project, as_json):
    """Run QUERY on one arm; print receipts to paste into a note's `## Prior art` section."""
    if old_library:
        raise click.UsageError(pa.LIBRARY_FLAG_REFUSED)
    if arm is None:
        raise click.UsageError(f"choose --internal or {pa.GRAPHS_FLAG}")
    if graphs and arm != pa.GRAPHS_ARM:
        raise click.UsageError(f"--graph names a graph; use it with {pa.GRAPHS_FLAG}")
    try:
        out = run_search(arm, query, roots, top, project, note=note, graphs=tuple(graphs))
    except (pa.PriorArtError, FileNotFoundError) as exc:
        raise click.ClickException(str(exc))
    _report_commit(out)
    if as_json:
        click.echo(json.dumps(out, indent=1, default=str))
        return
    click.echo(f"{arm} search: {query!r}  ({out['total_hits']} hit(s), {out['seconds']} s)")
    for n in out.get("notes") or []:
        click.echo(f"  (note: {n})", err=True)
    if arm == "internal":
        _print_corpora(out["corpora"])
        for h in out["top"]:
            click.echo(f"  {h['score']:>8.3f}  {h['root']}:{h['cite']}  (lines {h['lines']})")
    else:
        # A result without `graphs` predates AD-036-R21, when the one graph was squiddy's `library` (its name, kept).
        for g in out.get("graphs") or [{"graph": "library", **out}]:
            origin = f" ({g['origin']})" if g.get("origin") else ""
            if g.get("error"):
                click.echo(f"  graph {g['graph']}{origin}: unavailable: {g['error']}")
                continue
            # SEL-064 (squiddy R-318): `is False` only; None is a ledger that seals nothing, not an unsealed release.
            unsealed = g.get("release_sealed") is False
            click.echo(f"  graph {g['graph']}{origin}: release {g['release']} sha256:{str(g['sha256'])[:12]}..., "
                       f"{g['total_hits']} row(s)" + (", NOT SEALED" if unsealed else ""))
            if unsealed:
                click.echo(f"prior-art: graph {g['graph']} answered from release {g['release']} with "
                           f"release_sealed false: squiddy has not sealed it (built before its gates, or a gate killed "
                           f"it); its receipt verifies while the export is on disk (squiddy R-306)", err=True)
            for h in g["top"]:
                click.echo(f"    {h['doc_id']}  {h['text'][:120]!r}")
        for g in out.get("not_searched") or []:
            click.echo(f"  not searched: {g['graph']}: {g['why']}")
    click.echo("\nReceipts:")
    for r in out["receipts"]:
        click.echo(r)
    for line in saved_lines(out):
        click.echo(line)
    rec = out.get("record")
    if rec:
        # AD-036-R48: the record tier under its own heading, beside (after) the design tier's, never merged into it.
        click.echo(f"\nRecord tier (AD-036-R48; RESULTs, after-action reports, evidence): {rec['total_hits']} hit(s)")
        _print_corpora(rec["corpora"])
        for h in rec["top"]:
            click.echo(f"  {h['score']:>8.3f}  {h['root']}:{h['cite']}  (lines {h['lines']})")
        click.echo("\nRecord-tier receipts:")
        for r in rec["receipts"]:
            click.echo(r)
        for line in saved_lines(rec, arm="internal"):
            click.echo(line)


@prior_art_group.command("verify")
@click.argument("note")
@click.option("--no-record", is_flag=True, help="Do not write the verdict to the governed ledger.")
@click.option("--project", "project", default=None,
              help="The project the verdict and log lines go to (default: the repository holding NOTE).")
@click.option("--json", "as_json", is_flag=True, help="Print the verdict payload as JSON.")
def verify_command(note, no_record, project, as_json):
    """Re-run every receipt in NOTE and its addenda; exit 0 on pass, 2 on fail (AD-036-R2)."""
    try:
        out = run_verify(note, not no_record, project)
    except (pa.PriorArtError, FileNotFoundError) as exc:
        raise click.ClickException(str(exc))
    _report_commit(out)
    if as_json:
        click.echo(json.dumps(out, indent=1, default=str))
    else:
        click.echo(f"prior-art verify {out['note']} (sha256 {out['sha256'][:12]}): "
                   f"{out['verdict'].upper()}")
        for a in out["addenda"]:
            click.echo(f"  with addendum {a['path']}")
        for r in out["receipts"]:
            label = r.get("query") or r.get("url") or r.get("raw", "")[:60]
            click.echo(f"  {r['status']:<20} {r['section']:<8} {r['kind']:<8} "
                       f"{r['source']}:{r['line']}  {label!r}")
        for x in out.get("substitutions") or []:
            # AD-036-R41: a corrected line is said, with the line it replaced, so the verdict hides nothing.
            click.echo(f"  CORRECTED {x['member']}:{x['line']} by {x['erratum']}:{x['erratum_line']} "
                       f"({x['reason']}); was: {x['original']}")
        for p in out["problems"]:
            click.echo(f"  PROBLEM: {p}")
        if out.get("recorded"):
            click.echo(f"  verdict recorded in the governed ledger: event {out['recorded']}")
    raise SystemExit(0 if out["verdict"] == "pass" else 2)
