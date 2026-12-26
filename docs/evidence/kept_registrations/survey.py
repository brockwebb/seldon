"""SEL-307 Part A step 5: every open task of the registered repositories whose task file main lacks. Reads only.

Run from the seldon checkout with NEO4J_PASSWORD set: `python -m dotenv -f .env run -- python docs/evidence/kept_registrations/survey.py`.
Prints one JSON line per task: the repository, the id, the state, the file, whether it is on disk, which local
branches hold it, whether a linked worktree still has it, and the session that registered it.
"""
import json
import subprocess
import sys
from pathlib import Path

from seldon.config import get_neo4j_driver, load_project_config

HOME = Path.home() / "GitHub"
REPOS = ("seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "red-green-button", "factory")
OPEN = ["proposed", "accepted", "in_progress", "blocked"]


def git(repo, *a):
    return subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True)


def main():
    for name in REPOS:
        repo = HOME / name
        config = load_project_config(repo)
        driver = get_neo4j_driver(config)
        with driver.session(database=config["neo4j"]["database"]) as s:
            rows = [dict(r) for r in s.run(
                "MATCH (t:ResearchTask) WHERE t.state IN $open RETURN t.artifact_id AS id, t.name AS name, "
                "t.state AS state, t.source_file AS source_file, t.created_at AS created_at", open=OPEN)]
        driver.close()
        main_ref = ((config.get("dispatch") or {}).get("branch")) or "main"
        named = [r for r in rows if r["source_file"]]
        missing = [r for r in named
                   if git(repo, "cat-file", "-e", f"{main_ref}:{r['source_file']}").returncode != 0]
        print(f"{name}: {len(rows)} open, {len(named)} name a file, {len(missing)} of those files are not on "
              f"{main_ref}", file=sys.stderr)
        branches = git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads").stdout.split()
        trees = [ln[9:] for ln in git(repo, "worktree", "list", "--porcelain").stdout.splitlines()
                 if ln.startswith("worktree ")]
        for r in missing:
            f = r["source_file"]
            r = {"repo": name, **r, "created_at": str(r["created_at"]), "on_disk": (repo / f).exists(),
                 "branches": [b for b in branches if git(repo, "cat-file", "-e", f"{b}:{f}").returncode == 0],
                 "trees": [t for t in trees if Path(t) != repo and (Path(t) / f).exists()],
                 "ever_on_main": bool(git(repo, "log", "-1", "--format=%h", main_ref, "--", f).stdout.strip())}
            print(json.dumps(r))


main()
