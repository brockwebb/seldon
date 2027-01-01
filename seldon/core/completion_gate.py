"""AD-034-R41 as amended by ADDENDUM 15: the guard on a ResearchTask's move into `completed` (SEL-062).

**Why this exists.** SEL-058 (AD-034-R41) made `seldon cc complete` refuse a task the dispatcher blocked unless a
passing full gate of main's tree is on record; REVIEW-001 F-02 put the MCP tool's completion on the same function.
REVIEW-001 F-16 found the rest of the machine's ways to `completed`: `seldon task close` and the MCP
`seldon_task_close` walk a blocked task there through `artifacts.walk_to_completed`, and `seldon task update` steps it
`blocked -> in_progress -> completed`. None of them called R41. F-21 found that the evidence was a gate of main's tree
alone, so a blocked task whose branch never reached main completed on main's unrelated green.

**The rule.** A guard belongs to the transition, not to the commands that happen to take it (guard conditions on
state-machine transitions: OMG SysML v2 and KerML, UML statecharts). `artifacts.plan_task_transition`, the one
planner every ResearchTask move goes through, calls `guard` for every move into `completed`:

* A task is held when it is `blocked` now, or when its newest move into `blocked` comes after its newest
  `dispatch_launched` (REVIEW-001 F-04), in a project with a dispatch block, and only when the dispatcher launched it
  (REVIEW-002 F-07, SEL-070): a person's block of a task never launched is not the dispatcher's.
* A held task passes on a passing, clean, full `gate_run` of the tree the dispatch branch holds now (F-03), AND when
  its own dispatch branch on record has every commit's patch on that branch (`git cherry`: a rebased or cherry-picked
  commit is recognised by its patch id, the way work reaches main by hand). The record's id is stored on the task as
  `completion_gate`.
* SEL-125 (ADDENDUM 27), SEL-328 (ADDENDUM 59): a held task whose newest finish after its newest launch records a
  merge, with its commit on the dispatch branch, passes on that merge (`merged_finish`): the dispatcher merged it and
  blocked it at the same finish (`return_unfiled (merged)`), so only its return was owed. The merge is judged as
  `merge_completion` judges it at the finish, save evidence since ruled short (`ruled_short`), and on evidence narrower
  than a full gate the guard also asks that the return is filed. The completion records the merge commit as
  `completion_merge` beside the gate.
* The dispatcher's own completion after a merge passes `completion={"by": "merge", ...}`: that merge was made on R26's
  evidence. The operator's `seldon cc complete --ungated "<reason>"` passes `{"by": "ungated", "reason": ...}`, and
  the reason is stored as `completed_ungated`.
* Otherwise the move is refused (`artifacts.R41Refused`) before anything is written: `blocked_ungated` with no
  evidence, `branch_not_on_main` naming the branch and its commits that main lacks.

This module is core, not a command: the CLI's and the MCP tool's completions keep calling `r41_completion` for their
early, friendly refusal (`seldon.commands.cc` re-exports it), and the guard repeats the check at the transition.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from seldon.core.stations import LANDED_OUTCOMES as _LANDED_OUTCOMES

#: The refusals (AD-034-R41 as amended).
REFUSED_UNGATED = "blocked_ungated"
REFUSED_BRANCH = "branch_not_on_main"
#: The records that name a dispatched task's branch, read in file order so the newest wins.
BRANCH_EVENTS = ("dispatch_worktree_named", "dispatch_finished", "worktree_kept")
#: How many of a branch's unmerged commits a refusal names.
UNMERGED_SHOWN = 5
#: SEL-125 (ADDENDUM 27): the finish outcomes whose recorded merge R41 reads as the dispatcher's. `merged` is the
#: dispatcher's own completion; `return_unfiled` merged with every declared Part (the round reads Parts before the
#: return, ADDENDUM 25) and owed only its return. `parts_not_in_merge` is not one: its merge lacks a Part.
#: SEL-135 (REVIEW-012 F-01): derived from the one "landed on main" definition, `stations.LANDED_OUTCOMES`, and kept a
#: named narrower subset of it, because what lands is not what completes (AD-034 ADDENDUM 25). A landed outcome added
#: there is not admitted here unless it is also named here.
MERGED_FINISH_OUTCOMES = tuple(o for o in _LANDED_OUTCOMES if o in ("merged", "return_unfiled"))


def blocked_since_launch(events: list, artifact_id: str) -> bool:
    """REVIEW-001 F-04: whether the task's newest move INTO `blocked` comes after its newest `dispatch_launched`.

    R41 is about a task the dispatcher blocked and did not merge: whatever reached main did so by hand. Its state at
    completion is not the test, because `seldon task update --state in_progress` steps a task out of `blocked` and
    `cc complete` would then never see it. A redrive the dispatcher launched again is not held: that launch's own finish
    gates and merges it (AD-034-R26). The event store is append-only, so file order is the order of record."""
    blocked_at = launched_at = -1
    for i, e in enumerate(events):
        q = e.get("payload") or {}
        if e.get("event_type") == "artifact_state_changed" and q.get("artifact_id") == artifact_id \
                and q.get("to_state") == "blocked":
            blocked_at = i
        elif e.get("event_type") == "dispatch_launched" and q.get("task_id") == artifact_id:
            launched_at = i
    return blocked_at > launched_at


def r41_held(events: list, artifact_id: str, current_state: str | None) -> bool:
    """SEL-070 (REVIEW-002 F-07, AD-034-R41 as amended by ADDENDUM 17): whether R41 holds this task's completion.

    R41 is about a task the DISPATCHER blocked, so only a task with a `dispatch_launched` on record is held: blocked
    now, or blocked after its newest launch (F-04). A task a person blocked for an external reason and the dispatcher
    never launched was held before (a block with no launch read as `blocked_at > -1`), asking a full gate of main or
    `--ungated` for a block the dispatcher did not make."""
    launched = any(e.get("event_type") == "dispatch_launched" and (e.get("payload") or {}).get("task_id") == artifact_id
                   for e in events)
    if not launched:
        return False
    return current_state == "blocked" or blocked_since_launch(events, artifact_id)


def task_branch(events: list, artifact_id: str) -> str | None:
    """The dispatch branch the newest launch, finish or kept-worktree record names for the task, or None."""
    branch = None
    for e in events:
        q = e.get("payload") or {}
        if e.get("event_type") in BRANCH_EVENTS and q.get("task_id") == artifact_id and q.get("branch"):
            branch = q["branch"]
    return branch


def branch_on_main(primary: Path, main: str, branch: str) -> tuple:
    """`(on_main, unmerged, why)`: whether every commit on `branch` has its patch on `main` (`git cherry`).

    `why` is set when the question cannot be answered: a branch that no longer resolves (deleted after a hand merge) is
    not shown to have reached main, so it is not on main here, and the operator's `--ungated` is the remedy."""
    ref = subprocess.run(["git", "-C", str(primary), "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"],
                         capture_output=True, text=True)
    if ref.returncode != 0:
        return False, [], f"the branch `{branch}` no longer resolves in {primary}"
    out = subprocess.run(["git", "-C", str(primary), "cherry", main, branch], capture_output=True, text=True)
    if out.returncode != 0:
        return False, [], f"`git cherry {main} {branch}` failed: {(out.stderr or '').strip()[-200:]}"
    unmerged = [ln[2:].strip() for ln in out.stdout.split("\n") if ln.startswith("+ ")]
    if unmerged:
        # SEL-256 (filing 22d92b9b): a `+` commit whose only difference from a copy on main is store lines
        # `kept_events_reconciled` already put on main is on main.
        unmerged, why = reconciled_patch_on_main(primary, main, branch, unmerged)
        if why:
            return False, unmerged, why
    return not unmerged, unmerged, None


#: SEL-256: how a commit's patch is printed for `git patch-id`. Fixed prefixes, no colour, no external diff, textconv
#: or rename detection, so neither side's text depends on a user's git config, and both sides are printed alike.
PATCH_LOG_ARGS = ("log", "-p", "--no-merges", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
                  "--src-prefix=a/", "--dst-prefix=b/", "--format=commit %H")
#: SEL-273 (REVIEW-016 F-09): how a patch is decoded and handed back to git. A patch holds the bytes of the files it
#: changes, and a repository may hold text that is not UTF-8: read strictly, one Latin-1 file raised out of
#: `branch_on_main`, which promises a reason. A byte that is not UTF-8 is carried through as itself, so two patches
#: that differ in one still differ.
PATCH_TEXT = {"encoding": "utf-8", "errors": "surrogateescape"}
_HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)$")


def _commits(text: str) -> dict:
    """`{sha: patch}` from `PATCH_LOG_ARGS` output: each `commit <sha>` header line starts one commit's patch."""
    out: dict = {}
    for part in re.split(r"(?m)^(?=commit [0-9a-f]{7,}$)", text):
        if part.startswith("commit "):
            head, _, body = part.partition("\n")
            out[head[len("commit "):].strip()] = body
    return out


def without_lines(patch: str, store_rel: str, drop: set) -> tuple[str, int]:
    """SEL-256: `(patch, removed)`: `patch` with every added line of the store file whose text is in `drop` removed.

    A hunk's counts are rewritten for what is left; a hunk with no change left is dropped, and a file section with no
    hunk left is dropped whole. Only `+` lines of `store_rel` are touched: any other line, a removed store line, or an
    added store line not in `drop` stays and still differs."""
    marker = f"diff --git a/{store_rel} b/{store_rel}"
    sections = re.split(r"(?m)^(?=diff --git )", patch)
    out, removed = [], 0
    for sec in sections:
        if sec.split("\n", 1)[0] != marker:
            out.append(sec)
            continue
        lines = sec.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        head, hunks = [], []
        for ln in lines:
            if ln.startswith("@@"):
                hunks.append([ln, []])
            elif hunks:
                hunks[-1][1].append(ln)
            else:
                head.append(ln)
        kept = []
        for header, body in hunks:
            left = [ln for ln in body if not (ln.startswith("+") and ln[1:] in drop)]
            gone = len(body) - len(left)
            removed += gone
            if not any(ln[:1] in ("+", "-") for ln in left):
                continue
            if gone:
                m = _HUNK.match(header)
                if m is None:
                    # Not a header git writes; keep the section unfiltered rather than guess at it (fail closed).
                    return patch, 0
                old_n = sum(1 for ln in left if ln[:1] in (" ", "-"))
                new_n = sum(1 for ln in left if ln[:1] in (" ", "+"))
                header = f"@@ -{m.group(1)},{old_n} +{m.group(2)},{new_n} @@{m.group(3)}"
            kept.append("\n".join([header, *left]))
        if kept:
            out.append("\n".join([*head, *kept]) + "\n")
    return "".join(out), removed


def _patch_ids(primary: Path, patches: dict) -> tuple[dict, str | None]:
    """`({sha: patch id}, why)`: `git patch-id --stable` over `{sha: patch}`; a patch with no diff gets no id."""
    text = "".join(f"commit {sha}\n{body}" for sha, body in patches.items())
    out = subprocess.run(["git", "-C", str(primary), "patch-id", "--stable"], input=text, capture_output=True,
                         **PATCH_TEXT)
    if out.returncode != 0:
        return {}, f"`git patch-id` failed: {(out.stderr or '').strip()[-200:]}"
    ids = {}
    for ln in out.stdout.split("\n"):
        pid, _, sha = ln.partition(" ")
        if sha:
            ids[sha.strip()] = pid
    return ids, None


def reconciled_patch_on_main(primary: Path, main: str, branch: str, unmerged: list) -> tuple[list, str | None]:
    """SEL-256 (answering factory filing 22d92b9b; AD-038-R25): `(still unmerged, why)` for `git cherry`'s `+` commits.

    `kept_events_reconciled` appends a kept branch's store lines to main byte for byte. A later cherry-pick of a commit
    that carried them finds that hunk already on main, so main's copy has a different patch id (git-patch-id(1): the
    id is a hash of the diff) and `git cherry` prints `+` although the whole change is on main. Here each `+` commit's
    patch has the lines main's store holds under an id a reconcile record names (`kept_events.reconciled_lines`)
    removed, and its patch id is compared with the ids of main's commits since the fork, filtered alike (what
    `git cherry` compares, git-cherry(1)). A commit whose patch matches, or that held nothing but such lines, is on
    main. Every other difference still counts: another line, a store line no record names, or a named id whose line
    is not main's byte for byte. A store outside the tree (`common_dir`) is never in a diff, so nothing changes there.
    `why` is set when a git read fails; the commits are then left as `git cherry` read them (fail closed)."""
    from seldon.core import events as EV
    from seldon.core import kept_events as KE

    try:
        if not EV.store_in_tree(primary):
            return unmerged, None
        store_rel = EV.store_relpath({EV.CONFIG_BLOCK: EV.store_block(primary)})
    except EV.EventStoreConfigError as exc:
        return unmerged, f"the event store block does not load, so reconciled lines cannot be read: {exc}"
    marker = f"diff --git a/{store_rel} b/{store_rel}\n"

    shown = subprocess.run(["git", "-C", str(primary), *PATCH_LOG_ARGS, "--no-walk", *unmerged],
                           capture_output=True, **PATCH_TEXT)
    if shown.returncode != 0:
        return unmerged, f"`git log -p` of {branch}'s commits failed: {(shown.stderr or '').strip()[-200:]}"
    if marker not in shown.stdout:
        return unmerged, None   # no `+` commit touches the store: git cherry's answer stands, no store read
    drop = KE.reconciled_lines(Path(primary) / store_rel)
    if not drop:
        return unmerged, None
    filtered = {}
    for sha, patch in _commits(shown.stdout).items():
        body, removed = without_lines(patch, store_rel, drop)
        if removed:
            filtered[sha] = body
    if not filtered:
        return unmerged, None
    resolved = {sha for sha, body in filtered.items() if "diff --git " not in body}   # nothing but reconciled lines
    rest = {sha: body for sha, body in filtered.items() if sha not in resolved}
    if rest:
        mine, why = _patch_ids(primary, rest)
        if why:
            return unmerged, why
        # Only main's commits that touch a path one of these commits touches can share its patch.
        paths = sorted({ln[len("diff --git a/"):].split(" b/", 1)[0]
                        for body in rest.values() for ln in body.split("\n") if ln.startswith("diff --git a/")})
        cand = subprocess.run(["git", "-C", str(primary), "log", "--no-merges", "--format=%H", f"{branch}..{main}",
                               "--", *paths], capture_output=True, text=True)
        if cand.returncode != 0:
            return unmerged, f"`git log {branch}..{main}` failed: {(cand.stderr or '').strip()[-200:]}"
        shas = cand.stdout.split()
        if shas:
            theirs = subprocess.run(["git", "-C", str(primary), *PATCH_LOG_ARGS, "--no-walk", "--stdin"],
                                    input="\n".join(shas) + "\n", capture_output=True, **PATCH_TEXT)
            if theirs.returncode != 0:
                return unmerged, f"`git log -p` of {main}'s commits failed: {(theirs.stderr or '').strip()[-200:]}"
            main_ids, why = _patch_ids(primary, {sha: without_lines(body, store_rel, drop)[0]
                                                 for sha, body in _commits(theirs.stdout).items()})
            if why:
                return unmerged, why
            on_main = set(main_ids.values())
            resolved |= {sha for sha, pid in mine.items() if pid in on_main}
    return [sha for sha in unmerged if sha not in resolved], None


def newest_finish(events: list, artifact_id: str) -> dict | None:
    """SEL-125: the task's newest `dispatch_finished` after its newest `dispatch_launched`, or None.

    A redrive is a new launch, read by its own finish only (F-04): a merge an earlier launch recorded says nothing of
    what the redrive did, and a redrive with no finish yet has none to read."""
    from seldon.core.dispatch import EVENT_FINISHED, EVENT_LAUNCHED
    found = None
    for e in events:
        if (e.get("payload") or {}).get("task_id") != artifact_id:
            continue
        if e.get("event_type") == EVENT_LAUNCHED:
            found = None
        elif e.get("event_type") == EVENT_FINISHED:
            found = e
    return found


def commit_on_branch(primary: Path, branch: str, commit: str) -> bool:
    """Whether `commit` is an ancestor of (or is) `branch`'s tip in `primary` (`git merge-base --is-ancestor`).

    The merge round fast-forwards the dispatch branch to the commit its finish records, so that commit stays on the
    branch unless the branch was rewritten. A commit or branch that does not resolve is not shown to be on it."""
    out = subprocess.run(["git", "-C", str(primary), "merge-base", "--is-ancestor", commit, branch],
                         capture_output=True, text=True)
    return out.returncode == 0


#: SEL-132: what `dispatch_stations._stop_gate_plan` records as a full plan's `deferred` (the Stop hook does not run a
#: full gate; it hands it to the merge round, which runs it under the gate's own timeout).
DEFERRED_TO_MERGE_ROUND = "merge_round"


def deferred_full_tier(stop_gate_record: dict | None) -> bool:
    """SEL-132: whether a `stop_gate` event's payload records that its plan was full and deferred to the merge round
    (`gate: {tier: full, deferred: merge_round}`). None, or a record with no plan, deferred nothing.

    SEL-293 (AD-034-R26 as amended by Amendment 51.9): only a tier the task's header asked for (`requested: ...`) is
    owed in full. A deferral recorded for any other cause (`deferred_plan`) is planned by the round itself, bounded."""
    return deferred_plan(stop_gate_record) and str(stop_gate_record["gate"].get("reason") or "").startswith("requested")


def deferred_plan(stop_gate_record: dict | None) -> bool:
    """SEL-293: whether the Stop gate handed its plan to the merge round, whatever the cause: the gate it stood for did
    not run, so the session's own checks are no evidence for the merge (Amendment 51.9)."""
    from seldon.core import gate_plan as GP
    plan = (stop_gate_record or {}).get("gate") or {}
    return plan.get("tier") == GP.TIER_FULL and plan.get("deferred") == DEFERRED_TO_MERGE_ROUND


def scoped_gate_red(stop_gate_record: dict | None) -> bool:
    """SEL-392: whether the session's last Stop gate ran the project's scoped gate and it did not pass (red or timed
    out). The pass's re-gate of a kept branch runs the task's `check:` lines and not that gate, so without this six
    branches merged on checks that had never been what failed (docs/evidence/a_round_that_changed_nothing)."""
    from seldon.core import gate_plan as GP
    outcome = ((stop_gate_record or {}).get("gate") or {}).get("outcome")
    return outcome is not None and outcome != GP.OUTCOME_PASS


def only_the_scoped_gate_failed(stop_gate_record: dict | None) -> bool:
    """SEL-392: whether that gate is the one row the last Stop round failed on: no check, no dirt, no missing section."""
    return scoped_gate_red(stop_gate_record) and len(stop_gate_record.get("failed") or []) == 1


def stop_gate_record(events: list, finish: dict) -> dict | None:
    """SEL-132: the payload of the `stop_gate` event the finish's Stop gate reading names (`stop_gate.event_id`,
    SEL-072), or None when the reading names none (recorded before SEL-072, or no Stop gate ran) or the store does not
    hold it. The reading copies the verdict and the check counts, not the plan; the plan is on the event."""
    eid = (finish.get("stop_gate") or {}).get("event_id")
    if not eid:
        return None
    for e in reversed(events):
        if e.get("event_id") == eid:
            return e.get("payload") or {}
    return None


def short_of(evidence: dict, stop_gate_record: dict | None) -> str | None:
    """What the gate was that a merge's evidence falls short of, in words for a refusal, or None when it does not: the
    one definition the round (`dispatch_worktree.gate_evidence`) and R41 (`merged_finish`, SEL-328) both read, the first
    through `ruled_short`. Each cause has its own words (SEL-396): a refusal that named the deferral for all of them was
    wrong over a red scoped gate.

    SEL-132: where the task asked for the full tier, anything but a passing full gate of the tip. SEL-293 (Amendment
    51.9): for a deferral of any other cause, the session's own checks (`stop_gate`, `kept_regate`). SEL-392: over a
    scoped gate that ran and did not pass, the kept branch's re-run checks (`kept_regate`): they are not that gate."""
    from seldon.core import gate_plan as GP
    deferred = ("its Stop gate had deferred the gate to the merge round, so that evidence is short of the gate that was "
                "due (SEL-132, AD-034-R26 as amended)")
    source = evidence.get("source")
    if deferred_full_tier(stop_gate_record):
        return None if GP.full_pass_evidence(evidence) else deferred
    if source == "kept_regate" and scoped_gate_red(stop_gate_record):
        gate = stop_gate_record["gate"]
        files = ", ".join(gate.get("failed_files") or [])
        return (f"its session's scoped gate had not passed (`{gate['outcome']}`{f' on {files}' if files else ''}), so "
                f"the kept branch's re-run checks are short of that gate (SEL-392, AD-034-R26 as amended)")
    return deferred if deferred_plan(stop_gate_record) and source in ("stop_gate", "kept_regate") else None


def ruled_short(evidence: dict, stop_gate_record: dict | None) -> bool:
    """Whether a merge's evidence is less than the gate that was due (`short_of`)."""
    return short_of(evidence, stop_gate_record) is not None


def blocked_after(events: list, artifact_id: str, finish: dict) -> bool:
    """SEL-328: whether the task moved into `blocked` after `finish` was recorded. The dispatcher blocks a task before
    it records the finish, so a later block is another one, written for another reason."""
    after = False
    for e in events:
        q = e.get("payload") or {}
        if e is finish:
            after = True
        elif after and e.get("event_type") == "artifact_state_changed" and q.get("artifact_id") == artifact_id \
                and q.get("to_state") == "blocked":
            return True
    return False


def _record_refusal(events: list, evidence: dict, kind: str, ref: str) -> str | None:
    """Why the record a merge's evidence names does not bear it out, or None. The finish carries a summary; the record
    in the store is what ran. A pass ledger's line is in the project's repository, not in the store, and is not read.

    A `gate_recorded` event (SEL-331) passed when its newest line for the commit the evidence names did: the merge
    round decides on that line (`gate_record_rule.coverage_decision`), whatever the command's exit was."""
    from seldon.core import gate_plan as GP
    from seldon.core import gate_record as GR

    if kind == "gate_run":
        q = next((e.get("payload") or {} for e in GP.runs(events) if e.get("event_id") == ref), None)
        if q is None:
            return f"its gate_run `{ref}` is not in the store"
        full = GP.full_pass_evidence(evidence)
        if q.get("outcome") != GP.OUTCOME_PASS or q.get("dirty") or (full and q.get("tier") != GP.TIER_FULL):
            return (f"its gate_run `{ref}` is not a passing, clean{', full' if full else ''} gate (tier "
                    f"{q.get('tier')!r}, outcome {q.get('outcome')!r}, dirty {bool(q.get('dirty'))})")
    elif kind == "stop_gate":
        q = next((e.get("payload") or {} for e in events if e.get("event_id") == ref), None)
        if q is None or q.get("verdict") != "pass":
            return f"its stop_gate `{ref}` is " + ("not in the store" if q is None else f"{q.get('verdict')!r}")
    elif kind == "regate":
        q = next((e["payload"] for e in events if _dict(e.get("payload")).get("regate_id") == ref), None)
        if q is None or q.get("outcome") != "pass":
            return f"its regate `{ref}` is " + ("not in the store" if q is None else f"{q.get('outcome')!r}")
    elif kind == GR.EVENT_RECORDED:
        q = next((_dict(e.get("payload")) for e in events
                  if e.get("event_id") == ref and e.get("event_type") == GR.EVENT_RECORDED), None)
        if q is None:
            return f"its {kind} `{ref}` is not in the store"
        commit = _coverage(evidence).get("recorded")
        line = next((x for x in reversed(q.get("lines") or []) if x[0] == commit), None)
        if line is None or line[1] is not True:
            return (f"its {kind} `{ref}` holds " + ("no line" if line is None else "a failing line")
                    + f" for the commit it names ({str(commit)[:12]})")
    return None


def merged_finish(primary: Path, branch: str, events: list, artifact_id: str) -> tuple[dict | None, str | None]:
    """The dispatcher's merge its own finish records, as R41 evidence (SEL-125, ADDENDUM 27; SEL-328, ADDENDUM 59).

    `(properties, None)` when the task's newest finish after its newest launch (`newest_finish`) records a merge that
    the dispatcher's own completion would have been made on: evidence `evidence_refusal` accepts, the test
    `merge_completion` applies at the finish, whose record in the store passed, and the merge commit is on `branch`.
    A task blocked at that finish (`return_unfiled (merged)`) owed only its return. SEL-125 asked a passing full gate
    here, for REVIEW-001 F-03: a scoped gate of main's own tree has no change to select tests by and passes having run
    nothing. That is `completion_evidence`'s case, which keeps it. A merge's gate was planned from the branch's change.

    Still refused, each for its own ruling: evidence since ruled short of the gate that was due (`short_of`,
    SEL-132, SEL-293 and SEL-392), a finish that is not one whose merge carries the task's work
    (`parts_not_in_merge`), a commit the branch no longer holds, and a task blocked again after that finish
    (`blocked_after`).

    `(None, why)` names why a recorded merge does not count; `(None, None)` when the finish records no merge, so the
    caller's refusal is the one it always was. Whether the return is filed is the caller's to ask (`return_owed`)."""
    finish = newest_finish(events, artifact_id)
    payload = _dict((finish or {}).get("payload"))
    merge = _dict(payload.get("merge"))
    commit = merge.get("commit")
    if not commit:
        return None, None
    evidence = merge.get("gate_evidence")
    where = f"its finish records a merge (commit {commit[:12]})"
    outcome = payload.get("outcome")
    if outcome not in MERGED_FINISH_OUTCOMES:
        # AD-034 ADDENDUM 25: a `parts_not_in_merge` merge does not carry the task's Parts; its remedy is a redrive.
        return None, (f"{where}, but the finish's outcome is `{outcome}`, not one whose merge carries the task's work "
                      f"({', '.join(MERGED_FINISH_OUTCOMES)})")
    if blocked_after(events, artifact_id, finish):
        return None, f"{where}, but the task was blocked again after that finish"
    why = evidence_refusal(evidence)
    if why:
        return None, f"{where}, but {why}"
    source, kind = evidence["source"], evidence_kind(evidence)
    ref = EVIDENCE_SOURCES[source][1](evidence)
    on = f"{where} on `{source}` evidence ({kind} `{ref}`)"
    short = short_of(evidence, stop_gate_record(events, payload))
    if short:
        return None, f"{on}, and {short}"
    if source in ("merge_gate", "regate") and not _dict(evidence.get("gate")).get("ok"):
        return None, f"{on}, which did not pass"
    why = _record_refusal(events, evidence, kind, ref)
    if why:
        return None, f"{where}, but {why}"
    if not commit_on_branch(primary, branch, commit):
        return None, f"{where}, but that commit is not on `{branch}`"
    return {"completion_evidence": source, "completion_gate": ref, "completion_gate_kind": kind,
            "completion_merge": commit}, None


def return_owed(primary: Path, config: dict, finish: dict) -> str | None:
    """SEL-328: why a merge held `return_unfiled`, on evidence narrower than a full gate, is not yet complete: its
    return is still not filed, or cannot be read. None when it is filed, and for every other finish.

    Asked in the guard because `seldon task close` and `seldon task update` never asked it, and before ADDENDUM 59 were
    stopped by the full gate instead. A merge on a full gate is admitted as it was."""
    from seldon.core import gate_plan as GP
    from seldon.core import returns as RT

    payload = _dict(finish.get("payload"))
    if payload.get("outcome") != RT.RETURN_UNFILED \
            or GP.full_pass_evidence(_dict(payload.get("merge")).get("gate_evidence")):
        return None
    task_path = Path(primary) / str(payload.get("source_file") or "")
    if not task_path.is_file():
        return f"its task file ({payload.get('source_file')}) is not there to say whether its return is filed"
    try:
        return RT.completion_refusal(primary, config, task_path, payload.get("task_id"))
    except Exception as exc:                                        # noqa: BLE001  (refused with the error, not passed)
        return f"whether its return is filed could not be read ({type(exc).__name__}: {str(exc)[:200]})"


def blocked_completion(project_dir: Path, config: dict, artifact_id: str | None,
                       ungated: str | None) -> tuple[dict, str | None]:
    """AD-034-R41 for one held task: `(properties to record, refusal or None)`.

    Evidence is, first (SEL-125, ADDENDUM 27; SEL-328, ADDENDUM 59), the merge the task's own newest finish records,
    with its commit on the dispatch branch (`merged_finish`) and its return filed (`return_owed`); otherwise a passing, clean, full `gate_run`
    of the dispatch branch's tip tree in the primary checkout's store (`gate_plan.completion_evidence`), and the task's
    own branch on that branch (`branch_on_main`). A project that
    declares no dispatch block has no gate to require. The operator's `--ungated REASON` completes it anyway, and the
    reason is recorded on the task (AD-034-R26: a gate that ran nothing is not evidence, so the override says so on its
    face instead of passing for one)."""
    from seldon.core import gate_plan as GP
    from seldon.core import worktree as WT
    from seldon.core.dispatch import DispatchConfigError, load_dispatch_config
    from seldon.core.events import read_events

    if ungated is not None:
        if not ungated.strip():
            return {}, "--ungated needs a reason: it is recorded on the task as the override's grounding"
        return {"completed_ungated": ungated.strip()}, None
    if not config.get("dispatch"):
        return {}, None
    try:
        cfg = load_dispatch_config(project_dir, config)
    except DispatchConfigError as exc:
        return {}, f"{REFUSED_UNGATED}: the dispatch block does not load, so no gate evidence can be read: {exc}"
    primary = WT.anchor(Path(project_dir).resolve())
    events = read_events(primary)
    merged, merge_why = merged_finish(primary, cfg["branch"], events, artifact_id) if artifact_id else (None, None)
    if merged is not None:
        owed = return_owed(primary, config, newest_finish(events, artifact_id))
        if owed is None:
            return merged, None
        merge_why = f"its finish records a merge (commit {merged['completion_merge'][:12]}), but {owed}"
    found = GP.completion_evidence(primary, cfg["branch"], events)
    if found is None:
        # SEL-125: a task whose finish records a merge is not one "the dispatcher did not merge"; say why that merge
        # does not count instead.
        held = (f"{merge_why}; R41 does not read that merge as evidence" if merge_why
                else "this task is blocked, so the dispatcher did not merge it")
        return {}, (f"{REFUSED_UNGATED}: {held}, and no passing full "
                    f"gate is recorded for the tree `{cfg['branch']}` holds now (AD-034-R41). Run `seldon gate main` "
                    f"(or `seldon gate run --full` on {cfg['branch']}) and complete it once that passes, or complete "
                    f"it with `seldon cc complete <file> --ungated \"<reason>\"`, which records the override on the "
                    f"task.")
    branch = task_branch(events, artifact_id) if artifact_id else None
    if branch:
        # REVIEW-001 F-21: main's green says nothing of a branch that never reached it.
        on_main, unmerged, why = branch_on_main(primary, cfg["branch"], branch)
        if not on_main:
            named = ", ".join(c[:12] for c in unmerged[:UNMERGED_SHOWN]) + (
                f" (+{len(unmerged) - UNMERGED_SHOWN} more)" if len(unmerged) > UNMERGED_SHOWN else "")
            detail = why or f"{len(unmerged)} commit(s) on `{branch}` have no patch on `{cfg['branch']}`: {named}"
            return {}, (f"{REFUSED_BRANCH}: this task is blocked and its dispatch branch `{branch}` is not on "
                        f"`{cfg['branch']}` ({detail}; AD-034-R41 as amended by ADDENDUM 15). Land the branch on "
                        f"{cfg['branch']} (merge, rebase or cherry-pick), let the scheduled gate or `seldon gate main` "
                        f"pass on the result, then complete it; or `seldon cc complete <file> --ungated \"<reason>\"`.")
    return {"completion_gate": found.get("event_id")}, None


def r41_completion(project_dir: Path, config: dict, artifact_id: str, current_state: str | None,
                   ungated: str | None) -> tuple[dict, str | None]:
    """AD-034-R41 for every completion: `(properties to record, refusal or None)`.

    Held when the dispatcher launched the task and it is `blocked` now, or was blocked after its newest launch (F-04;
    `r41_held`, SEL-070 F-07). A project with no dispatch block has no dispatcher to have blocked anything, so nothing
    is read."""
    if not config.get("dispatch"):
        return {}, None
    if not artifact_id:
        held = current_state == "blocked"
    else:
        from seldon.core import worktree as WT
        from seldon.core.events import read_events
        held = r41_held(read_events(WT.anchor(Path(project_dir).resolve())), artifact_id, current_state)
    if not held:
        return {}, None
    return blocked_completion(project_dir, config, artifact_id, ungated)


def _dict(x) -> dict:
    return x if isinstance(x, dict) else {}


#: SEL-072 (REVIEW-003 F-12, F-15): `dispatch_worktree.gate_evidence`'s vocabulary, and for each source the kind of
#: record it names and how to read that record's id. `completion_gate` held four kinds of id under one name, and a
#: Stop gate's completion none; `completion_gate_kind` now says which record `completion_gate` is: a `gate_run` event,
#: a `dispatch_regated` record's `regate_id`, the declared pass ledger's commit, or a `stop_gate` event.
#:
#: SEL-076 (REVIEW-004 F-09): a kind may depend on the evidence. `gate_record`'s deciding line is a ledger commit's,
#: or, under `branch_line: discard`, a `gate_recorded` event's, which no ledger commit holds; `GR.coverage` says which
#: (`recorded_kind`), and the id recorded is then that event's. Coverage recorded before SEL-076 names no kind and is
#: read as it was, a ledger commit.
EVIDENCE_SOURCES = {
    "gate_run": ("gate_run", lambda ev: ev.get("event_id")),
    "merge_gate": ("gate_run", lambda ev: _dict(ev.get("gate")).get("gate_run")),
    "regate": ("gate_run", lambda ev: _dict(ev.get("gate")).get("gate_run")),
    "kept_regate": ("regate", lambda ev: ev.get("regate_id")),
    "gate_record": (lambda ev: _gate_record_kind(ev), lambda ev: _gate_record_ref(ev)),
    "stop_gate": ("stop_gate", lambda ev: ev.get("event_id")),
}


def _coverage(ev) -> dict:
    return _dict(_dict(ev.get("record")).get("coverage"))


def _gate_record_kind(ev) -> str:
    return "gate_recorded" if _coverage(ev).get("recorded_kind") == "gate_recorded" else "ledger_commit"


def _gate_record_ref(ev):
    cov = _coverage(ev)
    return cov.get("recorded_event") if _gate_record_kind(ev) == "gate_recorded" else cov.get("recorded")


def evidence_kind(evidence: dict) -> str:
    """The kind of record `evidence` names (`EVIDENCE_SOURCES`): a name, or for `gate_record` where its line came
    from (SEL-076)."""
    kind = EVIDENCE_SOURCES[evidence["source"]][0]
    return kind(evidence) if callable(kind) else kind


def evidence_refusal(evidence) -> str | None:
    """SEL-072 (REVIEW-003 F-09, F-12, F-15): why a merge's R26 evidence cannot be recorded on the completion, or None.

    The source must be one `gate_evidence` produces, and the evidence must name the record that source refers to. The
    merge round asks this BEFORE its fast-forward (`dispatch_worktree`), so a refusal leaves main as it was; the
    completion's guard asks it again, so no in-process caller passes `by: merge` with a made-up source."""
    if not isinstance(evidence, dict) or not evidence.get("source"):
        return f"a merge completion carries no gate evidence ({evidence!r})"
    source = evidence["source"]
    if source not in EVIDENCE_SOURCES:
        return (f"gate evidence of source {source!r} is not one the merge round produces "
                f"({', '.join(sorted(EVIDENCE_SOURCES))})")
    ref = EVIDENCE_SOURCES[source][1]
    if not ref(evidence):
        return f"gate evidence of source {source!r} names no {evidence_kind(evidence)} record"
    return None


def merge_completion(evidence: dict | None) -> dict:
    """SEL-070 (REVIEW-002 F-08, AD-034-R41 as amended by ADDENDUMs 17 and 18): the dispatcher's `by: merge`
    completion. It needs the merge's R26 evidence and records it on the task: `completion_evidence` (its source),
    `completion_gate` (the id of the record it names) and, since SEL-072 (REVIEW-003 F-15), `completion_gate_kind`
    (`EVIDENCE_SOURCES`: which kind of record that id is). Evidence `evidence_refusal` refuses is refused here, raised
    loud: the merge round asserts the same before its fast-forward, so a refusal here is a defect in the caller."""
    from seldon.core.artifacts import R41Refused
    why = evidence_refusal(evidence)
    if why:
        raise R41Refused(f"{REFUSED_UNGATED}: {why}; the dispatcher merges only on AD-034-R26 evidence it can record, "
                         f"so this completion is refused")
    ref = EVIDENCE_SOURCES[evidence["source"]][1]
    return {"completion_evidence": evidence["source"], "completion_gate": ref(evidence),
            "completion_gate_kind": evidence_kind(evidence)}


def guard(project_dir: Path, artifact_id: str, current_state: str, completion: dict | None) -> dict:
    """The guard on a ResearchTask's move into `completed`: the properties to record with the move, or `R41Refused`.

    `completion` is how the caller completes: None (an ordinary completion, held to R41), `{"by": "merge", "evidence":
    ...}` (the dispatcher's own completion after a merge it made on R26's evidence), or `{"by": "ungated", "reason":
    ...}` (the operator's override, which `seldon cc complete --ungated` alone passes). A project directory with no
    seldon.yaml has no dispatch block and so no gate to require."""
    from seldon.config import load_project_config
    from seldon.core.artifacts import R41Refused

    by = (completion or {}).get("by")
    if by == "merge":
        return merge_completion(completion.get("evidence"))
    if by not in (None, "ungated"):
        raise R41Refused(f"{REFUSED_UNGATED}: unknown completion {completion!r} (expected `merge` or `ungated`)")
    try:
        config = load_project_config(project_dir) or {}
    except FileNotFoundError:
        return {}
    ungated = (completion or {}).get("reason") or "" if by == "ungated" else None
    props, refusal = r41_completion(project_dir, config, artifact_id, current_state, ungated)
    if refusal:
        raise R41Refused(refusal)
    return props
