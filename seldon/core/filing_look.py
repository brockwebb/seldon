"""The look at filing (SEL-130, AD-036-R47): registration runs the graph arm on the task's subject, bounded, and prints
the hits beside recall. Nothing is refused for what it finds or for not finishing.

**Why here.** AD-036 ADDENDUM 25, ruling 5, from the operator's words of 2026-12-03 22:18 and 22:35 EST: one principle,
look before a design and before a fix, "the adopt before create". Recall (RECALL-001) already puts the repositories'
own history in front of whoever files. The graph arm (AD-036-R3, R25: the project's own graphs, then the shared list)
was run only by a person writing a design note, so a fix was never shown the literature at filing
(`docs/evidence/sel130/cause.md`, "the look at filing").

**The bound.** One graph-arm query took 48.7 s on factory-kg and the shared library (FCT-14), 28 to 29 s per graph in
SEL-121. Registration must stay usable, so the arm runs in a child process under `prior_art.filing_look.timeout_s`. The
child prints one JSON line per graph as that graph answers, so a timeout keeps the graphs that answered and names the
ones it dropped; it never keeps part of one graph. Prior art: a deadline on a remote call that returns partial results
with what was not served named (Dean and Barroso, "The Tail at Scale", CACM 2013, partial results under a deadline);
the child is killed at the bound, as `subprocess.run(timeout=)` does.

**What a filer does with a hit.** Goes ahead or does not; going ahead, says why in one `**Prior art:**` line of the task
(the header 68 seldon, squiddy and factory task files already carry). A task filed with hits and no such line is
listed in `seldon go`'s `## Prior-art backlog`, beside the notes without a passing verdict (AD-036-R45). Never refused.

**Where the line goes once the task is registered (SEL-168R, filing 7e62621f).** Never into the registered file: the
line sits in its hashed spec region, and the branch that adds it is refused `foreign_spec_modified` at its own merge
(or `spec_modified`, if it is the task's own session; AD-038-R48). Say why in an ADDENDUM file to the task
(`<stem>_ADDENDUM_NN_<slug>.md`, carrying the `**Prior art:**` line), or supersede the task and re-file it with the
line. `unanswered` reads the task and its addenda, so the addendum route clears the listing.

The worker (`python -m seldon.core.filing_look`) reads `{project_dir, query, k}` as JSON on stdin and prints a line per
graph: `{graph, origin, release, sha256, hits: [{doc_id, row, text}]}` or `{graph, origin, error}`, then
`{"done": true}`. `prior_art.filing_look.command` replaces it (tests stand a script in for the graph arm).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

#: `prior_art.filing_look` in seldon.yaml.
CONFIG_KEY = "filing_look"
#: Seconds the arm may take at registration. Basis: one query took 48.7 s on factory-kg and the shared library
#: (FCT-14, 2026-12-03) and 28 s per graph in SEL-121; 60 s lets a two-graph search answer its first graph on a
#: loaded machine, and drops the rest by name. Registration's own bounded verify (600 s) is the slower step.
TIMEOUT_S_DEFAULT = 60
#: Hits printed per graph; the arm returns `graphs.k` (20) documents, and a filer reads the top few.
HITS_SHOWN_DEFAULT = 3
#: The task header that says why a filer goes ahead against a printed hit (AD-036-R47).
WHY_HEADER = "Prior art"
#: The event registration writes for each look (audit only: nothing in the graph changes).
EVENT_LISTED = "filing_look_listed"
#: Characters of a hit's text printed.
TEXT_SHOWN = 160

#: SEL-168R (filing 7e62621f): how a registered task takes the line without breaking a merge, printed wherever the
#: line is asked for. Editing the registered file changes its hashed spec region, and the branch that does it is
#: refused at its own merge (`foreign_spec_modified`, or `spec_modified` for the task's own session; AD-038-R48).
ADD_LATER = (f"Once the task is registered, never add the `**{WHY_HEADER}:**` line by editing its file (its merge "
             f"refuses `foreign_spec_modified`/`spec_modified`, AD-038-R48): write it in an ADDENDUM file to the task "
             f"(`<stem>_ADDENDUM_NN_<slug>.md`), or supersede the task and re-file it with the line.")

_H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
#: A leading task code or "CC Task" label on a title: `SEL-130:`, `CC Task:`, `SQ-181 ADDENDUM 01:`.
_TITLE_CODE_RE = re.compile(r"^(?:CC Task|[A-Z][A-Z0-9]*-\d+[A-Z0-9-]*(?:\s+ADDENDUM\s+\d+)?)\s*:\s*")
_WHY_RE = re.compile(r"^\*\*" + re.escape(WHY_HEADER) + r"[^*]*:\*\*\s*\S", re.MULTILINE)


class FilingLookConfigError(ValueError):
    """`prior_art.filing_look` is malformed. Registration refuses, as a malformed `recall:` block does."""


def load_settings(block) -> dict:
    """`prior_art.filing_look`, validated, with defaults: `{enabled, timeout_s, hits_shown, command}`. Absent means on:
    a look that refuses nothing needs no opt-in."""
    block = {} if block is None else block
    if not isinstance(block, dict):
        raise FilingLookConfigError(f"prior_art.{CONFIG_KEY} must be a mapping, got {block!r}")
    known = ("enabled", "timeout_s", "hits_shown", "command")
    unknown = set(block) - set(known)
    if unknown:
        raise FilingLookConfigError(f"prior_art.{CONFIG_KEY} has unknown key(s) {sorted(unknown)}; known: "
                                    f"{', '.join(known)}")
    enabled = block.get("enabled", True)
    if not isinstance(enabled, bool):
        raise FilingLookConfigError(f"prior_art.{CONFIG_KEY}.enabled must be a bool, got {enabled!r}")
    timeout = block.get("timeout_s", TIMEOUT_S_DEFAULT)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise FilingLookConfigError(f"prior_art.{CONFIG_KEY}.timeout_s must be a positive number of seconds, "
                                    f"got {timeout!r}")
    shown = block.get("hits_shown", HITS_SHOWN_DEFAULT)
    if isinstance(shown, bool) or not isinstance(shown, int) or shown < 1:
        raise FilingLookConfigError(f"prior_art.{CONFIG_KEY}.hits_shown must be a whole number of 1 or more, "
                                    f"got {shown!r}")
    command = block.get("command")
    if command is not None and (not isinstance(command, list) or not command
                                or not all(isinstance(x, str) and x for x in command)):
        raise FilingLookConfigError(f"prior_art.{CONFIG_KEY}.command must be a list of argument strings, "
                                    f"got {command!r}")
    return {"enabled": enabled, "timeout_s": timeout, "hits_shown": shown, "command": command}


def settings(config: dict) -> Optional[dict]:
    """The look's settings for a project, or None when it declares no `prior_art:` block (the arm is per project)."""
    pa_block = (config or {}).get("prior_art")
    if not isinstance(pa_block, dict):
        return None
    return load_settings(pa_block.get(CONFIG_KEY))


def subject(task_text: str) -> str:
    """The task's subject: its title, less a leading task code. The query a filer would type.

    SEL-285 (factory filing ba876cad): a title is free text, and the arm refuses a query holding a double quote because
    a receipt quotes its query (`prior_art.terms_of`). The look writes no receipt, so it puts a space where each quote
    was, which never joins two words. The double quote is the only character that rule refuses; any other title is
    sent as it was written."""
    m = _H1_RE.search(task_text or "")
    title = m.group(1).strip() if m else ""
    query = _TITLE_CODE_RE.sub("", title).strip()
    return " ".join(query.replace('"', " ").split()) if '"' in query else query


def says_why(task_text: str) -> bool:
    """Does the task carry a non-empty `**Prior art...:**` line (AD-036-R47)?"""
    return bool(_WHY_RE.search(task_text or ""))


def says_why_with_addenda(task_file: Path) -> bool:
    """SEL-168R: does the task, or any of its `<stem>_ADDENDUM*.md` files, carry the `**Prior art:**` line? A registered
    task's spec cannot take the line (AD-038-R48), so its addendum is where a filer gives the reason."""
    from seldon.core.dispatch import addenda_for
    task_file = Path(task_file)
    return any(says_why(f.read_text(encoding="utf-8", errors="replace"))
               for f in [task_file, *addenda_for(task_file)] if f.is_file())


def graphs_to_search(project_dir: Path, config: dict) -> tuple[list, list]:
    """`(names searched, [{name, why}] not searched)`: the arm's own-then-shared order (`library_plan`), keeping only a
    graph with a served export, so a project whose graphs are not built spawns nothing."""
    from seldon.core import prior_art as pa
    s = pa.settings(Path(project_dir), config)
    plan = pa.library_plan(s)
    names, skipped = [], [{"name": g["name"], "why": g["why"]} for g in plan["not_searched"]]
    for g in plan["search"]:
        why = pa.served_export_reason(g["path"])
        if why is None:
            names.append(g["name"])
        else:
            skipped.append({"name": g["name"], "why": why})
    return names, skipped


def run(project_dir: Path, look: dict, query: str, *, graphs: list) -> dict:
    """Run the worker under the bound. Returns `{query, answered: [graph lines], dropped: [names], timed_out, seconds,
    error}`; `dropped` is every graph in `graphs` with no line, when the bound cut the run short."""
    command = look.get("command") or [sys.executable, "-m", "seldon.core.filing_look"]
    request = json.dumps({"project_dir": str(project_dir), "query": query, "k": look.get("hits_shown",
                                                                                        HITS_SHOWN_DEFAULT)})
    started = time.monotonic()
    timed_out, error = False, None
    try:
        done = subprocess.run(command, input=request, capture_output=True, text=True, timeout=look["timeout_s"],
                              cwd=str(project_dir))
        out = done.stdout
        if done.returncode != 0:
            error = f"exit {done.returncode}: {(done.stderr or '').strip()[-300:]}"
    except subprocess.TimeoutExpired as exc:
        # The child is killed at the bound; what it printed before is kept.
        timed_out = True
        raw = exc.stdout or b""
        out = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    except OSError as exc:
        out, error = "", f"{type(exc).__name__}: {exc}"
    answered = []
    for line in out.splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue                    # a partial last line at the bound, or noise a library printed
        if isinstance(rec, dict) and rec.get("graph"):
            answered.append(rec)
    seen = {a["graph"] for a in answered}
    dropped = [g for g in graphs if g not in seen] if timed_out else []
    return {"query": query, "answered": answered, "dropped": dropped, "timed_out": timed_out, "error": error,
            "seconds": round(time.monotonic() - started, 1)}


def hits(res: dict) -> list:
    """Every hit the look printed, `[{graph, doc_id, row, text}]`."""
    return [{"graph": a["graph"], **h} for a in res.get("answered") or [] for h in a.get("hits") or []]


def searched(res: dict) -> list:
    """The names of the graphs that searched: each printed a line, and the line is not an error."""
    return [a["graph"] for a in res.get("answered") or [] if not a.get("error")]


def refused(res: dict) -> list:
    """`[{graph, error}]`: the graphs that answered with an error instead of searching (SEL-285)."""
    return [{"graph": a["graph"], "error": a["error"]} for a in res.get("answered") or [] if a.get("error")]


def render(res: dict, look: dict) -> str:
    """The registration output's `Graphs:` block (`Library:` before AD-036-R59)."""
    found = hits(res)
    lines = []
    if res.get("timed_out"):
        lines.append(f"Graphs: timed out after {look['timeout_s']} s (prior_art.{CONFIG_KEY}.timeout_s); "
                     f"not searched: {', '.join(res['dropped']) or 'none'}; registration goes on (AD-036-R47).")
    if res.get("not_searched"):
        lines.append(f"Graphs: not searched ({res['not_searched']}; AD-036-R47).")
    if res.get("error"):
        lines.append(f"Graphs: the look failed ({res['error']}); registration goes on (AD-036-R47).")
    errors = [f"{g['graph']}: {g['error']}" for g in refused(res)]
    if found:
        graphs = sorted({h["graph"] for h in found})
        lines.append(f"Graphs: {len(found)} hit(s) for \"{res['query']}\" from {', '.join(graphs)} "
                     f"({res['seconds']} s):")
        for h in found:
            text = " ".join((h.get("text") or "").split())[:TEXT_SHOWN]
            lines.append(f"  - {h['graph']} {h['row']}: {text}")
        lines.append(f"  Going ahead against these? Say why in one `**{WHY_HEADER}:**` line of the task. Nothing is "
                     f"refused without it; a task with hits and no line is listed in `seldon go` (AD-036-R47).")
        lines.append(f"  {ADD_LATER}")
    elif not res.get("timed_out") and not res.get("error") and not res.get("not_searched"):
        # SEL-285: `no hit` is said only of a graph that searched, and names it when another one refused.
        names = searched(res)
        if names:
            where = f" in {', '.join(names)}" if errors else ""
            lines.append(f"Graphs: no hit for \"{res['query']}\"{where} ({res['seconds']} s).")
        else:
            lines.append(f"Graphs: not searched: no graph answered \"{res['query']}\" ({res['seconds']} s; "
                         f"AD-036-R47).")
    if errors:
        lines.append("  graphs that could not answer: " + "; ".join(errors))
    return "\n".join(lines)


def payload(res: dict, *, task_id: str, source_file: str, said_why: bool) -> dict:
    """The `filing_look_listed` event's payload: what was shown, so `seldon go` can list a task filed against it."""
    return {"task_id": task_id, "source_file": source_file, "query": res["query"],
            "hits": [{"graph": h["graph"], "row": h["row"]} for h in hits(res)],
            "graphs_answered": searched(res), "graphs_refused": refused(res),
            "dropped": res.get("dropped") or [], "timed_out": bool(res.get("timed_out")),
            "error": res.get("error"), "not_searched": res.get("not_searched"), "seconds": res.get("seconds"),
            "said_why": said_why}


def look(project_dir: Path, config: dict, task_text: str) -> Optional[tuple[dict, str]]:
    """Registration's call: `(result, rendered text)`, or None when the project has no `prior_art:` block or the look
    is off. A project whose graphs have no served export, and no `command` of its own, is told so without a child."""
    look_cfg = settings(config)
    if look_cfg is None or not look_cfg["enabled"]:
        return None
    query = subject(task_text)
    if not query:
        res = {"query": "", "answered": [], "dropped": [], "timed_out": False, "seconds": 0.0, "error": None,
               "not_searched": "the task has no title to search for"}
        return res, render(res, look_cfg)
    names, skipped = graphs_to_search(Path(project_dir), config)
    if not names and not look_cfg["command"]:
        res = {"query": query, "answered": [], "dropped": [], "timed_out": False, "seconds": 0.0, "error": None,
               "not_searched": "no graph with a served export: "
                               + ("; ".join(f"{g['name']}: {' '.join(str(g['why']).split())[:160]}" for g in skipped)
                                  or "none declared")}
        return res, render(res, look_cfg)
    res = run(Path(project_dir), look_cfg, query, graphs=names)
    return res, render(res, look_cfg)


def record(project_dir: Path, res: dict, *, task_id: str, source_file: str, said_why: bool, actor: str,
           session_id: Optional[str]) -> dict:
    from seldon.core.events import append_event, make_event
    body = payload(res, task_id=task_id, source_file=source_file, said_why=said_why)
    append_event(Path(project_dir), make_event(EVENT_LISTED, actor, "accepted", body, session_id=session_id))
    return body


def unanswered(project_dir: Path) -> list:
    """Tasks whose latest look printed hits and whose file still carries no `**Prior art:**` line: `[{task_id,
    source_file, hits}]`. Read from the event store and the files; the caller drops the ones no longer open."""
    from seldon.core.events import read_events
    latest = {}
    for e in read_events(Path(project_dir)):
        if e.get("event_type") == EVENT_LISTED:
            p = e.get("payload") or {}
            if p.get("task_id"):
                latest[p["task_id"]] = p
    out = []
    for tid, p in latest.items():
        if not p.get("hits"):
            continue
        f = Path(project_dir) / (p.get("source_file") or "")
        if not f.is_file() or says_why_with_addenda(f):
            continue
        out.append({"task_id": tid, "source_file": p["source_file"], "hits": len(p["hits"])})
    return out


# ------------------------------------------------------------------------------------------------- the worker

def _config(project_dir: Path) -> dict:
    from seldon.config import load_project_config
    return load_project_config(Path(project_dir))


def worker(request: str) -> None:
    """Search each graph of the arm in order and print its line as it answers (flushed), so the bound keeps what
    answered."""
    from seldon.core import prior_art as pa
    req = json.loads(request)
    project_dir = Path(req["project_dir"])
    s = pa.settings(project_dir, _config(project_dir))
    tool = pa.Libraries(s)
    try:
        for name, lib in tool.libs.items():
            origin = tool.origin.get(name)
            try:
                res = lib.search(req["query"], None)
            except pa.PriorArtError as exc:
                print(json.dumps({"graph": name, "origin": origin, "error": str(exc)[:300]}), flush=True)
                continue
            shown = []
            for h in (res.get("hits") or [])[: int(req.get("k") or HITS_SHOWN_DEFAULT)]:
                rows = h.get("rows") or []
                if rows:
                    shown.append({"doc_id": h.get("doc_id"), "row": rows[0]["receipt"]["row_id"],
                                  "text": (rows[0].get("text") or "")[:TEXT_SHOWN * 2]})
            print(json.dumps({"graph": name, "origin": origin, "release": res.get("release"),
                              "sha256": res.get("sha256"), "hits": shown}), flush=True)
    finally:
        tool.close()
    print(json.dumps({"done": True}), flush=True)


if __name__ == "__main__":
    worker(sys.stdin.read())
