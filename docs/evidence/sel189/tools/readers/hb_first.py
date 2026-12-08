"""Per module: seconds in the first test touching each committed brief id (JUnit order)
versus the rest; JUnit order within a module under --dist loadfile is execution order."""
import json, re, sys, collections
rows = json.load(open('/tmp/sel189/hb_rows.json'))
ids = sorted(__import__('os').listdir('/Users/brock/GitHub/hazbrief-mcp/docs/briefs'))
mods = collections.OrderedDict()
for f, name, s, p in rows:
    mods.setdefault(f, []).append((name, s, p))
want = sys.argv[1:] or None
res = {}
for f, rs in mods.items():
    if want and f not in want:
        continue
    seen = set(); first = 0.0; firstn = 0; rest = 0.0; nonparam = 0.0
    for name, s, p in rs:
        m = re.search(r'\[([^\]]+)\]', name)
        sid = None
        if m:
            for i in ids:
                if i in m.group(1).split('-') or m.group(1).startswith(i) or i in m.group(1):
                    sid = i; break
        if sid is None:
            nonparam += s
        elif sid not in seen:
            seen.add(sid); first += s; firstn += 1
        else:
            rest += s
    res[f] = dict(first_touch_s=round(first, 1), first_touch_n=firstn, later_param_s=round(rest, 1), unparam_s=round(nonparam, 1))
if want:
    for f in want:
        print(f, res.get(f), [n for n, _, _ in mods[f][:4]])
else:
    tot = sum(v['first_touch_s'] for v in res.values())
    print('first-touch seconds over all modules', round(tot))
    json.dump(res, open('/tmp/sel189/hb_first.json', 'w'), indent=1)
