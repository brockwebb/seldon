import re, sys
PAT = re.compile(r"^def |^async def |^@cache|^@functools|^@pytest\.fixture|R\.brief\(|R\.replayed\(|BriefRun\(|assemble\(|replay_brief\(|one_chrome|chrome\.|subprocess\.|TestClient\(|^from tests|mark\.load_sensitive|scope=|parametrize|SIGKILL|re_derive|rederive")
for name in sys.argv[1:]:
    p = f"/Users/brock/GitHub/hazbrief-mcp/tests/{name}.py"
    print("===", name)
    for i, line in enumerate(open(p, encoding="utf-8"), 1):
        if PAT.search(line):
            print(f"{i}: {line.rstrip()[:150]}")
