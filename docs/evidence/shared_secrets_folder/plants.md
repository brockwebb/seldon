# What the two default folders cost before a launch

**SEL-320, 2026-12-26.** Each guarded folder is tried by 32 planted calls, each a child process. Two folders are 64 more.

`PYTHONPATH=$PWD python docs/evidence/shared_secrets_folder/plants.py`, with other work running:

| How | Seconds for one folder | Load, 10 cores |
|---|---|---|
| One at a time (before) | 42.4 | 37 |
| Two at a time (now) | 21.8 | 34 |

- The two default folders therefore take about as long as one folder did: some 45 seconds at that load. A project pays it once, on its first pass
  after a release or a changed list.
- **Four at a time was tried first.** Six test workers at four each were running when the load reached 85, though other work ran beside them. Every
  project tries its limits after a release, so the same could happen there.
