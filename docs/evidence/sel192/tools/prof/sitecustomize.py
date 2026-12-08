"""SEL-192 Part A instrument (extends SEL-183's sitecustomize): in every Python process that loads it, record WHO
asked each git question. `subprocess.Popen` is wrapped; when the program is git, the child's pid (which is the git
shim's pid, so the two logs join on it) is written with the calling seldon frames and whether the call was made
inside a dispatch pass (`_pass` / `dispatch_once` on the stack). Inert without $SEL192_CALLER_LOG. Not part of
seldon; it lives on PYTHONPATH only for the instrumented runs."""
import os

_log = os.environ.get("SEL192_CALLER_LOG")
if _log:
    import json
    import subprocess
    import sys

    _orig_init = subprocess.Popen.__init__
    _PASS = {"_pass", "dispatch_once"}

    def _frames():
        out, in_pass, test = [], False, None
        f = sys._getframe(2)
        while f is not None:
            co = f.f_code
            fn = co.co_filename
            # `/sel192/tools/`, not `/sel192/`: the branch run's archive copy lived under /tmp/sel192/ and the
            # wider filter dropped every frame of it (recorded in before_after.md).
            if "/seldon/" in fn and "/tests/" not in fn and "/sel192/tools/" not in fn:
                if len(out) < 14:
                    out.append(f"{fn.rsplit('/seldon/', 1)[1]}:{co.co_name}:{f.f_lineno}")
                if co.co_name in _PASS:
                    in_pass = True
            elif "/tests/" in fn and test is None and co.co_name.startswith("test_"):
                test = co.co_name
            f = f.f_back
        return out, in_pass, test

    def _init(self, args, *a, **k):
        _orig_init(self, args, *a, **k)
        try:
            argv = [args] if isinstance(args, (str, bytes)) else list(args)
            prog = os.path.basename(str(argv[0])) if argv else ""
        except TypeError:  # an argv the instrument cannot read is skipped, the call itself already ran
            return
        if prog != "git":
            return
        frames, in_pass, test = _frames()
        rec = {"kind": "caller", "pid": self.pid, "parent": os.getpid(), "frames": frames, "in_pass": in_pass,
               "test_frame": test, "py_argv0": (sys.argv[1:3] if len(sys.argv) > 1 else sys.argv)}
        with open(_log, "a") as fh:
            fh.write(json.dumps(rec) + "\n")

    subprocess.Popen.__init__ = _init
