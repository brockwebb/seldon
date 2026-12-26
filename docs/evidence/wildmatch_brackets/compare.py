"""Compare `seldon.core.wildmatch` with git over generated bracket patterns (SEL-304 Part A, step 2).

    python docs/evidence/wildmatch_brackets/compare.py <heading>        # prints one markdown section

git is the reference: one scratch repository whose `.gitignore` holds `/p<N>/<pattern>` per pattern, and one
`git check-ignore --stdin -z -v -n` over every (pattern, path) pair. `core.ignorecase` is set false: `git init` sets it
true on macOS, and git then folds case, which `:(glob)` pathspecs and this module do not.
"""
from __future__ import annotations

import itertools
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from seldon.core import wildmatch as WM  # noqa: E402

CLASSES = ("alnum alpha blank cntrl digit graph lower print punct space upper xdigit".split()
           + ["nope", "DIGIT", "", "digit "])
#: Pieces a bracket body is built from: members, ranges, `]`, escapes, `-`, `!`, `^`, `[`, `/`, POSIX classes.
PIECES = ["a", "d", "a-f", "f-a", "-", "]", "[", "!", "^", "/", ":", r"\]", r"\\", r"\-", r"\d", r"\a-f", r"a-\f",
          "[:digit:]", "[:nope:]", "[:alpha", "[.a.]", "[=a=]", "+-0"]
#: Every one-character ASCII name (NUL cannot be in a path), and two letters outside ASCII.
CHARS = [chr(c) for c in range(1, 128)] + ["é", "日"]


def patterns() -> list:
    bodies = [f"[:{c}:]" for c in CLASSES]
    short = len(bodies) + len(PIECES) + len(PIECES) ** 2
    for n in (1, 2, 3):
        bodies += ["".join(t) for t in itertools.product(PIECES if n < 3 else PIECES[2:3] + PIECES[4:8] + PIECES[11:15]
                                                         + PIECES[17:19], repeat=n)]
    # `^` is git's second spelling of `!`: tried on every body but the 1,000 of three pieces, which doubles the time.
    out = [f"a[{neg}{b}]b" for k, b in enumerate(bodies) for neg in (("", "!", "^") if k < short else ("", "!"))]
    out += ["a[b", "a[]b", "a[!]b", r"a[\]b", "a[[:digit:]b", "a[[:digit:", "a[a-", "a[", "a[!", "a[\\"]
    out += ["a[é]b", "a[!é]b", "a[a-é]b", r"a[\é]b", "a[!a][!a]b", "a?b", "a??b"]
    return list(dict.fromkeys(out))


def git_answers(pats: list) -> set:
    """The (pattern index, character) pairs git matches."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-q", d], check=True)
        subprocess.run(["git", "-C", d, "config", "core.ignorecase", "false"], check=True)
        (Path(d) / ".gitignore").write_text("".join(f"/p{i}/{p}\n" for i, p in enumerate(pats)), encoding="utf-8")
        names = [(i, c) for i in range(len(pats)) for c in CHARS]
        r = subprocess.run(["git", "-C", d, "check-ignore", "--no-index", "--stdin", "-z", "-v", "-n"],
                           input="".join(f"p{i}/a{c}b\0" for i, c in names).encode(), capture_output=True)
        if r.returncode not in (0, 1):
            raise SystemExit(r.stderr.decode())
        f = r.stdout.decode().split("\0")
        rows = [f[k:k + 4] for k in range(0, len(f) - 1, 4)]      # source, line, pattern, path
        if len(rows) != len(names):
            raise SystemExit(f"git answered {len(rows)} of {len(names)} pairs")
        for (i, c), row in zip(names, rows):
            if row[1] and int(row[1]) != i + 1:
                raise SystemExit(f"{row} was matched by another pattern's line than {pats[i]!r}")
        return {n for n, row in zip(names, rows) if row[1]}


def main() -> None:
    t0 = time.time()
    pats = patterns()
    git = git_answers(pats)
    missed, extra, refused = defaultdict(list), defaultdict(list), {}
    for i, p in enumerate(pats):
        try:
            WM.validate([p], "x")
        except WM.PatternError as exc:
            refused[p] = (str(exc), [c for c in CHARS if (i, c) in git])
            continue
        for c in CHARS:
            ours, theirs = WM.match(p, f"a{c}b"), (i, c) in git
            if ours != theirs:
                (missed if theirs else extra)[p].append(c)
    show = lambda cs: " ".join(ascii(c)[1:-1].replace("|", "\\|").replace("`", "backtick") for c in cs[:8]) + (
        f" and {len(cs) - 8} more" if len(cs) > 8 else "")
    cell = lambda p: "`" + p.replace("|", "\\|") + "`"
    bad = list(dict.fromkeys([*missed, *extra]))
    refused_hit = {p: v for p, v in refused.items() if v[1]}
    print(f"## {sys.argv[1]}\n")
    print(f"- {len(pats)} patterns, {len(CHARS)} paths each: {len(pats) * len(CHARS)} pairs, "
          f"{time.time() - t0:.0f} s. {subprocess.check_output(['git', '--version'], text=True).strip()}.")
    print(f"- Patterns read, not refused, that disagree on some path: **{len(bad)}** "
          f"({len(missed)} miss a path git matches, {len(extra)} match a path git does not).")
    print(f"- Patterns refused at load: {len(refused)}, of which git matches some path with {len(refused_hit)}.\n")
    if bad:
        print("The 40 shortest that disagree:\n\n| Pattern | git matches, seldon does not | seldon matches, git does not |")
        print("|---|---|---|")
        for p in sorted(bad, key=len)[:40]:
            print(f"| {cell(p)} | {show(missed.get(p, []))} | {show(extra.get(p, []))} |")
        print()
    if refused_hit:
        print("Refused here though git matches something (the 20 shortest):\n\n| Pattern | git matches | refusal |\n|---|---|---|")
        for p in sorted(refused_hit, key=len)[:20]:
            print(f"| {cell(p)} | {show(refused_hit[p][1])} | {refused_hit[p][0]} |")
        print()


if __name__ == "__main__":
    main()
