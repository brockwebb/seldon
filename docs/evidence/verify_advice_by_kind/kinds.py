import sys, os
from pathlib import Path
from collections import Counter, defaultdict
from dotenv import load_dotenv
load_dotenv(os.environ.get("SELDON_PRIMARY_CHECKOUT","/Users/brock/GitHub/seldon")+"/.env")
from seldon.config import load_project_config, get_neo4j_driver
from seldon.commands.verify import _sha256
for name in ["seldon","arnold","critical-thinking-ai","factory"]:
    p=Path("/Users/brock/GitHub")/name
    try: c=load_project_config(p)
    except Exception as e: print(name,"ERR",e); continue
    d=get_neo4j_driver(c); db=c["neo4j"]["database"]
    with d.session(database=db, default_access_mode="READ") as s:
        rs=s.run("MATCH (a:Artifact) WHERE a.content_hash IS NOT NULL RETURN a, labels(a) AS l").data()
    n=Counter(); ex=defaultdict(list)
    for r in rs:
        a=r["a"]; fp=a.get("file_path") or a.get("path")
        t=a.get("artifact_type"); 
        if not fp: n[(t,"no path: not compared")]+=1; continue
        f=Path(fp); f=f if f.is_absolute() else p/f
        st="snapshot" if a.get("snapshot") is True else "missing" if not f.exists() else "dir" if f.is_dir() else "same" if _sha256(f)==a["content_hash"] else "changed"
        k=(t,"governed_id" if a.get("governed_id") else "-",st); n[k]+=1
        if st not in("same",): ex[k].append((fp,a.get("state"),a.get("name")))
    print("==",name,db,c.get("paper"),c.get("governed"))
    for k,v in sorted(n.items(),key=str): print("  ",k,v)
    for k,v in ex.items(): print("     ",k,v[:6])
