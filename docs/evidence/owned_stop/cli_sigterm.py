"""What the Claude CLI does to its own Bash call when it gets SIGTERM (SEL-364 Part B step 2).

A stand-in for the model's API on this machine answers the CLI with two Bash calls, so nothing is spent and nothing
leaves the machine.  The first call starts two runs and returns: one with `&`, one by the start line sessions are told
to use (`setsid`).  The second starts the same two and a plain child it waits for.  Then the CLI's group gets SIGTERM,
as `_reap_group` sends it.  Every pid is written by the run itself; survivors are stopped here by that pid.
Usage: PYTHONPATH=<seldon> python cli_sigterm.py
"""
import http.server, json, os, signal, subprocess, sys, tempfile, threading, time
from pathlib import Path
from seldon.core.controls import START_LINE

TMP = Path(tempfile.mkdtemp(prefix="sel364_cli_"))
SLEEP = f"{sys.executable} -c 'import os,sys,time; open(sys.argv[1],\"w\").write(str(os.getpid())); time.sleep(120)'"


def call(which, *more):
    return "\n".join((f"{START_LINE} {SLEEP} '{TMP}/{which}, setsid' > /dev/null 2>&1 &",
                      f"{SLEEP} '{TMP}/{which}, background' > /dev/null 2>&1 &", *more))


FIRST = call("earlier call", "sleep 1")
SECOND = call("running call", f"{SLEEP} '{TMP}/running call, foreground'")


def sse(events):
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()


class Stub(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_HEAD(self):
        self.send_response(200); self.end_headers()

    do_GET = do_HEAD

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or b"{}")
        tools = [t.get("name") for t in body.get("tools") or []]
        if "Bash" in tools:
            COMMAND = SECOND if "tool_result" in json.dumps(body.get("messages")) else FIRST
            block = {"type": "tool_use", "id": "toolu_stub", "name": "Bash", "input": {}}
            delta = {"type": "input_json_delta", "partial_json": json.dumps({"command": COMMAND, "description": "x"})}
            stop = "tool_use"
        else:
            block, delta, stop = {"type": "text", "text": ""}, {"type": "text_delta", "text": "ok"}, "end_turn"
        out = sse([
            {"type": "message_start", "message": {"id": "msg_stub", "type": "message", "role": "assistant",
             "model": body.get("model"), "content": [], "stop_reason": None, "stop_sequence": None,
             "usage": {"input_tokens": 1, "output_tokens": 1}}},
            {"type": "content_block_start", "index": 0, "content_block": block},
            {"type": "content_block_delta", "index": 0, "delta": delta},
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None},
             "usage": {"output_tokens": 1}},
            {"type": "message_stop"}])
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("content-length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


def field(pid, f):
    return subprocess.run(["ps", "-o", f + "=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()


def alive(pid):
    s = field(pid, "stat")
    return bool(s) and not s.startswith("Z")


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stub)
threading.Thread(target=server.serve_forever, daemon=True).start()
(TMP / "cwd").mkdir()
# Only what the CLI needs: none of this session's own settings, hooks, sign-in or session id reaches it.
env = {k: os.environ[k] for k in ("PATH", "HOME", "USER", "SHELL", "LANG") if k in os.environ}
env.update(ANTHROPIC_BASE_URL=f"http://127.0.0.1:{server.server_port}", ANTHROPIC_API_KEY="stub", TMPDIR=str(TMP),
           CLAUDE_CONFIG_DIR=str(TMP / "config"), CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
log = open(TMP / "cli.log", "w")
cli = subprocess.Popen(["claude", "-p", "go", "--dangerously-skip-permissions", "--output-format", "stream-json", "--verbose"],
                       cwd=TMP / "cwd", env=env, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
names = ("earlier call, setsid", "earlier call, background", "running call, setsid", "running call, background",
         "running call, foreground")
deadline = time.time() + 60
while time.time() < deadline and cli.poll() is None and not all(
        (TMP / n).exists() and (TMP / n).read_text() for n in names):
    time.sleep(0.1)
pids = {n: int((TMP / n).read_text()) for n in names if (TMP / n).exists() and (TMP / n).read_text()}
try:
    if len(pids) < 5:
        sys.exit(f"the CLI did not start the five runs (exit {cli.poll()}); its log:\n{(TMP / 'cli.log').read_text()[-2000:]}")
    print(subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip())
    groups = {n: field(p, "pgid") for n, p in pids.items()}
    parents = {n: "1 (its shell has ended)" if field(p, "ppid") == "1" else "alive" for n, p in pids.items()}
    print(f"CLI pid {cli.pid}, group {field(cli.pid, 'pgid')}")
    os.killpg(cli.pid, signal.SIGTERM)
    t = time.time()
    code = cli.wait(timeout=60)
    print(f"SIGTERM to the CLI's group: exit {code} after {time.time() - t:.1f} s")
    time.sleep(2)
    for n, p in pids.items():
        print(f"  {n:25} group {'the CLI`s' if groups[n] == str(cli.pid) else 'its own' if groups[n] == str(p) else 'the shell`s'}, parent {parents[n]}"
              f" | {'STILL RUNS' if alive(p) else 'gone'}")
finally:
    if cli.poll() is None:
        cli.kill(); cli.wait()
    for p in pids.values():
        if alive(p):
            os.kill(p, signal.SIGKILL)
    time.sleep(0.3)
    print("left by this script after its own cleanup:", sum(alive(p) for p in pids.values()))
