"""SEL-188R Part A step 6: one row a scaffold test, from
- the blind readings where they agree with the first pass on class and on pass-need (basis `agreed`);
- the adjudication where they do not (basis `adjudicated:<A|B|neither|both>`);
- SEL-183's own classification for its five files (basis `sel183`, adopted as recorded there);
- one measured rule for `test_sel076_part_a`'s 102-way mutation test (basis `measured`): a parameter that took more
  than SEL076_ACCEPTED_S in the JUnit ran real pytest on both trees (R1 also W-adapter); one under it returned at the
  classifier's refusal (R1). The test body is `if not W.evidential_check(...): return` then two real runs.

Seconds are the whole-suite JUnit's (SEL-186's gate, the newest whole-suite record, after seam 1 landed).

Usage: python build_all.py <data_dir> <sel183_dir> <chunk_dir> > all.json
"""
import csv
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import first_pass as F  # noqa: E402
import sel183_rows as S  # noqa: E402

SEL076_FUNC = "test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree"
SEL076_ACCEPTED_S = 0.5  # the JUnit splits at 0.0 s (83 ids) against 3.5 s and up (19 ids); any cut between works
WHOLE = {"W", "W-adapter"}
CLASSES = ("R1", "R2", "W-adapter", "W", "unknown")


def also_of(cell):
    return sorted({x.strip() for x in re.split(r"[,+]", cell or "") if x.strip() in CLASSES})


def split_line(cell):
    """'seldon/core/x.py:12-30' -> ('seldon/core/x.py', 12) ; anything else -> (cell, None)"""
    m = re.search(r"((?:seldon|tests)/[\w/]+\.py):(\d+)", cell or "")
    return (m.group(1), int(m.group(2))) if m else (cell, None)


# The readers wrote ~100 spellings of a stage. Each maps to one of AD-041-R2's stages or a named group outside the
# dispatcher, by the first rule that matches (order matters: "stop gate" before "gate", "launch planning" before
# "launch"). A row with no stage (SEL-183's next4 file has no stage column) is mapped from its rule cell.
STAGE_RULES = [
    (r"completion|return", "other: completion and returns"),
    (r"controls|session guard|limit|hive mint|egress|refuses a call|guarded", "controls and limits"),
    (r"launch planning|parallel hold|opt-in hold|plan_launches|exclusive", "launch planning"),
    (r"eligib", "eligibility"),
    (r"stop gate|terminal-task|inspection|premise|part-complete|check-in|stations", "check-in (stations)"),
    (r"finish", "finish classification"),
    (r"registration|filing|cadence|requirements|decision register|register projection|prior.art", "other: registration and filing"),
    (r"gate|gate_record|GR\\.", "gate plan and record"),
    (r"merge decision|own-code merge|_merge|union|kept", "merge decision"),
    (r"launch", "launch"),
    (r"sweep|reconcile|redrive|record commit|_reap_stale|supervisor", "sweep and reconcile"),
    (r"release|promotion|smoke", "release and promotion"),  # before "lease": "release" contains it
    (r"standing|streak|pass entry|\blease\b|held ring|last-pass|stop file", "standing conditions and streaks"),
    (r"desktop commit", "other: desktop commit"),
    (r"event store|store lock|timestamps", "other: event store"),
    (r"hooks", "other: hooks"),
    (r"wiring|status|transcript", "wiring and status"),
]


def stage_of(stage, rule):
    for text in (stage, rule) if stage.strip() else (rule,):
        for pat, name in STAGE_RULES:
            if re.search(pat, text, re.I):
                return name
        if text.strip():
            return "other"
    return "other"


# classification_next4.md has no stage column; its sections are one stage each (that file's own headings and notes).
SEL183_FILE_STAGE = {"test_sel024_gate_record.py": "gate plan and record",
                     "test_sel054_identity_and_controls.py": "controls and limits",
                     "test_sel098_kept_hold.py": "merge decision",
                     "test_dispatch_parallel.py": "eligibility"}  # only its one unstaged row, parse_concurrency

data_dir, sel183_dir, chunk_dir = sys.argv[1:4]
tests = json.load(open(os.path.join(data_dir, "tests.json")))["tests"]
merged = {(r["file"], r["function"]): r for r in json.load(open(os.path.join(data_dir, "blind_merged.json")))}

adj = {}
for path in sorted(glob.glob(os.path.join(data_dir, "adj_group_*.tsv"))):
    for a in csv.DictReader(open(path), delimiter="\t"):
        fid = a["function_id"]
        params = None
        if "[" in fid and fid.endswith("]"):
            base, params = fid.split("[", 1)
            params = params[:-1]
            fid = base
        key = F.function_of(fid)
        adj.setdefault(key, []).append(dict(a, params=params))

s183 = S.rows(sel183_dir)
s183_exact = {(r["file"], r["test"]): r for r in s183}
s183_func = {(r["file"], r["test"].split("[")[0]): r for r in s183}

out = []
for t in tests:
    tid = "tests/" + t["id"]
    key = F.function_of(tid)
    param = t["id"].split("[", 1)[1][:-1] if "[" in t["id"] else None
    row = {"id": t["id"], "file": t["file"], "function": key[1], "seconds": t["seconds"]}
    if t["origin"] == "sel183":
        r = s183_exact.get((t["file"], t["id"].split("::")[-1])) or s183_func.get(key)
        # A parameter's note often says "same as the neo4j case" / "as for [fail]": the function's parameters share
        # their secondary claims.
        sib_also = sorted({a for x in s183 if x["file"] == t["file"] and x["test"].split("[")[0] == key[1]
                           for a in x["also"]} - {r["class"]})
        row.update(cls=r["class"], also=sib_also, rule=r["rule"], line="",
                   stage=r["stage"] or SEL183_FILE_STAGE.get(t["file"], ""), basis="sel183",
                   why="")
    elif key[1] == SEL076_FUNC:
        accepted = (t["seconds"] or 0) > SEL076_ACCEPTED_S
        row.update(cls="R1", also=["W-adapter"] if accepted else [], rule="evidential_check",
                   line="seldon/commands/dispatch_worktree.py:1627", stage="gate plan and record", basis="measured",
                   why=("accepted: ran real pytest on the green and red trees" if accepted else
                        "refused by the classifier: the test returns before any run"))
    elif key in adj:
        cands = adj[key]
        pick = None
        if param is not None and len(cands) > 1:
            pick = next((c for c in cands if c["params"] is not None and param in c["params"]), None)
            if pick is None:  # a parameter id the adjudicator wrote differently: the unbracketed row, else first
                pick = next((c for c in cands if c["params"] is None), cands[0])
        else:
            pick = cands[0]
        row.update(cls=pick["class"].strip(), also=also_of(pick["also"]), rule=pick["rule_function"],
                   line=pick["file_line"], stage=pick["stage"], basis="adjudicated:" + pick["verdict"].strip(),
                   why=pick["why"])
    else:
        m = merged[key]
        r = m["readings"][0]
        row.update(cls=r["class"], also=r["also"], rule=r["rule"], line=r["line"], stage=r["stage"],
                   basis="agreed", why="")
    found = re.findall(r"\b(W-adapter|R1|R2|W|unknown)\b", row["cls"])
    row["cls"] = found[0] if found else "unknown"
    row["stage_raw"] = row["stage"]
    row["stage"] = stage_of(row["stage"], row["rule"] + " " + row["line"])
    row["needs_pass"] = row["cls"] in WHOLE or bool(set(row["also"]) & WHOLE)
    row["moves"] = not row["needs_pass"] and row["cls"] in ("R1", "R2")
    out.append(row)
json.dump(out, sys.stdout, indent=1)
