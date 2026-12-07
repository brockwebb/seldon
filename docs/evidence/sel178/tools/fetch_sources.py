"""SEL-180: fetch named sources into the Library inbox, one file per URL, and append MANIFEST.tsv rows."""
import hashlib
import sys
import urllib.request
from pathlib import Path

DEST = Path(sys.argv[1])
PAIRS = [a.split("=", 1) for a in sys.argv[2:]]  # name=url

DEST.mkdir(parents=True, exist_ok=True)
for name, url in PAIRS:
    req = urllib.request.Request(url, headers={"User-Agent": "seldon-prior-art-fetch/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
            final = r.geturl()
            code = r.status
    except Exception as e:  # report every failure; nothing is swallowed
        print(f"FAIL {name} {url} {type(e).__name__}: {e}")
        continue
    (DEST / name).write_bytes(data)
    print(f"{code} {len(data)} {hashlib.sha256(data).hexdigest()} {name} {final}")
