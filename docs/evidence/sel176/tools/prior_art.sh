#!/bin/bash
# SEL-176 Part A step 2: the task's prior-art searches, both arms.
out="$1"
: > "$out"
for q in "parallel change" "expand and contract" "backward compatible configuration rollout" \
         "deploy code before configuration" "feature flag default off" "tolerant reader" \
         "unknown key configuration" "robustness principle"; do
  for arm in --internal --library; do
    echo "=== query: $q  arm: $arm" >> "$out"
    seldon prior-art search $arm --top 6 "$q" >> "$out" 2>&1
    echo "EXIT $?" >> "$out"
  done
done
echo DONE
