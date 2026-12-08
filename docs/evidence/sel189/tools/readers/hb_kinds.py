"""Count heavy-fixture kinds across hazbrief tests/ and their JUnit seconds."""
import json, re, sys, collections
from pathlib import Path
ROOT = Path('/Users/brock/GitHub/hazbrief-mcp')
rows = json.load(open('/tmp/sel189/hb_rows.json'))
sec = collections.defaultdict(float); n = collections.Counter()
for f, name, s, p in rows:
    sec[f] += s; n[f] += 1
KINDS = {
    'replay_store (served committed brief)': r'replay_once\.(?:brief|replayed)\(',
    'fresh_brief_assembly': r'\b(?:cli\.replay_brief|orchestrator\.assemble|replay_brief)\(|(?<![\w.])assemble\(',
    'live_page_run (web.BriefRun)': r'\bBriefRun\(|web\.BriefRun|_late_start\(|\b_start\(',
    'committed_brief_parametrize': r'committed_ids\(\)|COMMITTED\b|docs/briefs|"docs",\s*"briefs"',
    'chrome': r'one_chrome|headless|--headless|chrome\b|Chrome\(',
    'http_server_or_port': r'TestClient\(|uvicorn|\.bind\(\(|http\.server|ThreadingHTTPServer|socket\.socket\(',
    'subprocess': r'subprocess\.(?:run|Popen|check_output|check_call)\(|sys\.executable',
    'kill_resume': r'SIGKILL|os\.kill\(|os\.killpg\(',
    'ics201_assembly': r'build_ics_201\.assemble\(|from hazbrief\.tools\.build_ics_201 import',
    'rederive_held_evidence': r're_?derive|rederive|docs/evidence/hb\d+',
    'git_history_read': r'"git",\s*"(?:log|show|diff|rev-list|ls-files)"|git log',
    'scratch_git_repo': r'"git",\s*"init"|git init',
    'pytest_collect_subrun': r'--collect-only|"pytest",\s*"--co"|pytest\.main\(',
}
files = sorted(ROOT.glob('tests/**/test_*.py'))
out = {}
for p in files:
    rel = str(p.relative_to(ROOT))
    text = p.read_text(encoding='utf-8', errors='replace')
    hits = {k: len(re.findall(rx, text)) for k, rx in KINDS.items()}
    out[rel] = {'tests': n[rel], 'seconds': round(sec[rel], 2), 'hits': hits}
json.dump(out, open('/tmp/sel189/hb_kinds.json', 'w'), indent=1)
tot = sum(sec.values())
print(f"files={len(files)} total_s={tot:.0f}")
print("| kind | files | tests | seconds | share |")
for k in KINDS:
    fs = [f for f, v in out.items() if v['hits'][k]]
    s = sum(out[f]['seconds'] for f in fs); t = sum(out[f]['tests'] for f in fs)
    print(f"| {k} | {len(fs)} | {t} | {s:.0f} | {100*s/tot:.1f}% |")
top = sorted(out, key=lambda f: -out[f]['seconds'])[:20]
for f in top:
    print(f, out[f]['seconds'], {k[:14]: v for k, v in out[f]['hits'].items() if v})
