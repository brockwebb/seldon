"""SEL-370: replay.json's counts. Used: how many of the hits a side drops, and keeps, the task's own `Recall used:`
line named; `chance` is what a random drop of the same size from the same list would lose."""
import json
import sys
from pathlib import Path

d = json.loads((Path(__file__).parent / next((a for a in sys.argv[1:] if a.endswith(".json")), "replay.json")).read_text())
full = "-v" in sys.argv
for q in d["questions"]:
    print(q["from"], "|", q["question"], "|", q["side"], "| recall command", q["loop_at"], "| registration",
          q["loop_at_registration"], f"of {len(q['registration'])}")
for p in d["projects"]:
    for side in ("three", "all"):
        n_in = n_out = lost = named = own_out = 0
        chance = 0.0
        frm = {}
        for t in p["tasks"]:
            b = [x[0] for x in t["before"]]
            a = [x[0] for x in t[side]]
            out, new = [x for x in b if x not in a], [x for x in a if x not in b]
            u = set(t["used"] or [])
            n_in, n_out, lost = n_in + len(new), n_out + len(out), lost + len(u & set(out))
            named += len(u & set(b))
            own_out += sum(x.split(":")[0] == p["reads"]["before"][0] for x in out)
            chance += len(out) * len(u & set(b)) / len(b) if b else 0
            for x in new:
                frm[x.split(":")[0]] = frm.get(x.split(":")[0], 0) + 1
            if full and (out or new):
                why = dict(t["before"]) | dict(t[side])
                print("  ", side, t["task"][:60], "used", sorted(u))
                for x in out:
                    print("      OUT", x[:70], "|", why[x][:90])
                for x in new:
                    print("      IN ", x[:70], "|", why[x][:90])
        print(f"{p['project']} {side}: tasks {len(p['tasks'])}, hits before "
              f"{sum(len(t['before']) for t in p['tasks'])}, after {sum(len(t[side]) for t in p['tasks'])}, in {n_in} "
              f"{frm}, out {n_out} (own {own_out}), used named in before {named}, lost {lost}, chance {chance:.1f}")
