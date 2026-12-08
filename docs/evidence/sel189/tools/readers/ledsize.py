import subprocess, os
R = '/Users/brock/GitHub/squiddy'
fs = subprocess.run(['git', '-C', R, 'ls-files', 'graphs/library/ledger'], capture_output=True, text=True).stdout.split()
print('tracked ledger files', len(fs), 'bytes', sum(os.path.getsize(os.path.join(R, f)) for f in fs if os.path.exists(os.path.join(R, f))))
