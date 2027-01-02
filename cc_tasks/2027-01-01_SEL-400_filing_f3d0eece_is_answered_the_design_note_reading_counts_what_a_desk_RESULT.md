# RESULT: SEL-400, the design-note reading counts only the tasks a session filed itself

- **The notice now counts the tasks the session filed itself.** It leaves out filings, and tasks created by the code actors a project names in
  `handoff.code_actors`. It says so in its own words.
- **The filing's case reads 24 before and 0 after.** 23 were the tick's and 1 was a filing.
- **Over the 14 days before, no task a Desktop session filed is left out, except filings.** For example, the long window to 2026-12-29 falls from
  54 to 5, and the one to 2026-12-24 13:01 UTC from 49 to 13. All windows are in `docs/evidence/sel400/replay.md`.
- **Factory must add one line before the tick is left out.** See "For factory".

Recall used: seldon:AD-030-R9, seldon:AD-030-R11, seldon:LESSON-003

**Addenda to the task:** none. **Parts:** A done. **Date:** 2027-01-01.

## What was done

1. **The setting.** `handoff.code_actors` is a list, empty by default. No project's actor is named in seldon's code. A value that is not a list of
   non-empty names is refused, and so are `desktop` and `human`. Each message names the key.
2. **Filings.** The kind is read with seldon's own reader from the task's file. A task whose file is missing or is not text is counted.
3. **One reading, two uses.** `seldon go` and `seldon handoff` both use the new count. Registration does not read the list; a test holds that.
4. **A bad list.** `seldon handoff` refuses it. `seldon go` still opens, counts every actor but `cc`, and its notice says why.
5. **AD-030-R11** is amended, with the new statement. `seldon decision check` says `register: clean`.

## Tests

- **Failing first.** With empty stand-ins for the new functions, 14 of the 21 new tests failed on what they check. The other 7 hold behaviour that
  was already right. With the change all 21 pass.
- **Both acceptance checks pass:** 55 tests, and the replay page exists.
- **Files near the change:** `test_governed.py`, `test_go.py` and `test_session_identity.py` pass (257 tests), and so do the
  12 of `test_cadence_pass.py`, run in three groups because they take about seven minutes together on the loaded machine.
- The whole suite was not run; the merge gate selects.

## Was a Desktop decision left out?

I judge not, with one near case. Arnold's filing `18aaab71` records, in its section 4, what the operator had decided about his health app. It is
left out because it is a filing. The task that acted on it, `b7085fce` (FAC-734), is still counted. If factory wants such a filing to owe a note,
the kind header cannot tell the two apart, and that would be a new rule.

## Prediction

- **Predicted:** once factory runs the release and has the line, the notice names no task created by `coordinator-tick` and no filing.
- **Where to read it:** the notice under the latest handoff in `seldon go --brief` on factory, or `docs/evidence/sel400/replay.py` with a later
  `--last`.
- **Refuted by:** one id in the notice that the tick created or that is a filing; or a session that filed its own task, wrote no note, and got
  no notice.

## For factory

**Edit needed:** in factory's `seldon.yaml`, under the existing `handoff:` block, add this line:

```yaml
  code_actors: [coordinator-tick]
```

The line does nothing until factory runs the release that holds this change.

- **The release:** the first one cut from a seldon main that holds the commit `fix(SEL-400): the design-note reading leaves out filings and a
  project's own code actors`. It does not exist yet, so it has no id to give. Factory's link today points at `a5ee7803`, which does not hold it.
  The merge may change the commit's id; find it with `git -C ~/GitHub/seldon log main --grep "fix(SEL-400)" --format=%H`.
- The filings are left out from that release on, without the line. The tick's tasks are left out only with it.

**Outside Touches:** this RESULT.

**AI use:** a Claude session wrote this. No person has reviewed it.
