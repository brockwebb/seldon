"""SEL-092 Part B: the external search for what the coordinator's recall did not name (build or CI systems that keep
their run journal inside or outside the repository they build; logs of record beside version control).

    python docs/evidence/sel091/openalex_search.py > docs/evidence/sel091/openalex_search.txt

One request per query to api.openalex.org (on the task's Network line), the top hits printed with their ids, DOIs and
open-access locations. Nothing is fetched beyond the search response. No contact address is sent (the operator's
privacy rule), so the polite pool is not used.
"""
import json
import urllib.parse
import urllib.request

QUERIES = [
    "continuous integration build log storage outside repository",
    "event sourcing event store version control git",
    "append-only log shared by concurrent writers",
    "storing metadata in git refs separate from working tree",
]
PER_PAGE = 8

for q in QUERIES:
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode({"search": q, "per-page": PER_PAGE})
    req = urllib.request.Request(url, headers={"User-Agent": "seldon-biblio/0.1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    print(f"\n## query: {q!r} ({data['meta']['count']} works; top {PER_PAGE})  {url}")
    for w in data["results"]:
        oa = (w.get("open_access") or {}).get("oa_url")
        print(f"- {w['id'].rsplit('/', 1)[-1]} | {w.get('publication_year')} | {w.get('display_name')} | doi {w.get('doi')} | oa {oa}")
