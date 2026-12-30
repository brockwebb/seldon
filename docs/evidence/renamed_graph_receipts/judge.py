"""SEL-366: do the receipts that say `graph library` still verify once squiddy's graph is called `ai-ml-literature`?

    python judge.py --code <seldon tree> --layout real|today|renamed|link_gone --repo NAME [--sample N]
                    [--kit-follows] [--unnamed]

Read only. It builds, under $TMPDIR, sibling folders like the operator's: each repository's own `seldon.yaml` (seldon's is
this branch's, which declares the former name), and a scratch `squiddy` repository. That one borrows the real one's git
objects (`objects/info/alternates`; nothing is written there) and has one commit more, the rename as DN-075 makes it. Its
graph folder holds a LINK to each file of the real `squiddy/graphs/library`, but for the few small files whose place in
git is asked for by path (`COPIED`), which are copied. `renamed` calls that folder `ai-ml-literature` and puts the link `library` beside it;
`link_gone` leaves the link out; `today` calls it `library`; `real` reads the repositories where they are, as the
control for the links themselves. Every query log line goes to the scratch folder.

`--unnamed` takes instead the receipts that name no graph, from before AD-036-R21: they mean the first graph listed, which
is this one.

Counted: every line `graph library |` that parses as a graph receipt at HEAD, in a tracked `.md` file (`notes`) and in the
saved searches (`saved`). ALL of them are put to the name lookup verify uses; `--sample N` of them, spread evenly over the
distinct (release, query) pairs, are judged in full (`_verify_library`: the search run again on the release named), and with
them every line on an older release that lists a row the served release no longer holds: those can pass only on their own.

`--kit-follows` stands in, in this process only, for a change squiddy does not have yet: its reader of a release's parity
record asks git for the graph's folder where it was at that commit, and not where it is now.
"""
import argparse
import collections
import dataclasses
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOME = Path("/Users/brock/GitHub")
BRANCH = Path(__file__).resolve().parents[3]
OLD, NEW = "library", "ai-ml-literature"
COPIED = ("EXPORT_VERSIONS.md", "graph.yaml", "config.yaml", "control.yaml", "manifest.yaml")

a = argparse.ArgumentParser()
a.add_argument("--code", type=Path, default=BRANCH)
a.add_argument("--layout", choices=("real", "today", "renamed", "link_gone"), required=True)
a.add_argument("--repo", required=True)
a.add_argument("--sample", type=int, default=0)
a.add_argument("--kit-follows", action="store_true")
a.add_argument("--unnamed", action="store_true")
a = a.parse_args()
sys.path.insert(0, str(a.code))
sys.dont_write_bytecode = True
import yaml  # noqa: E402
from seldon.core import prior_art as pa  # noqa: E402

assert Path(pa.__file__).is_relative_to(a.code.resolve()), pa.__file__


if a.kit_follows:
    from squiddy import index as ix
    plain = ix._git_at
    ix._git_at = lambda cwd, *args: plain(cwd, *(x.replace(f"graphs/{NEW}/", f"graphs/{OLD}/") for x in args))


def git(*args) -> str:
    return subprocess.run(["git", "-C", str(HOME / a.repo), *args], capture_output=True, text=True).stdout


def receipts() -> dict:
    out = {"notes": [], "saved": []}
    for line in git("grep", "-hF", "library receipt: query" if a.unnamed else f"graph {OLD} |", "HEAD", "--", "*.md").splitlines():
        out["notes"].append(line)
    for line in git("show", "HEAD:state/prior_art_receipts.jsonl").splitlines():
        out["saved"] += [r for r in json.loads(line).get("receipts", []) if a.unnamed or f"graph {OLD} |" in r]
    parsed = {}
    for where, lines in out.items():
        parsed[where] = []
        for raw in lines:
            m = pa._RECEIPT_START_RE.match(raw)
            r = pa._parse_receipt("External", m.group(1), m.group(2), 0, where, raw) if m else None
            if r is not None and r.kind == "graph" and r.graph == (None if a.unnamed else OLD) and not r.error:
                parsed[where].append(r)
    return parsed


def squiddy(home: Path) -> None:
    """The scratch repository: the real one's HEAD, and for a renamed layout one commit more that renames the folder."""
    real, folder = HOME / "squiddy", OLD if a.layout == "today" else NEW

    def git_in(*args, stdin="") -> str:
        ident = {f"GIT_{w}_{k}": v for w in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "t"), ("EMAIL", "t@t"))}
        return subprocess.run(["git", "-C", str(home), *args], input=stdin, capture_output=True, text=True, check=True,
                              env={**os.environ, **ident}).stdout.strip()

    home.mkdir()
    git_in("init", "-q", "-b", "main")
    (home / ".git" / "objects" / "info" / "alternates").write_text(f"{real / '.git' / 'objects'}\n")
    head = subprocess.run(["git", "-C", str(real), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if folder == NEW:
        rows = [r for r in git_in("ls-tree", f"{head}:graphs").splitlines()]
        rows = [r.replace(f"\t{OLD}", f"\t{NEW}") if r.endswith(f"\t{OLD}") else r for r in rows]
        if a.layout == "renamed":
            rows.append(f"120000 blob {git_in('hash-object', '-w', '--stdin', stdin=NEW)}\t{OLD}")
        graphs = git_in("mktree", stdin="\n".join(rows) + "\n")
        top = [f"040000 tree {graphs}\tgraphs" if r.endswith("\tgraphs") else r
               for r in git_in("ls-tree", head).splitlines()]
        head = git_in("commit-tree", git_in("mktree", stdin="\n".join(top) + "\n"), "-p", head, "-m", "the move")
    git_in("update-ref", "refs/heads/main", head)
    src, dst = real / "graphs" / OLD, home / "graphs" / folder
    for d, _dirs, files in os.walk(src):
        there = dst / Path(d).relative_to(src)
        there.mkdir(parents=True)
        for f in files:
            if f in COPIED:
                (there / f).write_bytes((Path(d) / f).read_bytes())
            else:
                (there / f).symlink_to(Path(d) / f)
    if a.layout == "renamed":
        (dst.parent / OLD).symlink_to(NEW)


def layout(tmp: Path) -> Path:
    squiddy(tmp / "squiddy")
    for repo in {a.repo, "seldon"}:
        (tmp / repo).mkdir(exist_ok=True)
        src = BRANCH if repo == "seldon" else HOME / repo
        (tmp / repo / "seldon.yaml").write_bytes((src / "seldon.yaml").read_bytes())
    return tmp / a.repo


with tempfile.TemporaryDirectory(prefix="renamed-graph-", dir=os.environ["TMPDIR"]) as t:
    started = time.monotonic()
    project = HOME / a.repo if a.layout == "real" else layout(Path(t).resolve())
    s = pa.settings(project, yaml.safe_load((project / "seldon.yaml").read_text()))
    s = dataclasses.replace(s, log=Path(t).resolve() / "queries.jsonl")
    found = receipts()
    libs = pa.Libraries(s)
    every = found["notes"] + found["saved"]
    refused = collections.Counter()
    for r in every:
        try:
            libs._resolve(r.graph or libs.default)
        except pa.PriorArtError as exc:
            refused[str(exc).replace(t, "$TMP")[:200]] += 1
    out = {"repo": a.repo, "layout": a.layout, "kit_follows": a.kit_follows, "searched": [g["name"] for g in libs.plan["search"]],
           "lines": {k: len(v) for k, v in found.items()}, "refused_for_the_name": sum(refused.values()),
           "refusals": dict(refused)}
    if a.sample:
        pairs = sorted({(r.release, r.query): r for r in every}.items())
        step = max(1, len(pairs) // a.sample)
        picked = [r for _k, r in pairs[step // 2::step][:a.sample]]
        served = libs.for_graph(OLD).served_rows()
        gone = [r for _k, r in pairs if r.sha256 != served["sha256"] and not set(r.rows) <= served["rows"]]
        out["only_on_their_own_release"] = len(gone)
        picked += [r for r in gone if r not in picked]
        pa._verify_library(picked, s, libs)
        out["distinct"], out["judged"] = len(pairs), [
            {"release": r.release, "query": r.query, "status": r.status, "detail": r.detail.replace(t, "$TMP")}
            for r in picked]
    libs.close()
    out["seconds"] = round(time.monotonic() - started, 1)
    print(json.dumps(out, indent=1))
