# The release move of 2026-12-25 (SEL-305)

**Factory moved to seldon `13a4c86b` at 16:46Z, by its own trial. The book did not: its own main is red, with seldon old or new.**

| Project | Trial (UTC) | Tests | Outcome | Its release now |
|---|---|---|---|---|
| factory | 16:12 to 16:46 | 4,334 | pass | `13a4c86b`, the current one |
| critical-thinking-ai | 16:46 to 17:01 | 1,304 | 3 failed, all in `tests/test_review010f1.py` | `0c288196`, as before |

## The cause, confirmed

- At `0c288196`, `_pass` returns into `pass_parallel` as soon as `max_parallel` is above 1. The only `_release_trial` call is after that return (`seldon/commands/dispatch.py:2685`).
- `pass_parallel` at that commit starts main's whole run when nothing is running, and never a release trial.
- Two lanes opened at 04:43Z in the book (`b6a20c43`) and 05:12Z in factory (`be29dfac`). The last trials were at 00:54Z and 00:43Z.
- From 05:12Z to 16:29Z factory made 71 passes and the book 88. Neither log holds a release-trial line.
- The stores hold no `release_trial` from 01:00Z until the two run here (`read_store.py`).

## How the trials were run

`run.sh <project root>` starts `run_owed_trial.py` in the project, on the current release's own code, in the environment a
launchd job gets. It takes the project's `main_run.lock` and the machine's slot, reads the stop files, and calls
`_release_trial`, which calls `trial_if_due`. That is main's child without its first stage, the whole run. No link was moved by hand.

The records: `factory_trial.txt`, `book_trial.txt`. Each trial was for the 12:00Z time.

## Why the book failed

`test_f03_every_chapter_page_names_every_status_not_counted` reads every `docs/reports/chapter_[0-9]*.html`. CTAI-178 added three
review pages with such names today (`4db75daa`). They rate no point, so they do not carry the rating rule.

Control: the same file on the same commit (`21f0278b`) fails the same three tests under `0c288196` and under `13a4c86b`
(`book_control.txt`). The fault is the book's. CTAI-193 (`critical-thinking-ai:d16804a8`) is filed there.
SEL-308 (`12e3f6bd`) waits on it, and then runs the book's trial again.

## Later passes (`passes.txt`)

- **factory, 16:52:23Z**, the first after the move. Its lease names the files of `13a4c86b`. Two build sessions were running
  (`61cfbac2`, `3f63300e`) and it started main's run beside them.
- **factory, 16:59:39Z**: main's run is alive, so it is not started again. Two sessions still running.
- **Not seen: a pass that starts a release trial with two lanes open.** Factory is on the current release, so it owes none.
  `maybe_start` asks for the two together, and that call was reached. The first real case is the first stated time after `current` moves again.
- **critical-thinking-ai, 16:59:47Z**: still on `0c288196`, with no `main's run` line. It cannot start a trial by itself.

## Other registered projects

None has the gap and more than one lane. Three are pinned to releases without SEL-294, each at one lane, where the old code does start a trial. All three
are stopped by their own `DISPATCH_STOP`, so none is tried: hazbrief-mcp (`eb7cccf2`), ai-readiness-kg and aacps-ai-policy (`d64d559a`).
If one opened a second lane before it moved, it would get stuck the same way.

arnold (`f2ded638`) and icsp_notebook (`002b8e68`) hold the repair. seldon and squiddy follow `current`.
