"""SEL-188R Part B: the whole migration, sized from the classification (Part A) and a copy of the reach table.

Every figure is labelled COMPUTED (from a record) or ASSUMED (a prediction or a constant taken from elsewhere).

End-state cost of one scaffold test (seconds, gate terms):
- it moves (no claim needs a pass or a real adapter): min(now, RULE_S);
- it stays (some claim needs one): max(now - seam-2 saving, RULE_S), plus RULE_S for its rule half when its cheapest
  claim is R1/R2 (the two-claim rule: the rule half becomes a rule test, the test itself stays);
- non-scaffold tests: unchanged.

Usage: python size.py <data_dir> <junit.xml> <seeds_judged.json> > size.json
"""
import collections
import gzip
import json
import os
import statistics
import sys
import xml.etree.ElementTree as ET

# COMPUTED: SEL-183's trial ran three rule tests in 0.11 s (docs/evidence/sel183/trial/runs.txt); SEL-183's
# reach_share.py rounds that to 0.05 s a test (MOVED_S). The same constant is used here.
RULE_S = 0.05
# ASSUMED: seam 2 (SEL-187) has not landed. Its prediction (plan item 2): 1,700 to 1,900 test-seconds over about
# 1,560 scaffold tests, i.e. 1.09 to 1.22 s a test.
SEAM2_LOW, SEAM2_HIGH = 1700 / 1560, 1900 / 1560

data_dir, junit, seeds_path = sys.argv[1:4]
rows = json.load(open(os.path.join(data_dir, "all.json")))
cites = {c["id"]: c for c in json.load(open(os.path.join(data_dir, "cite_check.json")))}
table = json.load(gzip.open(os.path.join(data_dir, "reach_table_copy_38a53fb0.json.gz")))
seeds = json.load(open(seeds_path))

root = ET.parse(junit).getroot()
suite = root.find("testsuite") if root.tag == "testsuites" else root
file_secs = collections.defaultdict(float)
for tc in root.iter("testcase"):
    stem = next((p for p in tc.get("classname", "").split(".") if p.startswith("test_")), None)
    if stem:
        file_secs[f"tests/{stem}.py"] += float(tc.get("time") or 0)
total_now = sum(file_secs.values())
wall_now = float(suite.get("time"))
parallel = total_now / wall_now  # COMPUTED: effective parallelism of SEL-186's gate (6 workers)
scaffold_files = {"tests/" + r["file"] for r in rows}
nonscaffold_now = sum(s for f, s in file_secs.items() if f not in scaffold_files)


def seam_name(path, name):
    """A cited name that is a rule a seam would extract or call: not the module's own stem (`dispatch` picked up from
    "seldon dispatch once"), not a constant, not an exception class."""
    stem = os.path.basename(path or "")[:-3]
    return name != stem and not name.isupper() and not name.endswith(("Error", "_STATES"))


def end_cost(r, seam2):
    now = r["seconds"] or 0.0
    if r["moves"]:
        return min(now, RULE_S)
    cost = max(now - seam2, RULE_S)
    if r["cls"] in ("R1", "R2"):
        cost += RULE_S
    return cost


out = {"labels": {}, "stages": {}}
L = out["labels"]
scaffold_now = sum(r["seconds"] or 0 for r in rows)
moves = [r for r in rows if r["moves"]]
stays = [r for r in rows if not r["moves"]]
L["suite_now_test_s"] = ("COMPUTED", round(total_now))
L["suite_now_wall_s"] = ("COMPUTED", round(wall_now))
L["parallelism"] = ("COMPUTED", round(parallel, 2))
L["scaffold_now_test_s"] = ("COMPUTED", round(scaffold_now))
L["nonscaffold_now_test_s"] = ("COMPUTED", round(nonscaffold_now))
L["scaffold_tests"] = ("COMPUTED", len(rows))
L["tests_move"] = ("COMPUTED", len(moves))
L["tests_stay"] = ("COMPUTED", len(stays))
L["moves_now_s"] = ("COMPUTED", round(sum(r["seconds"] or 0 for r in moves)))
L["stays_now_s"] = ("COMPUTED", round(sum(r["seconds"] or 0 for r in stays)))
L["rule_halves_added"] = ("COMPUTED", sum(1 for r in stays if r["cls"] in ("R1", "R2")))
by_cls = collections.Counter((r["cls"], r["moves"]) for r in rows)
L["by_class_and_move"] = ("COMPUTED", {f"{c}|{'moves' if m else 'stays'}": n for (c, m), n in sorted(by_cls.items())})

for tag, seam2 in (("high", SEAM2_LOW), ("low", SEAM2_HIGH)):  # a larger seam-2 saving gives the lower total
    sc_end = sum(end_cost(r, seam2) for r in rows)
    tot_end = nonscaffold_now + sc_end
    L[f"scaffold_end_test_s_{tag}"] = ("ASSUMED (seam 2 predicted, rule time measured)", round(sc_end))
    L[f"suite_end_test_s_{tag}"] = ("ASSUMED", round(tot_end))
    L[f"suite_end_wall_min_{tag}"] = ("ASSUMED (parallelism of SEL-186 held)", round(tot_end / parallel / 60, 1))
    seam2_only = nonscaffold_now + sum(max((r["seconds"] or 0) - seam2, RULE_S) if (r["seconds"] or 0) > RULE_S
                                       else (r["seconds"] or 0) for r in rows)
    L[f"suite_after_seam2_only_test_s_{tag}"] = ("ASSUMED", round(seam2_only))
    L[f"suite_after_seam2_only_wall_min_{tag}"] = ("ASSUMED", round(seam2_only / parallel / 60, 1))
L["longest_staying_test_s"] = ("COMPUTED", round(max(r["seconds"] or 0 for r in stays), 1))
L["share_tests_move"] = ("COMPUTED", round(len(moves) / len(rows), 3))
L["share_scaffold_seconds_move"] = ("COMPUTED", round(sum(r["seconds"] or 0 for r in moves) / scaffold_now, 3))


def reaches(unit_row, funcs):
    reach = unit_row.get("reach") or {}
    for path, name in funcs:
        for q in reach.get(path, []):
            if q == name or q.endswith("." + name):
                return True
    return False


units_missing = sorted(f for f in scaffold_files if f not in table["units"])
out["units_not_in_reach_table"] = units_missing
mid = (SEAM2_LOW + SEAM2_HIGH) / 2
end_by_file = collections.defaultdict(float)
for r in rows:
    if not r["moves"]:
        end_by_file["tests/" + r["file"]] += end_cost(r, mid)
total_end_mid = nonscaffold_now + sum(end_cost(r, mid) for r in rows)
L["suite_end_test_s_mid"] = ("ASSUMED", round(total_end_mid))

stages = collections.defaultdict(list)
for r in rows:
    stages[r["stage"]].append(r)
for stage, rs in sorted(stages.items(), key=lambda kv: -sum(x["seconds"] or 0 for x in kv[1] if x["moves"])):
    funcs = set()
    for r in rs:
        c = cites.get(r["id"])
        if r["cls"] in ("R1", "R2") and c and c["cited_path"] and c["cited_path"].startswith("seldon/"):
            for n in filter(lambda n, p=c["cited_path"]: seam_name(p, n), c["names_found"]):
                funcs.add((c["cited_path"], n))
    mv = [r for r in rs if r["moves"]]
    st = [r for r in rs if not r["moves"]]
    reaching = [u for u, ur in table["units"].items() if reaches(ur, funcs)] if funcs else []
    sel_now = sum(file_secs.get(u, 0.0) for u in reaching)
    sel_end = (sum(end_by_file.get(u, 0.0) if u in scaffold_files else file_secs.get(u, 0.0) for u in reaching)
               + RULE_S * len(mv))
    files_mv = collections.Counter(r["file"] for r in mv)
    files_st = collections.Counter(r["file"] for r in st)
    seeds_hit = sorted(s for s, v in seeds.items()
                       if set(v.get("failing_by_text", []) + v.get("failing_alone", []) + v.get("failing", []))
                       & {"tests/" + f for f in files_mv})
    two = [r for r in st if r["cls"] in ("R1", "R2")]
    pure_w = [r for r in st if r["cls"] == "W"]
    adapter = [r for r in st if r["cls"] == "W-adapter"]
    r1_funcs, r2_funcs = set(), set()
    for r in rs:
        c = cites.get(r["id"])
        if c and c["cited_path"] and c["cited_path"].startswith("seldon/"):
            for n in filter(lambda n, p=c["cited_path"]: seam_name(p, n), c["names_found"]):
                (r1_funcs if r["cls"] == "R1" else r2_funcs if r["cls"] == "R2" else set()).add(f"{c['cited_path']}:{n}")
    out.setdefault("stage_detail", {})[stage] = {
        "two_claim_n": len(two), "two_claim_s": round(sum(r["seconds"] or 0 for r in two), 1),
        "pure_w_n": len(pure_w), "pure_w_s": round(sum(r["seconds"] or 0 for r in pure_w), 1),
        "adapter_n": len(adapter), "adapter_s": round(sum(r["seconds"] or 0 for r in adapter), 1),
        "r5_saving": [round(sum(max((r["seconds"] or 0) - s2 - RULE_S, 0) for r in mv)
                            + sum(max((r["seconds"] or 0) - s2 - RULE_S, 0) for r in two), 1)
                      for s2 in (SEAM2_HIGH, SEAM2_LOW)],
        "r1_functions": sorted(r1_funcs), "r2_functions": sorted(r2_funcs - r1_funcs),
        "r2_rows_lines": sorted({(cites[r["id"]]["cited_path"] or "") + ":" + str(cites[r["id"]]["cited_line"])
                                 for r in mv + two if r["cls"] == "R2" and cites.get(r["id"])
                                 and cites[r["id"]]["cited_line"]}),
        "pure_w_files": dict(collections.Counter(r["file"] for r in pure_w).most_common()),
        "adapter_files": dict(collections.Counter(r["file"] for r in adapter).most_common()),
        "two_claim_files": dict(collections.Counter(r["file"] for r in two).most_common()),
    }
    out["stages"][stage] = {
        "tests": len(rs), "seconds_now": round(sum(r["seconds"] or 0 for r in rs), 1),
        "by_class": dict(collections.Counter(r["cls"] for r in rs)),
        "by_class_s": {c: round(sum(r["seconds"] or 0 for r in rs if r["cls"] == c), 1) for c in
                       sorted({r["cls"] for r in rs})},
        "move_n": len(mv), "move_s_now": round(sum(r["seconds"] or 0 for r in mv), 1),
        "move_r1_n": sum(1 for r in mv if r["cls"] == "R1"), "move_r2_n": sum(1 for r in mv if r["cls"] == "R2"),
        "move_r1_s": round(sum(r["seconds"] or 0 for r in mv if r["cls"] == "R1"), 1),
        "move_r2_s": round(sum(r["seconds"] or 0 for r in mv if r["cls"] == "R2"), 1),
        "stay_n": len(st), "stay_s_now": round(sum(r["seconds"] or 0 for r in st), 1),
        "saving_now_terms": round(sum(max((r["seconds"] or 0) - RULE_S, 0) for r in mv), 1),
        "saving_after_seam2": [round(sum(max((r["seconds"] or 0) - s2 - RULE_S, 0) for r in mv), 1)
                               for s2 in (SEAM2_HIGH, SEAM2_LOW)],
        "files_move": dict(files_mv.most_common()), "files_stay": dict(files_st.most_common()),
        "rule_functions": sorted(f"{p}:{n}" for p, n in funcs),
        "reach_units": len(reaching), "select_now_s": round(sel_now), "select_now_share": round(sel_now / total_now, 3),
        "select_end_s": round(sel_end), "select_end_share": round(sel_end / total_end_mid, 3),
        "select_end_wall_min": round(sel_end / parallel / 60, 1),
        "seeds": seeds_hit,
    }
# Scenario R5 (ASSUMED): AD-041-R5 keeps wiring "in one or two whole-pass tests per stage". Here every two-claim test
# (cheapest claim R1/R2, a pass or adapter claim in `also`) gives up its whole pass, its wiring claim taken as made by
# its stage's pure W / W-adapter tests, which stay. This is the upper bound of what the rule seams can do; it assumes
# no two-claim test makes a wiring claim nothing else makes, which no one has checked.
def end_cost_r5(r, seam2):
    if r["cls"] in ("R1", "R2"):
        return min(r["seconds"] or 0.0, RULE_S) if r["moves"] else RULE_S
    return max((r["seconds"] or 0.0) - seam2, RULE_S)


for tag, seam2 in (("high", SEAM2_LOW), ("low", SEAM2_HIGH)):
    tot = nonscaffold_now + sum(end_cost_r5(r, seam2) for r in rows)
    L[f"r5_suite_end_test_s_{tag}"] = ("ASSUMED (R5 consolidation)", round(tot))
    L[f"r5_suite_end_wall_min_{tag}"] = ("ASSUMED (R5 consolidation)", round(tot / parallel / 60, 1))
r5_by_file = collections.defaultdict(float)
for r in rows:
    if r["cls"] not in ("R1", "R2"):
        r5_by_file["tests/" + r["file"]] += end_cost_r5(r, mid)
r5_total = nonscaffold_now + sum(end_cost_r5(r, mid) for r in rows)
for stage, v in out["stages"].items():
    funcs = {tuple(f.rsplit(":", 1)) for f in v["rule_functions"]}
    reaching = [u for u, ur in table["units"].items() if reaches(ur, funcs)] if funcs else []
    n_rule = sum(1 for r in stages[stage] if r["cls"] in ("R1", "R2"))
    sel = (sum(r5_by_file.get(u, 0.0) if u in scaffold_files else file_secs.get(u, 0.0) for u in reaching)
           + RULE_S * n_rule)
    sel_nonscaffold = sum(file_secs.get(u, 0.0) for u in reaching if u not in scaffold_files)
    v["r5_select_end_s"] = round(sel)
    v["r5_select_end_share"] = round(sel / r5_total, 3)
    v["select_nonscaffold_s"] = round(sel_nonscaffold)
L["r5_suite_end_test_s_mid"] = ("ASSUMED", round(r5_total))

# A change to ONE rule function (the typical rule change), per stage: the median over the stage's cited functions of
# the seconds selected, today and at both end states. Moved tests that cite the function come back at RULE_S each in
# a rule file reaching only the function.
cite_funcs = collections.defaultdict(list)
for r in rows:
    c = cites.get(r["id"])
    if r["cls"] in ("R1", "R2") and c and c["cited_path"] and c["cited_path"].startswith("seldon/"):
        for n in filter(lambda n, p=c["cited_path"]: seam_name(p, n), c["names_found"]):
            cite_funcs[(c["cited_path"], n)].append(r)
per_func = {}
for f, citing in cite_funcs.items():
    reaching = [u for u, ur in table["units"].items() if reaches(ur, {f})]
    now = sum(file_secs.get(u, 0.0) for u in reaching)
    a = sum(end_by_file.get(u, 0.0) if u in scaffold_files else file_secs.get(u, 0.0) for u in reaching)
    b = sum(r5_by_file.get(u, 0.0) if u in scaffold_files else file_secs.get(u, 0.0) for u in reaching)
    n_rule = len({r["id"] for r in citing})
    per_func[f"{f[0]}:{f[1]}"] = {"units": len(reaching), "now_s": round(now), "end_s": round(a + RULE_S * n_rule),
                                  "r5_end_s": round(b + RULE_S * n_rule)}
out["per_function"] = per_func
for stage, v in out["stages"].items():
    fs = [per_func[f] for f in v["rule_functions"] if f in per_func]
    if fs:
        v["one_function_median"] = {k: round(statistics.median(x[k] for x in fs)) for k in ("now_s", "end_s",
                                                                                              "r5_end_s")}
all_f = list(per_func.values())
for k in ("now_s", "end_s", "r5_end_s"):
    med = statistics.median(x[k] for x in all_f)
    L[f"one_function_median_{k}"] = ("COMPUTED" if k == "now_s" else "ASSUMED", round(med))
    L[f"one_function_median_{k}_wall_min"] = ("COMPUTED" if k == "now_s" else "ASSUMED", round(med / parallel / 60, 1))
L["one_function_count"] = ("COMPUTED", len(all_f))
L["one_function_quartiles_r5_end_s"] = ("ASSUMED", [round(q) for q in statistics.quantiles(
    [x["r5_end_s"] for x in all_f], n=4)])
L["one_function_quartiles_end_s"] = ("ASSUMED", [round(q) for q in statistics.quantiles(
    [x["end_s"] for x in all_f], n=4)])
L["one_function_quartiles_now_s"] = ("COMPUTED", [round(q) for q in statistics.quantiles(
    [x["now_s"] for x in all_f], n=4)])
r5_ends = [v["r5_select_end_s"] for k, v in out["stages"].items() if not k.startswith("other") and v["rule_functions"]]
L["r5_typical_rule_change_select_end_s_median"] = ("ASSUMED", round(statistics.median(r5_ends)))
L["r5_typical_rule_change_select_end_wall_min_median"] = ("ASSUMED",
                                                          round(statistics.median(r5_ends) / parallel / 60, 1))
L["moves_already_under_half_second"] = ("COMPUTED", [sum(1 for r in moves if (r["seconds"] or 0) < 0.5),
                                                     round(sum(r["seconds"] or 0 for r in moves
                                                               if (r["seconds"] or 0) < 0.5), 1)])
L["two_claim_stays"] = ("COMPUTED", [sum(1 for r in stays if r["cls"] in ("R1", "R2")),
                                     round(sum(r["seconds"] or 0 for r in stays if r["cls"] in ("R1", "R2")))])
ends = [v["select_end_s"] for k, v in out["stages"].items() if not k.startswith("other") and v["rule_functions"]]
L["typical_rule_change_select_end_s_median"] = ("ASSUMED", round(statistics.median(ends)))
L["typical_rule_change_select_end_wall_min_median"] = ("ASSUMED", round(statistics.median(ends) / parallel / 60, 1))
nows = [v["select_now_s"] for k, v in out["stages"].items() if not k.startswith("other") and v["rule_functions"]]
L["typical_rule_change_select_now_s_median"] = ("COMPUTED", round(statistics.median(nows)))
json.dump(out, sys.stdout, indent=1)
