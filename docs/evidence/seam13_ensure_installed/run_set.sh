#!/usr/bin/env bash
# SEL-243 Part B step 4: the hook test files and the status callers once each, and test_dispatch_launch.py three
# times, each alone and serial, into $1 (base/ or branch/). Run from the worktree root.
set -u
out="${1:?usage: run_set.sh OUTDIR}"
here="$(dirname "$0")"
for f in tests/test_hooks.py tests/test_sel052_hook_path.py tests/test_desk004r_tool_commits_what_it_writes.py \
         tests/test_sel017_links_hook_parts.py tests/test_sel063_part_b.py tests/test_sq096_pass_ledger.py \
         tests/test_desk001_desktop_commit.py; do
  "$here/run_alone.sh" "$out" "$f" run1
done
for r in run1 run2 run3; do "$here/run_alone.sh" "$out" tests/test_dispatch_launch.py "$r"; done
echo "SET DONE"
