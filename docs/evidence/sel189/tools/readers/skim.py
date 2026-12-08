import re
from pathlib import Path
T = Path('/Users/brock/GitHub/squiddy/tests')
FILES = ['test_sq092_lock.py', 'test_private_basetemp_root.py', 'test_sq142_session_guard.py', 'test_sq168_end_admission.py',
         'test_sq167_kit_pass_pins_its_environment.py', 'test_init.py', 'test_acq001_text_routes.py', 'test_sq005_mesh.py',
         'test_sq199_killed_run_reaches_the_cost_ledger.py', 'test_sq001_kit.py', 'test_pa001_zero_model_calls.py']
pat = re.compile(r'^def _|^@pytest\.fixture|subprocess\.(run|Popen)|write_graph|record_pass|SIGKILL|["\']pytest["\']|fy\.run|cli\.main|make_ctx')
for f in FILES:
    lines = (T / f).read_text().splitlines()
    print('===', f, len(lines), 'lines')
    doc = []
    for l in lines[:14]:
        doc.append(l[:200])
    print('\n'.join(doc))
    n = 0
    for i, l in enumerate(lines, 1):
        if pat.search(l):
            print(f'  {i}: {l.strip()[:170]}'); n += 1
            if n >= 10: break
