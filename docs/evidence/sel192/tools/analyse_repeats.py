"""SEL-192 Part A analysis: of every git question the five files' tests asked, how many repeat a question already
answered in the same state, i.e. asked again with no git write in between, and answered the same.

Usage: python analyse_repeats.py <outdir> [--json <path>]
Reads `<outdir>/<stem>.git.jsonl` (the shim), `.caller.jsonl` (who asked) and `.tests.jsonl` (test windows) as written
by run_files.py in `instr` mode.

Definitions (written before the counts were read):
- A *question* is (cwd, full argv, every GIT_* variable). Its *answer* is (exit code, MD5 of stdout).
- A *write* is any git call whose verb is not on the read list below (conservative: an unknown verb is a write). A
  write anywhere in the test ends the state for every repository of the test, because worktrees share refs.
- A question fed on stdin (`--stdin`, `--batch*`, `-F -`) cannot be compared from its argv, so it never repeats.
- *Repeat*: the question was asked before in the same test with no write since, and got the same answer.
- *Changed*: asked before with no git write since, but the answer differs: the state moved without git (a file
  written by Python), so no git-write boundary could have served it from memory.
- A repeat is *same process* when the earlier asking came from the same process; only those can be answered from a
  pass's own memory. *In pass* means both askings had `_pass` or `dispatch_once` on the stack.
"""
import collections
import glob
import json
import os
import re
import sys

READ_VERBS = {"rev-parse", "status", "log", "show", "diff", "ls-files", "ls-tree", "cat-file", "check-ignore",
              "merge-base", "rev-list", "for-each-ref", "show-ref", "describe", "name-rev", "check-attr", "var",
              "version", "diff-tree", "diff-index", "diff-files", "grep", "blame", "shortlog", "count-objects",
              "check-ref-format", "ls-remote", "whatchanged", "cherry", "range-diff", "help"}
GLOBAL_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
STDIN_MARKS = ("--stdin", "--batch", "--batch-check", "--batch-command")


def verb_and_rest(argv):
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in GLOBAL_WITH_VALUE:
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        return a, argv[i + 1:]
    return "", []


def is_read(argv):
    verb, rest = verb_and_rest(argv)
    pos = [a for a in rest if not a.startswith("-")]
    if verb in READ_VERBS:
        return True
    if verb == "config":
        if any(a in ("--get", "--get-all", "--get-regexp", "--list", "-l", "--get-urlmatch") for a in rest):
            return True
        return len(pos) == 1 and not any(a in ("--unset", "--unset-all", "--add", "--replace-all") for a in rest)
    if verb == "branch":
        return (not pos) or any(a in ("--show-current", "--list", "-l", "--contains", "--merged", "--no-merged",
                                      "--points-at") for a in rest)
    if verb == "worktree":
        return bool(pos) and pos[0] == "list"
    if verb == "symbolic-ref":
        return len(pos) == 1 and "-d" not in rest and "--delete" not in rest
    if verb == "remote":
        return (not pos) or pos[0] in ("get-url", "show")
    if verb == "stash":
        return bool(pos) and pos[0] in ("list", "show")
    if verb == "hash-object":
        return "-w" not in rest
    if verb == "notes":
        return bool(pos) and pos[0] in ("show", "list")
    if verb == "tag":
        return (not pos) or any(a in ("-l", "--list", "--contains", "--points-at") for a in rest)
    return False


def stdin_fed(argv):
    return any(a.startswith(STDIN_MARKS) for a in argv) or any(
        argv[i] in ("-F", "--file") and i + 1 < len(argv) and argv[i + 1] == "-" for i in range(len(argv)))


SHA = re.compile(r"\b[0-9a-f]{7,40}\b")
TMP = re.compile(r"/(private/)?var/folders/\S+?/pytest-\d+/[^/\s]+")


def signature(argv):
    s = " ".join(argv)
    s = TMP.sub("<tmp>", s)
    s = SHA.sub("<sha>", s)
    return s[:120]


def load(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def pass_caller(frames):
    """The innermost frame in the dispatcher's command modules, else the innermost seldon frame."""
    for fr in frames:
        if fr.startswith("commands/dispatch"):
            return fr.rsplit(":", 1)[0]
    return frames[0].rsplit(":", 1)[0] if frames else "(no seldon frame)"


def analyse(outdir):
    files = sorted(glob.glob(f"{outdir}/*.git.jsonl"))
    total = collections.Counter()
    secs = collections.Counter()
    per_file = {}
    by_sig = collections.defaultdict(lambda: {"n": 0, "s": 0.0, "tests": set(), "same_proc": 0, "in_pass": 0,
                                               "callers": collections.Counter()})
    by_verb = collections.defaultdict(lambda: collections.Counter())
    hook_uncounted = 0
    for gpath in files:
        stem = os.path.basename(gpath)[: -len(".git.jsonl")]
        gits = load(gpath)
        callers = {c["pid"]: c for c in load(f"{outdir}/{stem}.caller.jsonl")}
        hook_uncounted += sum(1 for pid in callers if pid not in {g["pid"] for g in gits})
        tests = sorted(load(f"{outdir}/{stem}.tests.jsonl"), key=lambda t: t["t0"])
        wall = sum(t["t1"] - t["t0"] for t in tests)
        fc = collections.Counter()
        fs = collections.Counter()
        gits.sort(key=lambda g: g["t0"])
        ti = 0
        seen = {}
        current = None
        for g in gits:
            while ti < len(tests) and g["t0"] > tests[ti]["t1"]:
                ti += 1
            test = tests[ti]["nodeid"] if ti < len(tests) and g["t0"] >= tests[ti]["t0"] else "(outside a test)"
            if test != current:
                current, seen = test, {}
            c = callers.get(g["pid"], {})
            frames = c.get("frames", [])
            in_pass = c.get("in_pass", False)
            dt = g["t1"] - g["t0"]
            fc["calls"] += 1
            fs["calls"] += dt
            verb = verb_and_rest(g["argv"])[0]
            if not is_read(g["argv"]):
                fc["writes"] += 1
                fs["writes"] += dt
                seen = {}
                by_verb[verb]["write"] += 1
                continue
            fc["reads"] += 1
            fs["reads"] += dt
            if stdin_fed(g["argv"]):
                fc["stdin"] += 1
                by_verb[verb]["stdin"] += 1
                continue
            key = (g["cwd"], tuple(g["argv"]), tuple(sorted(g["env"].items())))
            ans = (g["rc"], g["out"])
            prev = seen.get(key)
            seen[key] = {"ans": ans, "ppid": g["ppid"], "in_pass": in_pass}
            if prev is None:
                fc["first"] += 1
                by_verb[verb]["first"] += 1
                continue
            if prev["ans"] != ans:
                fc["changed"] += 1
                fs["changed"] += dt
                by_verb[verb]["changed"] += 1
                continue
            fc["repeat"] += 1
            fs["repeat"] += dt
            by_verb[verb]["repeat"] += 1
            same = prev["ppid"] == g["ppid"]
            both_pass = same and prev["in_pass"] and in_pass
            if same:
                fc["repeat_same_proc"] += 1
                fs["repeat_same_proc"] += dt
            if both_pass:
                fc["repeat_in_pass"] += 1
                fs["repeat_in_pass"] += dt
            sig = by_sig[(verb, signature(g["argv"]))]
            sig["n"] += 1
            sig["s"] += dt
            sig["tests"].add(test)
            sig["same_proc"] += same
            sig["in_pass"] += both_pass
            sig["callers"][pass_caller(frames)] += 1
        per_file[stem] = {"wall": wall, "tests": len(tests), "c": fc, "s": fs}
        total += fc
        secs += fs
    return per_file, total, secs, by_sig, by_verb, hook_uncounted


def pct(a, b):
    return f"{100 * a / b:.1f} %" if b else "n/a"


def main():
    outdir = sys.argv[1]
    per_file, c, s, by_sig, by_verb, hook_uncounted = analyse(outdir)
    wall = sum(v["wall"] for v in per_file.values())
    print("| file | tests | wall s | git calls | git s | reads | writes | repeats | of calls | repeat s "
          "| same-process repeats | in-pass repeats | changed (no git write) |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for stem, v in list(per_file.items()) + [("**all five**", {"wall": wall, "tests": sum(
            x["tests"] for x in per_file.values()), "c": c, "s": s})]:
        fc, fs = v["c"], v["s"]
        print(f"| {stem} | {v['tests']} | {v['wall']:.0f} | {fc['calls']} | {fs['calls']:.1f} | {fc['reads']} "
              f"| {fc['writes']} | {fc['repeat']} | {pct(fc['repeat'], fc['calls'])} | {fs['repeat']:.1f} "
              f"| {fc['repeat_same_proc']} ({fs['repeat_same_proc']:.1f} s) "
              f"| {fc['repeat_in_pass']} ({fs['repeat_in_pass']:.1f} s) | {fc['changed']} |")
    print()
    print(f"stdin-fed reads (never counted as repeats): {c['stdin']}; first askings: {c['first']}; "
          f"git calls made inside hooks, outside the shim (untimed, not in any row): {hook_uncounted}")
    print(f"repeats share of calls: {pct(c['repeat'], c['calls'])}; of reads: {pct(c['repeat'], c['reads'])}; "
          f"repeat seconds share of the files' wall: {pct(s['repeat'], wall)}; "
          f"in-pass same-process repeat seconds share of wall: {pct(s['repeat_in_pass'], wall)}")
    print()
    print("## By verb")
    print()
    print("| verb | first | repeat | changed | write | stdin |")
    print("|---|---:|---:|---:|---:|---:|")
    for verb, v in sorted(by_verb.items(), key=lambda kv: -sum(kv[1].values())):
        print(f"| `{verb}` | {v['first']} | {v['repeat']} | {v['changed']} | {v['write']} | {v['stdin']} |")
    print()
    print("## The repeated questions, most repeated first (top 30)")
    print()
    print("| question | repeats | s | tests reaching it | same process | in pass | asked from (top 3) |")
    print("|---|---:|---:|---:|---:|---:|---|")
    for (verb, sig), v in sorted(by_sig.items(), key=lambda kv: -kv[1]["n"])[:30]:
        top = "; ".join(f"`{k}` {n}" for k, n in v["callers"].most_common(3))
        print(f"| `{sig}` | {v['n']} | {v['s']:.1f} | {len(v['tests'])} | {v['same_proc']} | {v['in_pass']} "
              f"| {top} |")
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        with open(out, "w") as f:
            json.dump({"per_file": {k: {"wall": v["wall"], "tests": v["tests"], "counts": dict(v["c"]),
                                        "seconds": dict(v["s"])} for k, v in per_file.items()},
                       "total": {"counts": dict(c), "seconds": dict(s), "wall": wall},
                       "by_signature": [{"verb": k[0], "sig": k[1], "n": v["n"], "s": v["s"],
                                         "tests": len(v["tests"]), "same_proc": v["same_proc"],
                                         "in_pass": v["in_pass"], "callers": dict(v["callers"])}
                                        for k, v in sorted(by_sig.items(), key=lambda kv: -kv[1]["n"])]},
                      f, indent=1)


if __name__ == "__main__":
    main()
