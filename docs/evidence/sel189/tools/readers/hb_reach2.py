"""Classify every hazbrief test function by the heavy fixture kinds it reaches (through
module helpers and helpers imported from other test modules), and sum JUnit seconds.

Kinds (direct markers, matched on a call's dotted name):
  store   : R.brief / R.replayed / replay_once.brief/replayed   (HB-223 run-shared replay)
  fresh   : cli.replay_brief / assemble / orchestrator.assemble / cli.main / build_scenario
  live    : web.BriefRun                                        (live page run; fresh assemble)
  chrome  : run_chrome / dump_live / _chrome / pdfium            (headless Chrome)
  subproc : subprocess.run/Popen/check_output
  ics201  : build_ics_201 assemble / tool call
  threat  : threat.build                                        (timeline compute)
  scichem : SC.derive / F.decode etc (re-derive held engine records)
"""
import ast, json, re, sys, collections
from pathlib import Path
ROOT = Path('/Users/brock/GitHub/hazbrief-mcp')
rows = json.load(open('/tmp/sel189/hb_rows.json'))
secs = collections.defaultdict(list)
for f, n, s, p in rows:
    secs[(f, re.sub(r'\[.*', '', n).split('@')[0])].append(s)

MARK = [
    ('live', re.compile(r'(^|\.)BriefRun$')),
    ('store_b', re.compile(r'^(R|replay_once)\.brief$')), ('store_r', re.compile(r'^(R|replay_once)\.replayed$')),
    ('fresh', re.compile(r'(^|\.)(replay_brief|assemble)$|^cli\.main$|^command\.main$')),
    ('chrome', re.compile(r'(^|\.)(run_chrome|dump_live|_chrome|_chrome_args)$|^pdfium\.')),
    ('subproc', re.compile(r'^subprocess\.(run|Popen|check_output|check_call)$')),
    ('threat', re.compile(r'^threat\.build$')),
    ('rederive', re.compile(r'^(SC|F|A|S)\.(derive|decode|outputs|tables)$|^mod\.migrate$')),
]

def dotted(fn):
    parts = []
    while isinstance(fn, ast.Attribute):
        parts.append(fn.attr); fn = fn.value
    if isinstance(fn, ast.Name):
        parts.append(fn.id)
    else:
        return None
    return '.'.join(reversed(parts))

mods = {}
for p in sorted(ROOT.glob('tests/*.py')):
    name = p.stem
    try:
        tree = ast.parse(p.read_text(encoding='utf-8'))
    except SyntaxError:
        continue
    funcs = {}; imports = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith('tests.'):
            for a in node.names:
                imports[a.asname or a.name] = (node.module.split('.', 1)[1], a.name)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            calls = set()
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call):
                    d = dotted(sub.func)
                    if d: calls.add(d)
            funcs[node.name] = calls
    mods[name] = (funcs, imports)

memo = {}
def kinds(mod, fn, stack=()):
    key = (mod, fn)
    if key in memo: return memo[key]
    if key in stack or mod not in mods: return set()
    funcs, imports = mods[mod]
    if fn not in funcs:
        if fn in imports:
            m2, f2 = imports[fn]
            return kinds(m2, f2, stack + (key,))
        return set()
    out = set()
    for c in funcs[fn]:
        for k, rx in MARK:
            if rx.search(c): out.add(k)
        base = c.split('.')[0] if '.' not in c else None
        if '.' not in c and (c in funcs or c in imports) and c != fn:
            out |= kinds(mod, c, stack + (key,))
    memo[key] = out
    return out

PRIO = ['live', 'chrome', 'fresh', 'subproc', 'threat', 'rederive', 'store_r', 'store_b']
tot = collections.Counter(); ntests = collections.Counter(); files = collections.defaultdict(set)
anyk = collections.Counter(); anyn = collections.Counter(); anyfiles = collections.defaultdict(set)
per_test = []
for mod, (funcs, _) in mods.items():
    if not mod.startswith('test_'): continue
    rel = f'tests/{mod}.py'
    for fn in funcs:
        if not fn.startswith('test_'): continue
        ks = kinds(mod, fn)
        v = secs.get((rel, fn), [])
        s = sum(v)
        prim = next((k for k in PRIO if k in ks), 'none')
        tot[prim] += s; ntests[prim] += len(v); files[prim].add(rel)
        for k in ks:
            anyk[k] += s; anyn[k] += len(v); anyfiles[k].add(rel)
        per_test.append((rel, fn, len(v), round(s, 1), sorted(ks), prim))
json.dump(per_test, open('/tmp/sel189/hb_reach2.json', 'w'), indent=0)
T = sum(r[2] for r in rows)
print('all test-seconds', round(T))
print('| primary kind | files | tests | seconds | share |')
for k in PRIO + ['none']:
    print(f'| {k} | {len(files[k])} | {ntests[k]} | {tot[k]:.0f} | {100*tot[k]/T:.1f}% |')
print('| reaches kind (any) | files | tests | seconds |')
for k in PRIO:
    print(f'| {k} | {len(anyfiles[k])} | {anyn[k]} | {anyk[k]:.0f} |')
# tests > 1 s by primary
big = collections.Counter(); bigs = collections.Counter()
for rel, fn, n, s, ks, prim in per_test:
    pass
unmatched = sum(1 for f, n, s, p in rows if (f, re.sub(r'\[.*', '', n).split('@')[0]) not in {(r[0], r[1]) for r in per_test})
print('junit rows not mapped to a top-level test function:', unmatched)
