# SEL-201: every use of "library" in `seldon/`, classified (Part A step 1)

**Produced by:** `docs/evidence/sel201/uses_table.py` (run on a `git archive` copy of the base commit `7926ad8b` in
`/tmp/sel201_red`, so the table is of what there was to rename). Rules apply in order, the first match classifying the
line; the last rule takes what is left. Classes below are what the task's step 1 names.

**What changed, by class.**

- **The arm** (`seldon prior-art search --library`, the MCP tool's `arm: library`, the query log's `arm: library`):
  renamed `--graphs` / `graphs`. `--library` is kept as a hidden flag only so it is refused in one line naming
  `--graphs` and AD-036-R59 (`pa.LIBRARY_FLAG_REFUSED`); `run_search("library", ...)` (the MCP path) is refused the
  same way. `--graph NAME` is unchanged.
- **The receipt grammar:** the reader takes `graph receipt:` and `library receipt:` (and both in a correction line,
  R41), parsing both to kind `graph` and keeping each line's words in `raw`; the writer (`Library.receipt`) writes only
  `graph receipt:`. A verdict's ledger payload now names kind `graph`; older ledger lines keep `library`.
- **The config key:** `prior_art.graphs` is read, `prior_art.library` is still read alone, and a block naming both is
  refused naming both (`graphs_block`, AD-036-R61). `seldon.yaml` keeps `library` here: the promoted release
  (`7b04458e`, `python -m seldon release status` on 2026-12-08) has `"library"` in `_REQUIRED` and would refuse a
  `seldon.yaml` that has only `graphs`. The switch is a follow-up task, filed by this one.
- **Printed lines:** registration's look prints `Graphs:` (was `Library:`); `seldon go`'s backlog says "graph hits",
  its own-graphs notice and `seldon verify`'s check say "graph arm"; the verdict work's step 3 says `--graphs`;
  `PriorArtError` texts say "graph" for the arm's graphs. The registration outcome key `library_look` is `graphs_look`
  (read only by `seldon/mcp_server.py`).
- **Internal identifiers** (`Library`, `Libraries`, `library_plan`, `Settings.library_*`, `_verify_library`, parameters
  named `library`): kept. They are not user-facing, and 34 test files stand in for the arm by replacing
  `pa.Library` / `pa.Libraries` (the comment at `Libraries._make`); renaming them changes no name a person or session
  types or reads. Recorded so a later reader does not take them for a miss.
- **Another meaning, kept:** squiddy's `library` graph (its directory name `graphs/library`, the `graph library` in
  receipts, "the shared library" in measurements), Python's standard library and third-party libraries, and macOS
  `~/Library/LaunchAgents`. The task says squiddy's graph name and path are squiddy's.

**Outside `seldon/`, not renamed, and why:** `scripts/sel089/render_tasks.py:93` and `scripts/sel037/proof.py` are
one-off scripts of finished tasks (SEL-089, SEL-037) and are not run again; `docs/decisions/register/*` and
`governed/ledger/events.jsonl` are records, and history is not rewritten; every `library receipt:` line in `docs/`
and `cc_tasks/` stays as written (the task's "What NOT to do").

210 mentions in 24 files (`grep -rn -i library seldon/` at the base commit)

| Class | Mentions | What this task did |
|---|---:|---|
| another meaning: Python's standard library / a third-party library | 13 | kept |
| another meaning: macOS ~/Library | 4 | kept |
| another meaning: squiddy's `library` graph (its name or path) | 12 | kept |
| receipt grammar (reader takes both; writer writes `graph receipt:`) | 18 | renamed: new writer, both readers |
| config key `prior_art.library` | 15 | reader takes `graphs` or `library` (R61); seldon.yaml switch is a follow-up |
| the arm: CLI flag / MCP arm / query-log arm | 19 | renamed (`--graphs`, `graphs`); `--library` refused (R59) |
| printed line (registration look, go, verify, errors) | 36 | renamed |
| internal identifier (class, function, field, parameter) | 57 | kept: not user-facing; tests stand in for `Library` |
| comment or docstring naming the arm | 36 | renamed where it instructs a reader; history kept |

## Every mention

| File:line | Class | Text (truncated) |
|---|---|---|
| `seldon/release.py:29` | another meaning | Standard library only, and no import of any other seldon module: this runs before seldon's own imports decide  |
| `seldon/core/sync.py:105` | comment or docstring naming the arm | # SEL-130 (AD-036-R47): what the library look at registration showed a task; 'seldon go' reads it. |
| `seldon/core/verdict_work.py:21` | another meaning | count R, held in the library). No verdict is waived, no refused task's file is edited, and no note is removed  |
| `seldon/core/verdict_work.py:79` | comment or docstring naming the arm | #: library releases took over 10 minutes (SEL-039, 'scripts/sel089/verify_all.yaml'), and that one is left to  |
| `seldon/core/verdict_work.py:407` | the arm | "3. Run the internal and library arms ('seldon prior-art search --internal', '--library'), one query at a time |
| `seldon/core/req_trace.py:4` | another meaning | files with the standard library's 'ast' (no import, no collection: a file that does not import still traces, a |
| `seldon/core/recall.py:19` | another meaning | the same cycle is ReMe (arXiv 2512.10696, in the squiddy library: retrieval, reranking and |
| `seldon/core/wildmatch.py:12` | another meaning | **Why a translation and not a library.** 'fnmatch''s '*' crosses '/' (so 'for_operator/*.md' would take |
| `seldon/core/wildmatch.py:14` | another meaning | library. 'pathspec''s 'gitwildmatch' is the library form; Section 8 (lean stack) asks a dependency to earn its |
| `seldon/core/decisions.py:79` | another meaning | #: English (1976), cited from knowledge and not in the library; the library holds the coreference framing, "fi |
| `seldon/core/adopt.py:235` | another meaning | ln -s {plist_path} ~/Library/LaunchAgents/{label}.plist |
| `seldon/core/adopt.py:236` | another meaning | launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/{label}.plist |
| `seldon/core/desktop_commit.py:74` | printed line | (AD-036 ADDENDUM 05). Verification is not run here: it costs library searches, and registration |
| `seldon/core/gate_reach_hook/sitecustomize.py:221` | another meaning | # The standard library asks 'os.stat in os.supports_dir_fd' and the like to choose a code path (shutil.rmtree, |
| `seldon/core/gate_record_rule.py:19` | another meaning | imports only the standard library. **One departure, recorded in SEL-196's RESULT:** 'coverage_decision' takes  |
| `seldon/core/gate_budget.py:34` | another meaning | Statistical process control as held: Shewhart 1931 ('shewhart1931economic', held as OCR in factory's library)  |
| `seldon/core/prior_art.py:4` | another meaning | seldon prior-art search --library "<query>"    # the squiddy library graph, in-process |
| `seldon/core/prior_art.py:15` | receipt grammar | against: a library receipt names the index release and its sha256; an internal receipt names the |
| `seldon/core/prior_art.py:23` | receipt grammar | - library receipt: query "<q>" \| release <export file> sha256:<64 hex> \| rows <row id>, <row id> |
| `seldon/core/prior_art.py:51` | comment or docstring naming the arm | **Dependencies.** The library arm and the ledger write import squiddy lazily; everything else is |
| `seldon/core/prior_art.py:52` | another meaning | the standard library, PyYAML and git. |
| `seldon/core/prior_art.py:83` | receipt grammar | #: AD-036-R19 (SEL-029 Part A, SEL-028): a library receipt whose named release cannot be rebuilt, every one of |
| `seldon/core/prior_art.py:84` | comment or docstring naming the arm | #: rows a release the library still carries contains (the served one first). The receipt is not rewritten in t |
| `seldon/core/prior_art.py:90` | config key `prior_art.library` | #: 'prior_art.library.superseded_releases' is not set. Each costs one pass over the library's corpus checkpoin |
| `seldon/core/prior_art.py:99` | receipt grammar | _RECEIPT_START_RE = re.compile(r"^\s*[-*]\s+(library\|internal\|web)\s+receipt:\s*(.*)$", |
| `seldon/core/prior_art.py:102` | comment or docstring naming the arm | #: AD-036-R21 (SEL-036): '\| graph <name> \|' names the library graph a receipt's rows came from. Optional: a  |
| `seldon/core/prior_art.py:103` | config key `prior_art.library` | #: without it names the FIRST graph 'prior_art.library.graph' lists, which is the only graph every receipt wri |
| `seldon/core/prior_art.py:104` | another meaning | #: before R21 could name (squiddy's library), so each of them verifies as it did. AD-036-R26 (SEL-039): anothe |
| `seldon/core/prior_art.py:119` | receipt grammar | #: '<member path>:<line> sha256:<64 hex> \| reason <text> \| <library\|internal\|web> receipt: <R1 body>'; the |
| `seldon/core/prior_art.py:123` | receipt grammar | r"(library\|internal\|web) receipt:\s*(.*)$", re.IGNORECASE) |
| `seldon/core/prior_art.py:158` | internal identifier | library_graph: Path |
| `seldon/core/prior_art.py:159` | internal identifier | library_k: int |
| `seldon/core/prior_art.py:161` | internal identifier | library_superseded_releases: int |
| `seldon/core/prior_art.py:170` | config key `prior_art.library` | #: AD-036-R21 (SEL-036): every library graph, '((name, path), ...)' in the order 'library.graph' lists them; t |
| `seldon/core/prior_art.py:171` | internal identifier | #: first is 'library_graph'. A graph's name is its directory's name, unique across the list. Empty only for a |
| `seldon/core/prior_art.py:172` | internal identifier | #: Settings built by hand (tests), which then means 'library_graph' alone. |
| `seldon/core/prior_art.py:173` | internal identifier | library_graphs: tuple = () |
| `seldon/core/prior_art.py:195` | config key `prior_art.library` | _REQUIRED = ("log", "internal_roots", "internal", "library", "gate") |
| `seldon/core/prior_art.py:199` | comment or docstring naming the arm | #: AD-036-R25 (SEL-039): a project's own library graphs, declared. Per project like the baseline: a referencin |
| `seldon/core/prior_art.py:295` | receipt grammar | '.claude/worktrees/squiddy', which does not exist, so every sibling receipt and every library receipt verified |
| `seldon/core/prior_art.py:321` | config key `prior_art.library` | the CORPUS (internal_roots[].path, library.graph) is the machine's and resolves against the |
| `seldon/core/prior_art.py:337` | config key `prior_art.library` | internal, library, gate = block["internal"], block["library"], block["gate"] |
| `seldon/core/prior_art.py:340` | config key `prior_art.library` | ("library", library, ("graph", "k")), |
| `seldon/core/prior_art.py:362` | config key `prior_art.library` | graphs = library_graphs_of(library["graph"], lambda p: at(corpus_dir, p), where) |
| `seldon/core/prior_art.py:368` | internal identifier | own = library_graphs_of(block[OWN_GRAPHS_KEY], lambda p: at(own_repo, p), |
| `seldon/core/prior_art.py:378` | internal identifier | library_graph=graphs[0][1], library_graphs=graphs, library_k=int(library["k"]), |
| `seldon/core/prior_art.py:379` | config key `prior_art.library` | library_superseded_releases=int(library.get("superseded_releases", |
| `seldon/core/prior_art.py:468` | config key `prior_art.library` | def library_graphs_of(value, resolve, where: str = "seldon.yaml prior_art", key: str = "library.graph") -> tup |
| `seldon/core/prior_art.py:469` | config key `prior_art.library` | """'library.graph' (or 'own_graphs') as '((name, path), ...)': one path, or a list of them searched together |
| `seldon/core/prior_art.py:470` | comment or docstring naming the arm | (AD-036-R21, R25). A graph's name is its directory's name ('library', 'seldon-biblio'); a receipt names it, so |
| `seldon/core/prior_art.py:487` | comment or docstring naming the arm | '<exports_dir>/<artifact_stem>.json' ('squiddy.serve.ExportBackend', the file the library arm's search loads), |
| `seldon/core/prior_art.py:505` | comment or docstring naming the arm | directory), else why not. The library arm's search needs it beside the export. Never raises.""" |
| `seldon/core/prior_art.py:542` | internal identifier | def library_plan(s: Settings) -> dict: |
| `seldon/core/prior_art.py:543` | printed line | """The library arm's graphs for this project, in search order (AD-036-R25): |
| `seldon/core/prior_art.py:547` | config key `prior_art.library` | 2. shared: the graphs 'library.graph' lists, less every graph inside the referenced project's repository; |
| `seldon/core/prior_art.py:566` | internal identifier | listed = s.library_graphs or ((s.library_graph.name, s.library_graph),) |
| `seldon/core/prior_art.py:571` | another meaning | # A listed graph in this project's own repository is its own (seldon's seldon-biblio, squiddy's library). |
| `seldon/core/prior_art.py:585` | printed line | raise PriorArtError(f"the library arm's graphs for {s.project_dir} name two graphs with one directory name: " |
| `seldon/core/prior_art.py:590` | internal identifier | reachable[s.library_graph.name] = Path(s.library_graph).resolve() |
| `seldon/core/prior_art.py:597` | printed line | the library arm can read (a served export AND a served index); None otherwise. Names each graph and what it la |
| `seldon/core/prior_art.py:614` | printed line | return (f"the project has {len(dirs)} graph(s) of its own and the prior-art library arm can read none, so its  |
| `seldon/core/prior_art.py:615` | printed line | f"library searches never reach its own literature (AD-036-R27): " + "; ".join(lacking)) |
| `seldon/core/prior_art.py:948` | comment or docstring naming the arm | #: The library graph's export register: one row per release, carrying the first 16 hex of the release's sha256 |
| `seldon/core/prior_art.py:958` | internal identifier | class Library: |
| `seldon/core/prior_art.py:959` | comment or docstring naming the arm | """The library arm: squiddy's served 'search' verb, in-process (AD-036-R3), and any older release a receipt na |
| `seldon/core/prior_art.py:960` | comment or docstring naming the arm | rebuilt from the library's own checkpoints (AD-036 ADDENDUM 06).""" |
| `seldon/core/prior_art.py:964` | internal identifier | #: The graph this arm searches (AD-036-R21): one of 's.library_graphs'; the first when not named. |
| `seldon/core/prior_art.py:965` | internal identifier | self.path = Path(graph) if graph is not None else s.library_graph |
| `seldon/core/prior_art.py:972` | internal identifier | #: because each holds a dense matrix the size of the served one; '_verify_library' orders its work by release. |
| `seldon/core/prior_art.py:979` | comment or docstring naming the arm | # The library search is local; nothing here may reach a network (PA-001: Network none). |
| `seldon/core/prior_art.py:983` | another meaning | # let the tokenizer library warn on every fork. |
| `seldon/core/prior_art.py:987` | comment or docstring naming the arm | """The library graph's squiddy 'Graph', loaded once.""" |
| `seldon/core/prior_art.py:993` | printed line | raise PriorArtError(f"the library arm needs squiddy installed in this interpreter " |
| `seldon/core/prior_art.py:996` | printed line | raise PriorArtError(f"{RELEASE_UNAVAILABLE}: library graph " |
| `seldon/core/prior_art.py:1023` | the arm | """The served release's top-k: the receipt 'search --library' prints, and verification's current-release |
| `seldon/core/prior_art.py:1027` | internal identifier | res = self.verbs().search(query, k=k or self.s.library_k) |
| `seldon/core/prior_art.py:1031` | printed line | raise PriorArtError(f"{RELEASE_UNAVAILABLE}: library graph {self.name} has no served index: {exc}") from exc |
| `seldon/core/prior_art.py:1033` | printed line | raise PriorArtError(f"{RELEASE_UNAVAILABLE}: library search failed: {res['error']}") |
| `seldon/core/prior_art.py:1045` | comment or docstring naming the arm | """Where the library keeps its release exports (the graph's 'exports_dir').""" |
| `seldon/core/prior_art.py:1052` | printed line | raise PriorArtError(f"{RELEASE_UNAVAILABLE}: release {release!r} is not a file name in the library's " |
| `seldon/core/prior_art.py:1115` | internal identifier | res = idx.search(query, k or self.s.library_k) |
| `seldon/core/prior_art.py:1151` | comment or docstring naming the arm | the database does not hash to its manifest, as 'Index.open' refuses it. Cached for this Library. |
| `seldon/core/prior_art.py:1162` | printed line | raise PriorArtError(f"the library declares no index ({exc})") from exc |
| `seldon/core/prior_art.py:1177` | comment or docstring naming the arm | """The releases the library's export register carries, newest first: '[{release, sha16}]' (AD-036-R19).""" |
| `seldon/core/prior_art.py:1182` | comment or docstring naming the arm | the register's 'sha16'; its rows are rebuilt from the library's checkpoints ('release_row_ids'). Cached. |
| `seldon/core/prior_art.py:1199` | comment or docstring naming the arm | """Resolve a receipt whose release cannot be rebuilt against the releases the library still carries |
| `seldon/core/prior_art.py:1200` | internal identifier | (AD-036-R19): the served release first, then up to 'library_superseded_releases' register releases, newest |
| `seldon/core/prior_art.py:1224` | internal identifier | for r in others[:max(0, self.s.library_superseded_releases)]: |
| `seldon/core/prior_art.py:1239` | receipt grammar | return (f'- library receipt: query "{result["query"]}" \| {graph}release {result["release"]} ' |
| `seldon/core/prior_art.py:1244` | comment or docstring naming the arm | """The library graphs of one project, searched together (AD-036-R21, SEL-036), in AD-036-R25's order (SEL-039) |
| `seldon/core/prior_art.py:1247` | comment or docstring naming the arm | Each graph is its own 'Library' (its own served index, release and register), so a result, a receipt and a |
| `seldon/core/prior_art.py:1251` | config key `prior_art.library` | Verification routes each receipt to the graph it names ('for_graph'), the first graph 'library.graph' lists wh |
| `seldon/core/prior_art.py:1256` | internal identifier | self.plan = library_plan(s) |
| `seldon/core/prior_art.py:1257` | config key `prior_art.library` | #: An unnamed receipt's graph: the first 'library.graph' lists, as AD-036-R21 rules, whatever is searched firs |
| `seldon/core/prior_art.py:1258` | internal identifier | self.default = s.library_graph.name |
| `seldon/core/prior_art.py:1276` | internal identifier | def _make(self, name: str, path: Path) -> Library: |
| `seldon/core/prior_art.py:1277` | internal identifier | # The first listed graph is 'Library(s)''s own default ('s.library_graph'), so it is built exactly as every |
| `seldon/core/prior_art.py:1278` | comment or docstring naming the arm | # caller before R21 built the arm: one argument. Tests that stand in for the arm by replacing 'Library' keep |
| `seldon/core/prior_art.py:1280` | internal identifier | if Path(path).resolve() == Path(self.s.library_graph).resolve() and name == self.s.library_graph.name: |
| `seldon/core/prior_art.py:1281` | internal identifier | return Library(self.s) |
| `seldon/core/prior_art.py:1282` | internal identifier | return Library(self.s, path, name) |
| `seldon/core/prior_art.py:1297` | printed line | raise PriorArtError(f"{RELEASE_UNAVAILABLE}: the receipt names library graph {name!r}, which is not one of " |
| `seldon/core/prior_art.py:1310` | printed line | raise PriorArtError(f"{RELEASE_UNAVAILABLE}: library graph {name!r} names {path}, which holds no " |
| `seldon/core/prior_art.py:1314` | internal identifier | def for_graph(self, name: str \| None) -> Library: |
| `seldon/core/prior_art.py:1324` | comment or docstring naming the arm | """One result per graph, in search order: the Library result, or '{graph, query, error}'; each carries the |
| `seldon/core/prior_art.py:1348` | comment or docstring naming the arm | itself; a host whose exports another squiddy held is named by 'Library._export_exists').""" |
| `seldon/core/prior_art.py:1380` | comment or docstring naming the arm | """Rebuild the library index of the release whose export hashes to 'sha256', in 'work', encoding nothing. |
| `seldon/core/prior_art.py:1483` | printed line | raise PriorArtError(f"{unavailable}: the library declares no index ({exc})") from exc |
| `seldon/core/prior_art.py:1532` | another meaning | which is what seldon has read since AD-036 ADDENDUM 06. The known limit (AD-036-R30): for squiddy's library 3  |
| `seldon/core/prior_art.py:1848` | receipt grammar | kind: str                # library \| internal \| web \| unknown |
| `seldon/core/prior_art.py:1853` | comment or docstring naming the arm | #: The library graph the receipt names (AD-036-R21); None names the first graph listed. |
| `seldon/core/prior_art.py:1877` | receipt grammar | return self.kind in ("library", "internal") and not (self.rows or self.hits) |
| `seldon/core/prior_art.py:1911` | receipt grammar | if r.kind == "library": |
| `seldon/core/prior_art.py:1959` | receipt grammar | "<library\|internal\|web> receipt: <receipt>") |
| `seldon/core/prior_art.py:2006` | receipt grammar | error="a receipt is 'library receipt:', 'internal receipt:' or " |
| `seldon/core/prior_art.py:2107` | internal identifier | library: "Libraries \| Library \| None" = None, include_addenda: bool = True) -> Verdict: |
| `seldon/core/prior_art.py:2120` | internal identifier | owned = library is None |
| `seldon/core/prior_art.py:2121` | internal identifier | library = library or Libraries(s) |
| `seldon/core/prior_art.py:2150` | receipt grammar | problems.append("External carries only web receipts; at least one library receipt is " |
| `seldon/core/prior_art.py:2159` | receipt grammar | _verify_library([r for r in receipts if r.kind == "library" and not r.status], s, library) |
| `seldon/core/prior_art.py:2162` | internal identifier | library.close()       # a rebuilt release's temporary index goes with the Library that built it |
| `seldon/core/prior_art.py:2237` | internal identifier | def _verify_library(receipts: list, s: Settings, library) -> None: |
| `seldon/core/prior_art.py:2238` | receipt grammar | """Each library receipt re-run in the GRAPH it names (AD-036-R21), against the release it names. |
| `seldon/core/prior_art.py:2240` | internal identifier | 'library' is a 'Libraries' (every listed graph; a receipt that names none goes to the first) or a single |
| `seldon/core/prior_art.py:2241` | comment or docstring naming the arm | 'Library'-like object, which then answers every receipt, as before R21. A receipt naming a graph the list does |
| `seldon/core/prior_art.py:2243` | internal identifier | if not hasattr(library, "for_graph"): |
| `seldon/core/prior_art.py:2244` | internal identifier | _verify_library_one(receipts, s, library) |
| `seldon/core/prior_art.py:2248` | internal identifier | groups.setdefault(r.graph or library.default, []).append(r) |
| `seldon/core/prior_art.py:2251` | internal identifier | lib = library.for_graph(name) |
| `seldon/core/prior_art.py:2256` | internal identifier | _verify_library_one(rs, s, lib) |
| `seldon/core/prior_art.py:2259` | internal identifier | def _verify_library_one(receipts: list, s: Settings, library: Library) -> None: |
| `seldon/core/prior_art.py:2260` | receipt grammar | """Each library receipt re-run against the release it NAMES (AD-036-R2, R3; ADDENDUM 06), in one graph. |
| `seldon/core/prior_art.py:2263` | internal identifier | 'library.search_release', which rebuilds the named release when its export is on disk with the named digest an |
| `seldon/core/prior_art.py:2271` | internal identifier | r.detail = f"not returned in the top {s.library_k}: {', '.join(missing[:5])}" |
| `seldon/core/prior_art.py:2276` | the arm | log_query(s, {"arm": "library", "purpose": "verify", "query": res["query"], |
| `seldon/core/prior_art.py:2287` | internal identifier | res = library.search(query) |
| `seldon/core/prior_art.py:2300` | internal identifier | res = library.search_release(query, release, sha) |
| `seldon/core/prior_art.py:2303` | internal identifier | _resolve_superseded(r, str(exc), served_error, library) |
| `seldon/core/prior_art.py:2310` | internal identifier | def _resolve_superseded(r: Receipt, why: str, served_error: str \| None, library: Library) -> None: |
| `seldon/core/prior_art.py:2311` | receipt grammar | """A library receipt whose release cannot be rebuilt ('why'), resolved before it fails (AD-036-R19, SEL-028). |
| `seldon/core/prior_art.py:2313` | comment or docstring naming the arm | It is 'pass (superseded)' when a release the library still carries holds every row it lists ('resolve_supersed |
| `seldon/core/prior_art.py:2321` | internal identifier | got = library.resolve_superseded(r.rows, exclude_sha256=r.sha256) |
| `seldon/core/filing_look.py:1` | comment or docstring naming the arm | """The look at filing (SEL-130, AD-036-R47): registration runs the library arm on the task's subject, bounded, |
| `seldon/core/filing_look.py:6` | comment or docstring naming the arm | own history in front of whoever files. The library arm (AD-036-R3, R25: the project's own graphs, then the sha |
| `seldon/core/filing_look.py:10` | another meaning | **The bound.** One library query took 48.7 s on factory-kg and the shared library (FCT-14), 28 to 29 s per gra |
| `seldon/core/filing_look.py:23` | internal identifier | '{"done": true}'. 'prior_art.filing_look.command' replaces it (tests stand a script in for the library). |
| `seldon/core/filing_look.py:37` | another meaning | #: Seconds the arm may take at registration. Basis: one query took 48.7 s on factory-kg and the shared library |
| `seldon/core/filing_look.py:41` | config key `prior_art.library` | #: Hits printed per graph; the arm returns 'library.k' (20) documents, and a filer reads the top few. |
| `seldon/core/filing_look.py:111` | internal identifier | """'(names searched, [{name, why}] not searched)': the arm's own-then-shared order ('library_plan'), keeping o |
| `seldon/core/filing_look.py:115` | internal identifier | plan = pa.library_plan(s) |
| `seldon/core/filing_look.py:152` | another meaning | continue                    # a partial last line at the bound, or noise a library printed |
| `seldon/core/filing_look.py:167` | printed line | """The registration output's 'Library:' block.""" |
| `seldon/core/filing_look.py:171` | printed line | lines.append(f"Library: timed out after {look['timeout_s']} s (prior_art.{CONFIG_KEY}.timeout_s); " |
| `seldon/core/filing_look.py:174` | printed line | lines.append(f"Library: not searched ({res['not_searched']}; AD-036-R47).") |
| `seldon/core/filing_look.py:176` | printed line | lines.append(f"Library: the look failed ({res['error']}); registration goes on (AD-036-R47).") |
| `seldon/core/filing_look.py:180` | printed line | lines.append(f"Library: {len(found)} hit(s) for \"{res['query']}\" from {', '.join(graphs)} " |
| `seldon/core/filing_look.py:188` | printed line | lines.append(f"Library: no hit for \"{res['query']}\" ({res['seconds']} s).") |
| `seldon/core/filing_look.py:218` | printed line | "not_searched": "no library graph with a served export: " |
| `seldon/core/gate_recorder_plugin.py:6` | another meaning | seldon (the gate runs in the project's own interpreter, which need not have seldon installed): the standard li |
| `seldon/core/merge_rule.py:19` | another meaning | graph, a child process or the clock, and the module imports only the standard library. The round reads the fac |
| `seldon/core/governing_commit.py:216` | internal identifier | def verify(project_dir: Path, config: dict, pending: list[Pending], library=None) -> tuple[list, list[str]]: |
| `seldon/core/governing_commit.py:221` | internal identifier | the baseline is grandfathered). ''library'' replaces the library arm (tests). |
| `seldon/core/governing_commit.py:230` | internal identifier | library = library or pa.Libraries(s) |
| `seldon/core/governing_commit.py:235` | internal identifier | v = pa.verify_note(Path(project_dir) / pn.note, s, internal=internal, library=library) |
| `seldon/core/governing_commit.py:272` | internal identifier | def verify_missing(project_dir: Path, config: dict, holds: list, library=None, *, |
| `seldon/core/governing_commit.py:293` | comment or docstring naming the arm | called from MCP and from the reconciler inside a pass, which should not wait on a verify that rebuilds old lib |
| `seldon/core/governing_commit.py:319` | internal identifier | # 'library=None' lets 'verify_note' own the arm and close it (a rebuilt release's temporary index goes with |
| `seldon/core/governing_commit.py:322` | internal identifier | library=library), timeout_s) |
| `seldon/models.py:37` | another meaning | **Dependencies.** Standard library and PyYAML only, so 'import seldon.models' costs nothing in a |
| `seldon/commands/cc.py:1875` | comment or docstring naming the arm | # SEL-130 (AD-036-R47, ADDENDUM 25 ruling 5): the look at filing. The library arm on the task's subject, bound |
| `seldon/commands/cc.py:1915` | printed line | "library_look": look_text, "reference_class": reference_text, |
| `seldon/commands/cc.py:2003` | comment or docstring naming the arm | # untracked one. The library form raises instead, because a 'SystemExit' inside an |
| `seldon/commands/dispatch.py:1443` | another meaning | click.echo(f"  3. ln -s {out['plist_path']} ~/Library/LaunchAgents/{label}.plist && " |
| `seldon/commands/dispatch.py:1444` | another meaning | f"launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/{label}.plist") |
| `seldon/commands/go.py:707` | printed line | prior-art library arm cannot read, so its library searches never reach its own literature; else None. Never |
| `seldon/commands/go.py:724` | printed line | #: Open task states, for the backlog's list of tasks filed against library hits with no '**Prior art:**' line. |
| `seldon/commands/go.py:750` | printed line | holding nothing; each corrected when next amended or by backlog work) and the open tasks filed against library |
| `seldon/commands/go.py:784` | printed line | lines.append(f"{len(shown)} task(s) filed against library hits with no '**Prior art:**' line saying why " |
| `seldon/commands/go.py:1300` | comment or docstring naming the arm | # Section 5.2 — own graphs the prior-art library arm cannot read (AD-036-R27), only when there are such |
| `seldon/commands/go.py:1305` | printed line | # Section 5.25 — notes without a passing verdict and tasks filed against library hits (SEL-130, AD-036-R45, R4 |
| `seldon/commands/verify.py:367` | printed line | because a verification re-runs library searches (seconds each) and 'verify' must stay cheap. |
| `seldon/commands/verify.py:409` | printed line | prior-art library arm can read none of its own graphs (a served export and a served index), so its library sea |
| `seldon/commands/verify.py:421` | printed line | summary="the library arm reads this project's own graphs first, or it has none " |
| `seldon/commands/prior_art.py:4` | the arm | seldon prior-art search --library "<query>" [--graph NAME ...] [--project DIR] [--json] |
| `seldon/commands/prior_art.py:53` | the arm | Library arm (AD-036-R25, R26): without 'graphs', the project's own graphs first, then the shared list less the |
| `seldon/commands/prior_art.py:82` | the arm | elif arm == "library": |
| `seldon/commands/prior_art.py:92` | printed line | raise pa.PriorArtError("no library graph answered: " |
| `seldon/commands/prior_art.py:99` | the arm | pa.log_query(s, {"arm": "library", "purpose": "search", "query": query, "graph": res["graph"], |
| `seldon/commands/prior_art.py:105` | internal identifier | "receipt": pa.Library.receipt(res), |
| `seldon/commands/prior_art.py:109` | the arm | pa.log_query(s, {"arm": "library", "purpose": "search", "query": query, "graph": res["graph"], |
| `seldon/commands/prior_art.py:196` | the arm | @click.option("--library", "arm", flag_value="library", |
| `seldon/commands/prior_art.py:197` | the arm | help="The library graphs: the project's own first, then the shared list (AD-036-R25).") |
| `seldon/commands/prior_art.py:199` | the arm | help="Library arm: search exactly this graph instead (repeatable): one of the project's graphs by name, " |
| `seldon/commands/prior_art.py:212` | the arm | raise click.UsageError("choose --internal or --library") |
| `seldon/commands/prior_art.py:213` | the arm | if graphs and arm != "library": |
| `seldon/commands/prior_art.py:214` | the arm | raise click.UsageError("--graph names a library graph; use it with --library") |
| `seldon/commands/prior_art.py:231` | another meaning | for g in out.get("graphs") or [{"graph": "library", **out}]: |
| `seldon/mcp_server.py:1662` | another meaning | # been overridden), the library's guard is told the question is settled. |
| `seldon/mcp_server.py:1762` | printed line | if outcome.get("library_look"): |
| `seldon/mcp_server.py:1763` | printed line | lines.append(outcome["library_look"])              # SEL-130 (AD-036-R47): the look at filing |
| `seldon/mcp_server.py:1815` | printed line | if out.get("library_look"): |
| `seldon/mcp_server.py:1816` | printed line | lines.append(out["library_look"])              # SEL-130 (AD-036-R47): the look at filing |
| `seldon/mcp_server.py:2501` | the arm | arnold, icsp_notebook, Wintermute, the 2026-10-03 audit, at their HEAD commits), 'library' |
| `seldon/mcp_server.py:2502` | comment or docstring naming the arm | (the literature: the project's OWN graphs first, then the shared library list; a graph another |
| `seldon/mcp_server.py:2511` | the arm | arm: internal, library or both. |
| `seldon/mcp_server.py:2517` | the arm | graphs: Library arm only: search exactly these graphs instead of the project's own and the shared list, |
| `seldon/mcp_server.py:2523` | the arm | arms = ("internal", "library") if arm == "both" else (arm,) |
| `seldon/mcp_server.py:2529` | the arm | graphs=tuple(graphs or ()) if a == "library" else ()) |
| `seldon/mcp_server.py:2538` | comment or docstring naming the arm | # AD-036-R21: one block per library graph, each with its own release; R25: own first, labelled |
| `seldon/mcp_server.py:2539` | another meaning | for g in r.get("graphs") or [{"graph": "library", **r}]: |
