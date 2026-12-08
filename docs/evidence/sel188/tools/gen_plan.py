"""SEL-188R Part B step 2: the rule seams for every stage, in the plan's item form, from data/size.json.

Order: by the stage's seconds at stake (the R5 bound: measured seconds of its tests whose rule claims move, after
seam 2), largest first. Size: S when it extracts at most 5 functions and rewrites at most 40 tests; M at most 15 and
120; L above.

Usage: python gen_plan.py <evidence_dir> > plan_items.md
"""
import json
import os
import sys

ev = sys.argv[1]
size = json.load(open(os.path.join(ev, "data", "size.json")))
ST, DT = size["stages"], size["stage_detail"]
PLAN_ITEM = {"launch planning": "4", "merge decision": "5", "gate plan and record": "6",
             "finish classification": "7", "eligibility": "9", "sweep and reconcile": "10",
             "standing conditions and streaks": "11", "launch": "12"}
COMMON_SEEDS = {"S04", "S13", "S14", "S15", "S21"}


def size_of(r2f, tests):
    if r2f <= 5 and tests <= 40:
        return "S"
    if r2f <= 15 and tests <= 120:
        return "M"
    return "L"


def fl(d, n=8):
    items = list(d.items())
    s = ", ".join(f"`{k}` {v}" for k, v in items[:n])
    return s + (f", and {len(items) - n} more files" if len(items) > n else "") if items else "none"


def funcs(xs, n=10):
    s = ", ".join(f"`{x.split('seldon/', 1)[1]}`" for x in xs[:n])
    return s + (f" and {len(xs) - n} more (`by_stage.md`)" if len(xs) > n else "") if xs else "none"


order = sorted((k for k in ST if DT[k]["r5_saving"][1] > 0), key=lambda k: -DT[k]["r5_saving"][1])
out = []
for i, k in enumerate(order, 1):
    s, d = ST[k], DT[k]
    rewrite = s["move_n"] + d["two_claim_n"]
    sz = size_of(len(d["r2_functions"]), rewrite)
    item = PLAN_ITEM.get(k)
    head = f"### R{i}. {k[0].upper() + k[1:]} (rule seam). Size: {sz}."
    head += f" Plan item {item}, re-measured." if item else " New: not in the plan."
    out.append(head + "\n")
    lo_c, hi_c = s["saving_after_seam2"][0], s["saving_after_seam2"][1]
    lo_r, hi_r = d["r5_saving"][0], d["r5_saving"][1]
    out.append(f"- **Measured** (SEL-186's gate JUnit): {s['tests']} scaffold tests, {s['seconds_now']:.0f} s. "
               f"{s['move_n']} move ({s['move_s_now']:.0f} s); {d['two_claim_n']} are two-claim tests that keep a pass "
               f"({d['two_claim_s']:.0f} s); {d['pure_w_n']} are wiring ({d['pure_w_s']:.0f} s) and {d['adapter_n']} "
               f"adapter tests ({d['adapter_s']:.0f} s).")
    out.append(f"- **Part a, R1 only (tests move, no production code changes):** {s['move_r1_n']} tests "
               f"({s['move_r1_s']:.0f} s) call these pure functions directly: {funcs(d['r1_functions'])}.")
    out.append(f"- **Part b, R2 (extract, then move):** {s['move_r2_n']} tests ({s['move_r2_s']:.0f} s), plus the "
               f"R2 halves of the two-claim tests. Functions whose decision is inline with an effect: "
               f"{funcs(d['r2_functions'])}. Lines cited: {len(d['r2_rows_lines'])} spans (`classification_all.md`).")
    out.append(f"- **Test files that move** (tests): {fl(s['files_move'])}.")
    out.append(f"- **Whole-pass tests that stay:** wiring {fl(d['pure_w_files'], 6)}; adapter {fl(d['adapter_files'], 6)}; "
               f"two-claim (each kept or retired by this seam under AD-041-R5) {fl(d['two_claim_files'], 6)}.")
    seeds = sorted(set(s["seeds"]) - COMMON_SEEDS)
    out.append(f"- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and "
               f"{', '.join(seeds) if seeds else 'no others'} (SEL-169 seeds that failed a file this seam changes).")
    out.append(f"- **Hypothesis.** A saving of **{lo_c:.0f} to {hi_r:.0f} test-seconds** in SEL-186's terms: "
               f"{lo_c:.0f}–{hi_c:.0f} from the tests that move (after seam 2), up to {lo_r:.0f}–{hi_r:.0f} if every "
               f"two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. "
               f"A change to one of the stage's rule functions selects a median of {s.get('one_function_median', {}).get('now_s', 0)} s "
               f"today, predicted {s.get('one_function_median', {}).get('end_s', 0)} s (two-claim tests keep their pass) "
               f"to {s.get('one_function_median', {}).get('r5_end_s', 0)} s (they do not).")
    out.append(f"- **Refuted if** the stage's files fall by less than {lo_c:.0f} test-seconds between two gate "
               f"JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by "
               f"a whole-pass test.\n")
json.dump({"order": order}, open(os.path.join(ev, "data", "plan_order.json"), "w"))
print("\n".join(out))
