"""The workspace port (AD-041-R3), first slice: the repository facts a pass asks once (SEL-192, plan item 3).

AD-041-R3 names four ports by purpose. The workspace port holds the repository, its worktrees, and the files in them.
This module holds the one thing a pass needs from it so far: **inside a pass, a path's repository facts are asked of
git once, and every later asker in the same pass gets that answer.**

**Why these two questions, and only these.** SEL-192 Part A logged every git question the five costliest scaffold
files asked (`docs/evidence/sel192/repeats.md`). 45 % of 12,606 calls repeated a question already answered in the
same state. 71 % of those repeats were two questions whose answer is fixed for as long as the path exists:
- the git common directory, which `worktree.primary_checkout` asks under `anchor`, under `dispatch.config_path`, for
  every state file a pass resolves (about 11 times a pass);
- the top level, which `hooks.toplevel` asks.

`events.git_common_dir` already treats the first as fixed and caches it per project. That is the precedent. The
other repeated questions (`status`, `rev-parse HEAD`, `check-ignore`, `config`) depend on the working tree. Part A
saw 63 askings whose answer changed with no git write in between, so they are not remembered here. A sound state
signal for them costs what `status` costs (`docs/evidence/sel192/prediction.md`).

**The rules of the memory, each pinned by `tests/test_sel192_a_pass_asks_a_paths_repository_once.py`:**
- Memory exists only inside `pass_scope()`, which `seldon dispatch once` opens around its whole pass. Outside a scope,
  every asking goes to git exactly as before. So a supervisor, a hook, the MCP server and every other process are
  unchanged, and no answer outlives the pass that asked it.
- Only a successful answer (exit 0) is kept. A failure is asked again, so "not in a work tree" stays as live as it was.
- The key is the path's real path. A remembered answer is dropped when the path is no longer a directory, so a
  worktree removed during the pass is asked again and fails as it does outside a pass.
- A nested scope shares the outer pass's memory. A thread starts with no scope (`contextvars`), so it asks git.
- `remembered` refuses any question not on the invariant list. A state question cannot be added to it by accident.

**One parse of each YAML text (SEL-358).** `parsed_yaml` keeps, for the pass, what a text parsed to. The key is the
text, which the caller has just read from disk, so a file that changed during the pass is a different key and no old
copy can be served. What is saved is the parse, about 0.1 s for seldon's own `seldon.yaml`, never the read.

**Real adapter and stand-in.** The real adapter is the caller's own git call, which `remembered` receives as `ask`.
The caller keeps its environment, its `-C`, and its error handling. This slice has no in-memory stand-in, because no
test needs one: these two answers cost one git call per pass. AD-041-R3's stand-in for this port arrives with the
first seam that answers a test from it (plan items 8 and 9).
"""
from __future__ import annotations

import os
import pickle
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Any, Callable

import yaml

#: `git rev-parse --path-format=absolute --git-common-dir`, as `worktree.primary_checkout` asks it.
COMMON_DIR = ("rev-parse", "--path-format=absolute", "--git-common-dir")
#: `git rev-parse --show-toplevel`, as `hooks.toplevel` asks it.
TOPLEVEL = ("rev-parse", "--show-toplevel")
#: The questions whose answer cannot change while the path exists, and so may be remembered for a pass.
INVARIANT = frozenset({COMMON_DIR, TOPLEVEL})

_PASS: ContextVar[dict | None] = ContextVar("seldon_workspace_pass", default=None)
#: SEL-358: the pass's parsed YAML, `{text: the pickled value}`. Opened and closed with `_PASS`.
_PARSED: ContextVar[dict | None] = ContextVar("seldon_parsed_yaml", default=None)


@contextmanager
def pass_scope():
    """Open the pass's memory for the body of the `with`, or join the one already open."""
    if _PASS.get() is not None:
        yield
        return
    token, parsed = _PASS.set({}), _PARSED.set({})
    try:
        yield
    finally:
        _PARSED.reset(parsed)
        _PASS.reset(token)


def in_pass() -> bool:
    return _PASS.get() is not None


def remembered(path, question: tuple, ask: Callable):
    """`ask()`'s answer to `question` about `path`, asked at most once per path inside a pass.

    `ask` is the caller's own git call. Its result (a `CompletedProcess`) is returned as it is. Only a result with
    `returncode == 0` is kept. An exception raised by `ask` propagates and nothing is kept.

    Raises:
        ValueError: `question` is not in `INVARIANT`.
    """
    if question not in INVARIANT:
        raise ValueError(f"{question!r} is not a question whose answer is fixed while the path exists; "
                         f"only {sorted(INVARIANT)} may be remembered for a pass (SEL-192)")
    memory = _PASS.get()
    if memory is None:
        return ask()
    real = os.path.realpath(Path(path))
    key = (real, question)
    hit = memory.get(key)
    if hit is not None:
        if os.path.isdir(real):
            return hit
        del memory[key]
    result = ask()
    if result.returncode == 0:
        memory[key] = result
    return result


def parsed_yaml(text: str) -> Any:
    """`yaml.safe_load(text)`, parsed at most once for each text inside a pass (SEL-358). Every caller gets its own copy
    (a pickle, so dates and sets come back as they were), and a text that does not parse is refused each time.

    Raises:
        yaml.YAMLError: `text` is not YAML.
    """
    memory = _PARSED.get()
    if memory is None:
        return yaml.safe_load(text)
    if text not in memory:
        memory[text] = pickle.dumps(yaml.safe_load(text))
    return pickle.loads(memory[text])
