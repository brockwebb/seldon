"""Census of heavy-fixture kinds across factory's test files, joined to the whole-suite JUnit's seconds."""
import glob, json, os, re, sys

KINDS = {
    "git_scratch_init": r"""(?s)["']git["'][^\n]{0,80}?["']init["']|\b_?g(?:it)?\(\s*(?:[^()\n]*,\s*)?["']init["']""",
    "git_cli_any": r"""\[\s*["']git["']\s*,""",
    "seldon_library_import": r"""^\s*(?:from|import)\s+seldon\b|importorskip\(\s*["']seldon""",
    "seldon_cli_process": r"""(?:subprocess\.(?:run|Popen|check_output|check_call)|\bPopen)\(\s*\[\s*["']seldon["']|\bmake_project\b|["']dispatch["']\s*,\s*["']once["']""",
    "neo4j": r"""^\s*(?:from|import)\s+neo4j\b|GraphDatabase|bolt://""",
    "child_python": r"""\[\s*(?:sys\.executable|PY)\s*,|command=sys\.executable|f["']#!\{sys\.executable\}|FAKE[A-Z_]*\.format\(py=sys\.executable""",
    "sigkill_resume": r"""SIGKILL""",
    "sleep_literal": r"""time\.sleep\(\s*(?:[1-9]|0?\.\d*[1-9])""",
    "local_http_server": r"""HTTPServer|socketserver""",
    "nested_pytest": r"""(?:sys\.executable|PY)\s*,\s*["']-m["']\s*,\s*["']pytest["']""",
    "coordinator_world_tick": r"""\bWorld\(|import[^\n]*\bWorld\b|\bdiag_world\(|\bct\.tick\(""",
    "mcp_stdio_child": r"""StdioServerParameters|stdio_client""",
    "real_tree_scan": r"""\.rglob\(|event_log_of\(|corpus["']?\s*/\s*["']manifest\.yaml|corpus/manifest\.yaml|ls-files""",
}
COMPILED = {k: re.compile(v, re.M) for k, v in KINDS.items()}

prof = json.load(open(sys.argv[1]))
per = {f["file"]: f for f in prof["files_ranked"]}
tests_dir = sys.argv[2]
rows = []
SRC = {os.path.basename(p)[:-3]: open(p, encoding="utf-8", errors="replace").read()
       for p in glob.glob(os.path.join(tests_dir, "*.py"))}
DIRECT = {m: {k for k, rx in COMPILED.items() if rx.search(s)} for m, s in SRC.items()}
IMP = re.compile(r"^\s*(?:from\s+(\w+)\s+import|import\s+(\w+))", re.M)
def inherited(m, seen=None):
    seen = seen or set()
    out = set(DIRECT.get(m, ()))
    for a, b in IMP.findall(SRC.get(m, "")):
        dep = a or b
        if dep in SRC and dep not in seen and dep != m:
            seen.add(dep)
            out |= inherited(dep, seen)
    return out
MODE = os.environ.get("MODE", "direct")
for p in sorted(glob.glob(os.path.join(tests_dir, "test_*.py"))):
    rel = "tests/" + os.path.basename(p)
    m = os.path.basename(p)[:-3]
    hs = DIRECT[m] if MODE == "direct" else inherited(m)
    hit = [k for k in KINDS if k in hs]
    f = per.get(rel, {"tests": 0, "seconds": 0.0})
    rows.append((rel, f["tests"], f["seconds"], hit))
total_s = sum(r[2] for r in rows)
total_t = sum(r[1] for r in rows)
print("files", len(rows), "tests", total_t, "seconds", round(total_s, 1))
print("| kind | files | tests in them | seconds in them | share of suite seconds |")
for k in KINDS:
    sel = [r for r in rows if k in r[3]]
    print(f"| {k} | {len(sel)} | {sum(r[1] for r in sel)} | {sum(r[2] for r in sel):.1f} | {sum(r[2] for r in sel)/total_s:.0%} |")
none = [r for r in rows if not r[3]]
print(f"| none of these | {len(none)} | {sum(r[1] for r in none)} | {sum(r[2] for r in none):.1f} | {sum(r[2] for r in none)/total_s:.0%} |")
json.dump([dict(file=r[0], tests=r[1], seconds=r[2], kinds=r[3]) for r in rows], open(f"/tmp/sel189/census_rows_{MODE}.json", "w"), indent=1)
top = sorted(rows, key=lambda r: -r[2])[:20]
for r in top:
    print(r[0], r[1], r[2], ",".join(r[3]))
