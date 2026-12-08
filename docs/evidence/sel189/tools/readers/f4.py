import re, sys
pat = re.compile(r'subprocess\.|Popen|SIGKILL|SIGTERM|os\.kill|killpg|time\.sleep|sleep\(|"git"|\bgit\b.*\[|git_init|\binit\b.*repo|"seldon"|seldon\.|make_project|neo4j|bolt:|GraphDatabase|HTTPServer|socket|urlopen|requests\.|monkeypatch\.setattr|^def _|^def [a-z]|@pytest\.fixture|REPO /|ROOT /|timeout=|load\(|sys\.executable')
for f in sys.argv[1:]:
    print('=====', f)
    for i, l in enumerate(open('/Users/brock/GitHub/factory/tests/' + f), 1):
        if pat.search(l) and not l.lstrip().startswith('#'):
            print(f'{i}: {l.rstrip()[:150]}')
