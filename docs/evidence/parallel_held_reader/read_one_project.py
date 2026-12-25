import sys, time
from pathlib import Path
import yaml
from seldon.core import qc
y = Path(sys.argv[1]) / "seldon.yaml"
c = yaml.safe_load(y.read_text()) or {}
t = time.time()
recs = qc.parallel_records(y.parent, c)
took = round(time.time() - t, 1)
r = qc.parallel_readings(recs)
name = qc.repository_name(y)
print(f"{name}: max_parallel {qc.configured_max_parallel(c)}, opted in {name in qc.parallel_opt_ins(recs)}, "
      f"records {[x['id'] for x in r.get(name, [])]}, findings {qc.parallel_findings(y, r)}, read in {took} s")
