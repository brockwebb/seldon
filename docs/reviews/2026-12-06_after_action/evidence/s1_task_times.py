"""Step 1 helper: the filed, launched and finished times of the tasks the timeline names, from the event stores.

    python s1_task_times.py [CODE ...]     (no argument: the timeline's list)

One line per task: repository, code, filed, each launch and each finish with its outcome (and the merge commit).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

DEFAULT = ("SEL-076 SEL-076R SEL-090 SEL-103 SEL-114 SEL-130 SEL-136 SEL-142 SEL-145 SEL-146 SEL-147 SEL-148 SEL-149 "
           "SEL-152 SEL-153 FAC-158 FAC-163 FAC-173 FAC-185 FAC-189 FAC-198 FAC-200 FAC-203 FAC-205 FAC-277 FAC-280 "
           "FAC-294 FAC-295 FAC-296 FAC-298 FAC-300 FAC-301 FAC-302 FAC-303 FAC-304 FAC-305 FAC-307 FAC-308 FAC-312 "
           "OODA-306 OODA-283 OODA-321 CTAI-078 CTAI-067 CTAI-068 SQ-172 SQ-172R SQ-177 SQ-180 SQ-195").split()
want = sys.argv[1:] or DEFAULT
repos = {n: lib.Repo(n) for n in lib.REPOS}
for code in want:
    hit = False
    for n, r in repos.items():
        for tk in r.tasks.values():
            if tk["code"] != code or tk["kind"].startswith("filing ("):
                continue
            hit = True
            parts = [f"filed {tk['created'][5:16]}"]
            ev = [(e["timestamp"], "launch", "") for e in tk["launches"]]
            for f in tk["finishes"]:
                p = f["payload"]
                m = p.get("merge") or {}
                ev.append((f["timestamp"], p.get("outcome") or "?", (m.get("reason") or "") + (" " + m["commit"][:8] if m.get("commit") else "")))
            for when, what, extra in sorted(ev):
                parts.append(f"{what} {when[5:16]}{(' ' + extra.strip()) if extra.strip() else ''}")
            last = tk["states"][-1]
            print(f"{n} {code} [{last[1]} {last[0][5:16]}] {lib.short(tk['name'], 60)} :: " + "; ".join(parts))
    if not hit:
        print(f"{code}: no task with this code in the four stores")
