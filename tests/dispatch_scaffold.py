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

import itertools
import json
import os
import re
import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import yaml
from click.testing import CliRunner

from seldon.core import dispatch as D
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
    """A git project with a dispatch block, a tracked event store and a bare origin: `build_project`'s project, copied.

    SEL-187 (AD-041-R5, plan item 2): building costs about 1.6 s, most of it the `init` commit through the three commit
    hooks (three Python starts), and the bytes are the same every time for the same options. So the project is built
    once per process (once per xdist worker) for each set of options into a template, and each call copies it and
    gives the copy its own paths (`_copy_template`). Options whose bytes would name the test's own directory, or that
    are not plain data, are not covered: they build as today (`template_covers`). `real_probe` writes no byte, so it is
    covered: the stand-in is registered on the copy's own path, as `build_project` registers it on its own.

    The template is built from this process's code, so a seeded break in the build (S21, `install_commit_gate`) or in
    the hooks (S13 to S15) fails the template's build, and with it every test that asks for the project."""
    key = _template_key(tmp_path, dispatch_extra, track_store, union_store, placement)
    if key is None:
        return build_project(tmp_path, dispatch_extra=dispatch_extra, track_store=track_store,
                             union_store=union_store, placement=placement, real_probe=real_probe)
    template = _TEMPLATES.get(key)
    if template is None:
        template = _build_template(dispatch_extra=dispatch_extra, track_store=track_store,
                                   union_store=union_store, placement=placement)
        _TEMPLATES[key] = template
    p = _copy_template(template, tmp_path)
    if not real_probe:
        from seldon.core import sessions_port
        sessions_port.use_stand_in(p)
    return p


#: options key -> template directory (`proj/`, `origin.git/`, `models_home/`, `init_commit`), for this process only.
_TEMPLATES: dict[str, Path] = {}
_TEMPLATE_HOME: list[Path] = []
_ATTEMPTS = itertools.count()


def _template_key(tmp_path: Path, dispatch_extra, track_store, union_store, placement) -> str | None:
    """The options as canonical JSON, or None when the template cannot cover them.

    Not covered: options that are not plain data (`json.dumps` refuses them), and options naming the test's own
    directory (a secrets directory, a recorder script), which no template built elsewhere can hold. The test database
    and the Neo4j URI are part of the key because `seldon.yaml`, which is committed, carries them."""
    try:
        key = json.dumps({"dispatch_extra": dispatch_extra, "track_store": track_store, "union_store": union_store,
                          "placement": placement, "database": NEO4J_DB,
                          "uri": os.getenv("NEO4J_URI", "bolt://localhost:7687")}, sort_keys=True)
    except (TypeError, ValueError):
        return None
    tmp = Path(tmp_path)
    if any(form in key for form in {str(tmp), str(tmp.resolve()), json.dumps(str(tmp))[1:-1],
                                     json.dumps(str(tmp.resolve()))[1:-1]}):
        return None
    return key


def template_covers(tmp_path: Path, *, dispatch_extra: dict | None = None, track_store: bool = True,
                    union_store: bool = True, placement: str | None = None, real_probe: bool = False) -> bool:
    """Whether `make_project` copies a template for these options (`real_probe` never changes that)."""
    return _template_key(tmp_path, dispatch_extra, track_store, union_store, placement) is not None


def _template_for(tmp_path: Path, **opts) -> Path:
    """The template these options are copied from (tests only); it must already exist."""
    opts.pop("real_probe", None)
    return _TEMPLATES[_template_key(tmp_path, opts.get("dispatch_extra"), opts.get("track_store", True),
                                    opts.get("union_store", True), opts.get("placement"))]


def _template_roots() -> list[Path]:
    return list(_TEMPLATES.values())


def _build_template(**opts) -> Path:
    """Build the project once into a fresh directory of this process's template home and record its `init` commit."""
    if not _TEMPLATE_HOME:
        import atexit
        import tempfile
        _TEMPLATE_HOME.append(Path(tempfile.mkdtemp(prefix="seldon_scaffold_templates_")))
        atexit.register(_remove_template_home, _TEMPLATE_HOME[0])
    # A directory per attempt, and a failed attempt's removed: a build that fails (a seeded break, S13 to S15 or S21)
    # is not kept, so the next test's attempt fails with the same cause and not on the half-built directory.
    root = _TEMPLATE_HOME[0] / f"t{next(_ATTEMPTS)}"
    prev_home = os.environ.get("SELDON_MODELS_HOME")
    try:
        p = build_project(root, real_probe=True, **opts)   # real_probe: never register the template's own path
    except BaseException:
        import shutil
        shutil.rmtree(root, ignore_errors=True)   # the build's own error is the one raised; a leftover is harmless
        raise
    finally:
        # build_project points SELDON_MODELS_HOME at the template's lock; the copy points it at its own.
        if prev_home is None:
            os.environ.pop("SELDON_MODELS_HOME", None)
        else:
            os.environ["SELDON_MODELS_HOME"] = prev_home
    raw = subprocess.run(["git", "cat-file", "commit", "HEAD"], cwd=p, check=True, capture_output=True).stdout
    (root / "init_commit").write_bytes(raw)
    return root


def _remove_template_home(home: Path) -> None:
    import shutil
    try:
        shutil.rmtree(home)
    except OSError as e:   # at exit there is no test to fail; say so rather than leave the directory unannounced
        print(f"dispatch_scaffold: could not remove the template directory {home}: {e}", file=sys.stderr)


_COMMIT_TIME_RE = re.compile(rb"^((?:author|committer) .* )(\d+) ([+-]\d{4})$", re.M)


def _copy_template(template: Path, tmp_path: Path) -> Path:
    """Copy the template's project and origin into `tmp_path` and make them the test's own.

    - Paths: the template's directory is replaced by the test's in both repositories' `.git/config` (the origin URL
      and the absolute `core.hooksPath`, each in the form `build_project` writes it); the stub `claude` is rewritten
      to name its own spec, and the models home is written under `tmp_path`, as `build_project` does.
    - The `init` commit: a built project's carries the time it was built, so no two tests share it. The copy's is the
      template's commit object with the time of the copy (same tree, message, author and committer), written into
      both repositories, with the refs and reflogs that named the template's commit naming it instead. The
      template's commit object is not left in the copy.
    - Files are copied, not linked, without their times (`shutil.copy`), so nothing a test writes reaches the template.
    """
    import shutil
    import time
    import zlib
    tmp = Path(tmp_path)
    p, origin = tmp / "proj", tmp / "origin.git"
    for name in ("proj", "origin.git"):
        shutil.copytree(template / name, tmp / name, symlinks=True, copy_function=shutil.copy)
    # Longest form first, so a resolved path (`/private/var/...`) is not cut at its `/var/...` suffix.
    forms = sorted({(str(template.resolve()), str(tmp.resolve())), (str(template), str(tmp))},
                   key=lambda f: len(f[0]), reverse=True)
    pattern = re.compile("|".join(re.escape(old) for old, _ in forms))
    mapping = dict(forms)
    for cfg in (p / ".git" / "config", origin / "config"):
        text = cfg.read_text(encoding="utf-8")
        cfg.write_text(pattern.sub(lambda m: mapping[m.group(0)], text), encoding="utf-8")

    old_raw = (template / "init_commit").read_bytes()
    now = int(time.time())
    off = time.localtime(now).tm_gmtoff
    tz = f"{'-' if off < 0 else '+'}{abs(off) // 3600:02d}{abs(off) % 3600 // 60:02d}".encode()
    old_times = {m.group(2) for m in _COMMIT_TIME_RE.finditer(old_raw)}
    new_raw = _COMMIT_TIME_RE.sub(lambda m: m.group(1) + str(now).encode() + b" " + tz, old_raw)
    old_sha, new_sha = (_object_sha(b"commit", raw) for raw in (old_raw, new_raw))
    stored = zlib.compress(b"commit %d\0" % len(new_raw) + new_raw)
    # SEL-217: copied in the second the template was built, the re-timed commit IS the template's, which the copy
    # already holds (read-only, as git writes objects); there is nothing to re-time, and writing it over itself raised
    # `PermissionError` (test_a_serial_pass_launches_a_build_beside_its_check_in.py, the same-second test).
    for repo_git in ((p / ".git", origin) if new_sha != old_sha else ()):
        new_obj = repo_git / "objects" / new_sha[:2] / new_sha[2:]
        new_obj.parent.mkdir(exist_ok=True)
        new_obj.write_bytes(stored)
        old_obj = repo_git / "objects" / old_sha[:2] / old_sha[2:]
        old_obj.unlink()
        if not any(old_obj.parent.iterdir()):
            old_obj.parent.rmdir()
        for f in [repo_git / "packed-refs", *(repo_git / "refs").rglob("*"), *(repo_git / "logs").rglob("*")]:
            if f.is_file():
                _retarget(f, old_sha, new_sha, old_times, str(now).encode() + b" " + tz)
    use_stub_lock(tmp, p)
    write_stub(p, {})
    return p


def _object_sha(kind: bytes, raw: bytes) -> str:
    import hashlib
    return hashlib.sha1(kind + b" %d\0" % len(raw) + raw).hexdigest()


def _retarget(f: Path, old_sha: str, new_sha: str, old_times: set, new_time: bytes) -> None:
    """Name `new_sha` where `f` (a ref or a reflog) named `old_sha`; a reflog line's time becomes the copy's."""
    data = f.read_bytes()
    out = data.replace(old_sha.encode(), new_sha.encode())
    if "logs" in f.parts:
        out = re.sub(rb"(> )(" + b"|".join(re.escape(t) for t in old_times) + rb") [+-]\d{4}(\t)",
                     lambda m: m.group(1) + new_time + m.group(3), out)
    if out != data:
        f.write_bytes(out)


def build_project(tmp_path: Path, *, dispatch_extra: dict | None = None,
                  track_store: bool = True, union_store: bool = True, placement: str | None = None,
                  real_probe: bool = False) -> Path:
    """A git project with a dispatch block, a tracked event store and a bare origin, built from nothing.

    `make_project` copies this function's project from a template (SEL-187); it calls this function itself for options
    the template does not cover, and the equality test compares the two.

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
    # SEL-387: git packs a repository by itself after a commit or a push once it guesses at 100 loose objects, a guess it
    # makes from one folder of them. `_copy_template` and some tests remove a loose object by its path.
    git(p, "config", "maintenance.auto", "false")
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
    git(origin, "config", "maintenance.auto", "false")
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
    """Invoke a click group with cwd at the project, as launchd would. The supervisors a pass starts are remembered, so
    that the test ends after they do (`join_supervisors`)."""
    prev = Path.cwd()
    os.chdir(p)
    try:
        res = CliRunner().invoke(group, argv, catch_exceptions=False)
    finally:
        os.chdir(prev)
    _SUPERVISORS.update({int(pid): Path(p) for pid in _SUPERVISOR_RE.findall(res.output)})
    return res


def task_states(driver) -> dict:
    with driver.session(database=NEO4J_DB) as s:
        return {r["n"]: r["s"] for r in s.run(
            "MATCH (t:ResearchTask) RETURN t.name AS n, t.state AS s")}


# ----------------------------------------------------------------------- waiting for detached supervisors (SEL-321)
#
# One wait for every test that starts one. It ends when the work is done, at once when the work can no longer be done
# (a dead holder, a finish that gave up), and otherwise when nothing has moved for STALL_S. Before SEL-321 each file had
# its own, ending after a fixed 90 to 300 s: at a load of 184 that failed finishes which were still going on
# (docs/evidence/red_main_dispatcher_waits/waits.md).

#: How long nothing at all may move in a project before a wait on it fails. The evidence file gives the measured
#: longest still stretch, which this is several times.
STALL_S = 180
#: A guard against work that moves for ever, not a window.
WAIT_CEILING_S = 900
#: SEL-049: how long a stub waits at a rendezvous for its peer's `start` mark, or for the test's own, before it gives up
#: and goes on. A ceiling: a met rendezvous takes as long as the peer's launch or the test's second pass does. Under
#: STALL_S, so that a missed one fails as such, in the test's own assertion.
RENDEZVOUS_CEILING_S = 150
WAIT_POLL_S = 0.25

LEASE_DIR = ".seldon/leases"
_SUPERVISOR_RE = re.compile(r"\(supervisor pid (\d+)\)")
#: supervisors started by the passes this process ran, by pid, each with its project
_SUPERVISORS: dict[int, Path] = {}


def lease_readings(p: Path) -> dict:
    """The project's worktree leases by task stem."""
    return {Path(x["path"]).stem: x for x in D.worktree_leases(p, {"lease_dir": LEASE_DIR})}


def dead_holders(p: Path) -> list:
    """The leases whose holder is gone without releasing them: a probe found the holder dead (`alive` False: the
    flock free, or before `supervising` the PID gone), and a read of the body made AFTER that probe still names the
    same holder. A release writes `holder: null` before it drops the flock (`D.Lease.__exit__`), so a lease released
    between the first read and its probe reads null on the second; only a holder that died holding it does not.
    One read alone cannot tell the two apart: SEL-079's first version of this check failed on ordinary releases."""
    suspect = {stem: x["body"].get("holder") for stem, x in lease_readings(p).items() if x["held"] and not x["alive"]}
    if not suspect:
        return []
    again = lease_readings(p)
    return sorted(stem for stem, holder in suspect.items()
                  if stem in again and again[stem]["body"].get("holder") == holder)


def _unsettled(p: Path, driver, names) -> dict:
    """What still stands between the tasks and their end; empty when they are settled. Read in this order: a finish
    records its task's state, then claims its removals, then gives its leases back (AD-034-R76), so with no lease held
    the claims and the states read afterwards are final."""
    held = sorted(stem for stem, x in lease_readings(p).items() if x["held"])
    removing = sorted(f.name for f in (p / LEASE_DIR).glob(f"*{D.REMOVAL_CLAIM_SUFFIX}"))
    states = task_states(driver)
    open_ = {n: states.get(n) for n in names if states.get(n) in ("in_progress", None)}
    return {k: v for k, v in (("held", held), ("removing", removing), ("open", open_)) if v}


def _cannot_settle(p: Path, driver, names) -> str | None:
    """Why no more waiting can settle the tasks, or None."""
    dead = dead_holders(p)
    if dead:
        return f"holder dead for {dead}"
    left = _unsettled(p, driver, names)
    if left.get("held"):
        return None
    if left.get("removing"):
        # A finish unlinks its claim while it still holds it, so a file whose flock is free was left by a dead one.
        gone = [n for n in left["removing"] if not D.flock_held(p / LEASE_DIR / n) and (p / LEASE_DIR / n).exists()]
        return f"the finish died while removing its tree: {gone}" if gone else None
    # In a real project the next pass answers this (`released_unfinished`); a test runs no pass while it waits.
    return f"nobody works on {left['open']}: its supervisor gave its lease back without a finish" if left else None


def _moved(p: Path) -> tuple:
    """What a supervisor, its session or its gate changes as it goes on: logs, leases, the lock journal, the store and
    the branches' reflogs."""
    files = [p / "seldon_events.jsonl", p / ".git" / "seldon" / "events.jsonl"]
    for d in (p / "logs" / "dispatch", p / ".seldon", p / ".git" / "logs", p / ".git" / "worktrees"):
        files += d.rglob("*")
    out = []
    for f in files:
        try:
            st = f.stat()
        except FileNotFoundError:
            continue
        out.append((str(f), st.st_size, st.st_mtime_ns))
    return tuple(sorted(out))


def _picture(p: Path) -> str:
    leases = {stem: {"held": x["held"], "alive": x["alive"],
                     **{k: x["body"].get(k) for k in ("holder", "pid", "acquired_at", "last_holder", "released_at")}}
              for stem, x in lease_readings(p).items()}
    logs = "".join(f"--- {f.name}\n{f.read_text(encoding='utf-8', errors='replace')}"
                   for f in sorted((p / "logs" / "dispatch").glob("*.supervisor.log")))
    return f"load {os.getloadavg()[0]:.0f}\nleases {json.dumps(leases, indent=1)}\n{logs or '(no supervisor log)'}"


def wait_until(p: Path, pred, what: str, cannot=lambda: None, stall_s: float | None = None) -> None:
    """Wait for `pred()` while the project `p` moves. Fails when `cannot()` says why it never will be, when nothing in the
    project has moved for `stall_s` (STALL_S), or at WAIT_CEILING_S; the message says which, and shows the leases and the logs."""
    stall_s = STALL_S if stall_s is None else stall_s
    start = last = time.monotonic()
    seen = None
    while not pred():
        now, state = time.monotonic(), _moved(p)
        if state != seen:
            seen, last = state, now
        why = cannot()
        if not why and now - last >= stall_s:
            why = f"nothing moved for {now - last:.0f} s"
        if not why and now - start >= WAIT_CEILING_S:
            why = "still moving at the ceiling"
        if why:
            raise AssertionError(f"waited {now - start:.1f} s for {what}: {why}; {_picture(p)}")
        time.sleep(WAIT_POLL_S)


def wait_settled(p: Path, driver, names) -> None:
    """Wait until every named task has left `in_progress`, no worktree lease is held, and no finish is still removing its
    tree (SEL-313: it does so after both leases are back)."""
    wait_until(p, lambda: not _unsettled(p, driver, names), f"{list(names)} to settle",
               cannot=lambda: _cannot_settle(p, driver, names))


def _child_runs(pid: int) -> bool:
    """Is `pid` this process's own child, and running? One already reaped, or not ours, is not."""
    try:
        return os.waitpid(pid, os.WNOHANG) == (0, 0)
    except ChildProcessError:
        return False


def join_supervisors() -> None:
    """Wait for the supervisors this test's passes started to end (`tests/pytest_basetemp.py` calls it after each test).

    A finish goes on writing in the test's folder after its task is settled for every reader: since AD-034-R76 it removes
    its tree, records that and commits the records with no lock held. One that stops moving is ended here, its session
    with it, and named, so a stuck supervisor is a red test of its own file and not an unnamed red session."""
    from seldon.commands.dispatch_worktree import SESSION_PGID_FIELD
    stuck = []
    while _SUPERVISORS:
        pid, p = _SUPERVISORS.popitem()
        try:
            wait_until(p, lambda: not _child_runs(pid), f"supervisor {pid}, which outlives its test, to end")
        except AssertionError as exc:
            groups = [pid] + [x["body"][SESSION_PGID_FIELD] for x in lease_readings(p).values()
                              if x["body"].get("pid") == pid and x["body"].get(SESSION_PGID_FIELD)]
            for group in groups:
                try:
                    os.killpg(group, signal.SIGKILL)
                except ProcessLookupError:
                    pass        # it ended since the lease was read
            os.waitpid(pid, 0)
            stuck.append(str(exc))
    if stuck:
        raise AssertionError("\n".join(stuck))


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
