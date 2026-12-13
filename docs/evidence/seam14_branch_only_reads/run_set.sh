#!/usr/bin/env bash
# SEL-245 Part B step 4: the test files that call a changed site or tree_state directly, each alone once, into $1
# (base/ or branch/); with "launch" as $2, test_dispatch_launch.py three times and the share sample too. Run from the
# worktree root. The base side runs with the three production files checked out at the Part A commit (a245684d).
set -u
out="${1:?usage: run_set.sh OUTDIR [launch]}"
here="$(dirname "$0")"
for f in tests/test_sel073_part_b.py tests/test_sel096_event_ref.py \
         tests/test_sel023_filing_kind_hand_dispatch_file_and_push.py tests/test_sel042_stopped_session_never_merges.py \
         tests/test_registration_no_c7_warning_for_sealed_store.py tests/test_sel022_standing_pre_lease_refusals.py \
         tests/test_dispatch_own_record.py tests/test_dispatch_c7_reasons.py; do
  "$here/run_alone.sh" "$out" "$f" run1
done
if [ "${2:-}" = launch ]; then
  for r in run1 run2 run3; do "$here/run_alone.sh" "$out" tests/test_dispatch_launch.py "$r"; done
  "$here/run_share.sh" "$out"
  "$here/run_alone.sh" "$out" tests/test_seam14_branch_only_sites_read_the_branch_alone.py run1
fi
echo "SET DONE"
