"""SEL-165 step 1: in every repository's logs/dispatch/, where the breaker text sits by record type, and records of
other types that mention denials or an abort (the CLI's own shapes). Read-only."""
import collections, glob, json, os
BREAKER = "too many classifier denials"
root = os.path.expanduser("~/GitHub")
shapes = collections.Counter()
examples = {}
for d in sorted(glob.glob(os.path.join(root, "*", "logs", "dispatch"))):
    repo = d.split(os.sep)[-3]
    c = collections.Counter(); nlogs = 0
    for path in glob.glob(os.path.join(d, "*.log")):
        nlogs += 1
        kinds = set()
        with open(path, errors="replace") as fh:
            for line in fh:
                try:
                    rec = json.loads(line)
                    k = (rec.get("type"), rec.get("subtype")) if isinstance(rec, dict) else ("json-nondict", None)
                except ValueError:
                    rec = None; k = ("plain", None)
                if BREAKER in line:
                    kinds.add(str(k))
                    if k[0] not in ("user", "assistant"):
                        examples.setdefault(str(k), (path, line[:600]))
                if k[0] not in ("user", "assistant") and ("denial" in line or "Agent aborted" in line):
                    shapes[str(k)] += 1
                    examples.setdefault("aborted/denial " + str(k), (path, line[:600]))
        for k in kinds: c[k] += 1
    print(repo, "logs:", nlogs, "breaker-holding by record:", dict(c))
print("non-conversation records naming denial/Agent aborted:", dict(shapes))
for k, v in examples.items():
    print("EXAMPLE", k, v[0]); print("   ", v[1])
