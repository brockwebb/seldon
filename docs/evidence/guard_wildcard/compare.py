"""SEL-322: the old path guard against the new one; nothing refused before for a guarded path may go through now.

    git show 25e16c5a:seldon/core/controls.py > "$TMPDIR/old_controls.py"
    PYTHONPATH=. python docs/evidence/guard_wildcard/compare.py "$TMPDIR/old_controls.py" <days of transcripts>

First on random commands over a planted tree, then on the calls recorded in the last days' transcripts, with the default
guarded folders. Runs none of them.
"""
import collections
import importlib.util
import json
import random
import sys
import tempfile
import time
from pathlib import Path

from seldon.core import controls as N

spec = importlib.util.spec_from_file_location("seldon.core.old_controls", sys.argv[1])
O = importlib.util.module_from_spec(spec)
spec.loader.exec_module(O)
# The old copy looks for its default list beside itself; the list did not change.
O.GUARD_DEFAULTS_FILE = N.GUARD_DEFAULTS_FILE


def ask(mod, hook, paths):
    try:
        return "refused" if mod.refusal(hook, paths) else "through"
    except ValueError as exc:
        return f"failed ({exc})"


def report(name, pairs):
    print(name, len(pairs), "calls")
    for (old, new), n in sorted(collections.Counter(pairs).items()):
        print(f"  {n:8d}  {old} -> {new}")


tree = Path(tempfile.mkdtemp()).resolve()
for d in ("vault/secrets/in", "vault/dir", "other/dir", "a[1]/vault/secrets"):
    (tree / d).mkdir(parents=True)
(tree / "other" / "link").symlink_to(tree / "vault")
roots = [str(tree / "vault/secrets"), str(tree / "a[1]/vault/secrets")]
parts = ["..", "..", ".", "d*", "*", "a[1]", "a*", "vault", "secrets", "secr*", "s?crets", "other", "link", "dir", "x",
         "[sv]*"]
rng, pairs, end = random.Random(322), [], time.time() + 45
while time.time() < end:
    words = []
    for _ in range(rng.randint(1, 2)):
        body = "/".join(rng.choices(parts, k=rng.randint(1, 6)))
        words.append(rng.choice(["", "", f"'{tree}'/", f"{tree}/"]) + body)
    cwd = str(tree / rng.choice(["other", "vault", "a[1]/vault", "."]))
    hook = {"tool_name": "Bash", "cwd": cwd, "tool_input": {
        "command": rng.choice(["cat ", "ls ", "grep -r x ", "find "]) + " ".join(words)}}
    if rng.random() < .15:
        hook = {"tool_name": "Glob", "tool_input": {"pattern": words[0].replace("'", ""), "path": cwd}, "cwd": cwd}
    pair = (ask(O, hook, roots), ask(N, hook, roots))
    pairs.append(pair)
    if pair == ("refused", "through"):
        print("LOST", hook)
report("random", pairs)

guarded, since, pairs = N.guard_paths({}), time.time() - 86400 * float(sys.argv[2]), []
files = [f for f in Path("~/.claude/projects").expanduser().rglob("*.jsonl") if f.stat().st_mtime > since]
for f in files:
    for line in f.open(encoding="utf-8", errors="replace"):
        if '"tool_use"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        content = (row.get("message") or {}).get("content")
        for c in content if isinstance(content, list) else []:
            if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") in ("Bash", "Glob"):
                hook = {"tool_name": c["name"], "tool_input": c.get("input"), "cwd": row.get("cwd") or str(tree)}
                pairs.append((ask(O, hook, guarded), ask(N, hook, guarded)))
report(f"recorded ({len(files)} transcripts, {sys.argv[2]} days)", pairs)
