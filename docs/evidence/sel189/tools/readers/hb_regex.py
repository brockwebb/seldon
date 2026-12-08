"""The heavy-fixture regexes for hazbrief test sources: counts on the working tree with
the newest scheduled gate's JUnit seconds, and file counts at earlier commits (git show)."""
import json, re, subprocess, collections, sys
from pathlib import Path
ROOT = Path('/Users/brock/GitHub/hazbrief-mcp')
REGEX = {
    'store_replay (HB-223 run-shared replayed brief)': r'from tests import replay_once|\breplay_once\.(?:brief|replayed)\(|\bR\.(?:brief|replayed)\(',
    'fresh_assembly (orchestrator.assemble / cli.replay_brief / cli.main)': r'\b(?:cli\.)?replay_brief\(|(?<![\w.])assemble\(|\borchestrator\.assemble\(|\bcli\.main\(',
    'live_page_run (web.BriefRun)': r'\bBriefRun\(',
    'chrome (headless Chrome)': r'\brun_chrome\(|\bdump_live\(|from tests\.one_chrome import|xdist_group\(\s*["\']chrome["\']',
    'server_or_port (TestClient / bound socket)': r'\bTestClient\(|xdist_group\(\s*["\']server_or_port["\']|\bsocket\.socket\(',
    'subprocess': r'\bsubprocess\.(?:run|Popen|check_output|check_call)\(',
    'kill_resume (SIGKILL)': r'\bSIGKILL\b|\bos\.kill(?:pg)?\(',
    'threat_compute (threat.build)': r'\bthreat\.build\(',
    'engine_rederive (scichem.derive on held records)': r'\b(?:SC|scichem)\.derive\(',
    'ics201_tool_assembly': r'\bbuild_ics_201\b',
    'committed_brief_parametrize (29 briefs)': r'parametrize\(\s*["\']sid["\']\s*,\s*(?:_ids\(\)|BRIEFS|IDS|R\.committed_ids\(\))',
    'git_history_read': r'["\']git["\']\s*,\s*["\'](?:log|show|diff|rev-list|ls-tree|cat-file)["\']',
    'scratch_git_repo': r'["\']git["\']\s*,\s*["\']init["\']',
}
rows = json.load(open('/tmp/sel189/hb_rows.json'))
sec = collections.Counter(); n = collections.Counter()
for f, name, s, p in rows:
    sec[f] += s; n[f] += 1
T = sum(sec.values())
files = sorted(ROOT.glob('tests/test_*.py'))
print('| kind | regex | files | tests | test-seconds | share of 14,351 s |')
print('|---|---|---:|---:|---:|---:|')
for k, rx in REGEX.items():
    hit = [str(p.relative_to(ROOT)) for p in files if re.search(rx, p.read_text(encoding='utf-8'))]
    s = sum(sec[h] for h in hit); t = sum(n[h] for h in hit)
    print(f'| {k} | `{rx}` | {len(hit)} | {t} | {s:.0f} | {100*s/T:.1f}% |')
# history: file counts at a few commits
def git(*a):
    return subprocess.run(['git', '-C', str(ROOT), *a], capture_output=True, text=True, check=True).stdout
pts = []
for since in ('2026-12-04', '2026-11-20', '2026-11-01', '2026-10-01'):
    sha = git('rev-list', '-1', f'--before={since}', 'HEAD').strip()
    if sha: pts.append((since, sha))
print('\n| kind | ' + ' | '.join(f'{d} ({s[:8]})' for d, s in pts) + ' |')
print('|---|' + '---:|' * len(pts))
srcs = {}
for d, sha in pts:
    names = [x for x in git('ls-tree', '-r', '--name-only', sha, 'tests/').split() if re.match(r'tests/test_[^/]*\.py$', x)]
    srcs[sha] = {nm: git('show', f'{sha}:{nm}') for nm in names}
for k, rx in REGEX.items():
    cells = [str(sum(1 for t in srcs[sha].values() if re.search(rx, t))) + f'/{len(srcs[sha])}' for d, sha in pts]
    print(f'| {k} | ' + ' | '.join(cells) + ' |')
