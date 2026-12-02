"""A task held on a governing note's prior-art verdict gets the work that produces the verdict filed by the dispatcher
(SEL-088, AD-036-R38).

**The condition.** Criterion c14 holds a task whose `**Governing:**` line names a note with no passing verdict for its
current bytes (AD-036-R4 as moved by ADDENDUM 05). Since AD-036-R37 a note with NO verdict gets one at registration,
by running the receipts it already carries. A note whose verdict is a recorded FAIL is still held, and the census
(`docs/evidence/sel084/unverified_notes.md`) shows who ended those holds: a person or a Desktop thread noticed and
filed the work (critical-thinking-ai CTAI-040, seldon SEL-082, SEL-084 Part A), between 3 and 6 hours later. Seven of
SEL-084's fourteen refusals ended that way.

**What this does.** On every pass with no claim in flight, after the queue is evaluated and the filing lock released,
the dispatcher reads c14's rows: for each held note (a recorded FAIL, or a verdict still missing because the note
changed after its task registered) it files ONE verdict task in the SEL-082 shape through `seldon cc file`'s own call
(`filing.file_task`), unless one is already open for the note. The filed task's Governing line names AD-036 (R1, R4),
never the held note, so c14 cannot hold the work that clears c14.

**Bounded.** At most `dispatch.verdict_work.max_filings_per_note` filings per note (default 2). A note still held
once that many have ended is escalated to a person once per note bytes (`prior_art_work_exhausted`, rung through
`notify` with `owner: person`): a retry budget that has run out is one of the published triggers for asking a person
(factory FAC-126's reading of OpenAI's "A practical guide to building agents" p. 31; DSPy Assertions' bounded retry
count R, held in the library). No verdict is waived, no refused task's file is edited, and no note is removed from a
Governing line: the work is filed, the hold stands until the note passes.

**Not a new refusal.** Nothing here refuses anything. A filing that registration refuses is printed and recorded as
`prior_art_work_refused` (once per note bytes and reason), never retried in a loop and never blocking the pass.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Optional

#: The `dispatch:` sub-block these settings come from.
CONFIG_KEY = "verdict_work"
#: Filings per note before the note is escalated to a person. Two: the first agent's attempt, and one more after it
#: ended without a pass (a re-verify can pass where the environment has healed, as hazbrief-mcp's DN-019 did at
#: 2026-11-08 22:11). NO MEASURED BASIS beyond the census: every held FAIL it lists ended at the first agent's attempt.
MAX_FILINGS_PER_NOTE_DEFAULT = 2
#: The filed task's Spend estimate, in tokens. SEL-082 and CTAI-040, the same work for one addendum, were estimated at
#: 0.55M by factory's build class template (`scripts/estimate.py --from-state`, 2026-11-29).
SPEND_TOKENS_DEFAULT = 550_000

EVENT_FILED = "prior_art_work_filed"
EVENT_EXHAUSTED = "prior_art_work_exhausted"
EVENT_REFUSED = "prior_art_work_refused"

#: A ResearchTask in one of these states has ended; the work it carried is no longer in flight (research.yaml).
ENDED_STATES = frozenset({"completed", "verified", "rejected", "superseded", "withdrawn"})

#: What the filed task's evidence directory and label are derived from.
_ID_RE = re.compile(r"(?:^|(?<=_))((?:AD|DN)-\d{3})(?=_|\.md$)")
_PART_RE = re.compile(r"_(ADDENDUM|erratum)_(\d+)(?=_|\.md$)")


class VerdictWorkConfigError(ValueError):
    """`dispatch.verdict_work` that does not parse; the message names the key."""


class FilingRefused(RuntimeError):
    """The injected `file` callable's refusal (the pass translates `filing.FilingError` into it): recorded as
    `prior_art_work_refused` for the note's bytes. Any other error propagates to the pass's stage, which prints it."""


def load_settings(block) -> dict:
    """`dispatch.verdict_work`, validated, with defaults: `{enabled, max_filings_per_note, spend_tokens, prefix}`.

    Absent means enabled with the defaults (F-054: a refusal for something an agent can produce is work; nothing
    should have to opt in to that)."""
    block = {} if block is None else block
    if not isinstance(block, dict):
        raise VerdictWorkConfigError(f"dispatch.{CONFIG_KEY} must be a mapping, got {block!r}")
    unknown = set(block) - {"enabled", "max_filings_per_note", "spend_tokens", "prefix"}
    if unknown:
        raise VerdictWorkConfigError(f"dispatch.{CONFIG_KEY} has unknown key(s) {sorted(unknown)}; known: enabled, "
                                     f"max_filings_per_note, spend_tokens, prefix")
    enabled = block.get("enabled", True)
    if not isinstance(enabled, bool):
        raise VerdictWorkConfigError(f"dispatch.{CONFIG_KEY}.enabled must be a bool, got {enabled!r}")
    cap = block.get("max_filings_per_note", MAX_FILINGS_PER_NOTE_DEFAULT)
    if isinstance(cap, bool) or not isinstance(cap, int) or cap < 1:
        raise VerdictWorkConfigError(f"dispatch.{CONFIG_KEY}.max_filings_per_note must be a whole number of 1 or "
                                     f"more, got {cap!r}")
    spend = block.get("spend_tokens", SPEND_TOKENS_DEFAULT)
    if isinstance(spend, bool) or not isinstance(spend, int) or spend < 1:
        raise VerdictWorkConfigError(f"dispatch.{CONFIG_KEY}.spend_tokens must be a positive whole number of tokens, "
                                     f"got {spend!r}")
    prefix = block.get("prefix")
    if prefix is not None and (not isinstance(prefix, str) or not re.match(r"^[A-Z][A-Z0-9]*$", prefix)):
        raise VerdictWorkConfigError(f"dispatch.{CONFIG_KEY}.prefix must be a task prefix (capital letters and digits, "
                                     f"SEL, SQ, HB), got {prefix!r}")
    return {"enabled": enabled, "max_filings_per_note": cap, "spend_tokens": spend, "prefix": prefix}


# --------------------------------------------------------------------------------------------- what is held

def _c14_notes(rows: Iterable[dict]):
    """`(row, unverified entry)` for every note c14 names on a candidate it refuses."""
    for row in rows:
        if not row.get("candidate"):
            continue
        c14 = (row.get("criteria") or {}).get("c14")
        if not c14 or c14.get("ok", True):
            continue
        for u in c14.get("unverified") or []:
            if u.get("note"):
                yield row, u


def any_held(rows: Iterable[dict]) -> bool:
    """Does c14 hold any candidate on a named note? The pass's cheap test before it reads the ledger or the store."""
    return next(_c14_notes(rows), None) is not None


def held_notes(rows: Iterable[dict], project_dir: Path, config: dict) -> list[dict]:
    """The notes c14 holds candidates on, one entry per note: `{note, sha256, state, problems, tasks}`.

    `state` is `fail` (a recorded FAIL for the note's current bytes) or `missing` (no verdict for them). A gate row that
    could not be evaluated (note None) names no note to work on and is left to the stuck alarm. The verdict is read
    here, not taken from the row's text, so the decision rests on the ledger c14 reads."""
    from seldon.core import prior_art as pa

    by_note: dict = {}
    for row, u in _c14_notes(rows):
        by_note.setdefault(u["note"], []).append(
            {"task_id": row.get("task_id"), "name": row.get("name"), "source_file": row.get("source_file")})
    if not by_note:
        return []
    have = pa.verdicts(project_dir, config)
    s = pa.settings(project_dir, config)
    out = []
    for note, tasks in sorted(by_note.items()):
        path = Path(project_dir) / note
        if not path.is_file():
            continue
        # The rule c14 reads (`judge_path`): an addendum or erratum is judged by its family's verdict (SEL-095,
        # AD-036-R40), so the work filed is the family's, not the member's alone.
        row = pa.judge_path(s, note, have)
        if row["ok"]:
            continue                    # passed since the rows were evaluated
        v = None
        if row["recorded"]:
            v = (have.get(row.get("family") or note) or {}).get(row.get("family_sha256") or row["sha256"])
        out.append({"note": note, "sha256": row["sha256"], "state": "missing" if v is None else "fail",
                    "problems": list((v or {}).get("problems") or []), "tasks": tasks})
    return out


# ------------------------------------------------------------------------------------------------- the plan

def plan(held: list[dict], events: Iterable[dict], states: dict, max_filings: int) -> dict:
    """Decide, from the record alone, what each held note gets: `{file, open, exhausted, refused}` lists of entries.

    - `open`: a verdict task filed for the note has not ended (its state is not in `ENDED_STATES`). Nothing is filed:
      one agent works on one note at a time.
    - `refused`: this note's current bytes already had a filing refused at registration. Not re-filed every pass; a
      change to the note (new bytes) tries again.
    - `exhausted`: `max_filings` filings for the note have ended and it is still held. Escalated once per note bytes.
    - `file`: everything else.

    `events` are the store's events (any order of types); `states` maps a filed task's id to its graph state (absent
    or None: never registered, treated as ended).
    """
    filed: dict = {}
    exhausted: set = set()
    refused: set = set()
    for e in events:
        t, p = e.get("event_type"), e.get("payload") or {}
        if t == EVENT_FILED and p.get("note"):
            filed.setdefault(p["note"], []).append(p)
        elif t == EVENT_EXHAUSTED and p.get("note"):
            exhausted.add((p["note"], p.get("sha256")))
        elif t == EVENT_REFUSED and p.get("note"):
            refused.add((p["note"], p.get("sha256")))
    out = {"file": [], "open": [], "exhausted": [], "refused": []}
    for h in held:
        mine = filed.get(h["note"], [])
        running = [f for f in mine if states.get(f.get("task_id")) not in ENDED_STATES | {None}]
        if running:
            out["open"].append({**h, "task_id": running[-1].get("task_id")})
        elif (h["note"], h["sha256"]) in refused:
            out["refused"].append(h)
        elif len(mine) >= max_filings:
            if (h["note"], h["sha256"]) not in exhausted:
                out["exhausted"].append({**h, "filed": [f.get("task_id") for f in mine]})
        else:
            out["file"].append({**h, "attempt": len(mine) + 1})
    return out


# ------------------------------------------------------------------------------------------------ the filing

def label_of(note: str) -> str:
    """`AD-034 ADDENDUM 19` for `docs/design/AD-034_ADDENDUM_19_...md`; the file stem when the name carries no id."""
    name = note.rsplit("/", 1)[-1]
    m = _ID_RE.search(name)
    if not m:
        return name[:-3] if name.endswith(".md") else name
    part = _PART_RE.search(name, m.end())
    return f"{m.group(1)} {part.group(1)} {part.group(2)}" if part else m.group(1)


def prefix_from_graph(driver, database: str) -> Optional[str]:
    """The prefix most of this project's numbered tasks carry (`returns._consumer_prefix`'s rule), or None."""
    from collections import Counter

    from seldon.core.numbering import graph_holders
    counts = Counter(h.token.prefix for h in graph_holders(driver, database))
    if not counts:
        return None
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def render(item: dict, *, token: str, project: str, date: str, spend_tokens: int) -> str:
    """The verdict task's text, in the SEL-082 shape (the work CTAI-040, SEL-082 and SEL-084 Part A each did by hand).

    The Governing line names AD-036 (R1, R4, R38) and never the held note: c14 must not hold the work that clears it.
    """
    note, sha = item["note"], item["sha256"]
    label = label_of(note)
    evidence = f"docs/evidence/{token.lower().replace('-', '')}"
    held = ", ".join(f"`{str(t['task_id'])[:8]}` ({t.get('name') or t.get('source_file') or '?'})"
                     for t in item["tasks"])
    if item["state"] == "fail":
        found = ("Its recorded verdict for these bytes is FAIL:\n\n"
                 + "\n".join(f"  - {p}" for p in item["problems"][:12])
                 + ("\n  - (and more; run the verify to see them all)" if len(item["problems"]) > 12 else ""))
    else:
        found = ("It has no recorded verdict for these bytes (the note changed after the task that names it "
                 "registered, or that task registered before AD-036-R37).")
    attempt = item.get("attempt", 1)
    again = ("" if attempt == 1 else
             f"\n\nThis is filing {attempt} for this note: an earlier verdict task for it ended without a pass. Read "
             f"its RESULT first (`seldon dispatch status` names it; the `{EVENT_FILED}` events list each filing).")
    spend = f"{spend_tokens / 1e6:.2f}".rstrip("0").rstrip(".")
    lines = [
        f"# {token}: {label} gets a passing prior-art verdict so the task it holds can launch",
        "",
        "**Status:** proposed",
        f"**Repo:** {project}. L4: commit on the task branch; the dispatcher merges on green.",
        f"**Date:** {date}. **Authored by:** the dispatcher (AD-036-R38, SEL-088). Source: criterion c14 "
        f"(`governing_unverified`) holds {held} on `{note}` (sha256 `{sha[:12]}`).",
        "**Governing:** AD-036 (R1: a note carries External and Internal prior art with receipts; R4: a note governs "
        "a task only with a passing verdict for its current bytes; R38: this filing). No new decision.",
        "**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).",
        "**Model:** primary",
        f"**Spend:** est. {spend}M tokens. Basis: SEL-082 and critical-thinking-ai CTAI-040, the same work for one "
        f"note, were estimated at 0.55M (`dispatch.verdict_work.spend_tokens`).",
        "**Parts:** A 1.",
        "**Network:** none",
        "**Exclusive:** no",
        f"**Touches:** {note}, {evidence}/, state/",
        "",
        f"`{note}` holds {held}. {found}{again}",
        "",
        "## Part A: do the missing work",
        "",
        f"1. Run `seldon prior-art verify {note}` and read what it reports. Write its output to "
        f"`{evidence}/verify_before.txt`. If it PASSES unchanged (a receipt that could not be run before may run now: "
        f"hazbrief-mcp's DN-019 failed and then passed on the same bytes on 2026-11-08), the verdict is recorded: say "
        f"so in the RESULT and stop.",
        "2. Read the note's `## Prior art` section and list each receipt the verify failed and each external item "
        "cited from memory.",
        "3. Run the internal and library arms (`seldon prior-art search --internal`, `--library`), one query at a time, "
        "for the note's subject and for each item from step 2. Keep the receipts.",
        "4. For each external item: if a held copy supports the sentence that cites it, cite the held passage with its "
        "receipt. If nothing held supports it, mark it \"from recall, not held; not relied on\" and list it in the "
        "RESULT with its title for a later fetch. Do not fetch; this task has no network.",
        "5. Complete or refresh the External and Internal subsections AD-036-R1 asks for, with the receipts. A note is "
        "immutable once committed (AD-036-R7): complete a committed base note's section through an addendum, and "
        "change nothing else in the note, not its rulings. If the searches turn up held work that contradicts a "
        "ruling, do not rewrite it; say so in the RESULT's first lines.",
        f"6. Run `seldon prior-art verify` until it passes and write its output to `{evidence}/verify.txt`. Commit the "
        "note (or addendum) with the verdict ledger the verify appended to, in one commit, as the commit gate requires.",
        "7. In the RESULT's first line say whether the held task(s) can now launch.",
        "",
        "Acceptance:",
        f"- `check: test -f {evidence}/verify.txt` passes.",
        f"- `check: python -m seldon prior-art verify --no-record {note}` passes.",
        "",
        "## What not to do",
        "",
        "- Do not edit a held task's file, and do not remove the note from its Governing line.",
        "- Do not waive the verdict. No external web search and no citation from memory.",
        "",
    ]
    return "\n".join(lines)


def file_name(token: str, item: dict, date: str) -> str:
    from seldon.core.returns import slug
    return f"{date}_{token}_{slug(label_of(item['note']) + ' gets a passing prior art verdict')}.md"


# ----------------------------------------------------------------------------------------------- the action

def act(project_dir: Path, config: dict, settings: dict, rows: list, *, events: list, states: Callable[[list], dict],
        allocate: Callable[[str], str], prefix: Callable[[], Optional[str]],
        file: Callable[[str, str], dict], emit: Callable[[str, dict], None],
        escalate: Callable[[dict], None], say: Callable[[str], None], today: Optional[str] = None) -> dict:
    """One pass's verdict work: read what c14 holds, plan from the record, file and escalate. Every side effect is
    injected (the pass wires `filing.file_task`, the event store, the notifier), so the rule is tested without them.

    Returns the plan with `filed` added: `[{note, task_id, rel_path}]`.
    """
    if not settings.get("enabled", True):
        return {"file": [], "open": [], "exhausted": [], "refused": [], "filed": []}
    held = held_notes(rows, project_dir, config)
    if not held:
        return {"file": [], "open": [], "exhausted": [], "refused": [], "filed": []}
    ids = [p.get("task_id") for e in events if e.get("event_type") == EVENT_FILED
           for p in [e.get("payload") or {}] if p.get("task_id")]
    out = plan(held, events, states(ids) if ids else {}, settings["max_filings_per_note"])
    out["filed"] = []
    today = today or datetime.now(timezone.utc).date().isoformat()
    for item in out["open"]:
        say(f"verdict work: {item['note']} is held; its verdict task {str(item['task_id'])[:8]} is open")
    pre = None
    if out["file"]:
        pre = settings.get("prefix") or prefix()
        if pre is None:
            say("verdict work: no task prefix (no numbered task in the graph and dispatch.verdict_work.prefix unset); "
                "nothing filed")
    for item in out["file"] if pre else []:
        token = allocate(pre)
        content = render(item, token=token, project=Path(project_dir).name, date=today,
                         spend_tokens=settings["spend_tokens"])
        name = file_name(token, item, today)
        base = {"note": item["note"], "sha256": item["sha256"], "state": item["state"],
                "held_tasks": [t["task_id"] for t in item["tasks"]], "attempt": item["attempt"]}
        try:
            got = file(content, name)
        except FilingRefused as exc:
            emit(EVENT_REFUSED, {**base, "file": f"cc_tasks/{name}", "error": str(exc)[:2000]})
            say(f"verdict work: filing for {item['note']} was refused: {exc}")
            continue
        emit(EVENT_FILED, {**base, "task_id": got.get("artifact_id"), "rel_path": got.get("rel_path"),
                           "token": token})
        out["filed"].append({"note": item["note"], "task_id": got.get("artifact_id"), "rel_path": got.get("rel_path")})
        say(f"verdict work: filed {got.get('rel_path')} ({str(got.get('artifact_id'))[:8]}) for {item['note']} "
            f"({item['state']}), which holds {len(item['tasks'])} task(s) (AD-036-R38)")
    for item in out["exhausted"]:
        payload = {"note": item["note"], "sha256": item["sha256"], "state": item["state"],
                   "filed": item["filed"], "held_tasks": [t["task_id"] for t in item["tasks"]],
                   "max_filings_per_note": settings["max_filings_per_note"], "owner": "person"}
        emit(EVENT_EXHAUSTED, payload)
        escalate(payload)
        say(f"verdict work: {item['note']} is still held after {len(item['filed'])} verdict task(s); escalated to a "
            f"person (AD-036-R38)")
    return out
