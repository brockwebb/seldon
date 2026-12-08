import glob, re, statistics, sys
names = sys.argv[1:]
files = sorted(glob.glob('/Users/brock/GitHub/factory/logs/dispatch/*.junit.xml'))
res = {n: [] for n in names}
for f in files[-200:]:
    try:
        txt = open(f, errors='replace').read()
    except OSError:
        continue
    for n in names:
        for m in re.finditer(r'<testcase [^>]*name="%s"[^>]*time="([0-9.]+)"' % re.escape(n), txt):
            res[n].append(float(m.group(1)))
print('junits scanned', len(files[-200:]), 'of', len(files))
for n, v in res.items():
    if v:
        print(n[:70], 'n=%d median=%.2f min=%.2f max=%.2f' % (len(v), statistics.median(v), min(v), max(v)))
    else:
        print(n[:70], 'none')
