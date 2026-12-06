"""Step 7a.5: eight numbers by ISO week, each from a store that already exists, the four repositories together.

N1 first-pass yield: finishes that merged, over all finishes (sessions that ended).
N2 hours not landed: median hours from a finish with a result that did not merge to the next act on that task.
N3 whole-suite gate hours per merged change: `gate_run` tier full seconds, over merged finishes (seldon, factory,
   critical-thinking-ai; squiddy's gate is its kit pass and is not in `gate_run`).
N4 red whole-suite gates sharing a failing file with another task's red inside 24 h, over all whole-suite gates.
N5 share of read tokens that changed a product (the rule of s4_where_time_went.py).
N6 tasks filed per task merged (filings excluded).
N7 median hours a fix task waited from filing to first launch (the rule of s2_fix_waits.py), by week of filing.
N8 median age in hours of filings closed in the week, and filings still open at the week's end.
A week is ISO (Monday to Sunday, UTC). Week 49 ends at the window's end, 2026-12-06T07:00Z, so it is not whole.
"""
import collections
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

MERGED = ("merged", "breaker_tripped_merged", "regated_merged")
PRODUCT = {"squiddy": ("squiddy/", "kit/", "schema/", "tools/", "graphs/", "governed/"),
           "critical-thinking-ai": ("book/", "course/", "graphs/", "corpus/", "research/", "deliverables/"),
           "factory": ("graphs/", "corpus/", "library/"), "seldon": ()}
WEEKS = ["2026-W45", "2026-W46", "2026-W47", "2026-W48", "2026-W49"]


def wk(s):
    y, w, _ = lib.ts(s).isocalendar()
    return f"{y}-W{w:02d}"


W = {w: collections.defaultdict(float) for w in WEEKS}
L = {w: collections.defaultdict(list) for w in WEEKS}
week_end = {}
for n in lib.REPOS:
    r = lib.Repo(n)
    red = [e for e in r.by_type.get("gate_run", []) if e["payload"].get("tier") == "full" and e["payload"].get("outcome") != "pass"]
    for e in r.by_type.get("gate_run", []):
        w = wk(e["timestamp"])
        if w not in W or e["timestamp"] >= lib.WINDOW_END or e["payload"].get("tier") != "full":
            continue
        W[w]["gate_s"] += e["payload"].get("seconds") or 0
        W[w]["gates"] += 1
        if e in red:
            ff = set(e["payload"].get("failed_files") or [])
            if any(o is not e and o["payload"].get("task_id") != e["payload"].get("task_id")
                   and abs(lib.hours(e["timestamp"], o["timestamp"])) <= 24 and ff & set(o["payload"].get("failed_files") or []) for o in red):
                W[w]["shared_red"] += 1
            W[w]["red"] += 1
    readings = collections.defaultdict(list)
    for typ in ("stop_gate", "part_complete"):
        for e in r.by_type.get(typ, []):
            p = e["payload"]
            if p.get("tokens") is not None and p.get("task_id"):
                readings[p["task_id"]].append((e["timestamp"], p["tokens"]))
    for tk in r.tasks.values():
        text = r.task_text(tk) or ""
        is_filing = tk["kind"].startswith("filing (") or bool(re.search(r"^\*\*Kind:\*\*\s*filing", text, flags=re.M))
        w = wk(tk["created"])
        if is_filing:
            closed = next((x for x, s in tk["states"] if s in ("completed", "superseded", "withdrawn", "closed")), None)
            if closed and closed < lib.WINDOW_END and wk(closed) in W:
                L[wk(closed)]["filing_age"].append(lib.hours(tk["created"], closed))
            for ww in WEEKS:
                y, k = ww.split("-W")
                from datetime import date, datetime, timezone
                end = min(datetime.combine(date.fromisocalendar(int(y), int(k), 7), datetime.max.time(), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), lib.WINDOW_END)
                if tk["created"] <= end and not (closed and closed <= end):
                    W[ww]["filings_open"] += 1
            continue
        if w in W and tk["created"] < lib.WINDOW_END:
            W[w]["filed"] += 1
            fix = bool(re.search(r"^\*\*(Failure class|Lands|Answers|Filing answered|Filings answered):\*\*", text, flags=re.M)
                       or re.search(r"\bfix", text.splitlines()[0] if text else tk["name"], flags=re.I))
            if fix:
                first = tk["launches"][0]["timestamp"] if tk["launches"] else lib.WINDOW_END
                L[w]["fix_wait"].append(lib.hours(tk["created"], min(first, lib.WINDOW_END)))
        m = re.search(r"^\*\*Touches:\*\*\s*(.*)$", text, flags=re.M)
        build = tk["kind"] == "build" or (tk["kind"] == "review" and re.search(r"REVIEW-\d+[A-Z]?-F\d", tk["source_file"] + tk["name"]))
        if build and n != "seldon":
            product = any(s.strip().strip("`").startswith(PRODUCT[n]) for s in re.split(r"[,;]\s*", m.group(1))) if m else n in ("squiddy", "critical-thinking-ai")
        else:
            product = False
        fin = {f["payload"].get("child_session_id"): f["timestamp"] for f in tk["finishes"]}
        for la in tk["launches"]:
            b = fin.get(la["payload"].get("child_session_id"))
            if not b or b >= lib.WINDOW_END or wk(b) not in W:
                continue
            rs = [t for (x, t) in readings.get(tk["id"], []) if la["timestamp"] <= x <= b]
            if rs:
                W[wk(b)]["tokens"] += max(rs)
                if product:
                    W[wk(b)]["product_tokens"] += max(rs)
        fs = tk["finishes"]
        for i, f in enumerate(fs):
            w2 = wk(f["timestamp"])
            if w2 not in W or f["timestamp"] >= lib.WINDOW_END:
                continue
            p = f["payload"]
            W[w2]["finishes"] += 1
            if p.get("outcome") in MERGED or p.get("outcome") == "return_unfiled":
                W[w2]["merged"] += 1
            elif p.get("result_present"):
                later = [g["timestamp"] for g in tk["launches"] if g["timestamp"] > f["timestamp"]] + [g["timestamp"] for g in fs[i + 1:]]
                later += [x for x, s in tk["states"] if x > f["timestamp"] and s in ("completed", "superseded", "withdrawn")]
                L[w2]["not_landed_h"].append(lib.hours(f["timestamp"], min(later + [lib.WINDOW_END])))

med = lambda xs: f"{statistics.median(xs):.1f} (n={len(xs)})" if xs else "none"  # noqa: E731
div = lambda a, b, pct=False: ("no record" if not b else (f"{100*a/b:.0f}%" if pct else f"{a/b:.2f}"))  # noqa: E731
print("number | " + " | ".join(WEEKS))
rows = [
    ("N1 first-pass yield (merged finishes / finishes)", lambda w: f"{div(W[w]['merged'], W[w]['finishes'], True)} of {W[w]['finishes']:.0f}"),
    ("N2 median h a finished, unmerged result waited", lambda w: med(L[w]["not_landed_h"])),
    ("N3 whole-suite gate h per merged change", lambda w: f"{div(W[w]['gate_s']/3600, W[w]['merged'])} ({W[w]['gate_s']/3600:.1f} h)" if W[w]["gates"] else "no gate_run record"),
    ("N4 red gates shared with another task / whole-suite gates", lambda w: f"{W[w]['shared_red']:.0f} of {W[w]['gates']:.0f} (all red {W[w]['red']:.0f})" if W[w]["gates"] else "no gate_run record"),
    ("N5 share of read tokens that changed a product", lambda w: f"{div(W[w]['product_tokens'], W[w]['tokens'], True)} of {W[w]['tokens']/1e6:.1f}M"),
    ("N6 tasks filed per task merged", lambda w: f"{div(W[w]['filed'], W[w]['merged'])} ({W[w]['filed']:.0f}/{W[w]['merged']:.0f})"),
    ("N7 median h a fix task waited to launch", lambda w: med(L[w]["fix_wait"])),
    ("N8 median age h of filings closed; open at week end", lambda w: f"{med(L[w]['filing_age'])}; open {W[w]['filings_open']:.0f}"),
]
for label, fn in rows:
    print(label + " | " + " | ".join(fn(w) for w in WEEKS))
