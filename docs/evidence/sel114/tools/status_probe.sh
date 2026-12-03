#!/bin/sh
# SEL-114: does `seldon dispatch status` exit 0 in every portfolio repository today, and does it dirty the tree?
for r in seldon squiddy hazbrief-mcp ai-readiness-kg icsp_notebook arnold aacps-ai-policy critical-thinking-ai factory; do
  d="/Users/brock/GitHub/$r"
  before=$(git -C "$d" status --porcelain 2>/dev/null | md5)
  start=$(date +%s)
  (cd "$d" && /opt/anaconda3/bin/python -P -m seldon dispatch status > /tmp/sel114_status_$r.out 2>&1)
  rc=$?
  end=$(date +%s)
  after=$(git -C "$d" status --porcelain 2>/dev/null | md5)
  same=yes; [ "$before" = "$after" ] || same=no
  echo "$r rc=$rc secs=$((end-start)) tree_unchanged=$same last=$(tail -1 /tmp/sel114_status_$r.out | cut -c1-150)"
done
