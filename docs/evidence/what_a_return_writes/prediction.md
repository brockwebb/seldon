# Prediction, written and committed before the replay ran (SEL-347 Part A step 2)

**Known before:** the filing's list (eight merged returns wrote the graph in the week to 2026-12-25), the task's count
(CTAI-174, 96 files, since then), and CTAI-209's finish, met while reading the store's format: one graph file. How many
returns ran and wrote none was not known.

**The candidate:** a key in the receiving repository's `seldon.yaml` that adds paths to the Touches of every return whose
section sets none.

| Quantity, critical-thinking-ai since 2026-12-18 | Predicted |
|---|---|
| Returns that ran on the default Touches | 20 |
| Of them, wrote the graph | 10 |
| Pairs that would have waited, needed (both wrote the graph) | more than half of all pairs |

**Decision rule.** If more than half of the pairs would have waited for nothing, the blanket line is not built: a narrower
form is, or none. If half or fewer, it is built, with a section's own Touches as the way out.
