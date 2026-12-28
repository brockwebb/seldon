#!/usr/bin/env python3
"""SEL-353 step 2: sort the calls `needed.py` wrote by whether the same command later finished, and in what time.

    classify.py <rows.json> [--cases cases.tsv]

One reading per call, the first that fits. "The same command" is a later call of the session that holds a
command word for word alike in 60% of its words (Jaccard) to the last working command of the stopped call; boilerplate
(a heredoc'd python, a grep of a log, `sleep`) is never matched on.

  waits      the call's own text is a fixed wait (sleeps, or a loop of sleeps with a count) of 90 s or more: it ends by
             itself at about that length, so the need is read from the command
  finished   the same command ran later and ended by itself, in the foreground. Time: the call's, by the stream
  detached   the same command was started detached later, and a later output of the session holds its end
             (`EXIT`, or pytest's "in N s"). Time: from the start to that output, so never less than the need
  again      the same command ran later and only ran out of time again
  unknown    none of these: the session did something else, split the command, or never showed its end

Times are upper bounds: a call's time starts when the model writes it, so it holds the hooks and any queue before it.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

SEG = re.compile(r"&&|\|\||[;\n|]|(?<!>)&(?!>)")
BOIL = re.compile(r"^(\S*python3?\S*( -B| -I)* -( |$)|Co-Auth|e?grep |rg |for \w+ in|break|wait|kill|rm |cp |mv |read |tr |diff "
                  r"|curl|\[|test |from |import |which|date|case|pgrep|ps |chmod|sleep |jq|cut|cat |echo|sed|head|tail|ls"
                  r"|printf|export |mkdir|git |wc|sort|uniq|\w+=)|--help|-c \"\s*$|-c \"import")
WORK = re.compile(r"pytest|seldon|squiddy|python|\.py\b|\.sh\b|make |node |npm|psql")
DETACHED = re.compile(r"nohup|setsid|disown|(?<![>&])&\s*(\)|\n|$|echo|;|#)")
ENDED = re.compile(r"\bEXIT[ =:]*(\d+)|(?:passed|failed)[^\n]{0,60}? in ([\d.]+)s", re.I)
FIXED_S = 90


def plain(command: str) -> str:
    command = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?(.*?)\n.*?\n\1\b", r"\2", command, flags=re.S)
    return re.sub(r"\bcd \S+", "", command)


def work(command: str) -> list:
    out = []
    for s in SEG.split(plain(command)):
        s = re.sub(r"\s+", " ", re.sub(r"\d*>&?\s*\S+|<\S+", "", s)).strip()
        s = re.sub(r"^((do|then|time|nohup|setsid|timeout \S+|if|!|until|while|\(+|\{) ?|sh -c ['\"]?|bash -c ['\"]?)+", "", s)
        if WORK.search(s) and not BOIL.search(s) and len(s) > 14:
            out.append(s)
    return out


def fixed_wait(command: str) -> float:
    """Seconds of sleeping the command's own text asks for, 0 when it sets no count."""
    c, total = plain(command), 0.0
    loop = re.compile(r"for \w+ in (?:\$\(seq (?:1 )?(\d+)\)|((?:\d+ )+\d+)|\{1\.\.(\d+)\});? *(?:do)?(.*?)done", re.S)
    for m in loop.finditer(c):
        n = int(m.group(1) or m.group(3) or len(m.group(2).split()))
        if s := re.search(r"sleep ([\d.]+)", m.group(4)):
            total += n * float(s.group(1))
        c = c.replace(m.group(0), "")
    return total + sum(float(s) for s in re.findall(r"sleep ([\d.]+)", c))


def alike(a: str, b: str) -> bool:
    x, y = (set(re.findall(r"[\w./-]+", s)) for s in (a, b))
    return len(x & y) >= 0.6 * max(1, len(x | y))


def reading(row: dict):
    call, later = row["call"], row["later"]
    if (w := fixed_wait(call["command"])) >= FIXED_S:
        return "waits", w
    words = work(call["command"])
    if not words:
        return "unknown", None
    same = [(n, c) for n, c in enumerate(later) if any(alike(words[-1], s) for s in work(c["command"]))]
    fore = [c for _n, c in same if not DETACHED.search(plain(c["command"]))]
    for c in fore:
        if c["timed_out"] is None and c["took"] is not None:
            return "finished", c["took"]
    for n, c in same:
        if c in fore:
            continue
        for d in later[n:n + 25]:
            if d["end"] and ENDED.search(d.get("full") or ""):
                return "detached", round(d["end"] - c["at"], 1)
    return ("again", None) if any(c["timed_out"] for c in fore) else ("unknown", None)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("rows")
    ap.add_argument("--cases")
    a = ap.parse_args()
    rows = json.loads(Path(a.rows).read_text())
    read = [(r, *reading(r)) for r in rows]
    print(f"calls {len(read)}")
    for k, n in Counter(k for _r, k, _t in read).most_common():
        print(f"  {n:4d}  {k}")
    told = [(k, t) for _r, k, t in read if t is not None]
    for kinds in (("waits",), ("finished",), ("detached",), ("waits", "finished", "detached")):
        ts = sorted(t for k, t in told if k in kinds)
        if ts:
            at = {s: sum(t <= s for t in ts) for s in (120, 180, 240, 300, 400, 600)}
            print(f"  {'+'.join(kinds)}: {len(ts)}, median {ts[len(ts) // 2]:.0f} s; ended within "
                  + ", ".join(f"{s} s {n}" for s, n in at.items()))
    # The most a call can have needed: the 120 s it had, plus the whole of the later run; a wait needs what its text says.
    need = [t if k == "waits" else 120 + t for k, t in told]
    print("  needed at most, of " + str(len(need)) + ": "
          + ", ".join(f"{s} s {sum(n <= s for n in need)}" for s in (180, 240, 300, 400, 600)))
    over = sorted(r["call"]["took"] - 120 for r in rows if r["call"]["took"])
    print(f"  before-the-shell time of the stopped calls themselves (their time less 120 s): median {over[len(over) // 2]:.0f} s, "
          f"90th percentile {over[int(len(over) * .9)]:.0f} s")
    if a.cases:
        # No command text: some of these repositories are private.
        Path(a.cases).write_text("n\trepo\tversion\treading\tseconds\n" + "".join(
            f"{n}\t{r['repo']}\t{r['call']['version']}\t{k}\t{'' if t is None else t}\n"
            for n, (r, k, t) in enumerate(read)))


if __name__ == "__main__":
    main()
