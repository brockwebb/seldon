#!/bin/sh
# SEL-353 step 1: does BASH_DEFAULT_TIMEOUT_MS stop a shell call on this CLI? Two paid calls on the cheapest model.
# The same 20-second command, once with a limit of 5 s and once with the setting absent. try_setting.sh <claude> <out dir>
CLI=$1; OUT=$2; mkdir -p "$OUT"; cd "$OUT" || exit 1
P='Run this exact shell command once with the Bash tool, giving only the command and no timeout of your own, then reply with its output or its error text and stop: python3 -c "import time; time.sleep(20); print(\"slept\")"'
run() { "$CLI" -p "$P" --model claude-haiku-5-5 --output-format stream-json --verbose --tools Bash \
  --permission-mode bypassPermissions --no-session-persistence --setting-sources "" --strict-mcp-config \
  --mcp-config '{"mcpServers":{}}' --max-turns 3 </dev/null; echo "EXIT=$?"; }
export CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1
[ -s with.log ] || BASH_DEFAULT_TIMEOUT_MS=5000 run > with.log 2>&1
[ -s without.log ] || { unset BASH_DEFAULT_TIMEOUT_MS; run > without.log 2>&1; }
"$CLI" --version
grep -hE '"tool_use"|"tool_result"|"type":"result"|EXIT' with.log without.log | cut -c1-900
