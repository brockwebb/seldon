# The release move of 2026-12-25 (SEL-305)

**Factory moved to seldon `13a4c86b` at 16:46Z, by its own trial. The book did not: its own main is red, with seldon old or new.**

**The book moved on 2026-12-26 at 01:22Z, to `7e888c79`, once its main was green (SEL-308, the last section).** What stands above that section is as it was on 2026-12-25.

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

## The book's second trial, 2026-12-26 (SEL-308)

**It passed, and the trial moved the link: `0c288196` to `7e888c79`, seldon's current release.** No link was moved by hand.

| Project | Trial (UTC) | Waited first | Tests | Outcome | Its release now |
|---|---|---|---|---|---|
| critical-thinking-ai | 01:08 to 01:22 | 63 min | 1,294 | pass | `7e888c79`, the current one |

- **CTAI-193 had repaired the three red tests.** The book's own whole run on main passed at 18:48Z on 2026-12-25 (1,302 tests).
- **The command was the same:** `run.sh`, started at 00:04:53Z for the 00:00Z time. Its output is `book_trial_2.txt`.
- **The 63 minutes were a queue.** One such run goes at a time on this machine. arnold's and factory's trials took the slot first.
- **It tried a newer release than it started under.** `current` moved from `44a0a223` to `7e888c79` during the wait, and `trial_if_due` reads it when it starts.

### Later passes (`passes_2.txt`)

- **critical-thinking-ai, 01:25:29Z**, the first after the move. Its lease names the files of `7e888c79`. It printed no `main's run` line.
- **critical-thinking-ai, 01:35:21Z**: the same release, and again no such line.
- **No line is right here.** A pass prints one only when something is due or alive. Asked after the two passes, neither a whole run nor a trial was due.
- Neither pass launched a task. Each stopped its launches because a sibling repository (seldon, then squiddy) was writing its own checkout.
- **Now seen, and not seen on 2026-12-25: a pass that starts a trial with two lanes set.** Factory's passes of 22:03:33Z and 00:04:03Z each started
  one (process 66176 is the second). So the book, now on the same code, can start its own.

### Factory and arnold did not move at the 00:00Z time

- **factory** stays on `13a4c86b`. One of its 4,539 tests failed under `44a0a223`, in `tests/test_factory_code_selection_coverage_map.py`: it allows 4
  test files that list `docs/`, and there are 5. FAC-637, FAC-647 and FAC-649 each reported it and did not fix it.
- **arnold** stays on `f2ded638`. `src/arnold-training-mcp/tests/test_set_duration.py` failed under `44a0a223`. The cause was not looked for.
- Both hold SEL-294, so both try again by themselves at the next stated time.
