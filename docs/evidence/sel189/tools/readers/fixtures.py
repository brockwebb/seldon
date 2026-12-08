"""Count heavy-fixture kinds across the book's tests by regex over source text (SEL-189 Job 2)."""
import json, os, re, sys
W='/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/'
B='/Users/brock/GitHub/critical-thinking-ai/'
d=json.load(open(W+'docs/evidence/sel189/data/critical-thinking-ai_junit_profile.json'))
sec={r['file']:r['seconds'] for r in d['files_ranked']}

KINDS = {
 # in-process replay of the tracked ledger through the kit (squiddy project.load_projection), directly or via the
 # book's wrappers that call it: common.graph_state(), common15.Graph(cfg), the W7 drivers' rater ev15.build
 "ledger_replay_inproc": r"graph_state\(|load_projection\(|\b(?:c|common15|ev\.c|run\.c)\.Graph\(|\bev15\.build\(|\bev\.build\(",
 # a generator's freshness check run as a child: subprocess + a "--check"/"check"/"plan" argument
 # the same, reached by running or importing a script that calls graph_state/Graph (list from a grep of scripts/ at
 # HEAD 2026-12-08; for older commits the list is approximate)
 "ledger_replay_any": r"graph_state\(|load_projection\(|\b(?:c|common15|ev\.c|run\.c)\.Graph\(|\bev15\.build\(|\bev\.build\(|scripts/ctai0(?:09/(?:defects|dictionary|concepts|report)|14/(?:links|quality_page|replication_report|release_report|concepts)|15/(?:page|evidence|candidates|outline|targeted_read)|30/pilot30|34/pilot34|39/quality_page39|50/report|56/candidates|57/run|65/run|66/run)\.py|\bcommon1[45]\b|^\s*import links\b",
 # a generator's freshness check (or a plan) run as a child: a "--check"/"check"/"plan" argument in a file that
 # spawns children (gate with child_process)
 "generator_check_child": r"""["']--check["']|,\s*["'](?:check|plan)["']\s*[\],)]""",
 # SIGKILL kill-and-resume harness (section 15.8): Popen + os.kill/send_signal SIGKILL, loop run 2-3 times
 "sigkill_resume": r"SIGKILL",
 # any child process
 "child_process": r"subprocess\.(?:run|Popen|check_output|check_call|call)\(",
 # the real 4.75 MB corpus manifest parsed (yaml) from the tree
 "real_manifest": r"corpus/manifest\.yaml|\bcommon\.manifest\(\)|ROOT\s*/\s*c(?:fg)?\[[\"']manifest[\"']\]|load_manifest\(|\bMANIFEST\b",
 # a walk or hash of the real graph tree
 "real_graph_tree": r"_tree_digest\(|GRAPH\s*\)?\.rglob\(",
 # the primary checkout's served export / release ledger
 "primary_served_export": r"primary_checkout\(|served_exports\(|SR\.carries\(|served_release\.carries|home_ledger\(",
 # a local HTTP server
 "local_http_server": r"http\.server|HTTPServer\(",
 # a scratch git repository
 "scratch_git_repo": r"""["']git["']\s*,\s*["'](?:init|commit|worktree|clone)|git init""",
 # the squiddy kit run as a CLI or its own venv interpreter
 "kit_cli": r"squiddy/\.venv/bin/python|[\"']-m[\"']\s*,\s*[\"']squiddy|[\"']squiddy[\"']\s*,\s*[\"'](?:admit|extract|export|release|manifest)",
 # fake-sleep model/network mocks that make a loop take wall time
 "fake_sleep_loop": r"MOCK_SLEEP_S|FAKE_SLEEP_S|--fake-sleep",
 # real network
 "real_network": r"urllib\.request\.urlopen\(|requests\.(?:get|post)\(|httpx\.",
 # a database
 "database": r"neo4j|psycopg|sqlite3\.connect",
}
pats={k:re.compile(v, re.M) for k,v in KINDS.items()}
files=sorted(f for f in os.listdir(B+'tests') if f.endswith('.py'))
res={k:[] for k in KINDS}
for f in files:
    s=open(B+'tests/'+f,errors='replace').read()
    for k,p in pats.items():
        if p.search(s) and (k != 'generator_check_child' or pats['child_process'].search(s)):
            res[k].append('tests/'+f)
top=[r['file'] for r in d['files_ranked'][:20]]
for k in KINDS:
    fs=res[k]; secs=sum(sec.get(f,0) for f in fs)
    print(f"{k:24s} files {len(fs):3d} seconds {secs:8.1f} top20 {sum(1 for f in fs if f in top):2d}")
if '-v' in sys.argv:
    for f in top:
        print(f, [k for k in KINDS if f in res[k]])
