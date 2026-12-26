"""git's `wildmatch` path patterns, the one matcher for protected paths and governed-commit globs (AD-038-R49, SEL-066).

**What it implements.** A pattern is matched against a whole repository-relative posix path, as git matches a
`:(glob)` pathspec (`gitglossary(7)`, "glob") and as `gitignore(5)` describes its asterisks:

- `*` matches anything except `/`; `?` matches one character except `/`;
- `[...]` matches one character of a class (`[!...]` or `[^...]` negates it; ranges `a-z`); it never matches `/`.
  Inside it `\\x` is `x` itself (so `[\\]]` holds `]`), a `]` or `-` written first is itself, a backward range (`f-a`)
  holds its first character only, and `[:digit:]` and git's eleven other POSIX classes are read, in ASCII;
- `**` as a whole path segment crosses `/`: a leading `**/` matches in every directory, a trailing `/**` matches
  everything inside, and `a/**/b` matches `a/b`, `a/x/b`, `a/x/y/b`. Any other `**` is an ordinary `*`;
- `\\x` matches `x` literally.

**Bytes, not letters (SEL-304).** git compares the UTF-8 bytes of the two names, and so does this module: a letter
outside ASCII is two to four characters to `?` and to `[!x]`, and is in no POSIX class (`?.md` does not match `é.md`).
`*`, `**` and a letter written as itself are unaffected.

**Refused, not matched.** Two bracket forms git accepts are a `PatternError` when the configuration loads, because git
reads them as something other than what they say: an unknown class (`[[:nope:]]`), with which git matches nothing, and
a letter outside ASCII inside brackets (`[é]`), of which git takes one byte and so never the letter. The reading was
compared with `git check-ignore` over generated patterns: `docs/evidence/wildmatch_brackets/compare.md`.

**Why a translation and not a library.** `fnmatch`'s `*` crosses `/` (so `for_operator/*.md` would take
`for_operator/done/x.md`, which is the very path factory needs left out), and Python has no wildmatch in its standard
library. `pathspec`'s `gitwildmatch` is the library form; Section 8 (lean stack) asks a dependency to earn its weight,
and this is one short walk over `re`, tested against git's own documented examples
(`tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py`). No gitignore negation (`!`), no
basename-anywhere rule for a slashless pattern: a protected list and an allowlist name paths from the repository root,
as a ruleset does.
"""
from __future__ import annotations

import os
import re
import string
from functools import lru_cache

#: The characters that make an entry a pattern rather than an exact path.
GLOB_CHARS = frozenset("*?[")

#: Every character a bracket expression can hold, `/` left out: a class never matches it, negated or not (wildmatch's
#: WM_PATHNAME). As integers, because names are compared as bytes.
_BYTES = frozenset(range(1, 256)) - {ord("/")}

#: git's POSIX classes, over ASCII. `space` is git's own table, which has no vertical tab and no form feed.
_POSIX = {name: frozenset(map(ord, chars)) for name, chars in {
    "alnum": string.ascii_letters + string.digits,
    "alpha": string.ascii_letters,
    "blank": " \t",
    "cntrl": "".join(map(chr, range(1, 32))) + "\x7f",
    "digit": string.digits,
    "graph": string.ascii_letters + string.digits + string.punctuation,
    "lower": string.ascii_lowercase,
    "print": string.ascii_letters + string.digits + string.punctuation + " ",
    "punct": string.punctuation,
    "space": " \t\n\r",
    "upper": string.ascii_uppercase,
    "xdigit": string.hexdigits,
}.items()}


class PatternError(ValueError):
    """A pattern that does not translate (an unclosed `[`, an unknown class, a letter outside ASCII inside brackets, an
    empty pattern, a path outside the repository)."""


def is_glob(entry: str) -> bool:
    return any(c in GLOB_CHARS for c in entry)


def _class(pattern: str, i: int) -> tuple[bytes, int]:
    """The regex for the bracket expression starting at `pattern[i] == '['`, and the index after it. The members are
    collected as git's `wildmatch.c` walks them, then written out one by one, so no character of the pattern is ever
    read by `re`."""
    def at(k: int) -> str:
        """The character at `k`, one the expression must still hold."""
        if k >= len(pattern):
            raise PatternError(f"pattern {pattern!r} has an unclosed '[' at {i}")
        if not pattern[k].isascii():
            raise PatternError(f"pattern {pattern!r} holds {pattern[k]!r} inside brackets: git compares bytes, so a "
                               f"letter outside ASCII is never matched there; write one pattern per letter")
        return pattern[k]

    def literal(k: int) -> tuple[int, int]:
        """The member written at `k`, an escape read, and the index after it."""
        return (ord(at(k + 1)), k + 2) if at(k) == "\\" else (ord(at(k)), k + 1)

    j = i + 1
    negate = at(j) in "!^"
    if negate:
        j += 1
    members: set = set()
    prev = None                 # what a `-` here would start a range from; None after a range, a class or at the start
    first = True                # a `]` first in the class is a member, as in POSIX and git
    while first or at(j) != "]":
        first = False
        if at(j) == "-" and prev is not None and at(j + 1) != "]":
            end, j = literal(j + 1)
            members.update(range(prev, end + 1))
            prev = None
            continue
        if at(j) == "[" and at(j + 1) == ":":
            close = pattern.find("]", j + 2)
            if close > j + 2 and pattern[close - 1] == ":":
                name = pattern[j + 2:close - 1]
                if name not in _POSIX:
                    raise PatternError(f"pattern {pattern!r} names an unknown class '[:{name}:]', with which git matches "
                                       f"nothing; the classes are {', '.join(_POSIX)}")
                members |= _POSIX[name]
                prev, j = None, close + 1
                continue
            # No `:]` closes it: an ordinary `[`, as git reads it.
        prev, j = literal(j)
        members.add(prev)
    members = _BYTES - members if negate else _BYTES & members
    # An empty class (`[/]`) matches nothing, as in git.
    return b"[" + b"".join(b"\\x%02x" % m for m in sorted(members)) + b"]" if members else b"(?!)", j + 1


@lru_cache(maxsize=512)
def compile_pattern(pattern: str) -> re.Pattern:
    """The compiled, anchored regex for one wildmatch pattern, over the bytes of a path. Raises `PatternError`."""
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
                    out.append(b".*")
                    i = j
                else:
                    # `**/`: zero or more whole directories
                    out.append(b"(?:[^/]*/)*")
                    i = j + 1
                continue
            out.append(b"[^/]*")
            i = j
        elif c == "?":
            out.append(b"[^/]")
            i += 1
        elif c == "[":
            rx, i = _class(pattern, i)
            out.append(rx)
        elif c == "\\" and i + 1 < n:
            out.append(re.escape(os.fsencode(pattern[i + 1])))
            i += 2
        else:
            out.append(re.escape(os.fsencode(c)))
            i += 1
    try:
        return re.compile(b"".join(out) + rb"\Z", re.DOTALL)
    except re.error as exc:
        raise PatternError(f"pattern {pattern!r} does not compile: {exc}") from exc


def match(pattern: str, path: str) -> bool:
    """Whether the repository-relative `path` matches the wildmatch `pattern` (the whole path)."""
    return compile_pattern(pattern).match(os.fsencode(path)) is not None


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
