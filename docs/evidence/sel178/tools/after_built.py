"""SEL-178R Part B step 3 (ADDENDUM 02 item 3): H1 and H2 of AD-036 ADDENDUM 26 section 4, measured through the BUILT
code: the record tier of `seldon.core.prior_art` (R48), `seldon.core.record_recall.for_query` (R50, the code behind
`seldon recall --query`) and `record_recall.for_handoff` (R49, the code behind `seldon go <handoff>`).

SEL-180's tools (`h1_rank.py`, `h1_control.py`, `h2_preview.py`) build their tier in memory, so they do not exercise
the built code; they are run unchanged as the "before" (`docs/evidence/sel178/before/`). This tool is new and edits
none of them; it imports their question loader and rank rule so the two measure the same thing.

`prior_art.internal.record_include` is not in any seldon.yaml on this branch (ADDENDUM 02 item 2). It is set IN MEMORY
to ADDENDUM 26's first value, by wrapping `prior_art.resolve_block`, the one function every `prior_art.settings` call
reads its block through. That reaches factory too, whose block is a `ref` to seldon's file.

No model call: the served arm is off in R49 and R50, and nothing here loads an encoder. Nothing is logged or committed
(`log=False`): this is a measurement, not a search a note cites.

Usage (from seldon's repository root; the factory checkout for H2):
    PYTHONPATH=. python docs/evidence/sel178/tools/after_built.py docs/evidence/sel178/h1_questions.yaml \
        --controls docs/evidence/sel178/h1_control.json --factory ../factory --out docs/evidence/sel178/after/after_built.json
"""
from __future__ import annotations

import argparse
import copy
import fnmatch
import json
import statistics
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from h1_rank import TOP_K, answered_at  # noqa: E402

from seldon.core import prior_art as PA  # noqa: E402
from seldon.core import recall as R  # noqa: E402
from seldon.core import record_recall as RR  # noqa: E402

#: ADDENDUM 26 R48's first value. `docs/evaluations/**` is not in it: SEL-180's W2 variant (all of docs/) leaves Q14,
#: whose answering file is there, unanswered, so the same tool's numbers do not support it (ADDENDUM 02 item 2).
FIRST_VALUE = ["cc_tasks/**", "docs/after_action/**", "docs/evidence/**"]

#: The 13 coordinator handoffs FCT-6 to FCT-18 (H2(a)); FCT-18's marker file is not a handoff a thread opens from.
HANDOFFS = [
    "2026-11-26_FCT-6_spec_check_and_needs_check_built_book_extraction_refiled_after_a_three_hour_stall.md",
    "2026-11-28_FCT-7_the_factory_runs_itself_tick_bank_hive_review_and_lessons_built_the_books_graph_at_4364_claims.md",
    "2026-11-28_FCT-8_design_session_the_after_action_of_hazbrief_comes_first_research_before_design_index_build_started.md",
    "2026-11-29_FCT-9_after_action_read_against_held_work_spend_is_the_coordinators_root_cause_first_five_queues_in_parallel_burn_to_tuesday_noon.md",
    "2026-11-30_FCT-10_a_missing_piece_is_work_he_is_one_node_the_disk_was_in_the_worktrees_published_reading_on_stops_and_the_parallel_condition_filed.md",
    "2026-12-01_FCT-11_causes_before_fixes_the_week_at_98_per_cent_parallel_at_two_and_the_factory_must_find_its_own_stuck_work.md",
    "2026-12-02_FCT-12_the_factory_watches_its_own_waiting_work_the_review_loop_is_ended_at_the_trigger_and_what_holds_the_queue_is_ordering_not_slots.md",
    "2026-12-03_FCT-13_three_repeat_blocks_were_traced_to_their_causes_and_the_fixes_landed_and_thursday_slows_the_plumbing_and_puts_the_tokens_into_the_book.md",
    "2026-12-05_FCT-14_the_components_are_baselined_the_prior_art_gate_is_narrowed_the_book_has_three_drafts_queued_and_a_cleared_block_is_not_a_diagnosed_one.md",
    "2026-12-06_FCT-15_factory_is_at_one_lane_on_his_word_the_library_is_named_and_its_door_built_the_dirty_tree_and_the_unread_usage_have_causes_and_seldon_is_where_the_work_waits.md",
    "2026-12-06_FCT-16_he_stopped_the_line_the_gates_now_run_what_a_change_touched_the_after_action_is_on_record_and_spend_is_monitored_not_stopped.md",
    "2026-12-07_FCT-17_everything_is_stopped_but_one_seldon_lane_the_whole_suite_fault_has_its_research_and_three_fixes_queued_and_fixes_now_follow_a_written_sequence.md",
    "2026-12-07_FCT-18_four_fixes_landed_in_seldon_the_gate_now_selects_tests_and_tests_the_branch_a_second_read_only_lane_is_being_opened_and_the_budget_is_next.md",
]
#: The two misses of 2026-12-07 (`h2_preview.py`'s MISSES, copied: that tool is not imported because it runs at import).
MISSES = {
    "M1_ctai089": ["critical-thinking-ai:cc_tasks/2026-12-06_CTAI-089_*"],
    "M2_spend": ["seldon:cc_tasks/2026-12-06_SEL-158_*", "seldon:cc_tasks/*SEL-170_*",
                 "factory:docs/design/2026-12-06_DN-022_*"],
}
#: H2(b) for R50: the questions whose answering files R50 must put in its top 5.
H2B_QUESTIONS = ("Q01", "Q02")
#: ADDENDUM 26 section 4's bounds.
H1_MIN_ANSWERED = 14
H1_MAX_MEDIAN_S = 3.0
H2A_MAX_S = 30.0


def with_record_tier() -> None:
    """Set `record_include` in memory, in every block `prior_art.settings` reads (own or by `ref`)."""
    original = PA.resolve_block

    def wrapped(project_dir, config):
        block, definer, defined_in = original(project_dir, config)
        block = copy.deepcopy(block)
        block["internal"].setdefault(PA.RECORD_INCLUDE_KEY, list(FIRST_VALUE))
        return block, definer, defined_in

    PA.resolve_block = wrapped


def line_rank(lines: list, answers: list) -> int | None:
    """1-based position of the first R50/R49 line lying in an answering file (`<repo>:<glob>`)."""
    for i, ln in enumerate(lines, 1):
        if ln.path and any(ln.repo == a.split(":", 1)[0] and fnmatch.fnmatch(ln.path, a.split(":", 1)[1])
                           for a in answers):
            return i
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("questions")
    ap.add_argument("--controls", required=True)
    ap.add_argument("--factory", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    project_dir = Path.cwd().resolve()
    config = yaml.safe_load((project_dir / "seldon.yaml").read_text())
    qs = [q for q in yaml.safe_load(Path(a.questions).read_text())["questions"] if not q.get("withdrawn")]
    controls = json.loads(Path(a.controls).read_text())["kept"]
    out: dict = {"top_k": TOP_K, "first_value": FIRST_VALUE, "n_questions": len(qs), "n_controls": len(controls)}

    # The design tier with the key absent: the "today" every control was selected against.
    design_without = PA.Internal(PA.settings(project_dir, config))
    with_record_tier()
    s = PA.settings(project_dir, config)
    assert s.record_roots, "record_include did not reach the settings"
    design, record = PA.Internal(s), PA.Internal(s, PA.TIER_RECORD)

    # ---------------------------------------------------------------- H1: the 21 questions, both tiers and R50
    t0 = time.time()
    record.search("load")                       # load the record tier's corpora once; timed separately
    out["record_tier_load_s"] = round(time.time() - t0, 1)
    pool_notes: list = []
    rs = R.settings(config, project_dir)
    pool = R.candidates(R.repositories(project_dir, config), rs, pool_notes)
    rows, record_times = [], []
    for q in qs:
        d_rank = answered_at(design.search(q["query"])["hits"], q["answers"])
        t1 = time.time()
        r_rank = answered_at(record.search(q["query"])["hits"], q["answers"])
        record_times.append(time.time() - t1)
        f = RR.for_query(project_dir, config, q["query"], log=False, record_tool=record, pool=pool)
        try:
            fq = RR.for_query(project_dir, config, q["question"], log=False, record_tool=record, pool=pool)
            q_rank, q_err = line_rank(fq.lines, q["answers"]), None
        except PA.PriorArtError as exc:
            q_rank, q_err = None, str(exc)
        rows.append({"id": q["id"], "design": d_rank, "record": r_rank,
                     "either_top5": any(x is not None and x <= TOP_K for x in (d_rank, r_rank)),
                     "r50_query": line_rank(f.lines, q["answers"]), "r50_query_lines": len(f.lines),
                     "r50_question_sentence": q_rank, "r50_question_error": q_err,
                     "record_s": round(record_times[-1], 3), "r50_s": f.seconds})
        print(f"{q['id']}  design {d_rank}  record {r_rank}  R50(query) {rows[-1]['r50_query']}  "
              f"R50(question) {q_rank}", flush=True)
    answered = sum(r["either_top5"] for r in rows)
    median = statistics.median(record_times)
    out["h1"] = {"answered_either_top5": answered, "rate": round(answered / len(qs), 3),
                 "record_alone_top5": sum(1 for r in rows if r["record"] is not None and r["record"] <= TOP_K),
                 "design_alone_top5": sum(1 for r in rows if r["design"] is not None and r["design"] <= TOP_K),
                 "r50_query_top5": sum(1 for r in rows if r["r50_query"] is not None and r["r50_query"] <= TOP_K),
                 "r50_question_sentence_top5": sum(1 for r in rows if r["r50_question_sentence"] is not None
                                                   and r["r50_question_sentence"] <= TOP_K),
                 "record_median_s_after_load": round(median, 3), "rows": rows}

    # ---------------------------------------------------------------- H1: the 20 controls, design tier, key set
    crows = []
    for c in controls:
        ans = [x.split(":", 1) for x in c["answers"]]
        def rk(hits):
            for i, h in enumerate(hits, 1):
                if any(h.root == r and h.path == g for r, g in ans):
                    return i
            return None
        crows.append({"query": c["query"], "selected_rank": c["today"],
                      "design_key_absent": rk(design_without.search(c["query"])["hits"]),
                      "design_key_set": rk(design.search(c["query"])["hits"])})
    stay = sum(1 for c in crows if c["design_key_set"] is not None and c["design_key_set"] <= TOP_K)
    identical = all(c["design_key_absent"] == c["design_key_set"] for c in crows)
    out["controls"] = {"stay_in_design_top5": stay, "n": len(crows), "design_identical_with_and_without_key":
                       identical, "rows": crows}
    print(f"controls: {stay}/{len(crows)} stay in the design tier's top {TOP_K}; identical with and without the key: "
          f"{identical}", flush=True)

    # ---------------------------------------------------------------- H2: the start line on 13 handoffs (R49)
    fdir = Path(a.factory).resolve()
    fconfig = yaml.safe_load((fdir / "seldon.yaml").read_text())
    frecord = PA.Internal(PA.settings(fdir, fconfig), PA.TIER_RECORD)
    hrows = []
    for h in HANDOFFS:
        f = RR.for_handoff(fdir, fconfig, fdir / "handoffs" / h, log=False, record_tool=frecord)
        printed = {name: any(fnmatch.fnmatch(f"{ln.repo}:{ln.path}", p) for ln in f.lines if ln.path for p in pats)
                   for name, pats in MISSES.items()}
        hrows.append({"handoff": h, "lines": len(f.lines), "top_n": f.top_n, "seconds": f.seconds,
                      "sources": sorted({ln.source for ln in f.lines}), "ids": [ln.id for ln in f.lines],
                      **printed})
        print(f"{h[:40]}  lines {len(f.lines)}  {f.seconds} s  M1 {printed['M1_ctai089']}  M2 {printed['M2_spend']}",
              flush=True)
    out["h2a"] = {"all_within_bounds": all(1 <= r["lines"] <= r["top_n"] and r["seconds"] <= H2A_MAX_S
                                           for r in hrows), "rows": hrows}
    by_id = {r["id"]: r for r in rows}
    out["h2b"] = {
        "start_line_printed_a_miss": any(r["M1_ctai089"] or r["M2_spend"] for r in hrows),
        "r50": {qid: {"query_rank": by_id[qid]["r50_query"], "question_sentence_rank":
                      by_id[qid]["r50_question_sentence"]} for qid in H2B_QUESTIONS},
    }

    # ---------------------------------------------------------------- predicted beside actual
    pred = [
        ("H1 answered in either tier's top 5", f">= {H1_MIN_ANSWERED} of 21 (preview 17)", f"{answered} of {len(qs)}",
         answered >= H1_MIN_ANSWERED),
        ("H1 controls stay in the design tier's top 5", "20 of 20", f"{stay} of {len(crows)}", stay == len(crows)),
        ("H1 record tier median s per query after load", f"<= {H1_MAX_MEDIAN_S}", f"{median:.2f}",
         median <= H1_MAX_MEDIAN_S),
        ("H2(a) start line: 1..top_n lines within 30 s, each of 13", "13 of 13",
         f"{sum(1 for r in hrows if 1 <= r['lines'] <= r['top_n'] and r['seconds'] <= H2A_MAX_S)} of {len(hrows)}",
         out["h2a"]["all_within_bounds"]),
        ("H2(b) start line prints a miss", "no (predicted to fail)",
         "yes" if out["h2b"]["start_line_printed_a_miss"] else "no", not out["h2b"]["start_line_printed_a_miss"]),
        ("H2(b) R50 puts Q01's and Q02's answer in its top 5 (query text)", "both",
         ", ".join(f"{q} rank {by_id[q]['r50_query']}" for q in H2B_QUESTIONS),
         all(by_id[q]["r50_query"] is not None and by_id[q]["r50_query"] <= TOP_K for q in H2B_QUESTIONS)),
    ]
    out["predicted_vs_actual"] = [{"what": w, "predicted": p, "actual": x, "as_predicted": ok} for w, p, x, ok in pred]
    print("\npredicted beside actual")
    for w, p, x, ok in pred:
        print(f"  {'OK  ' if ok else 'MISS'}  {w}: predicted {p}; actual {x}")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(out, indent=1, default=str) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
