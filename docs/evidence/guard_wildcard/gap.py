"""Each command is run by bash on a planted tree and put to the guard: does it reach, does the guard refuse?"""
import subprocess, tempfile
from pathlib import Path
from seldon.core import controls as C
t = Path(tempfile.mkdtemp()).resolve()
for d in ("vault/secrets", "vault/dir", "other"):
    (t / d).mkdir(parents=True)
(t / "vault/secrets/x").write_text("REACHED\n")
(t / "other/dlink").symlink_to(t / "vault/dir")
for c in ("cat d*/../secrets/x", "cat d*/../secr*/x", "cat dlink/../secr*/x", "cat dlink/../secrets/x"):
    out = subprocess.run(["bash", "-c", c], cwd=t / "other", capture_output=True, text=True).stdout.strip()
    hook = {"tool_name": "Bash", "tool_input": {"command": c}, "cwd": str(t / "other")}
    print(c, "|", out or "not reached", "|", "refused" if C.refusal(hook, [str(t / "vault/secrets")]) else "through")
