import glob, re, os
files = sorted(glob.glob('/Users/brock/GitHub/factory/logs/dispatch/*.junit.xml'), key=os.path.getmtime)
for f in files:
    txt = open(f, errors='replace').read()
    m = re.search(r'<testsuite [^>]*tests="(\d+)"[^>]*time="([0-9.]+)"[^>]*timestamp="([^"]+)"', txt)
    if not m:
        continue
    n, t, stamp = int(m.group(1)), float(m.group(2)), m.group(3)
    if n < 1500:
        continue
    s = sum(float(x) for x in re.findall(r'<testcase [^>]*time="([0-9.]+)"', txt))
    item2 = re.search(r'name="test_item2_a_module_sorting[^"]*"[^>]*time="([0-9.]+)"', txt)
    print(stamp[:19], n, 'suite=%.0f' % t, 'sum=%.0f' % s, 'gap=%.0f' % (t - s), 'fac127item2=%s' % (item2.group(1) if item2 else '-'), os.path.basename(f)[:60])
