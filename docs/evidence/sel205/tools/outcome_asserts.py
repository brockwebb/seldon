"""SEL-205 Part A step 1 (and Part B step 4): the assertions in tests/ that read one of finish_session's cascade
outcomes, by file. An assertion statement counts when it names one of the cascade's outcome words (or their
constants). A statement continued over lines is read over its first three lines.

Usage: python outcome_asserts.py [tests_dir]
"""
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TESTS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tests"
WORDS = {
    "session_failed": r"session_failed",
    "classifier_breaker": r"classifier_breaker",
    "hard_stopped": r"hard_stopped|HARD_STOPPED",
    "session_stopped": r"session_stopped|SESSION_STOPPED",
    "interrupted": r"[\"']interrupted[\"']|INTERRUPTED\b",
    "interrupted_thrice": r"interrupted_thrice|INTERRUPTED_THRICE",
    "stop_gate_unpassed": r"stop_gate_unpassed",
    "model_substituted": r"model_substituted|SUBSTITUTED",
    "database_unavailable": r"database_unavailable",
    "launch_failed": r"launch_failed",
    "breaker_tripped_merged": r"breaker_tripped_merged|BREAKER_MERGED",
}
pats = {k: re.compile(v) for k, v in WORDS.items()}
total = Counter()
print("| file | assertion statements | outcomes named |")
print("|---|---:|---|")
nfiles = nlines = 0
for p in sorted(TESTS.rglob("test_*.py")):
    if p.name == "test_finish_rule.py":
        continue
    lines = p.read_text(errors="replace").splitlines()
    hits, words = 0, Counter()
    for i, line in enumerate(lines):
        if not line.lstrip().startswith("assert"):
            continue
        stmt = " ".join(lines[i:i + 3]) if line.rstrip().endswith(("\\", "(", ",", "and", "or")) else line
        named = [k for k, pt in pats.items() if pt.search(stmt)]
        if named:
            hits += 1
            words.update(named)
    if hits:
        nfiles += 1
        nlines += hits
        total.update(words)
        print(f"| {p.relative_to(ROOT) if p.is_relative_to(ROOT) else p} | {hits} | "
              f"{', '.join(f'{k} {v}' for k, v in sorted(words.items()))} |")
print(f"\n{nfiles} files, {nlines} assertion statements. By outcome: "
      + ", ".join(f"{k} {v}" for k, v in total.most_common()))
