"""SEL-171: `seed_check.md` and `replay.md` from `data/seed_check.json` and `data/replay_built.json`.

Usage: python report_md.py <evidence dir>
The like-for-like comparison with SEL-169's reading C removes, from C's selection, the test files that did not exist at
the merge (`c_absent_at_merge`): C counted the table's test files, the planner counts the tree's, and a test written
after a merge could not have run at it.
"""
import json
import statistics
import sys
from pathlib import Path

ev = Path(sys.argv[1])
sc = json.loads((ev / "data" / "seed_check.json").read_text(encoding="utf-8"))
rp = json.loads((ev / "data" / "replay_built.json").read_text(encoding="utf-8"))
per = json.loads((ev / "data" / "per_file_seconds.json").read_text(encoding="utf-8"))["per_file"]
total = sum(per.values())

s = sc["summary"]
out = ["# SEL-171 Part B step 3: SEL-169's seeds, planned by the built planner", "",
       f"Table: `reach_table.json.gz`, recorded on `{s['table_commit'][:10]}`. Planner and gate configuration: this "
       f"branch at `{s['worktree_head'][:10]}` (`seldon.yaml` `dispatch.gate`, the block switched on). Each seed is "
       "SEL-169's edit (`docs/evidence/sel163/tools/seeds.py`), committed alone on a branch from the table's commit, "
       "and planned with `gate_plan.plan`; a seed's failing files are SEL-169's judged ones (`caught` and `misses`, "
       "each confirmed by a re-run with that seed alone). Staleness checks ran as in the gate.", "",
       f"**{s['caught']} of {s['real']} real seeds caught, {s['missed_files']} failing test files missed, "
       f"{len(s['full_plans'])} plans full.** {s['seeds'] - s['real']} seeds are void (broke no test) and say nothing.",
       "", "| seed | kind | path | tier | selected | failing | missed | selected by |", "|---|---|---|---|---|---|---|---|"]
for sid, r in sorted(sc["seeds"].items()):
    out.append(f"| {sid}{' (void)' if r['void'] else ''} | {r['kind']} | `{r['path']}` | {r['tier']} | {r['selected']} "
               f"| {len(r['failing'])} | {len(r['missed'])} | {', '.join(r['by'] or []) or '-'} |")
(ev / "seed_check.md").write_text("\n".join(out) + "\n", encoding="utf-8")

m = rp["summary"]
code = [r for r in rp["merges"] if r["code"]]
c_meas = [1.0 if r["c_full"] else r["c_share_seconds"] for r in code]
c_pres = [1.0 if r["c_full"] else (r["c_share_seconds"] * total - sum(per.get(f, 0) for f in r["c_absent_at_merge"])) / total
          for r in code]
built = [r["share_seconds"] for r in code]
q = statistics.quantiles(built, n=4)
saved = m["week_test_seconds_saved"]
wall = m["junit_wall_s"]
out = ["# SEL-171 Part B step 4: SEL-169's 7 days of merges, planned by the built planner", "",
       f"{m['merges']} merges since 2026-11-29T13:00 (SEL-169's list), {m['code_merges']} of which change a `.py` file. "
       f"Each was planned by `gate_plan.plan` at its own commit against the commit before it, with this branch's gate "
       f"block, against the one table (recorded on `{m['table_commit'][:10]}`, after every merge) with its staleness "
       "checks off: the same counterfactual as SEL-169's reading C, a current table for every merge "
       "(`tools/replay_built.py` says why). Weights: test-seconds per file from the gate's whole-suite junit, "
       f"{total:,.0f} test-seconds over 321 files, {wall:,.0f} s of wall time at `-n 6`.", "",
       "| | plans full | plans selected | median share of test-seconds | 25th to 75th | worst | mean | more than half | 10% or less |",
       "|---|---|---|---|---|---|---|---|---|",
       f"| built planner | {m['plans_full']} | {m['plans_selected']} | {m['median_share']:.3f} | {q[0]:.3f} to {q[2]:.3f} "
       f"| {m['worst_share']:.2f} | {m['mean_share']:.3f} | {m['over_half']} | {m['le10']} |",
       f"| SEL-169 reading C, as measured | {m['c_plans_full']} | {m['code_merges'] - m['c_plans_full']} | "
       f"{statistics.median(c_meas):.3f} | | 1.00 | {statistics.mean(c_meas):.3f} | | |",
       f"| reading C, files that existed at the merge | {m['c_plans_full']} | {m['code_merges'] - m['c_plans_full']} | "
       f"{statistics.median(c_pres):.3f} | | 1.00 | {statistics.mean(c_pres):.3f} | | |", "",
       "**Plans forced whole, by named path:** " + "; ".join(f"`{k}` {v}" for k, v in sorted(m["full_by_reason"].items()))
       + ". They are R32's own causes, the same 6 as reading C.", "",
       f"**Seconds over the week:** the {m['code_merges']} code changes would have run {m['week_test_seconds_planned']:,.0f} "
       f"test-seconds instead of {m['week_test_seconds_whole']:,.0f}; {saved:,.0f} saved, {saved / total:.1f} whole-suite "
       f"runs, about {saved * wall / total / 3600:.1f} hours of gate wall time at the junit's ratio of test-seconds to "
       "wall seconds (a scoped run at `-n 4` has its own start-up cost, so this is an estimate, not a measurement).", "",
       "## Where it differs from reading C, and why", "",
       f"- **C's 0.781 median counted tests that did not exist yet.** C selected from the table's 321 test files; at an "
       f"earlier merge some of them were not written. {sum(len(r['c_absent_at_merge']) for r in code):,} such file-"
       "selections over the week. With them taken out, C's median is "
       f"{statistics.median(c_pres):.3f} and its mean {statistics.mean(c_pres):.3f}, against the built planner's "
       f"{m['median_share']:.3f} and {m['mean_share']:.3f}.",
       f"- **Like for like, {sum(abs(a - b) > 0.01 for a, b in zip(built, c_pres))} of {len(code)} plans differ by more "
       f"than one point; the largest by {max(abs(a - b) for a, b in zip(built, c_pres)):.3f}.** Two causes: the planner "
       "builds its name index from the merge's own tree, where C built it once from the table's later tree (a function "
       "that loads a changed name at one commit and not the other); and the planner adds the declared source readers "
       "and, for a function the merge's tree had and the table's commit did not (in the gate: one main gained after the "
       "table), every importer of its module "
       f"({sum(1 for r in code if r['widened'])} merges widened). In the gate the table and the tree are at most "
       "`max_age_s` apart, so the first cause shrinks to the drift since the last re-record.",
       "- **No plan went full that C did not, and none the other way.**", "",
       "## Every code change", "",
       "| merge | branch | built | C | C, present | full by |", "|---|---|---|---|---|---|"]
for r, cp in zip(code, c_pres):
    cell = "full" if r["tier"] == "full" else f"{r['share_seconds']:.3f}"
    ccell = "full" if r["c_full"] else f"{r['c_share_seconds']:.3f}"
    pcell = "full" if r["c_full"] else f"{cp:.3f}"
    why = r["reason"] if r["tier"] == "full" else ""
    out.append(f"| `{r['commit'][:8]}` | {r['branch']} | {cell} | {ccell} | {pcell} | {why} |")
(ev / "replay.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("written")
