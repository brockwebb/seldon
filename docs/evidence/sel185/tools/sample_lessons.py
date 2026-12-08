"""SEL-185 Part A step 4: a seeded sample of (session, edited file, RESULT lesson section naming it) for a hand
judgement of whether the lesson bears on the edit. Prints, for each pair, the lesson lines that name the file.

    python docs/evidence/sel185/tools/sample_lessons.py docs/evidence/sel185/demand.json /Users/brock/GitHub 12 185
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from demand import lesson_text  # noqa: E402  (the same section rule the count used)

demand, repos_root, k, seed = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
d = json.load(open(demand))
pairs = []
for s in d["sessions"]:
    for f, v in s["edited"].items():
        for rid in v.get("examples", {}).get("result_lessons", []):
            pairs.append((s["repo"], s["code"], f, rid))
random.Random(seed).shuffle(pairs)
print(f"pairs available: {len(pairs)}; sampled {k}, seed {seed}\n")
for repo, code, f, rid in pairs[:k]:
    text = lesson_text((repos_root / repo / rid).read_text(errors="replace"))
    lines = [ln.strip() for ln in text.splitlines() if f in ln][:2]
    print(f"## {repo} {code} edited {f}\n   lesson in {rid}")
    for ln in lines:
        print("   >", ln[:400])
    print()
