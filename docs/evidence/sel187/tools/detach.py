"""Start a command in its own session (so the calling shell's end does not kill it), output to a log file.

Usage: python detach.py <log file> <command> [args...]
"""
import subprocess
import sys

subprocess.Popen(sys.argv[2:], stdout=open(sys.argv[1], "w"), stderr=subprocess.STDOUT, start_new_session=True)
print("started:", " ".join(sys.argv[2:]), flush=True)
