"""SEL-161 step 1: each registered repository's dispatch gate command, test command and branch."""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, sys.argv[1])
from seldon.commands.release import registered_repositories, _dispatches  # noqa: E402

repos = registered_repositories(Path(sys.argv[1]))
for name, path in sorted(repos.items()):
    cfg = yaml.safe_load((path / "seldon.yaml").read_text()) if (path / "seldon.yaml").is_file() else {}
    d = (cfg or {}).get("dispatch") or {}
    print(f"== {name} {path} dispatches={_dispatches(path)}")
    for k in ("enabled", "branch", "gate_command", "test_command", "gate_timeout_s"):
        if k in d:
            print(f"   {k}: {d[k]!r}")
    g = d.get("gate") or {}
    if g:
        print("   gate keys:", sorted(g))
