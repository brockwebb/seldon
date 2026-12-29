"""The dispatcher reconciles machine-written governed state before it judges the tree (AD-038-R1).

**Why this exists.** Between 10 and 17 October 2026 the two standing dispatchers refused 797 passes on c7, the
clean-tree criterion, and every one of those refusals was caused by a file the system itself had written and not
committed (`docs/design/AD-038_the_machine_reconciles_its_own_state.md` §1). Each writer had been taught, one task at a
time, to commit its own lines (AD-036-R11, DESK-001), and each fix exposed the next writer. The dispatcher committed
only lines whose actor was `dispatcher` or `desktop` (the retired `COMMITTABLE_ACTORS`), so a `governed_sync` or a
`cc` line counted as dirt and refused the whole queue.

**Prior art.** OpenGitOps principle 4: "software agents continuously observe actual system state and attempt to apply
the desired state". A reconciler that finds drift repairs it rather than stopping the world for a person. The duty that
R11 put on each writer moves to the one process that can always discharge it: the pass holding the lease, before it
reads the tree.

**What qualifies a path is its class and the shape of its change, never who wrote it** (AD-038-R1):

========================  ==============================================================  ==========================
class                     paths                                                           admitted change
========================  ==============================================================  ==========================
``event_store``           the tracked event store (``event_store.path``)                  append-only, every line parses
``prior_art``             the prior-art query log and the verdict ledger (AD-036-R3, R4)  append-only, every line parses
``decision_register``     a NEW record under the register dir; the rendered REGISTER.md;  a new record file; any render;
                          a pending record the merge numbered (SEL-359)                   its deletion
``cadence``               ``seldon.yaml``                                                 only ``last_instance:`` lines
``task_files``            an untracked registered task file, its untracked addendum, or   registration output
                          its untracked ``_OODA.md`` record (AD-038-R10); an untracked
                          addendum is admitted whether or not its base is tracked
``filing``                an untracked ``cc_tasks/<name>.md`` whose header block says     the file is untracked
                          ``**Kind:** filing`` or whose ``**Status:**`` names a consumer
                          filing, and an untracked addendum to such a file (AD-038-R23)
``hooks``                 ``.githooks/pre-commit`` and ``.githooks/commit-msg``           bytes exactly seldon's text
                          (AD-038-R15)
``desktop_write``         an untracked file under the project's ``desktop_commit``        unmodified for
                          allowlist that no class above admits (AD-038-R50)               ``reconcile.desktop_quiet_s``
========================  ==============================================================  ==========================

Anything else (a source file, a ledger edited in place, a deleted file, a hook refusal) is left for c7, which names
the path and the reason. One commit per class, path-scoped, hooks on (R11's gate is kept). The ``filing`` class is
the exception: one commit per filing, subject ``dispatcher: filing: <basename>``, so `git log` names each report.

**A Desktop session's write left uncommitted (AD-038-R50, SEL-069).** A Desktop note is not a machine write, so R1
does not admit it; six `stuck:dirty_tree` episodes (hazbrief HB-91, HB-148, HB-230 among them; AD-038 ADDENDUM 19
§1) showed that a rule depending on each session running `seldon commit-governed` did not change the rate. The
``desktop_write`` class is the backstop: an untracked file under the ``desktop_commit`` allowlist whose mtime is
older than the quiet period is committed one file per commit through
:func:`seldon.core.desktop_commit.commit_governed`, unchanged (the allowlist, the secret scan, the hooks, ``draft:``
for an unverified note), and a refusal stays on c7 with its reason. A file still inside the quiet period is left and
named with that reason; the guard is Watchman's ``settle`` and lsyncd's ``delay``. A tracked file edited in place is
never this class's: an edit may be half a session's work. The class is last, so the register records a note's labels
need (``decision_register``) are committed before the note's own commit is gated on them.

The caller holds the lease and has no claim in flight: a `git commit` beside a working dispatched session is DD-019's
class and an `index.lock` collision besides. This module checks neither; `seldon.commands.dispatch._reconcile` does.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import time
from pathlib import Path

import yaml

from seldon.core.decisions import PENDING_DIR

#: The classes, in the order their commits are made. The event store first: every other class's writer also appended
#: to it, and a reader of `git log` finds each record before the files it records. `desktop_write` last (R50).
CLASSES = ("event_store", "prior_art", "decision_register", "cadence", "task_files", "filing", "hooks",
           "desktop_write")

#: AD-038-R50 (SEL-069): seldon.yaml's block for the reconciler's own settings, and the quiet period's key.
CONFIG_BLOCK = "reconcile"
DESKTOP_QUIET_KEY = "desktop_quiet_s"
#: SEL-073 (REVIEW-003 F-06): every key the `reconcile:` block may hold; any other is refused, not ignored.
CONFIG_KEYS = (DESKTOP_QUIET_KEY,)

#: The seconds an untracked Desktop write must have been unmodified before the reconciler commits it (R50). Basis:
#: hazbrief HB-230 (AD-038 ADDENDUM 19 §1 item 3), where a Desktop session's note, its three register records and the
#: render landed within five minutes. Twice that span, so a session still writing a note and the records that answer
#: its labels is not committed mid-write; at the 300 s poll a forgotten write is committed within three passes.
DESKTOP_QUIET_S_DEFAULT = 600


class ReconcileConfigError(RuntimeError):
    """seldon.yaml's `reconcile:` block does not parse. A RuntimeError, so the pass reports it as it reports an
    unreadable tree (`reconcile: NOT run: ...`) and c7 refuses: a quiet period that cannot be read is never replaced
    by a default."""


def desktop_quiet_s(config: dict | None) -> float:
    """`reconcile.desktop_quiet_s`, or :data:`DESKTOP_QUIET_S_DEFAULT` when the key is absent.

    Raises:
        ReconcileConfigError: The block is not a mapping, names a key this module does not read, or the value is not
            a finite number of seconds, 0 or more.

    SEL-073 (REVIEW-003 F-06): NaN and inf were accepted (NaN made every Desktop write wait forever), and an unknown key
    was ignored (`desktop_quiet_seconds: 5` read as the 600 s default). Both are refused, as SEL-065's
    `stations.load_stations_config` refuses them.
    """
    block = (config or {}).get(CONFIG_BLOCK)
    if block is None:
        block = {}
    if not isinstance(block, dict):
        raise ReconcileConfigError(f"seldon.yaml `{CONFIG_BLOCK}:` must be a mapping, got {block!r}")
    unknown = sorted(str(k) for k in set(block) - set(CONFIG_KEYS))
    if unknown:
        raise ReconcileConfigError(f"seldon.yaml `{CONFIG_BLOCK}:` has unknown key(s) {unknown}; known: "
                                   f"{sorted(CONFIG_KEYS)} (AD-038-R50)")
    value = block.get(DESKTOP_QUIET_KEY, DESKTOP_QUIET_S_DEFAULT)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ReconcileConfigError(f"{CONFIG_BLOCK}.{DESKTOP_QUIET_KEY} must be a number of seconds, 0 or more, got "
                                   f"{value!r} (AD-038-R50)")
    return value

#: AD-034-R19 (SEL-038): the classes whose files are system-written append-only JOURNALS, which a Desktop tool may
#: append to in main while a dispatched session holds the lease, and which that session's branch may append to as
#: well. The merge round commits all of them under the lease before its fast-forward; with only the event store
#: committed there, hazbrief HB-155 (six hours, green, strictly ahead) was left `ff_refused` over six uncommitted lines
#: in `state/prior_art_queries.jsonl`. Every file in these classes is `merge=union` (`hooks.append_only_paths`), so the
#: round rebases over the commit without a re-gate. The other classes are not journals: the register's rendering is
#: regenerated, the cadence edits a line in place, and task files, filings and hooks are whole files a branch does not
#: share with main's dirt; committing them here would only turn a fast-forward into `main_kept_moving`.
JOURNAL_CLASSES = ("event_store", "prior_art")

#: SEL-025 (AD-038-R23): the directory a consumer files into (AD-036-R12), and the Status words a filing written
#: before `**Kind:** filing` existed (SEL-023 A) carries. factory's FAC-03 filing, `**Status:** proposed (consumer
#: filing; no dispatch headers. ...)`, sat untracked in seldon's cc_tasks/ and refused the queue that would fix it.
FILING_DIR = "cc_tasks"
_FILING_STATUS_RE = re.compile(r"\bconsumer\s+filing\b", re.IGNORECASE)

#: The one seldon.yaml line the cadence writes back (`seldon.core.cadence.write_last_instance`).
_LAST_INSTANCE_RE = re.compile(r"^\s*last_instance\s*:")

#: Addenda beside a task file (`seldon.core.dispatch.addenda_for` uses the same glob).
_ADDENDUM_RE = re.compile(r"^(?P<stem>.+)_ADDENDUM[^/]*\.md$")

#: The Desktop OODA's file record beside a task file (`seldon.core.dispatch.OODA_FILE_SUFFIX`, AD-038-R10). A Desktop
#: session writes it as it writes an addendum, so it is reconciled as one: c18 counts it only once it is committed.
_OODA_RE = re.compile(r"^(?P<stem>.+)_OODA\.md$")


def _git(project_dir: Path, *args: str, text: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=project_dir, capture_output=True, text=text)


def dirty_entries(project_dir: Path) -> list:
    """Every dirty path as `{path, status, tracked}` from `git status --porcelain -z --untracked-files=all`.

    `-z` so a path with a space or a quote is read as git wrote it; `--untracked-files=all` so a new file in a new
    directory is named, not its directory. `--no-optional-locks` for the reason `tree_state` gives.

    Raises:
        RuntimeError: When git status fails. An unreadable tree is not a clean one, and c7 reports it.
    """
    r = _git(project_dir, "--no-optional-locks", "status", "--porcelain", "-z", "--untracked-files=all")
    if r.returncode != 0:
        raise RuntimeError(f"git status exited {r.returncode}: {(r.stderr or '').strip()[:200]}")
    out, parts, i = [], r.stdout.split("\0"), 0
    while i < len(parts):
        entry = parts[i]
        i += 1
        if not entry:
            continue
        xy, path = entry[:2], entry[3:]
        if xy[0] in "RC":
            # A rename or copy carries its source as the next NUL field; neither is a machine write.
            out.append({"path": path, "status": xy, "tracked": True, "from": parts[i]})
            i += 1
            continue
        out.append({"path": path, "status": xy, "tracked": xy != "??"})
    return out


def _head_bytes(project_dir: Path, rel: str) -> bytes | None:
    r = _git(project_dir, "show", f"HEAD:{rel}", text=False)
    return r.stdout if r.returncode == 0 else None


def appended_rows(project_dir: Path, rel: str) -> dict:
    """`{ok, why, rows}` for a JSONL file: its change against HEAD must be an append of lines that each parse.

    An untracked file is all appended (HEAD holds no bytes of it). `why` is the reason c7 is given when not ok.
    """
    path = Path(project_dir) / rel
    if not path.is_file():
        return {"ok": False, "why": "deleted", "rows": []}
    base = _head_bytes(project_dir, rel) or b""
    work = path.read_bytes()
    if not work.startswith(base):
        return {"ok": False, "why": "not append-only against HEAD (edited in place)", "rows": []}
    rows = []
    for raw in work[len(base):].decode("utf-8", errors="replace").splitlines():
        if not raw.strip():
            continue
        try:
            rows.append(json.loads(raw))
        except json.JSONDecodeError:
            return {"ok": False, "why": "an appended line does not parse as JSON", "rows": rows}
    return {"ok": True, "why": None, "rows": rows}


def writer_of(row: dict) -> str:
    """Who wrote a JSONL line: the event store's `actor`, a squiddy ledger line's `stage`, a query-log line's
    `tool`, or the provenance block's tool. Named in the commit message; never a condition on committing."""
    if not isinstance(row, dict):
        return "unknown"
    for key in ("actor", "stage", "tool"):
        if row.get(key):
            return str(row[key])
    prov = row.get("provenance")
    if isinstance(prov, dict) and prov.get("tool"):
        return str(prov["tool"])
    return "unknown"


def _numbered_twin(project_dir: Path, register_dir: str, rel: str) -> bool:
    """SEL-359 ADDENDUM 01: does the register hold, under a number, the record HEAD holds at the deleted pending path
    `rel`? The numbered file must be whole: its content hashes to the same provisional id and to its own record hash."""
    from seldon.core import decisions as DEC
    raw = _head_bytes(project_dir, rel)
    try:
        was = yaml.safe_load(raw.decode("utf-8")) if raw is not None else None
    except (UnicodeDecodeError, yaml.YAMLError):
        return False
    pid = was.get("provisional_id") if isinstance(was, dict) else None
    if not pid or pid != DEC.provisional_id(was):
        return False
    want = DEC.slug(str(was.get("id", "")))
    for name, path in DEC.Register("", Path(project_dir), register_dir).written_slugs():
        if name != want or path.parent.name == DEC.PENDING_DIR:
            continue
        now = DEC._load_quiet(path)
        if isinstance(now, dict) and now.get("provisional_id") == pid == DEC.provisional_id(now) \
                and now.get("record_hash") == DEC.digest(now):
            return True
    return False


def cadence_only(project_dir: Path, rel: str) -> bool:
    """Does `rel` differ from HEAD only in `last_instance:` lines, line for line? The cadence's write-back
    (`write_last_instance`) edits that one line in place, and nothing else in seldon.yaml is machine-written."""
    path = Path(project_dir) / rel
    base = _head_bytes(project_dir, rel)
    if base is None or not path.is_file():
        return False
    old = base.decode("utf-8", errors="replace").splitlines()
    new = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(old) != len(new):
        return False
    changed = [(a, b) for a, b in zip(old, new) if a != b]
    return bool(changed) and all(_LAST_INSTANCE_RE.match(a) and _LAST_INSTANCE_RE.match(b) for a, b in changed)


def governed_paths(project_dir: Path, config: dict) -> dict:
    """The path of each single-file class, relative to the project: `{event_store, query_log, verdict_ledger,
    register_dir, rendered}`. A project without a `prior_art:` block has neither prior-art path (None). Under
    `event_store.placement: common_dir` the store is not in the tree, so the `event_store` class has no path (None):
    the reconcile has nothing of the store's to commit, and the pass seals it instead (SEL-096, AD-040-R1, R2)."""
    from seldon.core import decisions as DEC
    from seldon.core.events import store_in_tree, store_relpath

    project_dir = Path(project_dir)
    in_tree = store_in_tree(project_dir, config)
    out = {"event_store": store_relpath(config) if in_tree else None,
           "query_log": None, "saved_store": None, "verdict_ledger": None,
           "register_dir": ((config or {}).get("decisions") or {}).get("register_dir", DEC.DEFAULT_REGISTER_DIR),
           "rendered": ((config or {}).get("decisions") or {}).get("rendered", DEC.DEFAULT_RENDERED)}
    if isinstance((config or {}).get("prior_art"), dict):
        from seldon.core import prior_art as pa
        try:
            s = pa.settings(project_dir, config)
            out["query_log"] = pa._rel_to(project_dir, s.log)
            out["saved_store"] = pa._rel_to(project_dir, pa.saved_store(s))       # AD-036-R62 (SEL-231)
            out["verdict_ledger"] = pa._rel_to(project_dir, pa.verdict_ledger(project_dir, config))
        except pa.PriorArtError:
            # A misconfigured block is reported where it is used (search, verify); here its files are simply not a
            # class, so a dirty one is named by c7 like any other path.
            pass
    return out


def is_filing_text(text: str) -> bool:
    """Does a cc_tasks file's header block declare it a consumer filing: `**Kind:** filing` (SEL-023 A, AD-036-R17),
    or a `**Status:**` naming a consumer filing (the form filings took before the Kind header)? The header block only
    (AD-038-R14), so a task that mentions a consumer filing in its body is not one."""
    from seldon.core import dispatch as D
    if D.kind_of_text(text) == D.KIND_FILING:
        return True
    return any(_FILING_STATUS_RE.search(value) for _no, value in D.header_hits(text, "Status"))


def filing_path(project_dir: Path, rel: str) -> bool:
    """Is `rel` a filing in the project's task directory, or an addendum to one (AD-038-R23)? Directly under
    :data:`FILING_DIR` and `.md` only: a filing is one file in that directory, never something nested or elsewhere.
    An addendum's own header need not repeat the kind: it is the filing's if its base file, tracked or not, is one."""
    parts = rel.split("/")
    if len(parts) != 2 or parts[0] != FILING_DIR or not parts[1].endswith(".md"):
        return False
    m = _ADDENDUM_RE.match(rel)
    target = Path(project_dir) / (f"{m.group('stem')}.md" if m else rel)
    if not target.is_file():
        return False
    return is_filing_text(target.read_text(encoding="utf-8", errors="replace"))


def _desktop_allowlist(project_dir: Path, config: dict) -> dict:
    """`{matches, error}`: the project's `desktop_commit` allowlist as `commit_governed` reads it
    (`desktop_commit.settings` and `kind_of`: one matcher, R49's glob dialect). A block that does not parse gives
    `error`; every untracked path under the default roots is then named with it rather than committed, since
    `commit_governed` would refuse each as `config_invalid`."""
    from seldon.core import desktop_commit as DC
    try:
        s = DC.settings(project_dir, config)
    except DC.CommitConfigError as exc:
        return {"matches": lambda rel: any(rel.startswith(r) for r in DC.DEFAULT_ROOTS), "error": str(exc)}
    return {"matches": lambda rel: DC.kind_of(rel, s) is not None, "error": None}


def _quiet_for(path: Path, now: float) -> float | None:
    """Seconds since `path` was last modified, or None when it cannot be stat'ed (removed between git status and
    here). An mtime in the future (clock skew) reads as 0: not quiet."""
    try:
        return max(0.0, now - path.stat().st_mtime)
    except OSError:
        return None


def classify(project_dir: Path, config: dict, registered: set, entries: list | None = None,
             classes=CLASSES) -> dict:
    """Sort every dirty path into a class, or into `unreconciled` with the reason.

    Args:
        project_dir: The checkout.
        config: The parsed seldon.yaml.
        registered: The `source_file` of every registered ResearchTask (relative paths).
        entries: `dirty_entries(project_dir)`, when the caller already has it.
        classes: The classes the caller asks about. SEL-073 (REVIEW-003 F-07): `reconcile.desktop_quiet_s` is read
            only when `desktop_write` is one of them, so a malformed `reconcile:` block cannot stop the merge round's
            event-store and journal commits (`_record_own_lines`), which ask for those classes alone. A Desktop write
            met when `desktop_write` was not asked about goes to `unreconciled`, as any path of an unasked class is
            ignored by `reconcile`.

    Returns:
        `{"classes": {class: {"paths": [...], "writers": [...], "rows": [...]}}, "unreconciled": [{path, why}]}`;
        `decision_register` also holds `deletions`, those of its paths that are numbered pending records.

    Raises:
        ReconcileConfigError: `desktop_write` is asked about and the `reconcile:` block is malformed.
    """
    project_dir = Path(project_dir)
    want_desktop = "desktop_write" in classes
    # Read first when asked: a malformed value is reported by every full pass, not only a dirty one.
    quiet_s = desktop_quiet_s(config) if want_desktop else None
    entries = dirty_entries(project_dir) if entries is None else entries
    gp = governed_paths(project_dir, config)
    jsonl = {gp["event_store"]: "event_store"} if gp["event_store"] else {}
    for key in ("query_log", "saved_store", "verdict_ledger"):
        if gp[key]:
            jsonl[gp[key]] = "prior_art"
    reg_dir = gp["register_dir"].rstrip("/") + "/"
    classes = {c: {"paths": [], "writers": [], "rows": []} for c in CLASSES}
    classes["decision_register"]["deletions"] = []
    unreconciled = []
    from seldon.core.hooks import seldon_hook_scripts
    hook_scripts = seldon_hook_scripts()
    desktop = _desktop_allowlist(project_dir, config)
    now = time.time()

    def admit(cls, path, writers, rows=()):
        classes[cls]["paths"].append(path)
        classes[cls]["writers"].extend(w for w in writers if w not in classes[cls]["writers"])
        classes[cls]["rows"].extend(rows)

    def numbered(rel):
        return rel.startswith(f"{reg_dir}{PENDING_DIR}/") and _numbered_twin(project_dir, gp["register_dir"], rel)

    for e in entries:
        path, status = e["path"], e["status"]
        if status == "R " and path.startswith(reg_dir) and numbered(e["from"]):
            # The same numbering, staged by a commit that then failed: git pairs the two files as a rename.
            admit("decision_register", path, ["seldon decision (numbering)"])
            admit("decision_register", e["from"], [])
            classes["decision_register"]["deletions"].append(e["from"])
            continue
        if status[0] in "RC":
            unreconciled.append({"path": path, "why": f"renamed or copied from {e.get('from')}"})
            continue
        if "D" in status:
            if numbered(path):
                # SEL-359 ADDENDUM 01: the numbering's own deletion, whose commit met git's lock.
                admit("decision_register", path, ["seldon decision (numbering)"])
                classes["decision_register"]["deletions"].append(path)
                continue
            unreconciled.append({"path": path, "why": "deleted"})
            continue
        if path in jsonl:
            got = appended_rows(project_dir, path)
            if got["ok"]:
                admit(jsonl[path], path, [writer_of(r) for r in got["rows"]], got["rows"])
            else:
                unreconciled.append({"path": path, "why": got["why"]})
            continue
        if path == gp["rendered"]:
            admit("decision_register", path, ["seldon decision (render)"])
            continue
        if path.startswith(reg_dir):
            if e["tracked"] and status != "A ":       # "A ": new, and staged by a commit that then failed
                unreconciled.append({"path": path, "why": "a register record edited in place (one file per record "
                                                          "event, never edited: AD-033-R2)"})
            else:
                admit("decision_register", path, ["seldon decision"])
            continue
        if path == "seldon.yaml":
            if cadence_only(project_dir, path):
                admit("cadence", path, ["cadence"])
            else:
                unreconciled.append({"path": path, "why": "configuration edited beyond the cadence's last_instance"})
            continue
        if not e["tracked"] and path in registered:
            admit("task_files", path, ["cc register"])
            continue
        m = _ADDENDUM_RE.match(path)
        if not e["tracked"] and m and f"{m.group('stem')}.md" in registered:
            admit("task_files", path, ["addendum to a registered task"])
            continue
        m = _OODA_RE.match(path)
        if not e["tracked"] and m and f"{m.group('stem')}.md" in registered:
            admit("task_files", path, ["OODA record on a registered task"])
            continue
        if e["tracked"] and path in registered:
            unreconciled.append({"path": path, "why": "a registered task file edited after registration"})
            continue
        if not e["tracked"] and filing_path(project_dir, path):
            # AD-038-R23 (SEL-025): a consumer's report, written by a dispatched session of another repository under
            # AD-036-R12 and not registered. It is the machine's own write; held as dirt, it refused the queue that
            # would answer it. Committed, it is a tracked file that registration (SEL-023 A) can take as a filing.
            admit("filing", path, ["consumer filing"])
            continue
        if path in hook_scripts:
            # AD-038-R15: `ensure_installed` writes commit-msg before the lease and may not commit it; an older
            # `seldon hooks install` wrote and left it. Seldon's exact text only: other bytes are someone's hook.
            f = project_dir / path
            if f.is_file() and f.read_text(encoding="utf-8", errors="replace") == hook_scripts[path]:
                admit("hooks", path, ["seldon hooks install"])
            else:
                unreconciled.append({"path": path, "why": "a hook file that is not seldon's text"})
            continue
        if not e["tracked"] and desktop["matches"](path):
            # AD-038-R50 (SEL-069): a Desktop session's governed write it did not commit, committed once quiet.
            if not want_desktop:
                unreconciled.append({"path": path, "why": "a Desktop write; this call did not ask about the "
                                                          "desktop_write class (AD-038-R50)"})
                continue
            if desktop["error"]:
                unreconciled.append({"path": path, "why": f"a Desktop write under a desktop_commit block that does "
                                                          f"not parse: {desktop['error']} (AD-038-R50)"})
                continue
            age = _quiet_for(project_dir / path, now)
            if age is None:
                unreconciled.append({"path": path, "why": "a Desktop write that cannot be read (AD-038-R50)"})
            elif age >= quiet_s:
                admit("desktop_write", path, ["desktop session (uncommitted)"])
            else:
                unreconciled.append({"path": path, "why": f"a Desktop write inside its quiet period ({int(age)} s of "
                                                          f"reconcile.desktop_quiet_s {quiet_s:g} s); a later pass "
                                                          f"commits it once it is quiet (AD-038-R50)"})
            continue
        unreconciled.append({"path": path, "why": "not machine-written governed state"
                                                  + (" (untracked)" if not e["tracked"] else "")})
    return {"classes": {c: v for c, v in classes.items() if v["paths"]}, "unreconciled": unreconciled}


def _event_store_message(rows: list, writers: list) -> str:
    """The event store's commit subject: the types and ids first, so `git log` stays the log's own index."""
    types = list(dict.fromkeys(r.get("event_type") for r in rows if isinstance(r, dict)))
    ids = list(dict.fromkeys(
        str(p.get("task_id") or p.get("artifact_id"))[:8]
        for p in ((r.get("payload") or {}) for r in rows if isinstance(r, dict))
        if p.get("task_id") or p.get("artifact_id")))
    return (f"record: {', '.join(t for t in types if t)} {', '.join(ids) or '-'} — {len(rows)} line(s) written by "
            f"{', '.join(writers) or 'unknown'}; reconciled by the standing dispatcher (event_store, AD-038-R1)")


def message_for(cls: str, entry: dict) -> str:
    """One commit subject per class, naming the class and the writers found (FRICTION-001 Part A step 1). A filing's
    entry is one filing (:func:`reconcile` commits each alone): `dispatcher: filing: <basename>` (AD-038-R23)."""
    if cls == "filing":
        return f"dispatcher: filing: {Path(entry['paths'][0]).name}"
    if cls == "event_store":
        return _event_store_message(entry["rows"], entry["writers"])
    what = {"prior_art": f"{len(entry['rows'])} prior-art line(s)",
            "decision_register": f"{len(entry['paths'])} decision-register file(s)",
            "cadence": "the cadence's last_instance",
            "task_files": f"{len(entry['paths'])} registered task file(s): {', '.join(entry['paths'])}",
            "hooks": f"seldon's hook file(s): {', '.join(entry['paths'])}"}[cls]
    rule = "AD-038-R15" if cls == "hooks" else "AD-038-R1"
    return (f"reconcile: {what} written by {', '.join(entry['writers']) or 'unknown'}; committed by the standing "
            f"dispatcher ({cls}, {rule})")


def reconcile(project_dir: Path, config: dict, registered: set, classes=CLASSES, commit=None) -> dict:
    """Commit every dirty path in the governed classes, one commit per class; report the rest.

    Args:
        project_dir: The checkout. The caller holds the lease with no claim in flight.
        config: The parsed seldon.yaml.
        registered: Every registered ResearchTask's `source_file`.
        classes: Which classes to commit (all by default). A path of another class is left as it is and is not
            reported as unreconciled: the caller asked about these classes only.
        commit: `commit_paths(project_dir, paths, message)`; `seldon.core.dispatch.commit_paths` by default.

    Returns:
        `{"commits": [{class, paths, writers, committed, commit?, reason?, stderr?}], "unreconciled": [{path, why}]}`.
        A class whose commit fails (a hook refusal) contributes its paths to `unreconciled` with git's reason. A
        `desktop_write` (AD-038-R50) is one commit per file through `commit_governed`; a refusal contributes its
        path with the refusal's text.

    Raises:
        ReconcileConfigError: `desktop_write` is in `classes` and the `reconcile:` block is malformed (a
            RuntimeError, which the pass reports). A call for other classes never reads the block (F-07).
        RuntimeError: git status failed.
    """
    if commit is None:
        from seldon.core.dispatch import commit_paths as commit
    project_dir = Path(project_dir)
    found = classify(project_dir, config, registered, classes=classes)
    commits, unreconciled = [], list(found["unreconciled"]) if set(classes) == set(CLASSES) else []
    for cls in CLASSES:
        if cls not in classes or cls not in found["classes"]:
            continue
        whole = found["classes"][cls]
        if cls == "desktop_write":
            # AD-038-R50: one file per commit, through commit_governed with its refusals unchanged.
            for path in whole["paths"]:
                got = _commit_desktop_write(project_dir, config, path)
                commits.append(got)
                if not got["committed"]:
                    unreconciled.append({"path": path, "why": f"commit_governed refused: {got['why']} (AD-038-R50)"})
            if "event_store" in classes and any(c["committed"] for c in commits if c["class"] == "desktop_write"):
                # SEL-081 (REVIEW-005 F-07): a committed Desktop task file is registered (`_register_committed`), and
                # registration appends to the store after this pass committed it; its own commit of those lines
                # (`cc._commit_registration_lines`) skips them when another writer's line is among them (since
                # SEL-101, any line its own registration did not append: a concurrent process's). Left there, c7 refused the pass as "written after this pass reconciled", one
                # refused pass per Desktop task file. The store is committed again, here, in the same reconcile.
                again = reconcile(project_dir, config, registered, classes=("event_store",), commit=commit)
                commits.extend(again["commits"])
                unreconciled.extend(again["unreconciled"])
            continue
        # A filing is committed alone, so each report is one commit a reader finds by name (AD-038-R23); an addendum
        # that arrived with its base rides in the base's commit.
        for entry in (_filing_groups(whole) if cls == "filing" else [whole]):
            message = message_for(cls, entry)
            gone = entry.get("deletions")
            outcome = commit(project_dir, entry["paths"], message, **({"deletions": gone} if gone else {}))
            commits.append({"class": cls, "paths": entry["paths"], "writers": entry["writers"],
                            "message": message, **outcome})
            if not outcome.get("committed"):
                stderr = (outcome.get("stderr") or "").strip().splitlines()
                why = f"commit refused ({outcome.get('reason')})" + (f": {stderr[-1][:200]}" if stderr else "")
                unreconciled.extend({"path": p, "why": why} for p in entry["paths"])
    return {"commits": commits, "unreconciled": unreconciled}


def _commit_desktop_write(project_dir: Path, config: dict, path: str) -> dict:
    """AD-038-R50: one Desktop write committed alone through `commit_governed`, unchanged, as a commit record in the
    other classes' shape: `{class, paths, writers, message, committed, commit?, reason?, why?, stderr?, drafts,
    registered, unregistered}`.

    SEL-073 (REVIEW-003 F-16): a committed base task file is registered (`_register_committed`), as `commit_governed`
    does for the CLI and the MCP tool with `register_tasks=True` (AD-038-R20, SEL-023 Part C). A base task file
    committed here and left unregistered was a clean tree with nothing dispatchable and nothing that said so.
    Registered under the lease the caller holds, it is a candidate on the next pass; a registration refused
    (no headers, the graph down) leaves the commit and comes back in `unregistered` with its refusal, which the pass
    prints (`desktop_write_unregistered:`). Neither is ever an exception that would hide the commit that landed."""
    from seldon.core import desktop_commit as DC
    out = DC.commit_governed(project_dir, [path], config)
    rec = {"class": "desktop_write", "paths": [path], "writers": ["desktop session (uncommitted)"],
           "message": out.message, "committed": out.committed, "drafts": [d["note"] for d in out.drafts],
           "registered": [], "unregistered": []}
    if out.committed:
        rec["commit"] = out.sha
        rec["registered"], rec["unregistered"] = _register_committed(project_dir, config, out.paths)
    else:
        detail = " ".join((out.detail or out.refusal or "unknown").split())
        rec.update(reason=out.refusal, why=detail[:300], stderr=out.detail)
    return rec


#: SEL-081 (REVIEW-005 F-06): the reconciler registers a Desktop task file as itself, on Desktop's behalf. The record
#: was `actor: desktop` under the dispatcher's session id, which said Desktop registered what the reconciler did. W3C
#: PROV's `prov:actedOnBehalfOf` is the shape: the agent that acted is the actor, the one it acted for is named beside
#: it (`on_behalf_of`, a property of the registered task, so it is in the `artifact_created` payload).
REGISTER_ACTOR = "dispatcher"
REGISTER_ON_BEHALF_OF = "desktop"


def _register_committed(project_dir: Path, config: dict, paths: list) -> tuple:
    """SEL-073 (F-16): `desktop_commit.register_committed_tasks` after the commit (R20's own step), as the dispatcher
    on behalf of `desktop`, the writer of the file (SEL-081 F-06). It reports a graph it cannot open as one
    `unregistered` row per file; a graph that opens and then fails a query (the driver connects lazily) raises from
    inside it, and that is turned into the same rows here, because the commit has already landed and must not be
    hidden by an exception."""
    from seldon.core import desktop_commit as DC
    try:
        return DC.register_committed_tasks(project_dir, config, list(paths), REGISTER_ACTOR,
                                           on_behalf_of=REGISTER_ON_BEHALF_OF)
    except Exception as exc:                                    # noqa: BLE001 -- reported per file, never swallowed
        why = f"registration did not run ({type(exc).__name__}: {exc})"
        return [], [{"path": p, "refusal": why} for p in paths if DC.is_base_task_file(p)]


def _filing_groups(entry: dict) -> list:
    """The filing class as one entry per filing: a base file with its new addenda, or an addendum to a filing that is
    already tracked, alone. The base path is first, so the subject names the filing."""
    paths = sorted(entry["paths"])
    groups: dict = {}
    for p in paths:
        m = _ADDENDUM_RE.match(p)
        base = f"{m.group('stem')}.md" if m else p
        groups.setdefault(base if base in paths else p, []).append(p)
    return [{"paths": sorted(g, key=lambda p, k=k: (p != k, p)), "writers": entry["writers"], "rows": []}
            for k, g in groups.items()]
