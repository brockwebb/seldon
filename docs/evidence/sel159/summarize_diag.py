import json, statistics as st, sys
r = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
r = [x for x in r if "first_ask" in x]
late = [max(x["saw_go"]) for x in r]
span = [max(g for g in x["last_grant"] if g is not None) - min(g for g in x["first_grant"] if g is not None) for x in r]
# the later starter's first ask, relative to the earlier starter's first grant
lead = [max(x["first_ask"]) - min(x["first_ask"]) for x in r]
print("runs", len(r), "load1", min(x["load1"] for x in r), st.median(x["load1"] for x in r), max(x["load1"] for x in r))
print("saw_go latest: median %.3f p99 %.3f max %.3f" % (st.median(late), sorted(late)[int(.99*len(late))], max(late)))
print("grant span: median %.3f min %.3f max %.3f" % (st.median(span), min(span), max(span)))
print("first-ask lead: median %.3f p99 %.3f max %.3f" % (st.median(lead), sorted(lead)[int(.99*len(lead))], max(lead)))
print("min share", sorted(min(x["granted"]) for x in r)[:15])
for x in sorted(r, key=lambda x: min(x["granted"]))[:8]:
    lo = x["granted"].index(min(x["granted"])); hi = 1 - lo
    print(x["granted"], "loser saw_go %.3f first_ask %.3f first_grant %s last_grant %s | winner first_grant %.3f last_grant %.3f" % (
        x["saw_go"][lo], x["first_ask"][lo], x["first_grant"][lo], x["last_grant"][lo], x["first_grant"][hi], x["last_grant"][hi]))
waits = []
for x in r:
    for k in (0, 1):
        o = 1 - k
        if x["first_grant"][k] is None: continue
        w = x["first_grant"][k] - x["first_ask"][k]
        # the other was granting across that whole wait: its first grant before our ask... or within
        if x["first_grant"][o] is not None and x["first_grant"][o] < x["first_grant"][k]:
            waits.append(w)
waits.sort()
n = len(waits)
print("first-grant waits while the other held/re-took the lock:", n, "median %.3f p90 %.3f p99 %.3f max %.3f" % (waits[n//2], waits[int(.9*n)], waits[int(.99*n)], waits[-1]))
print(">0.1s", sum(w > 0.1 for w in waits), ">0.2s", sum(w > 0.2 for w in waits))
