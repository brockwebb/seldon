"""SEL-248 replay, read-only on icsp_notebook: its state as OODA-409 read it at 2026-12-13T19:38:15Z, rebuilt in a
scratch directory, and `dispatch_state` read over it.

Usage: PYTHONPATH=<a seldon tree> python icsp_copy.py <icsp_notebook's seldon.yaml> <scratch directory>

The scratch directory must not exist; it is made, used and removed. Four cases, each printed with its answer:
  a. key line in `.env` + the streak record (`dispatcher:api_key_present`, passes 5, notified, first seen 19:14:29Z)
  b. the streak record only (the line removed, the next pass not yet run to clear the streak)
  c. the key line only (before the first pass: what `seldon go` said after 19:09:30Z)
  d. the key in this process's environment only, nothing in `.env`, no streak
The planted text is no key. Exit 0 when a, b and c are `off` naming what the task asks and d is `on`, and the planted
text is in no answer; 1 otherwise; 2 on a usage error.
"""
import json
import os
import shutil
import sys
from pathlib import Path

PLANTED = "planted-sel248-not-a-key"
VARIABLE = "ANTHROPIC_API_KEY"
STREAK = {"dispatcher:api_key_present": {"criterion": "api_key_present", "passes": 5, "notified": True,
                                         "first_seen": "2026-12-13T19:14:29Z",
                                         "notified_at": "2026-12-13T19:14:29Z", "identity": VARIABLE}}


def main(config_source: str, scratch: str) -> int:
    from seldon.core import dispatch as D
    root = Path(scratch)
    if root.exists():
        print(f"refusing: {root} exists", file=sys.stderr)
        return 2
    ok = True
    try:
        for case, env_line, streak, environ in (("a", True, True, False), ("b", False, True, False),
                                                ("c", True, False, False), ("d", False, False, True)):
            p = root / case
            p.mkdir(parents=True)
            shutil.copyfile(config_source, p / "seldon.yaml")
            if env_line:
                (p / ".env").write_text(f"{VARIABLE}={PLANTED}\n", encoding="utf-8")
            cfg = D.load_dispatch_config(p)
            if streak:
                path = D.stuck_state_path(p, cfg)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(STREAK), encoding="utf-8")
            if environ:
                os.environ[VARIABLE] = PLANTED
            try:
                st = D.dispatch_state(p, loaded=lambda label: True)
            finally:
                os.environ.pop(VARIABLE, None)
            text = json.dumps(st)
            print(f"{case}. {st}")
            ok = ok and PLANTED not in text
            if case == "d":
                ok = ok and st["on"] is True
                continue
            ok = ok and st["on"] is False and VARIABLE in st["why"] and D.api_key_remedy(VARIABLE) in st["why"]
            if streak:
                ok = ok and all(s in st["why"] for s in ("dispatcher:api_key_present", "5 refused pass(es)",
                                                         "2026-12-13T19:14:29Z"))
            if env_line:
                ok = ok and str(p / ".env") in st["why"]
        print("AS PREDICTED" if ok else "NOT AS PREDICTED")
        return 0 if ok else 1
    finally:
        os.environ.pop(VARIABLE, None)
        shutil.rmtree(root, ignore_errors=False) if root.exists() else None


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
