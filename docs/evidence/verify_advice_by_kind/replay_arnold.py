"""arnold's two files as they stood when eeccf165 was written: the ledger and files from git, a stand-in for the graph."""
import hashlib, subprocess, sys, tempfile
from pathlib import Path
from seldon.commands import verify as V
from seldon.core import governed as G
A="/Users/brock/GitHub/arnold"   # read only
git=lambda *a: subprocess.run(["git","-C",A,*a],capture_output=True,check=True).stdout
files=["cc_tasks/2026-09-23_amend-workout-block-insertion.md","docs/ontology/intensity-constructs.md"]
rev=git("rev-list","-1","--before="+sys.argv[1],"HEAD").decode().strip()
with tempfile.TemporaryDirectory() as t:
    t=Path(t)
    for f in [*files,"governed/ledger/events.jsonl"]:
        (t/f).parent.mkdir(parents=True,exist_ok=True); (t/f).write_bytes(git("show",f"{rev}:{f}"))
    docs=[d for d in G.read_ledger(t/"governed/ledger/events.jsonl").documents() if d["path"] in files]
    class S:
        def __enter__(s): return s
        def __exit__(s,*a): pass
        def run(s,*a,**k): return s
        def data(s): return [{"a":{"artifact_type":"Document","artifact_id":d["id"],"governed_id":d["id"],"path":d["path"],"content_hash":d["content_hash"]}} for d in docs]
    class D:
        def session(s,**k): return S()
    r=V.check_file_hashes(D(),"x",t,{})
    print("arnold at",rev[:10]); print(r.symbol,"File hashes",r.summary); print("offered to --fix:",r.fixable)
