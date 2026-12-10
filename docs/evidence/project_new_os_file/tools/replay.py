"""SEL-212 Part A step 3: the replay, read-only on the originals.

For each repository, `git clone` its primary checkout into a temporary directory, plant `.DS_Store` and
`docs/.DS_Store`, read `reconcile.classify`, run `project_new.ignore_step`, read what changed, commit the change in
the clone, and read `classify` again. Writes the predicted and actual readings side by side to `replay.md` beside
this directory. Nothing is written in any original: `git clone` only reads it, and the clone is deleted.

Run from the seldon checkout that carries the change:
    PYTHONPATH=. python docs/evidence/project_new_os_file/tools/replay.py
"""
from __future__ import annotations

import datetime as dt
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

from seldon.core import project_new as PN
from seldon.core import reconcile as R

GITHUB = Path.home() / "GitHub"
PLANTED = (".DS_Store", "docs/.DS_Store")
# (repository, prediction): the three the task names as lacking a tracked rule, and seldon's own, which has one.
CASES = (
    ("critical-thinking-ai", "changed"),
    ("factory", "changed"),
    ("aacps-ai-policy", "changed"),
    ("seldon", "ok"),
)
GIT = ["git", "-c", "core.hooksPath=/dev/null", "-c", "user.name=replay", "-c", "user.email=replay@localhost",
       "-c", "commit.gpgsign=false"]
OUT = Path(__file__).resolve().parent.parent / "replay.md"


def git(d: Path, *args: str) -> str:
    r = subprocess.run([*GIT, *args], cwd=d, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} in {d}: {r.stderr.strip()}")
    return r.stdout


def config(d: Path) -> dict:
    p = d / "seldon.yaml"
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.is_file() else {}


def unreconciled(d: Path) -> list:
    return sorted(u["path"] for u in R.classify(d, config(d), set())["unreconciled"])


def one(name: str, predicted: str, tmp: Path) -> dict:
    src = GITHUB / name
    clone = tmp / name
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(src), str(clone)], check=True,
                   capture_output=True, text=True)
    head = git(clone, "rev-parse", "--short", "HEAD").strip()
    for rel in PLANTED:
        (clone / rel).parent.mkdir(parents=True, exist_ok=True)
        (clone / rel).write_bytes(b"\x00\x00\x00\x01Bud1")
    before = unreconciled(clone)
    gi_before = (clone / ".gitignore").read_bytes() if (clone / ".gitignore").is_file() else b""
    step = PN.ignore_step(clone)
    changed_files = [ln[3:] for ln in git(clone, "status", "--porcelain", "-uall").splitlines()
                     if not ln[3:].endswith(".DS_Store")]
    gi_after = (clone / ".gitignore").read_bytes() if (clone / ".gitignore").is_file() else b""
    added = gi_after[len(gi_before):].decode() if gi_after.startswith(gi_before) else None
    if step.status == "changed":
        git(clone, "commit", "-q", "-m", "SEL-212 replay", "--", ".gitignore")
    after = unreconciled(clone)
    sources = {}
    for rel in PLANTED:
        r = subprocess.run(["git", "check-ignore", "-v", "--no-index", rel], cwd=clone, capture_output=True, text=True)
        sources[rel] = r.stdout.strip() or "(not ignored)"
    added_lines = [ln for ln in (added or "").splitlines() if ln.strip()]
    if predicted == "changed":
        holds = (step.status == "changed" and before == sorted(PLANTED) and after == []
                 and changed_files == [".gitignore"] and added is not None and len(added_lines) == 2
                 and added_lines[0].startswith("#") and added_lines[1] == PN.OS_FILE_LINE)
    else:
        holds = (step.status == "ok" and gi_after == gi_before and changed_files == []
                 and before == [] and after == [])
    return {"name": name, "head": head, "predicted": predicted, "status": step.status, "detail": step.detail,
            "before": before, "after": after, "changed_files": changed_files, "added": added_lines,
            "sources": sources, "holds": holds}


def main() -> int:
    rows = []
    with tempfile.TemporaryDirectory(prefix="sel212-replay-") as t:
        for name, predicted in CASES:
            rows.append(one(name, predicted, Path(t)))
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        "# SEL-212 replay: the ignore step in throwaway clones",
        "",
        f"Run {now} by `docs/evidence/project_new_os_file/tools/replay.py` from seldon's SEL-212 worktree. Each "
        "repository's primary checkout was `git clone`d into a temporary directory (deleted after); `.DS_Store` and "
        "`docs/.DS_Store` were planted; `reconcile.classify` was read with the clone's own `seldon.yaml`; "
        "`project_new.ignore_step` was run; its `.gitignore` change was committed in the clone; `classify` was read "
        "again. No original was written. The hypothesis, written before the change, is `hypothesis.md`.",
        "",
        "| Repository (clone of HEAD) | Predicted step | Actual step | Unreconciled before | Unreconciled after "
        "(committed) | Files the step changed | Lines appended | Holds |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['name']} ({r['head']}) | {r['predicted']} | {r['status']}: {r['detail']} | "
                     f"{', '.join(r['before']) or 'none'} | {', '.join(r['after']) or 'none'} | "
                     f"{', '.join(r['changed_files']) or 'none'} | "
                     f"{'<br>'.join('`' + a + '`' for a in r['added']) or 'none'} | {'yes' if r['holds'] else 'NO'} |")
    lines += ["", "Predicted for the three without a tracked rule: two unreconciled rows before, none after; one "
              "comment line and one `.DS_Store` line appended; no other file changed. Predicted for seldon (tracked "
              "`**/.DS_Store`): `ok`, nothing written, nothing unreconciled.", "",
              "What ignores each planted file after the step (`git check-ignore -v --no-index`):", ""]
    for r in rows:
        for rel, src in r["sources"].items():
            lines.append(f"- {r['name']} `{rel}`: `{src}`")
    verdict = all(r["holds"] for r in rows)
    lines += ["", f"**Hypothesis {'holds' if verdict else 'REFUTED'}** in {sum(r['holds'] for r in rows)} of "
              f"{len(rows)} clones.", ""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0 if verdict else 1


if __name__ == "__main__":
    sys.exit(main())
