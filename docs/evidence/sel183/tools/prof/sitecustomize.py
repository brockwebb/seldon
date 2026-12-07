"""SEL-183 profile instrument: every Python process that loads this logs its start and end (wall clock) to
$SEL183_PROC_LOG. Inert without the variable. Not part of seldon; lives under /tmp only."""
import os

_log = os.environ.get("SEL183_PROC_LOG")
if _log:
    import atexit
    import json
    import sys
    import time

    _t0 = time.time()
    _argv = list(sys.argv) if hasattr(sys, "argv") else []

    def _done():
        try:
            argv = list(sys.argv)
        except Exception:  # noqa: BLE001 - instrument; argv unavailable at shutdown is recorded as empty
            argv = _argv
        rec = {"kind": "python", "pid": os.getpid(), "ppid": os.getppid(), "t0": _t0, "t1": time.time(),
               "argv": [str(a)[:200] for a in argv[:8]]}
        with open(_log, "a") as f:
            f.write(json.dumps(rec) + "\n")

    atexit.register(_done)
