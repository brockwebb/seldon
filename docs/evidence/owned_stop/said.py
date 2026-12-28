"""Where a dispatched session itself said a process was still running, had survived or had no owner (read only)."""
import csv, glob, json, os, re
from multiprocessing import Pool
from scan import HEAD, REPOS, ROOT, SINCE
W = re.compile(r"[^.\n]*\b(?:orphan(?:ed)? (?:process|run|pytest|child|shell|worker)|surviv(?:ed|ing) (?:the kill|my kill|process|child|worker)"
               r"|(?:child|worker|process|pytest|run|suite|build)(?:es|s|ren)? (?:\w+ ){0,3}(?:survived|outlived|kept running|(?:is|are|was|were) still (?:running|alive))"
               r"|left running|leftover (?:process|pytest|run)|still running (?:from|after)|nobody owns|did not start (?:it|them))[^.\n]*", re.I)


def one(path):
    out, at = [], ""
    for line in open(path, errors="replace"):
        if line.startswith("=== "):
            m = HEAD.match(line)
            at = m.group(1)[:19] if m else at
        elif at >= SINCE and '"assistant"' in line[:40] and '"text"' in line:
            try:
                content = json.loads(line)["message"]["content"]
            except (ValueError, KeyError):
                continue
            for b in content:
                if b.get("type") == "text":
                    out += [(path.split("/GitHub/")[1].split("/")[0], at, os.path.basename(path)[:-4],
                             " ".join(m.group(0).split())[:400]) for m in W.finditer(b["text"])]
    return out


if __name__ == "__main__":
    # arnold is private: its sessions' sentences were read and are not kept here
    fs = [p for r in REPOS if r != "arnold" for p in glob.glob(f"{ROOT}/{r}/logs/dispatch/*.log")
          if not p.endswith(".supervisor.log") and os.path.getmtime(p) > 1796083200]
    with Pool(4) as pool:
        rows = sorted(set(x for o in pool.imap_unordered(one, fs, 8) for x in o))
    with open("said.csv", "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([("repo", "launched", "task", "words")] + rows)
    print(len(rows), "sentences in", len({r[:3] for r in rows}), "sessions")
