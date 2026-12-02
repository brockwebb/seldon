# SEL-092 Part B: what is already known outside this repository, from held copies

**How the sources were held.** Every external source below was fetched by seldon-biblio's own fetcher
(`scripts/sel037/fetch.py`, SEL-037: robots.txt read for every origin before any request, the allowlist checked on
every redirect hop, raw bytes and a form-feed text derivative written under the graph's archive root
`~/kg-archive/seldon-biblio/docs/{raw,text}`), driven by `docs/evidence/sel091/fetch.yaml` with this task's Network
line verbatim. Each text was checked against a pattern from its title or first page (`expect`) before it was kept;
the checkpoint, with every URL, status, robots reading, held path and sha256, is
`docs/evidence/sel091/fetch_units.jsonl`, and the run's log is `fetch_progress.txt`. 21 requests, 15 targets,
14 held, 1 refused by its host, 0 failures. Every quotation below is copied from the held text, not from recall.

**Not yet admitted to the graph.** The bytes are in seldon-biblio's archive, which is the bibliography's held store,
but no release of `graphs/seldon-biblio` carries them yet: admitting them is a squiddy build and an install in the
primary, outside this task's Touches. So the design note cites them as web receipts with their held path and
sha256, and the library receipts it carries are the searches that show neither served graph held them before.
Their admission is follow-up work (the RESULT names it).

## 1. Held sources and what each says

| id | source | held as (archive root) | sha256 of the raw bytes | first-page check |
|---|---|---|---|---|
| fowler2005eventsourcing | M. Fowler, "Event Sourcing", 12 December 2005, martinfowler.com/eaaDev/EventSourcing.html | `docs/text/fowler2005eventsourcing__e21a1af752.txt` | `ff817ecc7b176c94...` | "Event Sourcing Capture all changes to an application state as a sequence of events. Martin Fowler 12 December 2005" |
| helland2015immutability | P. Helland, "Immutability Changes Everything", CIDR 2015 (CC BY 3.0, found in the text) | `docs/raw/helland2015immutability__bc81055223.pdf`, 6 pages | `788cbbaf36ee76fa...` | "Immutability Changes Everything Pat Helland Salesforce.com" |
| balakrishnan2012corfu | M. Balakrishnan et al., "CORFU: A Shared Log Design for Flash Clusters", NSDI 2012 | `docs/raw/balakrishnan2012corfu__6e0920ad96.pdf`, 14 pages | `46177642ac6d636b...` | "CORFU: A Shared Log Design for Flash Clusters Mahesh Balakrishnan" |
| doc_git_gitattributes | gitattributes(5), git-scm.com/docs/gitattributes | `docs/text/doc_git_gitattributes__8cbdbad76b.txt` | `4f9b38f47d31e3d9...` | page title "gitattributes" |
| doc_git_merge_file | git-merge-file(1) | `docs/text/doc_git_merge_file__5b57172059.txt` | `234b34153a862ac7...` | "git-merge-file - Run a three-way file merge" |
| doc_git_notes | git-notes(1) | `docs/text/doc_git_notes__ccb1f819ae.txt` | `9d7fd304142b2d79...` | page title "git-notes" |
| doc_git_worktree | git-worktree(1) | `docs/text/doc_git_worktree__b60b47425d.txt` | `1a4db352fcbb7f46...` | page title "git-worktree" |
| doc_gitrepository_layout | gitrepository-layout(5) | `docs/text/doc_gitrepository_layout__e381dbe2e0.txt` | `ede6bc85350f7355...` | page title "gitrepository-layout" |
| doc_git_update_ref | git-update-ref(1) | `docs/text/doc_git_update_ref__4569ba289c.txt` | `812c7e650afb4a22...` | "git-update-ref - Update the object name stored in a ref safely" |
| doc_git_commit_tree | git-commit-tree(1) | `docs/text/doc_git_commit_tree__ab1bb26837.txt` | `ce815ab75d1e3a14...` | "git-commit-tree - Create a new commit object" |
| doc_githooks | githooks(5) | `docs/text/doc_githooks__69bab27d9d.txt` | `c4fda39e46c22b88...` | page title "githooks" |
| doc_git_clone | git-clone(1) | `docs/text/doc_git_clone__ad1f69576c.txt` | `3d0df8b131ebcfea...` | "git-clone - Clone a repository into a new directory" |
| doc_sqlite_wal | SQLite, "Write-Ahead Logging", sqlite.org/wal.html | `docs/text/doc_sqlite_wal__d6f43ae05d.txt` | `f3467b530b883d4a...` | "Write-Ahead Logging Table Of Contents 1. Overview" |
| doc_sqlite_lockingv3 | SQLite, "File Locking And Concurrency In SQLite Version 3" | `docs/text/doc_sqlite_lockingv3__12420ca27c.txt` | `fa67031159fc0658...` | the page's lock-state list |

**Not held:**
- **J. Kreps, "The Log: What every software engineer should know about real-time data's unifying abstraction"**
  (LinkedIn Engineering, 2013). The URL the coordinator recalled answered HTTP 404 ("404 Resource at
  '/content/lem/engineering/us/en/distributed-systems/log-what-every-...'", checkpoint row `kreps2013log`). The host
  is on the allowlist; the page is gone from it. **From recall, not held; not relied on.**
- **Build or CI systems that keep their run journal inside or outside the repository they build.** Searched on
  OpenAlex (`docs/evidence/sel091/openalex_search.py`, output `openalex_search.txt`, four queries). The hits are CI
  failure studies, Bazel speed, a blockchain log service, and git tutorials; none states where a build's journal
  lives. Nothing held says it, so nothing in the decision rests on it.
- **Tango** (Balakrishnan et al., SOSP 2013, shared log): OpenAlex's only open copy is on dl.acm.org, which the
  fetcher does not ask (SEL-036 drew HTTP 403 there). CORFU, its predecessor, is held instead.

### 1.1 Where a log of record lives relative to the state it describes

- **Fowler:** "Event Sourcing ensures that all changes to application state are stored as a sequence of events. Not
  just can we query these events, we can also use the event log to reconstruct past states". And: "I find it useful
  to say that we are persisting two different things an application state and an event log." And: "Complete
  Rebuild: We can discard the application state completely and rebuild it by re-running the events from the event
  log on an empty application." The log and the state it produces are two persisted things; the state is derived.
- **Helland:** "Transaction logs record all the changes made to the database. High-speed appends are the only way to
  change the log. From this perspective, the contents of the database hold a caching of the latest record values in
  the logs. The truth is the log. The database is a cache of a subset of the log." And: "Accountants don't use
  erasers or they go to jail. All entries in a ledger remain in the ledger. Corrections can be made but only by
  making new entries in the ledger."
- **SQLite WAL:** the log is a separate file beside the database ("There is an additional quasi-persistent \"-wal\"
  file and \"-shm\" shared memory file associated with each database"), and it is checkpointed into the state: "A
  checkpoint operation takes content from the WAL file and transfers it back into the original database file." The
  journal and the state it describes are separate files with a defined transfer between them.

**What it says for seldon.** Seldon's store is the log and Neo4j is the state (`replay-check` rebuilds it). In all
three sources the log is kept apart from what it describes and moved into it by a defined step. None puts the log
inside a second versioned object (here, git's working tree, whose own history is a different log) that other
writers also change.

### 1.2 Concurrent appenders

- **SQLite WAL:** "Writers merely append new content to the end of the WAL file. Because writers do nothing that
  would interfere with the actions of readers, writers and readers can run at the same time. However, since there is
  only one WAL file, there can only be one writer at a time." And its limit: "All processes using a database must be
  on the same host computer; WAL does not work over a network filesystem."
- **SQLite locking:** "EXCLUSIVE An EXCLUSIVE lock is needed in order to write to the database file. Only one
  EXCLUSIVE lock is allowed on the file and no other locks of any kind are allowed to coexist with an EXCLUSIVE lock.
  In order to maximize concurrency, SQLite works to minimize the amount of time that EXCLUSIVE locks are held."
- **CORFU:** "To append data, a client first determines the next available position in the shared log – using a
  sequencer node as an optimization for avoiding contention with other appending clients". And: "the sequencer does
  not represent a single point of failure; it is merely an optimization to reduce contention in the system and is not
  required for either safety or progress."

**What it says for seldon.** One log, many appenders on one host, serialised by one short exclusive lock, is the
standard shape; the standard rule is to hold the writer's lock as briefly as possible. AD-034-R43 does the
serialising, but its round holds the lock across two hooked commits, a rebase, a dedupe commit and a register check
(SEL-079 ADDENDUM 01, section 2, item 3, confirmed): the opposite of SQLite's stated aim. It holds it that long only
because the merge round has to move the same file.

### 1.3 Merging two histories of one log, and keeping data beside a working tree

- **gitattributes, `union`:** "Run 3-way file level merge for text files, but take lines from both versions, instead
  of leaving conflict markers. This tends to leave the added lines in the resulting file in random order and the user
  should verify the result. Do not use this if you do not understand the implications." git-merge-file says the same
  of `--union`: conflicts are "resolved favouring ... lines from both". The driver's stated limit is order and
  verification, which is why AD-034-R7 checks the result (`union_invalid`) and why SEL-046 had to drop duplicated
  lines.
- **git-worktree:** a linked worktree shares "everything except per-worktree files such as HEAD, index, etc.", and
  "In general, all pseudo refs are per-worktree and all refs starting with refs/ are shared." So a ref under `refs/`
  is one thing across every worktree of a repository; a tracked file is one copy per worktree. gitrepository-layout
  says the same of the common directory: `refs` "is ignored (except refs/bisect, refs/rewritten and refs/worktree) if
  $GIT_COMMON_DIR is set and \"$GIT_COMMON_DIR/refs\" will be used instead."
- **git-update-ref:** "Given three arguments, stores the <new-oid> in the <ref> ... after verifying that the current
  value of the <ref> matches <old-oid>." That is a compare-and-swap on a ref, with no working tree, index or merge
  involved.
- **git-commit-tree:** "Creates a new commit object based on the provided tree object and emits the new commit object
  id on stdout." It is plumbing ("This is usually not what an end user wants to run directly. See git-commit[1]
  instead").
- **githooks:** "pre-commit This hook is invoked by git-commit[1], and can be bypassed with the --no-verify option";
  "post-commit This hook is invoked by git-commit[1]". The commit hooks are named as git-commit's (and git-merge's);
  commit-tree and update-ref are not among their invokers.
- **git-notes:** "Adds, removes, or reads notes attached to objects, without touching the objects themselves. By
  default, notes are saved to and read from refs/notes/commits". A note is keyed by the object it annotates; its
  merge strategies include `union` and `cat_sort_uniq`.
- **git-clone:** `--mirror` "maps all refs (including remote-tracking branches, notes etc.)"; a plain clone does not
  say it maps refs outside branches and tags, so a ref under another namespace needs a fetch refspec of its own.

**What it says for seldon.** Git already offers what the store needs without the working tree: a ref shared by every
worktree, a commit made by plumbing that no commit hook runs on, and a compare-and-swap update. The union driver the
store relies on today is documented as unordered and in need of verification. Notes are the wrong shape for a log
(they annotate objects one by one). A ref outside `refs/heads` and `refs/tags` must be fetched and pushed by name.

## 2. Internal arm (the registered repositories), one query at a time

Eleven queries, receipts verbatim in `docs/evidence/sel091/receipts_searches.txt` (queries 1 to 11). What they found:
- **The origin of the record commit.** ai-readiness-kg DN-006 ADDENDUM 03 section 4 (line 115): "The dispatcher's
  own finish event leaves the tree dirty, and nothing commits it." ADDENDUM 04 section 1 (line 16): "A line the
  dispatcher appends to the tracked event store is committed by the dispatcher in the same pass", with the CI pattern
  "a bot that commits the state files it writes" as its prior art. This is where every `record:` commit comes from.
  It ruled how to commit the tracked store; it did not weigh whether the store should be tracked.
- **The first defect of the class.** seldon `docs/design/2026-09-16_cadence.md` line 152: "because the event store is
  a tracked file, writing to it kept the tree dirty, which kept the refusal true."
- **One file across worktrees is already a ruling.** AD-034-R8 (`docs/design/AD-034_worktree_per_task_dispatch.md`
  line 43, register `00212`): "A file that must be one file across worktrees resolves to the primary checkout and is
  appended under its own flock." AD-036 ADDENDUM 08 (line 62) quotes git-worktree: "all refs starting with refs/ are
  shared". The store was never put under R8; each worktree keeps its own copy and merges it back.
- **The rulings that close the window** (AD-034 ADDENDUM 05, 09, 19; AD-038 ADDENDUM 11), hazbrief DN-027 ("The cause
  of `ff_refused` is not proven", 2026-11-11) and squiddy DN-057 (the round's line reaching main): the record of
  Part A's fix table, from the repositories' own side.
- **Nothing found** for `track_store` (0 hits), and no note in any repository proposes a ref, an orphan branch or
  notes for the store: the `orphan branch` and `git notes` hits are about orphan graph nodes, handoff notes and
  research notes.
- `event sourcing` hits are research notes and schema docs describing the graph as a projection of a log (ai-readiness-kg
  `docs/schema_v0.1.md` line 5; hazbrief HBD-303), consistent with section 1.1.

## 3. Library arm (seldon-biblio, then the shared library), one query at a time

Six queries (receipts 12 to 17 in `receipts_searches.txt`): `event sourcing`, `append-only log`, `write-ahead log`,
`union merge`, `shared log concurrent append`, `log of record`. Neither served graph holds any source on event
sourcing, write-ahead logs, shared logs or git's merge drivers. The one relevant row is seldon-biblio's RFC 9162
(`doc_rfc9162_1`: "A log is a single, append-only Merkle Tree of submitted certificate and precertificate entries"),
which concerns a log's structure, not where it lives or who appends. That gap is why section 1's sources were
fetched.
