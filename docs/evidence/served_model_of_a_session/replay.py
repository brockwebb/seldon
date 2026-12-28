"""The old and the new reading of each kept launch's model, side by side (SEL-346). Reads only.

    PYTHONPATH=. python docs/evidence/served_model_of_a_session/replay.py [ROOT]      # about half a minute

The old reading is `models.receipt` with the envelope alone; the new one adds `models.own_turn_models`. The model
asked for is the `--model` on the launch's own command line. A launch without one is counted and left out.
"""
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from seldon import models as M

HEAD = re.compile(rb"^=== (\S+) \| dispatch \|")
ASKED = re.compile(rb"--model (\S+)")
WORKERS = 4


def read_log(log: Path) -> list:
    """One row per launch in `log`: when, asked, old, new, own-turn models."""
    out, when, asked, lines, started = [], None, None, [], False

    def close():
        if when is None:
            return
        text = "".join(x.decode("utf-8", "replace") for x in lines)
        if asked is None:
            out.append((log, when, None, None, None, None))
            return
        envelope, own = M.last_result_envelope(text) or {}, M.own_turn_models(text)
        old, new = M.receipt(asked, envelope), M.receipt(asked, envelope, own_turns=own)
        out.append((log, when, asked, old, new, own))

    with log.open("rb") as fh:
        for line in fh:
            head = HEAD.match(line)
            if head:
                close()
                when, asked, lines, started = head.group(1).decode(), None, [], False
            if when is None:
                continue
            if line.startswith(b"{"):
                started = True
                if b'"assistant"' in line or b'"result"' in line or b'"modelUsage"' in line:
                    lines.append(line)
            elif not started:
                found = ASKED.findall(line)
                asked = found[-1].decode() if found else asked
    close()
    return out


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "GitHub")
    logs = sorted(root.glob("*/logs/dispatch/*.log"))
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = [r for part in pool.map(read_log, logs, chunksize=8) for r in part]
    read = [r for r in rows if r[2]]
    count = Counter()
    for _, _, _, old, new, own in read:
        count["a result that names a served model"] += old["served"] is not None
        count["more than one model in modelUsage"] += bool(old["side_models"])
        count["own turns that name a model"] += bool(own)
        count["old reading: a model other than the one asked for"] += old["served"] is not None and not old["ok"]
        count["new reading: a model other than the one asked for"] += new["served"] is not None and not new["ok"]
    print(f"launches {len(rows)}, with a --model {len(read)}, repositories {len({r[0].relative_to(root).parts[0] for r in read})}")
    for k, n in count.items():
        print(f"{n:6d}  {k}")
    differ = [r for r in read if (r[3]["ok"], r[3]["served"]) != (r[4]["ok"], r[4]["served"])]
    print(f"{len(differ):6d}  the two readings differ")
    for log, when, asked, old, new, own in differ:
        print(f"  {log.relative_to(root)} {when}\n    asked {asked} | old {old['served']} ok={old['ok']} | "
              f"new {new['served']} ok={new['ok']} | own turns {own}")
    for log, when, asked, old, new, own in read:
        if new["served"] is not None and not new["ok"]:
            print(f"  still substituted: {log.relative_to(root)} {when} asked {asked} served {new['served']} own {own}")


if __name__ == "__main__":
    main()
