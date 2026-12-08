"""Shared scaffolding for the dispatcher tests that run real passes against a scratch repository.

A scratch project is a git repository with a `dispatch:` block, a tracked event store, a bare
`origin` so pushes are real, and a stub `claude` on disk. The stub is a Python script driven by
`bin/stub_spec.json`: for each task stem it names what the "session" does (write files, append
an event, commit, complete the task in the graph, sleep, exit code). No model call, no network.

Used by `test_dispatch_serial_transcript.py` (SEL-004's `max_parallel: 1` byte-for-byte test)
and `test_dispatch_parallel.py` (the worktree-per-task tests). The fixture transcript was
recorded with this module against the dispatcher as it stood at main 77464f1, before SEL-004.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import yaml
from click.testing import CliRunner

from seldon.core.artifacts import create_artifact
from tests.testdb import TEST_DATABASE

NEO4J_DB = TEST_DATABASE
SELDON_REPO = Path(__file__).resolve().parents[1]
RESEARCH_YAML = SELDON_REPO / "seldon" / "domain" / "research.yaml"

TASK_BODY = textwrap.dedent("""\
    # CC Task — {stem}

    **Date:** 2026-09-15
    **Framework layer served (DN-005 §5 rule 1):** §2.2 Tier M
    **Spend:** zero model calls. **Network:** none.
    {extra}
    ## 1. Do the thing.
    """)


def git(p: Path, *a, check=True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=p, check=check, capture_output=True, text=True)


def install_commit_gate(p: Path) -> None:
    """HOOK-001: a dispatched project carries the tracked commit gate, as every real one does;
    `seldon dispatch once` refuses a checkout without it. Called before the fixture's first
    commit, so `.githooks/pre-commit` is tracked from the start. `commit=False`: the fixture's
    `init` commit takes the hook files, which keeps the history the recorded serial transcript
    pins (DESK-004R; install's own commit is tested in test_desk004r_*)."""
    from seldon.core.hooks import install
    install(p, python=sys.executable, commit=False)


def make_project(tmp_path: Path, *, dispatch_extra: dict | None = None,
                 track_store: bool = True, union_store: bool = True, placement: str | None = None,
                 real_probe: bool = False) -> Path:
    """A git project with a dispatch block, a tracked event store and a bare origin.

    SEL-184 (AD-041-R3, R5): a pass over the project reaches the controls' planted probe through the sessions port's
    stand-in (`seldon.core.sessions_port`), which gives the real probe's result without a child process per plant.
    `real_probe=True` keeps the real probe, for the tests of the controls themselves and any test asserting
    `limits_tried` or `limit_control_failed`.

    `placement="common_dir"` (SEL-096, AD-040-R1) declares `event_store.placement: common_dir`: the store is
    `<git common dir>/seldon/events.jsonl`, so no store file is written, tracked or declared `merge=union` here."""
    if placement == "common_dir":
        track_store, union_store = True, False   # nothing of the store's is ignored or declared: it is not in the tree
    p = tmp_path / "proj"
    (p / "cc_tasks").mkdir(parents=True)
    (p / "bin").mkdir()
    git(p, "init", "-q", "-b", "main")
    git(p, "config", "user.email", "t@t")
    git(p, "config", "user.name", "t")
    ignore = [".seldon/", "logs/", "bin/", ".worktrees/", ".claude/"]
    if not track_store:
        ignore.append("seldon_events.jsonl")
    (p / ".gitignore").write_text("\n".join(ignore) + "\n", encoding="utf-8")
    if union_store:
        (p / ".gitattributes").write_text("seldon_events.jsonl merge=union\n",
                                          encoding="utf-8")
    (p / "controls.yaml").write_text(
        yaml.safe_dump({"spend": {"daily_tokens": 55_000_000}}), encoding="utf-8")
    dispatch = {"enabled": True, "branch": "main",
                "standing_band_ref": "controls.yaml#spend.daily_tokens",
                "poll_interval_s": 300, "permission_mode": "bypassPermissions",
                "stop_file": ".seldon/DISPATCH_STOP", "log_dir": "logs/dispatch",
                "lease_file": ".seldon/dispatch.lock",
                # SEL-042 (AD-034-R26): nothing merges without recorded evidence that a gate passed, and the stub's
                # sessions declare no check, so the scaffold's project declares a gate the round runs. A test of a
                # project with no gate passes `gate_command: None`.
                "gate_command": "true"}
    dispatch.update(dispatch_extra or {})
    # AD-035 R3: the dispatcher execs the lock's CLI, so the stub is named by a fixture lock,
    # not by a `dispatch.cli` key (which is now refused). Undone after the test by conftest's
    # monkeypatched SELDON_MODELS_HOME.
    use_stub_lock(tmp_path, p)
    (p / "seldon.yaml").write_text(yaml.safe_dump({
        "event_store": {"path": "seldon_events.jsonl", **({"placement": placement} if placement else {})},
        "neo4j": {"database": NEO4J_DB, "uri": os.getenv("NEO4J_URI",
                                                         "bolt://localhost:7687")},
        "project": {"domain": "research", "name": "t", "slug": "t"},
        "dispatch": dispatch,
    }), encoding="utf-8")
    if placement != "common_dir":
        (p / "seldon_events.jsonl").write_text("", encoding="utf-8")
    install_commit_gate(p)
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "init")
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True,
                   capture_output=True)
    git(p, "remote", "add", "origin", str(origin))
    git(p, "push", "-q", "-u", "origin", "main")
    write_stub(p, {})
    if not real_probe:
        from seldon.core import sessions_port
        sessions_port.use_stand_in(p)
    return p


def use_stub_lock(tmp_path: Path, p: Path) -> Path:
    """Point SELDON_MODELS_HOME at a fixture lock whose CLI is the project's stub `claude`."""
    from tests.models_fixture import write_models_home
    home = write_models_home(tmp_path / "models_home", cli_path=p / "bin" / "claude")
    os.environ["SELDON_MODELS_HOME"] = str(home)
    return home


def add_task(p: Path, stem: str, extra: str = "", commit: bool = True) -> str:
    rel = f"cc_tasks/{stem}.md"
    (p / rel).write_text(TASK_BODY.format(stem=stem, extra=extra), encoding="utf-8")
    if commit:
        git(p, "add", "--", rel)
        git(p, "commit", "-q", "-m", f"task {stem}", "--", rel)
        git(p, "push", "-q")
    return rel


def register(p: Path, driver, domain_config, stem: str, created_at: str) -> str:
    # SEL-043 ADDENDUM 01: the session's test database is shared by every test and every scenario registers the same
    # few names at one `created_at`, so an earlier test's `a` was read by `task_states` and queued by the dispatcher
    # in whichever order Neo4j scanned them. A scenario's name is its own: an earlier one's same-named task goes.
    with driver.session(database=NEO4J_DB) as s:
        s.run("MATCH (t:ResearchTask {name: $n}) DETACH DELETE t", n=stem)
    return create_artifact(
        project_dir=p, driver=driver, database=NEO4J_DB, domain_config=domain_config,
        artifact_type="ResearchTask",
        properties={"description": f"stub task {stem}", "name": stem,
                    "source_file": f"cc_tasks/{stem}.md", "created_at": created_at},
        actor="desktop", authority="accepted")


STUB = '''#!{python}
"""Stub `claude -p`: does what bin/stub_spec.json says for the task named in the prompt."""
import json, os, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, {repo!r})
sys.stdout.reconfigure(line_buffering=True)  # a test may wait on a line of this log
prompt = sys.argv[sys.argv.index("-p") + 1]
stem = re.search(r"cc_tasks/([A-Za-z0-9_.-]+)\\.md", prompt).group(1)
spec = json.loads(Path({spec!r}).read_text()).get(stem, {{}})
if spec.get("launch_error"):
    # DISP-001R Part A: a CLI that exits before any model turn, its error on stderr.
    print(spec["launch_error"], file=sys.stderr)
    sys.exit(spec.get("exit", 1))
if "--worktree" in sys.argv:
    # As CLI 2.1.303 does (DISP-001R Part A): a name over 64 characters is refused; with no name the CLI generates
    # one, cuts `<repo>/.claude/worktrees/<name>` on `worktree-<name>` from HEAD and enters it.
    i = sys.argv.index("--worktree")
    name = sys.argv[i + 1] if i + 1 < len(sys.argv) and not sys.argv[i + 1].startswith("-") else None
    if name is not None and len(name) > 64:
        print("Error: Invalid worktree name: must be 64 characters or fewer", file=sys.stderr)
        sys.exit(1)
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                         check=True).stdout.strip()
    # The stand-in names the tree after the stem when that fits, so a test can find it; the real CLI's names are
    # random words. A longer stem gets a short generated name, as the real CLI's always is.
    name = name or spec.get("worktree_name") or (stem if len(stem) <= 64 else
                                                 "cli-" + __import__("hashlib").sha1(stem.encode()).hexdigest()[:8])
    wt = Path(top) / ".claude" / "worktrees" / name
    if not wt.exists():
        subprocess.run(["git", "worktree", "add", "-q", "-b", "worktree-" + name, str(wt), "HEAD"], cwd=top,
                       check=True, capture_output=True)
    os.chdir(wt)
cwd = Path.cwd()
# The CLI's own first records: `init` names its working directory (the worktree), then the first model turn.
print(json.dumps({{"type": "system", "subtype": "init", "cwd": str(cwd.resolve()), "session_id": "stub",
                  "claude_code_version": "stub"}}))
print(json.dumps({{"type": "assistant", "message": {{"id": "stub-1", "role": "assistant", "content": []}}}}))
if spec.get("usage_tokens"):
    # SEL-158: a turn whose usage the inspector reads (`stations.launch_tokens`), flushed so it is in the log while
    # the session still runs.
    print(json.dumps({{"type": "assistant", "message": {{"id": "stub-usage", "role": "assistant", "content": [],
                      "usage": {{"input_tokens": spec["usage_tokens"], "output_tokens": 0}}}}}}), flush=True)
print("stub cc:", " ".join(sys.argv[1:]))
print("stub cwd:", "worktree" if "/worktrees/" in str(cwd) else "primary")
def mark(what):
    if spec.get("mark"):
        with open(spec["mark"], "a") as fh:
            fh.write(f"{{stem}} {{what}} {{time.time()}}\\n")
mark("start")
if spec.get("rendezvous"):
    # SEL-049: overlap by a rendezvous, not by a `sleep` long enough to cover a peer's launch (SEL-047 saw that window
    # missed under load: Luo et al. FSE 2014's "async wait"). Wait until every named peer has written its `start` mark
    # (a test may be the peer: it writes `<name> start <t>` itself), up to `ceiling_s`; then go on and say which way it
    # ended, as a mark the test can assert on. A missed ceiling never hangs the test: the session proceeds.
    rv = spec["rendezvous"]
    if not spec.get("mark") or not rv.get("peers") or "ceiling_s" not in rv:
        print("stub rendezvous needs `mark`, `rendezvous.peers` and `rendezvous.ceiling_s`", file=sys.stderr)
        sys.exit(2)
    def started():
        p = Path(spec["mark"])
        return {{ln.split()[0] for ln in (p.read_text().splitlines() if p.exists() else [])
                 if ln.split()[1:2] == ["start"]}}
    deadline = time.monotonic() + rv["ceiling_s"]
    while not set(rv["peers"]) <= started() and time.monotonic() < deadline:
        time.sleep(0.05)
    missing = sorted(set(rv["peers"]) - started())
    if missing:
        print("stub rendezvous: ceiling", rv["ceiling_s"], "s reached; not started:", " ".join(missing))
    mark("rendezvous_missed" if missing else "rendezvous_met")
if spec.get("dump_env"):
    Path(spec["dump_env"]).write_text(json.dumps(
        {{k: v for k, v in os.environ.items() if k.startswith(spec.get("dump_env_prefix", "ANTHROPIC_DEFAULT_"))}}))
if spec.get("pidfile"):
    Path(spec["pidfile"]).write_text(str(os.getpid()))
if spec.get("snapshot_lease"):
    # SEL-043: the pass lease's body as the holder left it while this session runs (its phase, AD-037-R17).
    Path(spec["snapshot_lease"]).write_text(
        (Path(os.environ["SELDON_PRIMARY_CHECKOUT"]) / ".seldon" / "dispatch.lock").read_text())
for rel, text in (spec.get("write") or {{}}).items():
    (cwd / rel).parent.mkdir(parents=True, exist_ok=True)
    with open(cwd / rel, "a") as fh:
        fh.write(text)
for rel, target in (spec.get("symlink") or {{}}).items():
    # SEL-017 Part A: a session links gitignored data from the primary checkout itself, as hazbrief's did.
    (cwd / rel).parent.mkdir(parents=True, exist_ok=True)
    (cwd / rel).symlink_to(Path(os.environ["SELDON_PRIMARY_CHECKOUT"]) / target)
for rel, (old, new) in (spec.get("replace") or {{}}).items():
    path = cwd / rel
    path.write_text(path.read_text().replace(old, new))
for rel, text in (spec.get("primary_append") or {{}}).items():
    from seldon.core.worktree import locked
    with locked(Path(os.environ["SELDON_PRIMARY_CHECKOUT"]) / rel) as fh:
        fh.write(text)
for repo, files in (spec.get("other_commit") or {{}}).items():
    # DISP-004R: a cross-repo session commits on another repository's main by path (AD-036-R12).
    for rel, text in files.items():
        (Path(repo) / rel).parent.mkdir(parents=True, exist_ok=True)
        with open(Path(repo) / rel, "a") as fh:
            fh.write(text)
    subprocess.run(["git", "-C", repo, "add", "--", *files], check=True)
    subprocess.run(["git", "-C", repo, "commit", "-q", "-m", f"{{stem}}: cross-repo", "--", *files], check=True)
if spec.get("sleep"):
    time.sleep(spec["sleep"])
if spec.get("append_event"):
    from seldon.core.events import append_event, make_event
    append_event(cwd, make_event("note_recorded", "cc", "accepted", {{"stem": stem}}))
if spec.get("result", True):
    # SEL-013R: a spec may give the RESULT's text (a `## For <consumer>` section the finish's return writer reads).
    (cwd / "cc_tasks" / f"{{stem}}_RESULT.md").write_text(spec.get("result_text", "# RESULT\\n"))
if spec.get("complete"):
    from seldon.core.artifacts import walk_to_completed
    from seldon.domain.loader import load_domain_config
    from seldon.config import get_neo4j_driver
    d = get_neo4j_driver({{"neo4j": {{"uri": {uri!r}, "database": {db!r}}}}})
    tid = d.session(database={db!r}).run(
        "MATCH (t:ResearchTask {{source_file: $s}}) RETURN t.artifact_id AS i",
        s=f"cc_tasks/{{stem}}.md").single()["i"]
    walk_to_completed(project_dir=cwd, driver=d, database={db!r},
                      domain_config=load_domain_config(Path({research!r})),
                      artifact_id=tid, current_state="in_progress", actor="cc")
    d.close()
if spec.get("commit", True) and spec.get("result", True):
    paths = ([f"cc_tasks/{{stem}}_RESULT.md"] + list((spec.get("write") or {{}}).keys())
             + list((spec.get("replace") or {{}}).keys()))
    if (spec.get("append_event") or spec.get("complete")) and subprocess.run(
            ["git", "ls-files", "--error-unmatch", "seldon_events.jsonl"], capture_output=True).returncode == 0:
        # SEL-096: a session commits the store only where it is a tracked file (`working_tree`); under `common_dir`
        # its lines are already in the one shared store.
        paths.append("seldon_events.jsonl")
    subprocess.run(["git", "add", "--", *paths], check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"{{stem}}: result", "--", *paths],
                   check=True)
elif spec.get("work_commit"):
    # SEL-040: a session that committed work and no RESULT before its transport failed (HB-189).
    paths = list((spec.get("write") or {{}}).keys())
    subprocess.run(["git", "add", "--", *paths], check=True)
    subprocess.run(["git", "commit", "-q", "-m", spec["work_commit"], "--", *paths], check=True)
for n in range(spec.get("classifier_blocks", 0)):
    # FRICTION-002 Part D: the CLI runs the launch's PermissionDenied hook after each classifier denial.
    hooks = json.loads(sys.argv[sys.argv.index("--settings") + 1])["hooks"]["PermissionDenied"]
    subprocess.run(hooks[0]["hooks"][0]["command"], shell=True, check=True, input=json.dumps(
        {{"hook_event_name": "PermissionDenied", "tool_name": "Bash", "tool_use_id": f"tu{{n}}",
         "tool_input": {{"command": "git push --force"}}, "reason": f"blocked {{n}}"}}), text=True)
for part in spec.get("part_complete") or []:
    subprocess.run([sys.executable, "-m", "seldon", "dispatch", "part-complete", "--part", part], check=True)
if spec.get("stop_hook"):
    # As the CLI does when the session tries to end (FRICTION-002 Part C): run the launch's Stop hook.
    hooks = json.loads(sys.argv[sys.argv.index("--settings") + 1])["hooks"]["Stop"]
    r = subprocess.run(hooks[0]["hooks"][0]["command"], shell=True, check=True, capture_output=True, text=True,
                       input=json.dumps({{"hook_event_name": "Stop", "cwd": str(Path.cwd()),
                                         "stop_hook_active": False}}))
    print("stub stop hook:", r.stdout.strip() or "(allowed)")
if spec.get("await_event"):
    # SEL-068: stay alive until the primary checkout's store holds an event of this type (a station's answer to what
    # the session wrote), up to `ceiling_s`, then mark which way it ended. A ceiling, not a sleep: a met wait costs one
    # inspection interval, and a missed one never hangs the test.
    from seldon.core.events import read_events
    aw = spec["await_event"]
    primary = Path(os.environ["SELDON_PRIMARY_CHECKOUT"])
    deadline = time.monotonic() + aw["ceiling_s"]
    def seen():
        return any(e.get("event_type") == aw["type"] for e in read_events(primary))
    while not seen() and time.monotonic() < deadline:
        time.sleep(0.1)
    mark("await_met" if seen() else "await_missed")
if spec.get("print"):
    print(spec["print"])
if spec.get("tail"):
    # SEL-040: the end of a real session's stream (a fixture cut from its log), its own `result` record included.
    print(Path(spec["tail"]).read_text().rstrip("\\n"))
    mark("end")
    sys.exit(spec.get("exit", 0))
mark("end")
# AD-035 R6: the CLI's stream ends in a result object whose `modelUsage` names the served model.
# The stub serves what `--model` asked for, unless the spec plants a substitution.
served = spec.get("served") or sys.argv[sys.argv.index("--model") + 1]
print(json.dumps({{"type": "result", "subtype": "success", "usage": {{"output_tokens": 1}},
                  "modelUsage": {{served: {{"outputTokens": 1, "inputTokens": 1}}}}}}))
sys.exit(spec.get("exit", 0))
'''


def write_stub(p: Path, spec: dict) -> None:
    spec_path = p / "bin" / "stub_spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    stub = p / "bin" / "claude"
    stub.write_text(STUB.format(python=sys.executable, repo=str(SELDON_REPO),
                                spec=str(spec_path), research=str(RESEARCH_YAML),
                                uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
                                db=NEO4J_DB), encoding="utf-8")
    stub.chmod(0o755)


def run_cli(p: Path, group, argv):
    """Invoke a click group with cwd at the project, as launchd would."""
    prev = Path.cwd()
    os.chdir(p)
    try:
        return CliRunner().invoke(group, argv, catch_exceptions=False)
    finally:
        os.chdir(prev)


def task_states(driver) -> dict:
    with driver.session(database=NEO4J_DB) as s:
        return {r["n"]: r["s"] for r in s.run(
            "MATCH (t:ResearchTask) RETURN t.name AS n, t.state AS s")}


# ----------------------------------------------------------------------- normalization

_UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?")
_HEX_RE = re.compile(r"\b[0-9a-f]{7,40}\b")
_WALL_RE = re.compile(r"(\"wall_clock_s\": |in )\d+(?:\.\d+)?(s?)")


def normalize(text: str, project: Path) -> str:
    """Replace what differs between two runs of one scenario and nothing else.

    Paths, the host and pid in a holder id, uuids, timestamps, commit shas and wall clock.
    Ids are numbered by first appearance, so two transcripts are equal only when every id
    recurs in the same places.
    """
    import socket
    for form in {str(project.resolve()), str(project)}:
        text = text.replace(form, "<PROJ>")
    text = text.replace(str(Path(sys.executable)), "<PY>")
    text = re.sub(re.escape(socket.gethostname()) + r":\d+", "<HOST>:<PID>", text)
    for pattern, tag in ((_UUID_RE, "UUID"), (_HEX_RE, "HEX")):
        seen: dict[str, str] = {}
        text = pattern.sub(lambda m: seen.setdefault(m.group(0), f"<{tag}-{len(seen) + 1}>"),
                           text)
    text = _TS_RE.sub("<TS>", text)
    text = _WALL_RE.sub(lambda m: f"{m.group(1)}<WALL>{m.group(2)}", text)
    return text


def events_dump(p: Path) -> str:
    lines = []
    for raw in (p / "seldon_events.jsonl").read_text(encoding="utf-8").splitlines():
        if raw.strip():
            lines.append(json.dumps(json.loads(raw), sort_keys=True))
    return "\n".join(lines)
