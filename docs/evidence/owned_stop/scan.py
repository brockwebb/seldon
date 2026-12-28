"""Which dispatched sessions since 2026-12-01 started a detached process and show no end of it?

Read only. Reads the kept session logs (`logs/dispatch/*.log`, one JSON object a line) of every
registered repository. For each Bash call that starts something detached, looks for what ended it:
  joined   the same command waits for it or stops it
  read     a later result, of a command that names the run's log or pid file, shows an exit line
  stopped  a later command stops something (kill, launchctl bootout, docker stop, --stop)
  loose    no such command, but some later result shows an exit line
  none     nothing after the start shows an end: read by hand
Writes starts.csv (the loose and none rows, without their commands) and every row with its command to the temporary folder. Usage: python scan.py [workers]
"""
import csv, glob, json, os, re, sys, collections, tempfile
from multiprocessing import Pool

ROOT = os.path.expanduser("~/GitHub")
REPOS = ("seldon factory squiddy hazbrief-mcp ai-readiness-kg critical-thinking-ai icsp_notebook "
         "arnold aacps-ai-policy red-green-button slosh-pipe").split()
SINCE = "2026-12-01"
FULL = os.path.join(tempfile.gettempdir(), "sel362_starts_full.csv")   # with each command, for follow.py and after_end.py
HEAD = re.compile(r"^=== (\S+) \| (dispatch) \|")     # `gate run` and the like head other blocks: no session
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1(.*?)\n(.*?)\n\s*\2\b", re.S)
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", re.S)
COMMENT = re.compile(r"(?m)(^|\s)#.*$")
AMP = re.compile(r"(?<![&>|<\\])&(?![&>\d])")
WORDS = re.compile(r"\bsetsid\b|\bnohup\b|\bdisown\b|\bdocker (?:compose up|run)\b[^\n;|]*\s-d\b"
                   r"|\blaunchctl (?:kickstart|bootstrap|load|submit)\b|\bopen -a\b")
SEARCH = re.compile(r"^\s*(?:cd [^;&]*(?:;|&&)\s*)?(?:grep|rg|sed|cat|ls|git)\b")
STOP = re.compile(r"\bkill\b|\bpkill\b|\bkillpg\b|\bbootout\b|\bdocker (?:stop|rm|compose down)\b|--stop\b")
WAIT = re.compile(r"\bwait\b")
ENDED = re.compile(r"\bEXIT\b\W{0,3}\d|\bexit(?:ed)?\b[ =:]{1,2}(?:code )?\d|\brc ?= ?\d|\bEXIT=|\bDONE\b"
                   r"|\b\d+ (?:passed|failed)\b", re.I)
ASSIGN = re.compile(r"(?:^|[\s;(])(\w+)=([^\s;&|]+)")
SCRIPT = re.compile(r"([\w.-]+\.(?:sh|zsh|py))\b")
FILES = re.compile(r"(?:>>?|tee(?: -a)?)\s*[\"']?([^\s\"';&|()]+)")


def starts(cmd):
    """The kinds of detached start in one command, with here-document bodies left out."""
    bare = HEREDOC.sub(lambda m: "<<X" + m.group(3), cmd)
    kinds = set(m.group(0).split()[0] for m in WORDS.finditer(bare))
    if AMP.search(COMMENT.sub(" ", QUOTED.sub("''", bare))):
        kinds.add("&")
    if kinds and SEARCH.match(bare) and "&" not in kinds:
        return set(), bare      # a search for the word, not a start
    return kinds, bare


def result_text(block):
    c = block.get("content")
    return c if isinstance(c, str) else " ".join(x.get("text", "") for x in c or [] if isinstance(x, dict))


def scan(path):
    rows, sessions, seg = [], 0, None
    repo = path.split("/GitHub/")[1].split("/")[0]

    def close():
        if not seg:
            return
        calls = seg["calls"]
        for i, (tid, cmd, bg, why) in enumerate(calls):
            kinds, bare = starts(cmd)
            if bg:
                kinds.add("run_in_background")
            if not kinds:
                continue
            names = {os.path.basename(f) for f in FILES.findall(bare)} - {"null", "", "1", "2"}
            names |= set(SCRIPT.findall(bare))
            assigned = dict(ASSIGN.findall(bare))
            for n in list(names):            # `> $L` with `L=/tmp/x.log` is a run whose log is x.log
                var = re.fullmatch(r"\$\{?(\w+)\}?", n)
                if var:
                    names.add("$" + var.group(1))
                    names.add(os.path.basename(assigned.get(var.group(1), "").strip("\"'")))
            names = {n for n in names if len(n) > 3 or n.startswith("$")}
            tail = bare[AMP.search(bare).end():] if AMP.search(bare) else ""
            verdict = "none"
            if WAIT.search(tail) or STOP.search(tail):
                verdict = "joined"
            else:
                for t2, c2, _, _ in calls[i:]:
                    out = seg["results"].get(t2, "")
                    if t2 != tid and STOP.search(HEREDOC.sub("", c2)):
                        verdict = "stopped"; break
                    if (any(n in c2 for n in names) or t2 == tid and "sleep" in bare) and ENDED.search(out):
                        verdict = "read"; break
                    if verdict == "none" and t2 != tid and ENDED.search(out):
                        verdict = "loose"
            rows.append([repo, seg["at"], os.path.basename(path)[:-4], "+".join(sorted(kinds)), verdict,
                         len(calls) - 1 - i, seg["ended"], " ".join(cmd.split())[:700]])

    with open(path, errors="replace") as f:
        for line in f:
            if line.startswith("=== "):
                m = HEAD.match(line)
                if m:
                    close()
                    seg = None
                    if m.group(1) >= SINCE:
                        sessions += 1
                        seg = dict(at=m.group(1)[:19], calls=[], results={}, ended="no result line")
            elif seg is not None and line[:1] == "{":
                kind = line[:40]
                if '"assistant"' in kind and '"tool_use"' in line or '"user"' in kind and '"tool_result"' in line:
                    try:
                        content = json.loads(line)["message"]["content"]
                    except (ValueError, KeyError):
                        continue
                    for b in content if isinstance(content, list) else ():
                        if b.get("type") == "tool_use" and b.get("name") == "Bash":
                            i = b.get("input") or {}
                            seg["calls"].append((b["id"], i.get("command") or "", bool(i.get("run_in_background")), ""))
                        elif b.get("type") == "tool_result":
                            seg["results"][b.get("tool_use_id")] = result_text(b)
                elif '"result"' in kind:
                    seg["ended"] = "result"
            elif seg is not None and line.startswith("EXIT="):
                seg["ended"] = line.strip()[:30]
    close()
    return repo, sessions, rows


if __name__ == "__main__":
    files = [p for r in REPOS for p in glob.glob(f"{ROOT}/{r}/logs/dispatch/*.log")
             if not p.endswith((".supervisor.log", ".red_alone.log", ".gate.log")) and os.path.getmtime(p) > 1796083200]
    files.sort(key=os.path.getsize, reverse=True)
    n, rows = collections.Counter(), []
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as pool:
        for repo, s, r in pool.imap_unordered(scan, files, chunksize=4):
            n[repo] += s
            rows += r
    rows.sort(key=lambda r: (r[4], r[0], r[1]))
    here = os.path.dirname(os.path.abspath(__file__))
    head = "repo launched task kind end_seen calls_after session_end command".split()
    for path, cut in ((FULL, None), (os.path.join(here, "starts.csv"), -1)):   # the commands stay out of the repository
        with open(path, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(head[:cut])
            w.writerows(r[:cut] for r in rows if cut is None or r[4] in ("loose", "none"))
    print("log files", len(files), "| sessions launched since", SINCE, sum(n.values()), dict(n))
    print("detached starts", len(rows), "in", len({(r[0], r[1], r[2]) for r in rows}), "sessions")
    print("end seen:", dict(collections.Counter(r[4] for r in rows)))
    print("kinds:", dict(collections.Counter(r[3] for r in rows).most_common()))
    print("none, by session end:", dict(collections.Counter(r[6] for r in rows if r[4] == "none")))
