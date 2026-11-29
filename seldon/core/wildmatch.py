"""git's `wildmatch` path patterns, the one matcher for protected paths and governed-commit globs (AD-038-R49, SEL-066).

**What it implements.** A pattern is matched against a whole repository-relative posix path, as git matches a
`:(glob)` pathspec (`gitglossary(7)`, "glob") and as `gitignore(5)` describes its asterisks:

- `*` matches anything except `/`; `?` matches one character except `/`;
- `[...]` matches one character of a class (`[!...]` or `[^...]` negates it; ranges `a-z`); it never matches `/`;
- `**` as a whole path segment crosses `/`: a leading `**/` matches in every directory, a trailing `/**` matches
  everything inside, and `a/**/b` matches `a/b`, `a/x/b`, `a/x/y/b`. Any other `**` is an ordinary `*`;
- `\\x` matches `x` literally.

**Why a translation and not a library.** `fnmatch`'s `*` crosses `/` (so `for_operator/*.md` would take
`for_operator/done/x.md`, which is the very path factory needs left out), and Python has no wildmatch in its standard
library. `pathspec`'s `gitwildmatch` is the library form; Section 8 (lean stack) asks a dependency to earn its weight,
and these are a dozen lines over `re`, tested against git's own documented examples
(`tests/test_sel066_wildmatch_and_protected_paths.py`). No gitignore negation (`!`), no basename-anywhere rule for a
slashless pattern: a protected list and an allowlist name paths from the repository root, as a ruleset does.
"""
from __future__ import annotations

import re
from functools import lru_cache

#: The characters that make an entry a pattern rather than an exact path.
GLOB_CHARS = frozenset("*?[")


class PatternError(ValueError):
    """A pattern that does not translate (an unclosed `[`, an empty pattern, a path outside the repository)."""


def is_glob(entry: str) -> bool:
    return any(c in GLOB_CHARS for c in entry)


def _class(pattern: str, i: int) -> tuple[str, int]:
    """The regex for the bracket expression starting at `pattern[i] == '['`, and the index after it."""
    j = i + 1
    negate = j < len(pattern) and pattern[j] in "!^"
    if negate:
        j += 1
    start = j
    # A `]` first in the class is a member, as in POSIX and git.
    if j < len(pattern) and pattern[j] == "]":
        j += 1
    while j < len(pattern) and pattern[j] != "]":
        j += 1
    if j >= len(pattern):
        raise PatternError(f"pattern {pattern!r} has an unclosed '[' at {i}")
    body = pattern[start:j].replace("\\", "\\\\").replace("^", "\\^").replace("[", "\\[").replace("]", "\\]")
    # The class never matches `/`, negated or not (wildmatch's WM_PATHNAME).
    return (f"[^/{body}]" if negate else f"(?!/)[{body}]"), j + 1


@lru_cache(maxsize=512)
def compile_pattern(pattern: str) -> re.Pattern:
    """The compiled, anchored regex for one wildmatch pattern. Raises `PatternError`."""
    if not isinstance(pattern, str) or not pattern.strip():
        raise PatternError(f"a path pattern must be a non-empty string, got {pattern!r}")
    if pattern.startswith("/") or ".." in pattern.split("/"):
        raise PatternError(f"pattern {pattern!r} is not repository-relative")
    out, i, n = [], 0, len(pattern)
    while i < n:
        c = pattern[i]
        if c == "*":
            j = i
            while j < n and pattern[j] == "*":
                j += 1
            run = j - i
            seg_start = i == 0 or pattern[i - 1] == "/"
            seg_end = j == n or pattern[j] == "/"
            if run >= 2 and seg_start and seg_end:
                if j == n:
                    # trailing `**` (`a/**` or a bare `**`): everything below, at any depth
                    out.append(".*")
                    i = j
                else:
                    # `**/`: zero or more whole directories
                    out.append("(?:[^/]*/)*")
                    i = j + 1
                continue
            out.append("[^/]*")
            i = j
        elif c == "?":
            out.append("[^/]")
            i += 1
        elif c == "[":
            rx, i = _class(pattern, i)
            out.append(rx)
        elif c == "\\" and i + 1 < n:
            out.append(re.escape(pattern[i + 1]))
            i += 2
        else:
            out.append(re.escape(c))
            i += 1
    try:
        return re.compile("".join(out) + r"\Z", re.DOTALL)
    except re.error as exc:
        raise PatternError(f"pattern {pattern!r} does not compile: {exc}") from exc


def match(pattern: str, path: str) -> bool:
    """Whether the repository-relative `path` matches the wildmatch `pattern` (the whole path)."""
    return compile_pattern(pattern).match(path) is not None


def matching(paths, patterns) -> list:
    """The paths, sorted, that match any of `patterns`."""
    return sorted(p for p in paths if any(match(g, p) for g in patterns))


def validate(entries, where: str) -> list:
    """A list of patterns, each compiled once so a malformed one refuses at load. Raises `PatternError` naming
    `where` (the configuration key)."""
    if not isinstance(entries, list) or not all(isinstance(e, str) for e in entries):
        raise PatternError(f"{where} must be a list of repository-relative path patterns, got {entries!r}")
    out = []
    for e in entries:
        try:
            compile_pattern(e)
        except PatternError as exc:
            raise PatternError(f"{where}: {exc}") from exc
        out.append(e)
    return out
