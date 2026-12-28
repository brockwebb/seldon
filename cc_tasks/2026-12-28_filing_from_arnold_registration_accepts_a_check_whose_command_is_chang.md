# Filing from arnold: registration accepts a check whose command is changed by the words after it, and the command runs without them

**Kind:** filing
**Filed by:** arnold
**Exclusive:** no
**Touches:** none
**Status:** proposed
**Date:** 2026-12-28. **Author:** arnold ARN-032 (task a3369a4c). It changed nothing in seldon.

## Observed

arnold's ARN-029 was registered with this check, `cc_tasks/2026-12-28_ARN-029_the_other_tests_that_read_the_live_log_twice_read_one_state_of_it.md:45`:

> - check: `/opt/anaconda3/envs/arnold/bin/python scripts/merge_gate.py` with the changed test files as arguments passes.

`stations.check_command` takes what is inside the backticks. For this line it gives `/opt/anaconda3/envs/arnold/bin/python scripts/merge_gate.py`: run by ARN-032 on the line itself. Without file names that script runs every suite.

The author meant a few files. The Stop gate ran every suite, from 19:01Z to 19:24Z on 2026-12-28: 23 minutes on the one test line all database tests share. The times are factory's check-in's (OODA-647), given in ARN-032's task file; ARN-032 did not measure them again.

## How often

Once. The check-in searched every repository's task files for the same form and found only this one. ARN-032 did not repeat the search.

## What arnold has done

arnold's CLAUDE.md now says that a check names its test files inside the backticks, with an example, and that no program reads the words after them. A red run of the script now ends with the failed tests' names.

## What arnold asks

Should registration refuse such a line, or say which command it will run? The answer is seldon's: one case may not be worth a rule, and words after the backtick are usually harmless ("passes.").

## The number to watch

Checks registered whose command is followed by words that change it: 1 so far.
