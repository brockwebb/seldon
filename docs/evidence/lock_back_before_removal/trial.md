# Trial: the lock held by three finishes, before and after (SEL-313, step 4)

A scratch project with two lanes, real passes and supervisors, a stub session, and a `git worktree remove` that takes at least
20 s. `trial.py`, the same script on both sides; outputs in `before.txt` and `after.txt`. The machine's load was 301 and 299.

| | Before | Predicted | After |
|---|---|---|---|
| Lock held, each finish | 35.2, 38.4, 44.7 s | at least 20 s less | 13.6, 15.5, 17.0 s |
| Lock held, median | 38.4 s | 18.4 s or less | 15.5 s |
| Finish record to release | 30.1, 32.7, 36.1 s | at least 20 s less | 7.1, 8.2, 8.5 s |
| Tree removed | 6 to 9 s before the release | after the release | 25 to 26 s after the release |

The hold is shorter by 22.9 s at the median, more than the 20 s the stand-in took. The hypothesis is not refuted. Three finishes a
side show the order and the size of the stand-in, not what a loaded day will give: that is read from factory's lock journal.
