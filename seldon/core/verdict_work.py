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
count R, held in squiddy's library graph). No verdict is waived, no refused task's file is edited, and no note is removed from a
Governing line: the work is filed, the hold stands until the note passes.

**Per family, one write, a stall counted (SEL-100, REVIEW-008 F-01, F-04, F-05).** c14 judges an addendum or
erratum by its family's verdict (AD-036-R40), so the work is keyed by the family (its base note) and two held members
get one filing whose Touches name every file of the family. The filing is recorded on the filed task's own
`artifact_created` (`verdict_work_for`, `verdict_work_sha256`), the write that registers it, and `plan` reads those
back from the graph beside the `prior_art_work_filed` events: the transactional-outbox rule that a side effect and
the record of it are one write, so an event append that fails after the filing cannot cause a second filing. A filed
task still `proposed` or `blocked` `stalled_after_s` after it was filed counts as an ended attempt, so a stalled
filing spends the budget and the escalation still rings.

**Not a new refusal.** Nothing here refuses anything. A filing that registration refuses is printed and recorded as
`prior_art_work_refused` (once per note bytes and reason), never retried in a loop and never blocking the pass.

**Off by default since SEL-130 (AD-036-R45, ADDENDUM 25).** c14 is no longer a hold (R44): a note without a passing
verdict is listed (`prior_art.unverified_notes`, `seldon go`) and corrected when it is next amended or by ordinary
backlog work, one at a time. The dispatcher stops filing verdict work by itself, so `dispatch.verdict_work.enabled`
defaults to false; a project that sets it true gets the filing above for the notes its candidates cite, read from the
row's `governing_unverified` (a row recorded before SEL-130 carries them as c14's `unverified`).
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Optional

#: The `dispatch:` sub-block these settings come from.
CONFIG_KEY = "verdict_work"
#: SEL-130 (AD-036-R45): the dispatcher files no verdict work by itself unless a project opts in.
ENABLED_DEFAULT = False
#: Filings per note before the note is escalated to a person. Two: the first agent's attempt, and one more after it
#: ended without a pass (a re-verify can pass where the environment has healed, as hazbrief-mcp's DN-019 did at
#: 2026-11-08 22:11). NO MEASURED BASIS beyond the census: every held FAIL it lists ended at the first agent's attempt.
MAX_FILINGS_PER_NOTE_DEFAULT = 2
#: The filed task's Spend estimate per note, in tokens. 150,000. SEL-140 (factory filing `b33fcbdd` item 4): set from
#: the measured verdict runs, not factory's build class template (0.55M, `scripts/estimate.py --from-state`), which
#: they used a fifth of. Measured at each task's last stop gate (factory DIAG-002, copied with its source to
#: `docs/evidence/above_band_at_registration/verdict_work_actuals.txt`): SEL-082 118,275 (one note), CTAI-040 93,464
#: (one), FAC-168 86,825 (one), SEL-094 395,137 over two sessions for three (131,712 a note). Per note: median 105,870,
#: max 131,712, n=4. The value is the max rounded up to the next 50,000 (reference-class forecasting, Flyvbjerg 2006:
#: the estimate is read off the class's actual outcomes, taken at its top with n this small); the stop gate's ceiling
#: (1.2x the estimate, 180,000 for one note) clears every run above. At it, a 13-note batch is 1.95M, under a 2.0M band.
SPEND_TOKENS_DEFAULT = 150_000
#: The Spend line's basis, rendered into each filed task: a reader of the task sees where the number came from.
SPEND_BASIS = ("measured verdict runs, 87k to 132k tokens a note (SEL-082, CTAI-040, FAC-168, SEL-094; SEL-140), "
               "`dispatch.verdict_work.spend_tokens` per note")

#: SEL-100 (F-04): a filed verdict task still in a `STALL_STATES` state this many seconds after it was filed counts as
#: an ended attempt. 24 h. Basis: the census (`docs/evidence/sel084/unverified_notes.md`) shows the hand recoveries
#: this replaces ended holds 3 to 6 hours after they began, and a launchable task launches within one poll interval
#: (`dispatch.poll_interval_s`, 300 s); four times the slowest hand recovery is past any launch delay seen. NO MEASURED
#: BASIS for how long a verdict task legitimately stays proposed: none has been observed doing so.
STALLED_AFTER_S_DEFAULT = 86_400
#: SEL-100 (F-07): the seconds registration waits for the verify it runs for a note with NO verdict (AD-036-R37);
#: past it the hold stands and this module's verdict work takes the note. 600 s. Basis: SEL-089 verified 139 notes,
#: median 55 s, p95 211 s, max 326 s (`docs/evidence/sel089/verify_checkpoint.jsonl`); one verify that rebuilt old
#: library releases took over 10 minutes (SEL-039, `scripts/sel089/verify_all.yaml`), and that one is left to the
#: verdict task rather than to a registration that MCP or a pass is waiting on.
REGISTRATION_VERIFY_TIMEOUT_S_DEFAULT = 600
#: The states a filed task sits in with nobody working on it; `accepted` and `in_progress` are being worked.
STALL_STATES = frozenset({"proposed", "blocked"})

#: SEL-100 (F-05): the properties the filed task is registered with, read back by `plan` from the graph.
PROP_FOR = "verdict_work_for"
PROP_SHA = "verdict_work_sha256"
#: SEL-100 (F-03): AD-036 is seldon's note. Qualified, so a consumer with its own `AD-036_*.md` does not resolve it
#: (`prior_art.governing_notes` resolves a `<repository>:` id only in the repository of that name).
GOVERNING_REF = "seldon:AD-036"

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
    """`dispatch.verdict_work`, validated, with defaults: `{enabled, max_filings_per_note, spend_tokens, prefix,
    stalled_after_s, registration_verify_timeout_s}`.

    Absent means OFF since SEL-130 (AD-036-R45): no task is held for a note's verdict any more, so there is no hold
    to clear, and the dispatcher files no verdict work by itself. `registration_verify_timeout_s` still bounds
    registration's verify (R37), whatever `enabled` says."""
    block = {} if block is None else block
    if not isinstance(block, dict):
        raise VerdictWorkConfigError(f"dispatch.{CONFIG_KEY} must be a mapping, got {block!r}")
    known = ("enabled", "max_filings_per_note", "spend_tokens", "prefix", "stalled_after_s",
             "registration_verify_timeout_s")
    unknown = set(block) - set(known)
    if unknown:
        raise VerdictWorkConfigError(f"dispatch.{CONFIG_KEY} has unknown key(s) {sorted(unknown)}; known: "
                                     f"{', '.join(known)}")
    enabled = block.get("enabled", ENABLED_DEFAULT)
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
    seconds = {}
    for key, default in (("stalled_after_s", STALLED_AFTER_S_DEFAULT),
                         ("registration_verify_timeout_s", REGISTRATION_VERIFY_TIMEOUT_S_DEFAULT)):
        v = block.get(key, default)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
            raise VerdictWorkConfigError(f"dispatch.{CONFIG_KEY}.{key} must be a positive number of seconds, "
                                         f"got {v!r}")
        seconds[key] = v
    return {"enabled": enabled, "max_filings_per_note": cap, "spend_tokens": spend, "prefix": prefix, **seconds}


# --------------------------------------------------------------------------------------------- what is held

def _c14_notes(rows: Iterable[dict]):
    """`(row, unverified entry)` for every governing note without a passing verdict a candidate cites: the row's
    `governing_unverified` (SEL-130), or c14's `unverified` on a row built before it."""
    for row in rows:
        if not row.get("candidate"):
            continue
        listed = row.get("governing_unverified")
        if listed is None:
            c14 = (row.get("criteria") or {}).get("c14")
            listed = [] if not c14 or c14.get("ok", True) else c14.get("unverified") or []
        for u in listed:
            if u.get("note"):
                yield row, u


def any_held(rows: Iterable[dict]) -> bool:
    """Does c14 hold any candidate on a named note? The pass's cheap test before it reads the ledger or the store."""
    return next(_c14_notes(rows), None) is not None


def family_files(project_dir: Path, note: str) -> list[str]:
    """The family `note` heads, as project-relative paths: the note, then its addenda and errata (`prior_art.addenda_of`,
    the members `judge_family` reads). A note with none is a family of one."""
    from seldon.core import prior_art as pa

    root = Path(project_dir) / note
    return [note] + [p.resolve().relative_to(Path(project_dir).resolve()).as_posix() for p in pa.addenda_of(root)]


def family_sha256(project_dir: Path, files: list[str]) -> str:
    """What the family's work is keyed by for `refused` and `exhausted` (once per note bytes): the head's own sha256 for
    a family of one, which is what every filing recorded before SEL-100 carries; otherwise the sha256 of every member's
    path and sha256, so a change to ANY member is new bytes, as `judge_family` reads them."""
    import hashlib

    from seldon.core import prior_art as pa

    shas = [(f, pa._sha((Path(project_dir) / f).read_bytes())) for f in files]
    if len(shas) == 1:
        return shas[0][1]
    return hashlib.sha256("\n".join(f"{f} {h}" for f, h in shas).encode("utf-8")).hexdigest()


def held_notes(rows: Iterable[dict], project_dir: Path, config: dict) -> list[dict]:
    """The note families c14 holds candidates on, one entry per family:
    `{note, members, files, sha256, state, problems, tasks}`.

    `note` is the family's head (the base note an addendum or erratum belongs to, or the note itself), `members` the
    notes c14 named on the held rows, `files` every file of the family (head first), `sha256` `family_sha256`. Keyed by
    family because c14 judges a member by its family's verdict (SEL-095, AD-036-R40): two held members of one family
    are one piece of work (SEL-100, REVIEW-008 F-01).

    `state` is `fail` (a recorded FAIL for the family's current bytes) or `missing` (no verdict for them). A gate row
    that could not be evaluated (note None) names no note to work on and is left to the stuck alarm. The verdict is
    read here, not taken from the row's text, so the decision rests on the ledger c14 reads."""
    from seldon.core import prior_art as pa

    by_note: dict = {}
    for row, u in _c14_notes(rows):
        by_note.setdefault(u["note"], []).append(
            {"task_id": row.get("task_id"), "name": row.get("name"), "source_file": row.get("source_file")})
    if not by_note:
        return []
    have = pa.verdicts(project_dir, config)
    s = pa.settings(project_dir, config)
    families: dict = {}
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
        head = row.get("family") or note
        fam = families.setdefault(head, {"note": head, "members": [], "tasks": [], "state": "missing",
                                         "problems": [], "_family": bool(row.get("family"))})
        fam["members"].append(note)
        seen = {t["task_id"] for t in fam["tasks"]}
        fam["tasks"].extend(t for t in tasks if t["task_id"] not in seen)
        if v is not None and fam["state"] == "missing":
            fam["state"], fam["problems"] = "fail", list(v.get("problems") or [])
    out = []
    for head, fam in sorted(families.items()):
        # A member whose base does not resolve is judged as itself (`base_of`), so it is a family of one; a base note
        # named directly is judged by `judge`, but its family's verdict is the one recorded under it, so its work is
        # the family's.
        head_path = Path(project_dir) / head
        is_family = fam.pop("_family") or (not pa.is_family_member(head_path.name) and bool(pa.addenda_of(head_path)))
        files = family_files(project_dir, head) if is_family else [head]
        out.append({**fam, "files": files, "sha256": family_sha256(project_dir, files)})
    return out


# ------------------------------------------------------------------------------------------------- the plan

def plan(held: list[dict], events: Iterable[dict], states: dict, max_filings: int, *,
         filings_in_graph: Iterable[dict] = (), now=None, stalled_after_s: Optional[float] = None) -> dict:
    """Decide, from the record alone, what each held family gets: `{file, open, exhausted, refused}` lists of entries.

    - `open`: a verdict task filed for the family has not ended (its state is not in `ENDED_STATES`) and has not
      stalled. Nothing is filed: one agent works on one family at a time.
    - `refused`: this family's current bytes already had a filing refused at registration. Not re-filed every pass; a
      change to any of its files (new bytes) tries again.
    - `exhausted`: `max_filings` filings for the family have ended (or stalled) and it is still held. Escalated once
      per family bytes.
    - `file`: everything else.

    A filing is the family's when it names the family's head or any member c14 named (filings recorded before SEL-100
    name the member). Filings are read from two records, deduplicated by task id: the store's `prior_art_work_filed`
    events, and `filings_in_graph`, the tasks registered with `verdict_work_for` (`{task_id, note, sha256, state,
    created_at}`), which the registration itself wrote (SEL-100, F-05).

    A filing still in a `STALL_STATES` state more than `stalled_after_s` after it was filed (`now` minus the event's
    `timestamp` or the task's `created_at`) has stalled and counts as an ended attempt (SEL-100, F-04). Without `now`
    and `stalled_after_s` no filing stalls.

    `states` maps a filed task's id to its graph state (absent or None: never registered, treated as ended).
    """
    filed: dict = {}            # task_id -> {task_id, note, filed_at}
    exhausted: set = set()
    refused: set = set()
    states = dict(states)
    for e in events:
        t, p = e.get("event_type"), e.get("payload") or {}
        if t == EVENT_FILED and p.get("note"):
            key = p.get("task_id") or f"event:{len(filed)}"
            filed.setdefault(key, {**p, "filed_at": e.get("timestamp")})
        elif t == EVENT_EXHAUSTED and p.get("note"):
            exhausted.add((p["note"], p.get("sha256")))
        elif t == EVENT_REFUSED and p.get("note"):
            refused.add((p["note"], p.get("sha256")))
    for g in filings_in_graph:
        if not g.get("task_id") or not g.get("note"):
            continue
        filed.setdefault(g["task_id"], {"task_id": g["task_id"], "note": g["note"], "sha256": g.get("sha256"),
                                        "filed_at": g.get("created_at")})
        if g.get("state") is not None:
            states.setdefault(g["task_id"], g["state"])
    from seldon.core.timestamps import parse_ts
    now_dt = parse_ts(now)

    def stalled(f: dict) -> bool:
        if now_dt is None or stalled_after_s is None or states.get(f.get("task_id")) not in STALL_STATES:
            return False
        at = parse_ts(f.get("filed_at"))
        return at is not None and (now_dt - at).total_seconds() > stalled_after_s

    out = {"file": [], "open": [], "exhausted": [], "refused": []}
    for h in held:
        names = {h["note"], *h.get("members", ())}
        mine = sorted((f for f in filed.values() if f.get("note") in names),
                      key=lambda f: str(f.get("filed_at") or ""))
        running = [f for f in mine if states.get(f.get("task_id")) not in ENDED_STATES | {None} and not stalled(f)]
        bytes_seen = {(n, h["sha256"]) for n in names}
        if running:
            out["open"].append({**h, "task_id": running[-1].get("task_id")})
        elif bytes_seen & refused:
            out["refused"].append(h)
        elif len(mine) >= max_filings:
            if not bytes_seen & exhausted:
                out["exhausted"].append({**h, "filed": [f.get("task_id") for f in mine],
                                         "stalled": [f.get("task_id") for f in mine if stalled(f)]})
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

    The Governing line names `seldon:AD-036` (R1, R4, R38) and never the held note: c14 must not hold the work that
    clears it, in seldon or in a consumer with an `AD-036_*.md` of its own (SEL-100, F-03). `item` is a `held_notes`
    entry: one per family, so `**Touches:**` names every file of the family (SEL-100, F-01).
    """
    note, sha = item["note"], item["sha256"]
    files = item.get("files") or [note]
    members = [m for m in item.get("members") or [] if m != note]
    label = label_of(note)
    evidence = f"docs/evidence/{token.lower().replace('-', '')}"
    held = ", ".join(f"`{str(t['task_id'])[:8]}` ({t.get('name') or t.get('source_file') or '?'})"
                     for t in item["tasks"])
    via = (f" through {', '.join(f'`{m}`' for m in members)}, judged by its family's verdict (AD-036-R40)"
           if members else "")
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
        f"(`governing_unverified`) holds {held} on `{note}`{via} (sha256 `{sha[:12]}`).",
        f"**Governing:** {GOVERNING_REF} (R1: a note carries External and Internal prior art with receipts; R4: a note governs "
        "a task only with a passing verdict for its current bytes; R38: this filing). No new decision.",
        "**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).",
        "**Model:** primary",
        f"**Spend:** est. {spend}M tokens. Basis: {SPEND_BASIS}.",
        "**Parts:** A 1.",
        "**Network:** none",
        "**Exclusive:** no",
        f"**Touches:** {', '.join(files)}, {evidence}/, state/",
        "",
        f"`{note}`{via} holds {held}. {found}{again}",
        "",
        "## Part A: do the missing work",
        "",
        f"1. Run `seldon prior-art verify {note}` and read what it reports. Write its output to "
        f"`{evidence}/verify_before.txt`. If it PASSES unchanged (a receipt that could not be run before may run now: "
        f"hazbrief-mcp's DN-019 failed and then passed on the same bytes on 2026-11-08), the verdict is recorded: say "
        f"so in the RESULT and stop.",
        "2. Read the note's `## Prior art` section and list each receipt the verify failed and each external item "
        "cited from memory.",
        "3. Run the internal and graph arms (`seldon prior-art search --internal`, `--graphs`), one query at a time, "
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
        file: Callable[[str, str, dict], dict], emit: Callable[[str, dict], None],
        escalate: Callable[[dict], None], say: Callable[[str], None], today: Optional[str] = None,
        filings_in_graph: Callable[[], list] = lambda: [], now=None) -> dict:
    """One pass's verdict work: read what c14 holds, plan from the record, file and escalate. Every side effect is
    injected (the pass wires `filing.file_task`, the event store, the notifier), so the rule is tested without them.

    `file(content, name, properties)` writes, commits and registers the task with `properties` on its
    `artifact_created`; `filings_in_graph()` returns the tasks registered with `verdict_work_for` (`plan`'s
    `filings_in_graph`).

    Returns the plan with `filed` added: `[{note, task_id, rel_path}]`.
    """
    if not settings.get("enabled", True):
        return {"file": [], "open": [], "exhausted": [], "refused": [], "filed": []}
    held = held_notes(rows, project_dir, config)
    if not held:
        return {"file": [], "open": [], "exhausted": [], "refused": [], "filed": []}
    ids = [p.get("task_id") for e in events if e.get("event_type") == EVENT_FILED
           for p in [e.get("payload") or {}] if p.get("task_id")]
    out = plan(held, events, states(ids) if ids else {}, settings["max_filings_per_note"],
               filings_in_graph=filings_in_graph(), now=now or datetime.now(timezone.utc),
               stalled_after_s=settings["stalled_after_s"])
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
            # SEL-100 (F-05): the filing is recorded by the registration's own `artifact_created`, the write that
            # makes the task, so the next pass's `plan` sees it whether or not the event below lands.
            got = file(content, name, {PROP_FOR: item["note"], PROP_SHA: item["sha256"]})
        except FilingRefused as exc:
            emit(EVENT_REFUSED, {**base, "file": f"cc_tasks/{name}", "error": str(exc)[:2000]})
            say(f"verdict work: filing for {item['note']} was refused: {exc}")
            continue
        try:
            emit(EVENT_FILED, {**base, "task_id": got.get("artifact_id"), "rel_path": got.get("rel_path"),
                               "token": token})
        except Exception as exc:                                    # noqa: BLE001
            # Not swallowed: printed, and the filing stands on its registration (`verdict_work_for`), which `plan`
            # reads. Letting it propagate would end the pass's verdict work before the other families' filings
            # and escalations, for an audit line the bound no longer depends on.
            say(f"verdict work: {got.get('rel_path')} was filed and registered, but its {EVENT_FILED} event was not "
                f"recorded ({type(exc).__name__}: {exc}); the registration's {PROP_FOR} carries the filing")
        out["filed"].append({"note": item["note"], "task_id": got.get("artifact_id"), "rel_path": got.get("rel_path")})
        say(f"verdict work: filed {got.get('rel_path')} ({str(got.get('artifact_id'))[:8]}) for {item['note']} "
            f"({item['state']}), which holds {len(item['tasks'])} task(s) (AD-036-R38)")
    for item in out["exhausted"]:
        payload = {"note": item["note"], "sha256": item["sha256"], "state": item["state"],
                   "filed": item["filed"], "stalled": item.get("stalled", []), "held_tasks": [t["task_id"] for t in item["tasks"]],
                   "max_filings_per_note": settings["max_filings_per_note"], "owner": "person"}
        emit(EVENT_EXHAUSTED, payload)
        escalate(payload)
        say(f"verdict work: {item['note']} is still held after {len(item['filed'])} verdict task(s); escalated to a "
            f"person (AD-036-R38)")
    return out
