#!/bin/bash
# SEL-161 step 1: how many of each consumer's test files import seldon (a gate that imports none cannot break on it).
for r in factory critical-thinking-ai hazbrief-mcp aacps-ai-policy squiddy ai-readiness-kg arnold; do
  n=$(grep -rlE "^\s*(from|import) seldon\b" "$HOME/GitHub/$r/tests" 2>/dev/null | wc -l | tr -d ' ')
  t=$(ls "$HOME/GitHub/$r/tests" 2>/dev/null | grep -c '^test_.*\.py$')
  echo "$r: $n of $t test files import seldon"
done
