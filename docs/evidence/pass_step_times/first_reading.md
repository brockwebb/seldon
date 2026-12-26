# SEL-314 step 4: a first reading of the step times

**The sum holds.** Over 7 holds the steps and the recorded `held_s` differ by 0.007 s at most. The bound is 5 % or 1 s.

**No single step held more than half of the time to the claim.** In the two passes that launched, the largest step took 40 % (`evaluate_queue`) and 36 % (`seal`). That is
between the two limits of the prediction, so it neither supports nor refutes it. It is also the wrong queue to judge by: a scratch project with three tasks, no premises and a
short event store. Only a consumer's own passes can answer the question.

**Where it is from.** This task's own launch and finish run on the release before this change, so they carry no step times. The reading is `scaffold_pass.py`: real passes and
supervisors over a scratch project with two lanes, the store outside the tree as factory's is, a stub session and the real clock. Load 147 on 10 cores, 2026-12-26T07:21Z.

**What stands out.** `push` and `seal` together take about as long as anything else a pass does itself: 5.2 s and 6.2 s of a 34.7 s hold, and most of a pass that launches
nothing. The largest single step of a launching pass is `worktree_wait` (15.9 s of 34.7 s), and it comes after the claim. The remote here is a directory on the same disk.

**What it costs.** A pass writes 28 to 49 rows, 5 to 8 KB; a finish 26 to 28 rows, 6 KB. At factory's 115 passes and 65 finishes of 2026-12-25 that is about 1 MB a day, where
the journal has grown about 0.25 MB a day until now.

`python docs/evidence/pass_step_times/read_steps.py <the journal> --each`:

    2026-12-26T07:21:23Z pass_lease: held 34.7 s, steps 34.7 s in 49 rows: worktree_wait 15.9, seal 6.2, push 5.2, evaluate_queue 2.8, launch 1.0, reconcile 0.7, claim 0.6, tree_state 0.5, context_for_launch 0.5, pass 0.3, commit_shared 0.3, main_red_regate 0.3, usage_limit 0.1, launch_gates 0.1, claims_in_flight 0.1, tasks 0.1
    2026-12-26T07:21:23Z pass_lease: lease to claim 7.0 s, largest evaluate_queue 2.8 s (40%); evaluate_queue 2.8, seal 1.7, reconcile 0.7, tree_state 0.5, commit_shared 0.3, main_red_regate 0.3, claim 0.3, usage_limit 0.1, launch_gates 0.1, tasks 0.1, claims_in_flight 0.1
    2026-12-26T07:21:40Z worktree_lease: held 30.5 s, steps 30.5 s in 22 rows: merge_lock_wait 6.1, session 5.4, seal 4.8, merge 3.7, push 3.2, gate 2.7, finish_session 1.0, finish_merged 0.9, supervisor 0.8, emit 0.7, record 0.5, fast_forward 0.4, commit_shared 0.2, completion 0.1
        after the release: sweep 3.6, sweep_scratch 1.4
    2026-12-26T07:21:54Z worktree_lease: held 28.2 s, steps 28.2 s in 23 rows: session 5.4, merge 4.4, seal 4.3, gate 3.0, push 2.8, rebase 2.1, merge_lock_wait 1.8, finish_merged 1.1, finish_session 1.0, supervisor 0.7, emit 0.7, record 0.4, fast_forward 0.4, commit_shared 0.1, completion 0.1
        after the release: sweep 2.2, sweep_scratch 0.7
    2026-12-26T07:22:25Z pass_lease: held 12.9 s, steps 12.9 s in 39 rows: worktree_wait 6.2, push 2.4, seal 1.8, launch 0.5, reconcile 0.4, evaluate_queue 0.4, context_for_launch 0.2, tree_state 0.2, claim 0.2, main_red_regate 0.2, usage_limit 0.1, commit_shared 0.1
    2026-12-26T07:22:25Z pass_lease: lease to claim 2.7 s, largest seal 1.0 s (36%); seal 1.0, reconcile 0.4, evaluate_queue 0.4, tree_state 0.2, claim 0.2, main_red_regate 0.2, usage_limit 0.1, commit_shared 0.1
    2026-12-26T07:22:35Z worktree_lease: held 20.6 s, steps 20.6 s in 21 rows: session 3.9, seal 3.8, merge 2.9, merge_lock_wait 2.3, push 2.2, gate 2.2, finish_session 0.8, finish_merged 0.6, supervisor 0.5, record 0.4, commit_shared 0.4, emit 0.3, fast_forward 0.2, completion 0.1
        after the release: sweep 3.5, sweep_scratch 1.5
    2026-12-26T07:22:40Z pass_lease: held 5.6 s, steps 5.6 s in 28 rows: push 2.5, seal 1.9, reconcile 0.4, tree_state 0.3, main_red_regate 0.2, commit_shared 0.2, sweep_stale_kept 0.1
    2026-12-26T07:22:58Z pass_lease: held 6.6 s, steps 6.6 s in 28 rows: push 3.1, seal 2.1, reconcile 0.6, tree_state 0.3, commit_shared 0.2, main_red_regate 0.2
    2 launching pass(es): the largest step's share of the lease-to-claim time, median 38%, from 36% to 40%; largest in: {'evaluate_queue': 1, 'seal': 1}
    7 hold(s): steps and held_s differ by 0.007 s at most; 0 outside 5 % or 1 s
