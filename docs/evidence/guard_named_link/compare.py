"""SEL-336: the old path guard against the new one, on random words and on the calls sessions made. Runs no command.

    git show 03a7a989:seldon/core/controls.py > "$TMPDIR/old_controls.py"
    PYTHONPATH=. python docs/evidence/guard_named_link/compare.py "$TMPDIR/old_controls.py" <days> <seconds of random>

Random commands are asked over a planted tree with links in it. Where the answers differ, Python's `glob` lists what the
command's words open there, following links as the kernel does, and that says which answer is right. The recorded calls
are the Bash calls in the last days' transcripts, against the default guarded folders. Only those with a wildcard in the
command are judged: the changed line is reached by no other word, and by no other tool. The rest are counted. Both halves
are split over the machine's processors.
"""
import collections
import glob
import importlib.util
import json
import os
import random
import re
import shlex
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

from seldon.core import controls as N

OLD, DAYS, SECONDS = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
spec = importlib.util.spec_from_file_location("seldon.core.old_controls", OLD)
O = importlib.util.module_from_spec(spec)
spec.loader.exec_module(O)
O.GUARD_DEFAULTS_FILE = N.GUARD_DEFAULTS_FILE     # the old copy looks for its list beside itself; the list is the same
WORKERS = os.cpu_count() or 4
PARTS = ["..", "..", "..", ".", "d*", "*", "a[1]", "vault", "secrets", "secr*", "s?crets", "other", "dir", "x", "[sv]*",
         "link", "dlink", "dlink", "out", "missing"]
#: A word with a `..` before its first wildcard: the only kind the change can read differently, a linked cwd apart.
CLIMBS_FIRST = re.compile(r"(?:^|[\s'\"=/])\.\./[^\s*?\[]*[*?\[]")


def ask(mod, hook, paths):
    try:
        return "refused" if mod.refusal(hook, paths) else "through"
    except Exception as exc:                      # a gate that fails is an answer too, and is counted
        return f"failed ({type(exc).__name__}: {exc})"


def plant():
    tree = Path(tempfile.mkdtemp()).resolve()
    for d in ("vault/secrets/in", "vault/dir", "other/dir", "other/secrets", "clear/dir", "clear/secrets",
              "a[1]/vault/secrets"):
        (tree / d).mkdir(parents=True)
    for d in list(tree.rglob("*")):
        (d / "x").write_text("x")
    (tree / "other/link").symlink_to(tree / "vault")
    (tree / "other/dlink").symlink_to(tree / "vault/dir")
    (tree / "vault/out").symlink_to(tree / "clear/dir")
    return tree


def reaches(command, cwd, roots):
    """Whether a word of the command opens a guarded folder (or, for a recursive program, a folder above one)."""
    program, *words = shlex.split(command)
    recursive = program in ("grep", "find")
    for w in words:
        hits = glob.glob(w, root_dir=cwd) if glob.has_magic(w) else [w]
        for h in hits:
            path = os.path.join(cwd, h)
            if os.path.exists(path) and N._hit(os.path.realpath(path), roots, parent_too=recursive):
                return True
    return False


def random_part(seed):
    tree = plant()
    roots = [str(tree / "vault/secrets"), str(tree / "a[1]/vault/secrets")]
    rng, counts, examples, end = random.Random(seed), collections.Counter(), {}, time.time() + SECONDS
    while time.time() < end:
        words = [rng.choice(["", "", f"'{tree}'/", f"{tree}/"]) + "/".join(rng.choices(PARTS, k=rng.randint(1, 6)))
                 for _ in range(rng.randint(1, 2))]
        if not any(ch in w for w in words for ch in "*?["):
            continue
        cwd = str(tree / rng.choice(["other", "vault", "a[1]/vault", ".", "other/dlink"]))
        command = rng.choice(["cat ", "ls ", "grep -r x ", "find "]) + " ".join(words)
        hook = {"tool_name": "Bash", "cwd": cwd, "tool_input": {"command": command}}
        pair = (ask(O, hook, roots), ask(N, hook, roots))
        opened = "" if pair[0] == pair[1] else "opens it" if reaches(command, cwd, roots) else "does not open it"
        counts[(*pair, opened)] += 1
        if opened:
            examples.setdefault((*pair, opened), []).append(
                f"{command}   (in {cwd})".replace(str(tree), "T"))
    return counts, {k: sorted(v, key=len)[:6] for k, v in examples.items()}


def recorded_part(path):
    counts, changed, climbs = collections.Counter(), [], 0
    guarded = N.guard_paths({})
    for line in open(path, encoding="utf-8", errors="replace"):
        if '"tool_use"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        content = (row.get("message") or {}).get("content")
        for c in content if isinstance(content, list) else []:
            if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "Bash":
                if not any(ch in str((c.get("input") or {}).get("command")) for ch in "*?["):
                    counts[("no wildcard", "not judged")] += 1
                    continue
                hook = {"tool_name": c["name"], "tool_input": c.get("input"), "cwd": row.get("cwd") or "/"}
                pair = (ask(O, hook, guarded), ask(N, hook, guarded))
                counts[pair] += 1
                climbs += bool(CLIMBS_FIRST.search(str((c.get("input") or {}).get("command") or "")))
                if pair[0] != pair[1]:
                    changed.append((pair, hook))
    return counts, changed, climbs


def main():
    started = time.time()
    with Pool(WORKERS) as pool:
        counts, examples = collections.Counter(), {}
        for c, e in pool.imap_unordered(random_part, range(WORKERS)):
            counts += c
            for k, v in e.items():
                examples[k] = sorted(set(examples.get(k, []) + v), key=lambda s: (len(s), s))[:6]
        print(f"random: {sum(counts.values())} calls; where the answer changed, whether the command opens a guarded folder")
        for (old, new, opened), n in sorted(counts.items()):
            print(f"  {n:8d}  {old} -> {new}  {opened}")
            for e in examples.get((old, new, opened), []):
                print(f"              {e}")
        since = time.time() - 86400 * DAYS
        files = [str(f) for f in Path("~/.claude/projects").expanduser().rglob("*.jsonl") if f.stat().st_mtime > since]
        counts, changed, climbs = collections.Counter(), [], 0
        for c, ch, cl in pool.imap_unordered(recorded_part, files, chunksize=4):
            counts += c
            changed += ch
            climbs += cl
    print(f"recorded: {sum(counts.values())} calls, all of {len(files)} transcripts, {DAYS:g} days; "
          f"{climbs} hold a word with a `..` before its first wildcard")
    for (old, new), n in sorted(counts.items()):
        print(f"  {n:8d}  {old} -> {new}")
    for pair, hook in changed:
        print("  CHANGED", pair, json.dumps(hook)[:600])
    print(f"took {time.time() - started:.0f} s on {WORKERS} processors")


if __name__ == "__main__":
    main()
