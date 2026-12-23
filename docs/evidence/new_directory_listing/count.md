# Which directory's listing an added file asks for (SEL-279, REVIEW-017 F-07)

Run on 2026-12-23 from the repository root: `python docs/evidence/new_directory_listing/count.py`. It takes the last 20
first-parent commits of main that added or deleted a code file outside the test roots, and counts the test files each
rule selects by listing alone, from `state/reach_table.json.gz` as committed.

- **parent:** the file's own directory (the code before SEL-279);
- **nearest:** the nearest directory above it that existed at the table's commit;
- **every:** every directory above it but the root (`Table.readers`).

```
table commit b44dbc6a5097011a58662d6fd7d502a64ea3ccad units 389 listed dirs 444
1 cbb1a0f722 files 1 parent 0 nearest 0 every 0 ['seldon/core/adopt_node.py']
2 19d52802fc files 1 parent 0 nearest 0 every 0 ['seldon/core/recurring_hold.py']
3 e25389926d files 1 parent 0 nearest 0 every 0 ['seldon/core/spend_investigation.py']
4 7982ab04ee files 1 parent 0 nearest 0 every 0 ['seldon/core/usage_limit.py']
5 f0db82cb28 files 1 parent 0 nearest 0 every 0 ['seldon/core/fix_first.py']
6 f319112ca5 files 1 parent 0 nearest 0 every 0 ['seldon/core/finish_rule.py']
7 03ce223b30 files 1 parent 0 nearest 0 every 0 ['seldon/core/gate_record_rule.py']
8 83064fe187 files 1 parent 0 nearest 0 every 0 ['seldon/core/merge_rule.py']
9 2561318ae6 files 1 parent 0 nearest 0 every 0 ['seldon/core/workspace_port.py']
10 063aaccb15 files 2 parent 0 nearest 0 every 0 ['seldon/commands/recall.py', 'seldon/core/record_recall.py']
11 41985ceaa8 files 1 parent 0 nearest 0 every 0 ['seldon/core/sessions_port.py']
12 02c698361f files 1 parent 0 nearest 0 every 0 ['seldon/core/gate_budget.py']
13 6e0ae6cc13 files 2 parent 0 nearest 0 every 0 ['seldon/core/gate_reach_hook/__init__.py', 'seldon/core/gate_reach_hook/sitecustomize.py']
14 b576053ea4 files 1 parent 0 nearest 0 every 0 ['seldon/core/gate_reach.py']
15 5f1579848f files 1 parent 0 nearest 0 every 0 ['seldon/core/filing_look.py']
16 b3947336ce files 1 parent 0 nearest 0 every 0 ['scripts/sel113_opt_ins.py']
17 26d30a1374 files 1 parent 0 nearest 0 every 0 ['scripts/sel112_sweep_dry_run.py']
18 0417443805 files 1 parent 0 nearest 0 every 0 ['seldon/commands/release.py']
19 cb9168617c files 1 parent 0 nearest 0 every 0 ['seldon/release.py']
20 ac2d071c7d files 1 parent 1 nearest 1 every 1 ['scripts/sel101/duplicate_edges.py']
totals parent/nearest/every [1, 1, 1] over 20
```

**The count does not separate the rules:** each selects 1 test file over the 20 changes. The committed table lists few
code directories, and none of `seldon/`, `seldon/core/` or `seldon/commands/`.

**Chosen: nearest**, on two grounds the count does not give:

- SEL-279 requires that a file added in a directory the table holds selects what it does today. "Every" would change
  that; "nearest" is the parent there.
- It is the listing that changes. A new branch `pkg/new/c.py` adds one entry to `pkg`. A test that lists only a
  directory above `pkg` sees what it saw. A test that walks the tree lists `pkg` too, so it is selected.
