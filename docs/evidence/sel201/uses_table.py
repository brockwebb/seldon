"""SEL-201 Part A step 1: every `library` mention in seldon/ at the base commit, classified, as a markdown table.

Reads the base commit's tree (a git-archive copy in /tmp/sel201_red) so the table is of what was renamed, not of the
result. Rules are applied in order; the first that matches classifies the line. Every line printed is one mention.
"""
import re
import subprocess
import sys

BASE = "/tmp/sel201_red"
out = subprocess.run(["grep", "-rn", "-i", "library", "seldon/", "--include=*.py"], cwd=BASE, capture_output=True,
                     text=True).stdout.splitlines()

RULES = [
    # (class, action, regex)
    ("another meaning: Python's standard library / a third-party library", "kept",
     r"[Ss]tandard library|the library form|the library's guard|library\. `pathspec|a translation and not a library|noise a library printed|tokenizer library|library's `ast`"),
    ("another meaning: macOS ~/Library", "kept", r"~/Library"),
    ("another meaning: squiddy's `library` graph (its name or path)", "kept",
     r"in the squiddy library|squiddy's library|shared library \(FCT|and the shared library|not in the library; the library holds|factory's library|held in the library\)|the squiddy library graph|\"graph\": \"library\"|squiddy library"),
    ("receipt grammar (reader takes both; writer writes `graph receipt:`)", "renamed: new writer, both readers",
     r"library receipt|library\|internal\|web|\(library\|internal|kind == \"library\"|kind in \(\"library\"|# library \| internal"),
    ("config key `prior_art.library`", "reader takes `graphs` or `library` (R61); seldon.yaml switch is a follow-up",
     r"_REQUIRED|block\[\"library\"\]|\(\"library\", library|library\.graph|library\.k|prior_art\.library|library_graphs_of\(library|library\.get\(\"superseded"),
    ("the arm: CLI flag / MCP arm / query-log arm", "renamed (`--graphs`, `graphs`); `--library` refused (R59)",
     r"--library|flag_value=\"library\"|arm == \"library\"|\"arm\": \"library\"|a == \"library\"|arm != \"library\"|The library graphs: the project|\(\"internal\", \"library\"\)|arm: internal, library|`library`$|Library arm"),
    ("printed line (registration look, go, verify, errors)", "renamed",
     r"Library: |'Library:' block|`Library:` block|no library graph|library hits|library arm can read|library arm reads|library searches|library graph \{|library graph \"|library search failed|library declares|library arm needs|library arm's graphs|library's \"|library_look|names library graph"),
    ("internal identifier (class, function, field, parameter)", "kept: not user-facing; tests stand in for `Library`",
     r"class Library|\bLibrary\(|-> Library|library is None|hasattr\(library|pa\.Library|``library`` replaces|Libraries|library_plan|library_graph|library_k|library_superseded|_verify_library|library=|library: |library\.|library or|library\)|lib = library|library_graphs|def library|library\b.*=|\blibrary\b\.close"),
    ("comment or docstring naming the arm", "renamed where it instructs a reader; history kept", r"."),
]

rows = []
for line in out:
    path, num, text = line.split(":", 2)
    for cls, action, rx in RULES:
        if re.search(rx, text):
            rows.append((path, int(num), cls, action, text.strip()))
            break

print(f"{len(rows)} mentions in {len({r[0] for r in rows})} files (`grep -rn -i library seldon/` at the base commit)\n")
counts = {}
for r in rows:
    counts[r[2]] = counts.get(r[2], 0) + 1
print("| Class | Mentions | What this task did |\n|---|---:|---|")
seen = {}
for cls, action, _rx in RULES:
    if cls in counts:
        print(f"| {cls} | {counts[cls]} | {action} |")
print("\n## Every mention\n\n| File:line | Class | Text (truncated) |\n|---|---|---|")
for path, num, cls, _a, text in rows:
    t = text.replace("|", "\\|").replace("`", "'")[:110]
    print(f"| `{path}:{num}` | {cls.split(':')[0].split(' (')[0]} | {t} |")
