# SEL-147 Part A step 1: reproduction on SEL-136's tip

**Date:** 2026-12-05. **Tree:** a scratch worktree `/tmp/sel147-repro`, detached at `9832641b` (the tip of
`worktree-abundant-churning-wozniak`, SEL-136), removed afterwards (`git worktree remove --force`). Python 3.12.4.
Driver: a /tmp script that ran each command exactly as `gate_plan.run` runs a step (`/bin/sh -c <cmd>`, cwd at the
tree, the session's environment, new session). The session's environment has no `PYTHONPATH`.

## The two runs

Files: `tests/test_dispatch_serial_transcript.py tests/test_sel114_supervisor_lost.py`.

| PYTHONPATH form | command (cwd `/tmp/sel147-repro`) | outcome |
|---|---|---|
| relative (the gate's) | `python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}" python -m pytest -q -p no:cacheprovider <files>` | **red**: `8 failed in 145.47s`, EXIT=1 (`repro_relative.txt`) |
| absolute | `python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH="/tmp/sel147-repro${PYTHONPATH:+:$PYTHONPATH}" python -m pytest -q -p no:cacheprovider <files>` | **green**: `8 passed in 214.74s`, EXIT=0 (`repro_absolute.txt`) |

As expected; the task's stop branch (relative run green) did not apply.

## The refusal named

pytest truncates the transcript diff, so the serial transcript was re-recorded in the scratch tree under the relative
form (`SELDON_RECORD_SERIAL_TRANSCRIPT=1 ... env PYTHONPATH="." python -m pytest ... [no_key]`, EXIT 0) and diffed
against the committed fixture: `repro_relative_transcript.diff`, 94 lines changed (19+, 75-), the same 94-line diff
SEL-136's RESULT "Finding" names, and it carries

```
refused: limit_control_failed: a limit the launch line sets let its planted request through (network {"tool_name": "ReadMcpResourceTool", "tool_input": {"server": "planted", "uri": "planted://resource"}}: went through)
```

i.e. the `none_mcp_resource` plant answered by main's gate, which does not know the MCP resource tools.

## Which seldon a subprocess elsewhere imports

From `/tmp` (not the tree), with the scratch tree's seldon on PYTHONPATH in each form:

```
PYTHONPATH="."                 python -P -c "import seldon; print(seldon.__file__)"  -> /Users/brock/GitHub/seldon/seldon/__init__.py   (the primary, main)
PYTHONPATH="/tmp/sel147-repro" python -P -c "import seldon; print(seldon.__file__)"  -> /tmp/sel147-repro/seldon/__init__.py
```

## The Python documentation, verified (the task's "Outside" prior art)

- `python --help` (3.12.4): `-P : don't prepend a potentially unsafe path to sys.path; also PYTHONSAFEPATH`. So
  `python -P -m seldon` gets no cwd entry; only PYTHONPATH and site-packages can supply `seldon`. Verified.
- `python --help-env`: `PYTHONPATH : ':'-separated list of directories prefixed to the default module search path.`
  The relative-entry behaviour is CPython's `site.removeduppaths` (read from the 3.12.4 source): "Remove duplicate
  entries from sys.path along with making them absolute", by `os.path.abspath`, i.e. against the current directory of
  the process that starts. A relative entry therefore names a different directory in a subprocess started elsewhere.
  Verified, by source and by the two imports above.

## A second cause found while building the fix

The test of step 2 run through the real runner (`gate_plan.run`) was still red after `seldon.yaml` named the tree
absolutely: inside the gate's pytest, `PYTHONPATH` held only the runner's original value. The gate's per-test recorder
(`seldon/core/gate_recorder_plugin.py`, SEL-094) restored `PYTHONPATH` at configure to the value the runner had saved
before adding its own scratch directory, which also removed every entry the gate command itself had added. So since
SEL-094 (2026-12-02) no gate test's subprocess had the tree on PYTHONPATH in any form; on main a fresh dispatcher has
no PYTHONPATH, so they imported the installed (primary) seldon. The recorder now drops only its own entry.
