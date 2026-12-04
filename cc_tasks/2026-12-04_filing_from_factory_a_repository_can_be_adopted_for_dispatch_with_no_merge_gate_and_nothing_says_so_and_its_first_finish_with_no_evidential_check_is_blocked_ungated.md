# Filing from factory: a repository can be adopted for dispatch with no merge gate and nothing says so, and its first finish with no evidential check is then blocked `ungated`

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-04. **Author:** factory DIAG-011, a read-only diagnosis the tick's failure-class trigger filed (factory DN-019 D4) for the class `kind:merge_blocked:ungated`. Its RESULT and evidence are in factory: `cc_tasks/2026-12-04_DIAG-011_why_the_failure_class_kind_merge_blocked_ungated_recurs_diagnosed_read_only_RESULT.md` and `docs/evidence/diag011/evidence.md` (on main once DIAG-011 merges). Every line below is read from event stores and from seldon's code at `c27fe339`; what was not read is said.

**Failure class:** kind:merge_blocked:ungated | seen before: 6 (factory:FAC-06, factory:FAC-08, critical-thinking-ai:CTAI-008, critical-thinking-ai:CTAI-012, critical-thinking-ai:CTAI-023, factory:FAC-233) | cause: `seldon dispatch adopt` and `seldon project new --dispatch` write a `dispatch` block with no `gate_command` unless the caller passes the option, ask no question about it and print no warning, so a repository begins dispatching in the one state where a finish with no evidential check cannot merge (record: seldon/core/adopt.py:103; seldon/core/adopt.py:147) | change: removes the cause

This is not a complaint about AD-034-R26. The rule is right: an absent check denies. It is about how a repository
arrives in the state the rule refuses, and how late it hears.

## What factory saw

1. **Five blocks, one shape.** Every `merge_blocked: ungated` in the nine registered repositories' event stores:
   factory FAC-06 and FAC-08 (2026-11-24) and critical-thinking-ai CTAI-008, CTAI-012 and CTAI-023 (2026-11-27 and
   28). In each the Stop gate passed with `checks_run: 0`, and the repository's `dispatch` block had no
   `gate_command` and no `gate_record` (`commands/dispatch_worktree.py:2107-2111`). factory declared a gate on
   2026-11-25 (`d455b492`) and critical-thinking-ai on 2026-11-28 (`a7fdf3c`); there has been none since.
2. **A zero-check finish is ordinary, and a gate absorbs it.** Since 2026-11-24, 67 finishes whose Stop gate passed
   with no check run reached the merge round's evidence step. 62 were in a repository with a gate command or a pass
   record: 55 merged, 7 were red on the gate command, none was blocked `ungated`. 5 were in a repository with
   neither, and all 5 were. SEL-052 (the return template's check, AD-036-R34), SEL-058 (a bare `check:` line is
   read) and SEL-065 (a declared Part with no section) each closed one way to reach a zero-check finish; the gate
   command is what ended the class.
3. **Adoption leaves the gate out, silently.** `core/adopt.py:103-120` (`questions`) asks for the standing band,
   the branch and the launchd label. `adopt.py:147-148` writes `gate_command` only when the caller passed
   `--gate-command`, which `commands/dispatch.py:1198` calls "optional" and `commands/project.py:50` passes
   through. factory FAC-12 created critical-thinking-ai with `seldon project new` on 2026-11-25; its task and
   RESULT do not contain the word "gate". The repository merged five tasks on their own checks and blocked on the
   first task that had none, two days later. `seldon go` prints "**Gate:** no gate command"
   (`commands/go.py:975-981`) as a description, not as a warning.
4. **The evidence rule has tightened since, so the state costs more now.** Since SEL-062 and SEL-076R a check is
   evidence only when it begins with a declared evidence command (`pytest` by default;
   `dispatch_worktree.py:1526-1564`). A task whose checks are all `test -f` or `grep` now reaches the same block.
   In arnold today, read with `stations.part_criteria` and `evidential_check`, each of the four open tasks with
   declared Parts has no evidential check.
5. **Two registered repositories are in the state now.** ai-readiness-kg: `enabled: true`, no `gate_command`, no
   `gate_record`; its dispatcher is held by a stop file on the operator's word. arnold: no `gate_command`, no
   `gate_record`, `enabled: false`. Neither has blocked, because neither is launching.

## What factory asks

1. Could adoption stop leaving the gate out by default? One of these, seldon's choice: `questions` asks for the
   gate command like the other three, with an explicit answer for "none yet" that the block's comment records; or
   adoption prints, and `--enable` repeats, one line when the block has no `gate_command` and no `gate_record`:
   what will be blocked and what clears it.
2. Could the standing reading say it as a warning while the state lasts: `seldon go`'s Gate line, or the pass
   record, when `dispatch.enabled` is true and the project has neither key? The text SEL-052's RESULT gave factory
   by hand is the text: "What clears it is a gate ... declare `dispatch.gate_command`, then `seldon dispatch
   redrive`".

Whether a project may dispatch at all with neither key is seldon's ruling; factory does not ask for a refusal.
FRICTION-002 (a serial project need not declare a gate) is read as still standing.

## What factory does meanwhile

factory FAC-240 (filed by the same diagnosis) adds a spec-check row that names a registered repository whose
`dispatch` block has neither key, and stops the tick filing a replay for an `ungated` block: the replay's one check
is `test -f`, which is no longer evidence, so in a repository with no gate the replay would be blocked the same way.
