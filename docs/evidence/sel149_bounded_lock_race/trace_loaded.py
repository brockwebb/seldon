"""trace_runs.py with BURNERS CPU-bound processes beside it (SEL-154 diagnosis)."""
import subprocess
import sys

BURNERS = 14
burners = [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range(BURNERS)]
try:
    subprocess.run([sys.executable, "/tmp/sel154/trace_runs.py", *sys.argv[1:]])
finally:
    for b in burners:
        b.kill()
