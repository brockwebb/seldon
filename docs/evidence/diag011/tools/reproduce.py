"""DIAG-011, read-only on every repository: the mechanism of `api_key_present`, reproduced in a scratch directory.

Usage: python docs/evidence/diag011/tools/reproduce.py <a seldon.yaml with a dispatch block> <scratch directory>

The scratch directory must not exist; it is made, used and removed. Nothing else is written. The key planted is the
literal text PLANTED below, which is no key.

What it shows, in the order a scheduled pass meets it:
1. the wrapper's environment: `ANTHROPIC_API_KEY` unset (scripts/jobs/seldon_dispatch.sh line 24 unsets it);
2. `seldon.config.load_project_config` loads the project's `.env` into the process (seldon/config.py line 56);
3. `seldon.core.dispatch.api_key_present` then names the variable, so the pass refuses (commands/dispatch.py line 1268);
4. `seldon.core.dispatch.dispatch_state`, the reader behind `seldon go`'s `dispatch: on|off` line, answers `on` for
   the same directory, with the launchd job stubbed as loaded.

Exit 0 when all four hold (the fault is reproduced), 1 when any does not (the cause is gone or the script is wrong).

With `--fixed` as a third argument the verdict is turned round, for a fix's own check: exit 0 only when steps 1 to 3
still hold (the pass still refuses, as DD-007 requires) AND the reader answers `off` with the variable's name in its
reason; exit 1 otherwise. A reader that is off for some other reason (a stop file, say) is exit 1: it proves nothing
about the key. Exit 2 is this script refusing to run. So neither direction can pass by crashing.
"""
import os
import shutil
import sys
from pathlib import Path

PLANTED = "planted-not-a-key"
VARIABLE = "ANTHROPIC_API_KEY"


def main(config_source: str, scratch: str, fixed: bool = False) -> int:
    from seldon import config as C
    from seldon.core import dispatch as D

    scratch_dir = Path(scratch)
    if scratch_dir.exists():
        print(f"refusing: {scratch_dir} exists", file=sys.stderr)
        return 2
    scratch_dir.mkdir(parents=True)
    try:
        shutil.copyfile(config_source, scratch_dir / "seldon.yaml")
        (scratch_dir / ".env").write_text(f"{VARIABLE}={PLANTED}\n", encoding="utf-8")
        os.environ.pop(VARIABLE, None)                      # 1. what the wrapper's `unset` leaves
        before = D.api_key_present()
        config = C.load_project_config(scratch_dir)         # 2. the CLI's own load of the project's `.env`
        after = D.api_key_present()                         # 3. the DD-007 check as the pass makes it
        state = D.dispatch_state(scratch_dir, config, loaded=lambda label: True)   # 4. what `seldon go` prints
        enabled = bool((config.get("dispatch") or {}).get("enabled"))
        print(f"1. before the config is loaded, api_key_present() = {before!r}")
        print(f"2. load_project_config read {scratch_dir / '.env'}")
        print(f"3. after it, api_key_present() = {after!r}  (the pass refuses)")
        print(f"4. dispatch_state = {state}  (dispatch.enabled in the copied config: {enabled})")
        refuses = before is None and after == VARIABLE
        if fixed:
            said = refuses and state["on"] is False and VARIABLE in str(state.get("why"))
            print("FIXED: the pass still refuses and the reader says off, naming the variable" if said
                  else "NOT FIXED: the reader does not say off for the key")
            return 0 if said else 1
        reproduced = refuses and state["on"] is True
        print("REPRODUCED: the reader says on while every pass would refuse" if reproduced else "NOT REPRODUCED")
        return 0 if reproduced else 1
    finally:
        os.environ.pop(VARIABLE, None)
        shutil.rmtree(scratch_dir)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or (len(sys.argv) == 4 and sys.argv[3] != "--fixed"):
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2], fixed=len(sys.argv) == 4))
