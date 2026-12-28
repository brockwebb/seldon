# SEL-348: the folder each command reads, before and after

Written by `folders_read.py`, run with the tree before the change (`6426cbe1`) and after it. Nothing was written to any project.

## A sibling source, from a primary checkout and from its worktree

Before:

| project | source | `ontology` reads | `verify` and `paper` read |
|---|---|---|---|
| consumer | `../sibling/ontology` | /private/tmp/sel348_red/sibling/ontology | ../sibling/ontology |
| wt | `../sibling/ontology` | /Users/brock/GitHub/seldon/.claude/worktrees/concurrent-napping-pnueli/ontology | ../sibling/ontology (does not exist) |

After:

| project | source | `ontology` reads | `verify` and `paper` read |
|---|---|---|---|
| consumer | `../sibling/ontology` | /private/tmp/sel348_red/sibling/ontology | /private/tmp/sel348_red/sibling/ontology |
| wt | `../sibling/ontology` | /private/tmp/sel348_red/sibling/ontology | /private/tmp/sel348_red/sibling/ontology |

## The real configurations

Before:

| project | source | `ontology` reads | `verify` and `paper` read |
|---|---|---|---|
| aacps-ai-policy | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| ai-readiness-kg | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| arnold | (none) | - | - |
| critical-thinking-ai | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| factory | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| hazbrief-mcp | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| icsp_notebook | `/Users/brock/Documents/GitHub/seldon/ontology/` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| red-green-button | `/Users/brock/.seldon/releases/0c288196a1579304bc908c629a5c5db936a44183/ontology` | /Users/brock/GitHub/seldon/.claude/worktrees/concurrent-napping-pnueli/ontology | /Users/brock/.seldon/releases/0c288196a1579304bc908c629a5c5db936a44183/ontology (does not exist) |
| seldon | `ontology/` | /Users/brock/GitHub/seldon/ontology | ontology |
| slosh-pipe | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| squiddy | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| TickBiteRisk | `/Users/brock/Documents/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| ai-workflow-design | `/Users/brock/Documents/GitHub/seldon/ontology/` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| book_responsible_ai | `/Users/brock/Documents/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| brock_projects | `/Users/brock/Documents/GitHub/seldon/ontology/` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| census-web-concept-inventory | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| federal-survey-concept-mapper | `/Users/brock/Documents/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| regs-comment-pipeline | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| usai-harness | `/Users/brock/Documents/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |

After:

| project | source | `ontology` reads | `verify` and `paper` read |
|---|---|---|---|
| aacps-ai-policy | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| ai-readiness-kg | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| arnold | (none) | - | - |
| critical-thinking-ai | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| factory | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| hazbrief-mcp | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| icsp_notebook | `/Users/brock/Documents/GitHub/seldon/ontology/` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| red-green-button | `/Users/brock/.seldon/releases/0c288196a1579304bc908c629a5c5db936a44183/ontology` | /Users/brock/GitHub/seldon/.claude/worktrees/concurrent-napping-pnueli/ontology (says so) | /Users/brock/.seldon/releases/0c288196a1579304bc908c629a5c5db936a44183/ontology (does not exist) |
| seldon | `ontology/` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| slosh-pipe | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| squiddy | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| TickBiteRisk | `/Users/brock/Documents/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| ai-workflow-design | `/Users/brock/Documents/GitHub/seldon/ontology/` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| book_responsible_ai | `/Users/brock/Documents/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| brock_projects | `/Users/brock/Documents/GitHub/seldon/ontology/` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| census-web-concept-inventory | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| federal-survey-concept-mapper | `/Users/brock/Documents/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
| regs-comment-pipeline | `/Users/brock/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/GitHub/seldon/ontology |
| usai-harness | `/Users/brock/Documents/GitHub/seldon/ontology` | /Users/brock/GitHub/seldon/ontology | /Users/brock/Documents/GitHub/seldon/ontology |
