# Filing from factory: how often has a merged task deleted or skipped a test

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-25
**Reporter:** Desktop thread FCT-40, from factory `docs/evaluations/2026-12-25_twenty-nine-agent-team-repositories.md`.
**Exclusive:** no
**Touches:** docs/evidence/deleted_tests/

## What was read

wshobson/agents `tools/verified/judge.py`, read 2026-12-25, passes a run only on checks made by code: no test deleted, no new skip mark, no test-runner file edited, no hook bypassed in a shell call. Three other repositories check an agent's report the same way. Seldon's gate checks scope against `Touches` and runs the tests a change reaches. A deleted test reaches nothing, so it passes.

## What factory asks, and when

A count first, from git, no model: across every repository since 2026-11-01, how many merged task branches removed a test function, added a skip or xfail mark, or edited a `conftest.py`, and how many of those said so in their RESULT. If every one was declared, close this with the count. If some were silent, a gate line that refuses a removed or skipped test the task file does not name.
