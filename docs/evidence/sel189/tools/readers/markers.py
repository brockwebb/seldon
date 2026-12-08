import re, json, collections, xml.etree.ElementTree as ET
from pathlib import Path
T = Path('/Users/brock/GitHub/squiddy/tests')
M = {
 'git_repo':      r'''["']git["']\s*,|\bgit init\b|["']clone["']|_git\(|\bgit_repo\b''',
 'subprocess':    r'''subprocess\.(?:run|Popen|check_output|check_call|call)\b|os\.fork\(|multiprocessing''',
 'python_m_cli':  r'''sys\.executable\s*,\s*["']-m["']|["']-m["']\s*,\s*["']squiddy|["']squiddy["']\s*,\s*["'](?:init|extract|kit|factory|serve|admit)''',
 'click_runner':  r'''CliRunner|\.invoke\(\s*cli''',
 'neo4j':         r'''\bneo4j\b|bolt://|GraphDatabase''',
 'graph_fixture': r'''\bfixture_graph\b|\bfixture_registry\b''',
 'graph_build':   r'''write_graph|render_config|gen-pydantic|gen_pydantic|linkml|init_graph|from squiddy import init\b|scaffold''',
 'pipeline_run':  r'''run_dag|make_dag|extract_all|factory\.run\b|factory\.main|daemon\.run|cut_release|release\.cut|\bwrite\.write\b|run_factory''',
 'real_tree':     r'''(?:ROOT|REPO|REPO_ROOT|KIT)\s*/\s*["'](?:graphs|docs|kit|cc_tasks|logs)["']''',
 'encoder_model': r'''SentenceTransformer|sentence_transformers|\bencoder\b|\btorch\b''',
 'network':       r'''\bsocket\b|urlopen|requests\.(?:get|post|Session)|httpx|closed network|egress''',
 'sleep_timeout': r'''time\.sleep\(|\bsleep\(|timeout\s*=\s*\d''',
 'kill_signal':   r'''SIGKILL|os\.kill\(|killpg|signal\.SIG''',
 'nested_pytest': r'''["']pytest["']\s*[,\]]|pytest\.main\(|record_pass\(|["']record-pass["']|-m["']\s*,\s*["']pytest''',
}
CM = {k: re.compile(v) for k, v in M.items()}
files = sorted(p for p in T.rglob('test_*.py') if '__pycache__' not in p.parts)
rows = []
for p in files:
    s = p.read_text(encoding='utf-8', errors='replace')
    nt = len(re.findall(r'^\s*(?:async\s+)?def test_', s, re.M))
    hits = {k: len(c.findall(s)) for k, c in CM.items()}
    rows.append((str(p.relative_to(T.parent)), nt, len(s.splitlines()), hits))
print('files', len(rows), 'tests', sum(r[1] for r in rows))
tab = []
for k in M:
    fs = [r for r in rows if r[3][k]]
    tab.append((k, len(fs), sum(r[1] for r in fs)))
    print(f'{k:15s} files={len(fs):4d} tests={sum(r[1] for r in fs):5d}')
j = collections.defaultdict(lambda: [0, 0.0])
for tc in ET.parse('/Users/brock/.cache/squiddy/sq141/full_plain/junit.xml').iter('testcase'):
    f = 'tests/' + tc.get('classname').split('tests.', 1)[1].replace('.', '/') + '.py'
    j[f][0] += 1
    j[f][1] += float(tc.get('time') or 0)
heavy = ['subprocess', 'python_m_cli', 'git_repo', 'graph_build', 'pipeline_run', 'nested_pytest',
         'encoder_model', 'network', 'kill_signal', 'sleep_timeout', 'neo4j']
def score(r): return sum(1 for k in heavy if r[3][k])
ranked = sorted(rows, key=lambda r: (-score(r), -sum(r[3][k] for k in heavy)))
for r in ranked[:40]:
    js = j.get(r[0])
    print(r[0], r[1], score(r), {k: v for k, v in r[3].items() if v}, js)
# any heavy-kind count
anyh = [r for r in rows if score(r)]
print('any heavy marker files', len(anyh), 'tests', sum(r[1] for r in anyh))
json.dump({'markers': M, 'table': tab, 'rows': rows, 'junit': dict(j), 'ranked': [r[0] for r in ranked]},
          open('/tmp/sel189/markers.json', 'w'))
