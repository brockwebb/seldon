# SEL-105: seldon's rulings on seven waiting filings

Date: 2026-12-02. Task: `cc_tasks/2026-12-02_SEL-105_seldon_rules_on_seven_waiting_filings_each_gets_its_fix_task_or_a_recorded_decline.md`.
Each filing was read in full, with its addenda, against the code it names on main at `1c017448`. For each one, the search
for work that already answers it covered `cc_tasks/` (every id8 and stem), `git log` since the filing, and the code.
None of the seven is fixed on main. Four are answered by fix tasks registered here (`**Answers:**` header naming the
filing's stem, and the filing's id8). The task allows at most four, so three are ruled **fix, not yet filed** and
stay open. No filing is declined.

The four were chosen by harm measured in the filings: lost dispatch, work recorded done that is not on main, the
disk floor stopping work, and sessions lost at the Stop gate. The three left open have not recurred since
2026-11-04 (filing 5), cause no harm while squiddy keeps its absolute path (filing 4), or need a design read of
Claude Code's sandbox that this task's `Network: none` cannot do (filing 6).

| # | id8 | Ruling | Points to |
|---|---|---|---|
| 1 | `8f17ed37` | fix: refuse at registration | SEL-110 `a11a308e` |
| 2 | `3cbec494` | fix: yes to both questions | SEL-111 `835dbacc` |
| 3 | `dd54e2e6` | fix: the directory and the branch get different tests | SEL-112 `d0cedd1b` |
| 4 | `2aa30e8a` | fix, not yet filed | open |
| 5 | `56b7439a` | fix, not yet filed | open |
| 6 | `0ce7f383` | fix, not yet filed | open |
| 7 | `a16f4a24` | fix: hold the pass to one lane, do not refuse it | SEL-113 `a0f91444` |

## Filing 1, `8f17ed37`: a check that names an environment variable never runs (and ADDENDA 01, 02)

**Read.** `seldon/core/stations.py` `check_argv` still runs `shlex.split(command)` and execs the result. Registration's
only check-shape refusal is `parts_section_missing` (`parts_section_refusal`, SEL-065). Nothing reads a check for
`$NAME`, a list operator or a glob. Related work does not answer it. SEL-072 and SEL-076 judge merge evidence on the
executed argv. `dispatch.load_evidence_commands` refuses a list operator in an evidence template. `ooda._SHELL_SYNTAX_RE`
detects shell syntax in a premise only so that the OODA can retry it under `sh -c`. SEL-107 refuses evidence forms it
cannot follow.

**Ruling: fix, by a refusal at registration, not by expansion.** Expanding an allowlist (`os.path.expandvars`) would
give a check a second meaning beside its argv. REVIEW-003 F-01 and SEL-072 removed exactly that split from merge
evidence. A refusal adds no meaning and stops the defect where it is written (poka-yoke, Shingo 1986), as factory
prefers. ADDENDUM 01 (list operators and redirections) and ADDENDUM 02 (globs) are the same cause and are refused by
the same reader. On the glob case, ADDENDUM 02 offered a choice between a refusal and a warning. The ruling is a
**refusal**, drawn at the quoting: an unquoted `*`, `?` or `[` is refused, and a quoted word never is. That is the
line POSIX draws for pathname expansion (Shell Command Language §2.6.6, §2.13). It is mechanical, so it needs no
judgment about which option takes a pattern. `find . -name *.json` unquoted is refused correctly, because a shell
would expand it too. A dollar inside single quotes is literal (§2.2.2), so it is not refused. Premises use the same
reader in place of `ooda._SHELL_SYNTAX_RE`.

**Task:** SEL-110 (`a11a308e`), `cc_tasks/2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell.md`.

## Filing 2, `3cbec494`: a task completes, and its filings close, while its work is only on a kept branch

**Read.** `stations.stop_gate` reads only the `part_complete` events since the launch (`task_records(events, task_id,
since)`). A launch that records none runs no check and passes. `is_green` says so ("A gate that never ran (no Part
declared) ... lets an ordinary finish through"). `dispatch_worktree._finish_merged` then walks the task to
`completed` with `completion={"by": "merge"}`. Nothing compares the declared Parts with what the merged launch
recorded. `returns.write_return` calls `_close_each` as soon as the return registers, whatever state the answering
task is in. `_with_producer_wait` (SEL-065, AD-036-R35) only makes the return task wait; the filings still close.
Nothing since 2026-11-29 changes either path. The later filing about a land task queueing behind unstarted work is
a different defect.

**Ruling: fix, yes to both questions.** (1) Completion requires that the launch whose branch merged, or an earlier
launch whose work is on main, recorded each declared Part. Otherwise the merge keeps and the task waits `blocked`
with the reason `parts_not_in_merge`. (2) A return filed before its answering task merged leaves its filings open,
and the merge closes them on `_file_return_at_merge`'s `filed_by_session` path. Prior art is two-phase commit (Gray
and Reuter 1993, ch. 7): a vote is not the commit. Filing 5 also touches the Stop gate's record, but it is a
different change (the ceiling), so it is not folded in.

**Task:** SEL-111 (`835dbacc`), `cc_tasks/2026-12-02_SEL-111_a_task_completes_only_on_parts_its_merged_launch_recorded_and_a_return_closes_its_filings_at_the_merge.md`.

## Filing 3, `dd54e2e6`: finished worktrees hold 37 GB while the disk floor stops work

**Read.** Two sweeps exist in `seldon/commands/dispatch_worktree.py`. `sweep` removes a merged task's tree only when
its branch is an ancestor of main (`merge-base --is-ancestor`). `sweep_stale_kept` removes a kept tree only when
`rev-list --count main..branch` is 0. Both put the branch's test in front of the directory, so a branch rebased,
patched or landed by an R task keeps its directory forever. Factory measured that 56 of its 58 trees fail the
ancestry test. A local re-measurement with `git cherry` across seldon's 21 trees timed out at 120 s; factory's table
(`docs/evidence/fac122/where.md` in factory) is the measurement this ruling uses.

**Ruling: fix.** The filing asks two questions.
- **When and by whom?** The dispatcher of the worktree's own repository, in the pass that already sweeps, once the
  task is `completed`, `superseded` or `withdrawn`.
- **What test makes the work safe to drop?** The directory and the branch need different tests. `git worktree
  remove` loses no commit while the branch ref stays. So the directory needs only that no tracked file is modified,
  plus a record of the untracked and ignored files it discards, which both sweeps already write. Ancestry is the test
  for deleting the branch, and `git branch -d` keeps applying it.

Trees that no dispatcher record names (factory counted 3 in seldon) are left alone. Nothing is removed by hand.

**Task:** SEL-112 (`d0cedd1b`), `cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md`.

## Filing 4, `2aa30e8a`: a relative `shared_ontology.source` is resolved two ways

**Read.** On main, `seldon/paths.py` `resolve_ontology_root(configured_source, project_dir)` joins a relative source to
`project_dir` and falls back to the packaged tree. `seldon/config.py` `get_shared_ontology_source(s)` still returns
`Path(source) / vocabulary` with no project directory, so a relative source is read against the CWD. Its callers are
`verify.py:1111` and `paper.py:685`. Neither anchors a `../` word to the primary checkout
(`seldon/core/worktree.py` `anchor`, SEL-018/SEL-063/SEL-071). The filing reads the code correctly. No later commit
touches these functions.

**Ruling: fix, not yet filed.** The fix is small and the question is settled:
- Both `config.py` readers take `project_dir`.
- A source that stays inside the repository resolves against the tree, so a worktree can test a vocabulary edit, as
  `resolve_ontology_root`'s docstring requires.
- A source that leaves the repository (`../`) resolves against `worktree.anchor(project_dir)`.
- All three readers go through one function.

It is not filed here because the task allows four fix tasks, and this one causes no harm today: squiddy keeps its
absolute path until seldon resolves the relative one. It stays open for the next check-in, which files it with this
ruling as its design. Expected Spend is 0.3M or less.

## Filing 5, `56b7439a`: a Spend that reads as zero launches with no ceiling

**Read.** `stations.spend_ceiling` still returns `{"ceiling": None}` on `if not estimate`, and
`dispatch.spend_tokens` still returns 0 for a `zero` Spend line with no strict count (QC-002 only made a strict count
outrank `zero`). No event records a launch without a ceiling. The filing's last case was 2026-11-04.

**Ruling: fix, not yet filed.** Answering the filing's two questions:
- **What ceiling?** The candidate the filing names, `max(estimate, floor) × factor` with the estimate read as 0. That
  is the formula `spend_ceiling` already applies when the floor binds, so a zero is treated as an estimate below the
  floor. The condition becomes `estimate is None` (unreadable, which registration already refuses) rather than
  falsy. Only when no floor has been measured yet is the ceiling absent.
- **Should a launch with no ceiling be recorded?** Yes: that launch writes `ceiling_absent` with its reason in the
  `stop_gate` record and in the launch record.

It is not filed here because of the four-task limit, and it has not recurred since 2026-11-04. It stays open for the
next check-in. Expected Spend is 0.3M or less.

## Filing 6, `0ce7f383`: the Network header is applied nowhere

**Read.** At launch, `seldon/commands/dispatch.py` puts the header's hosts into `SELDON_NETWORK_ALLOWLIST`. Nothing
reads that variable at a tool boundary. `_session_settings` already installs a `PreToolUse` hook (`seldon dispatch
tool-gate`, matcher `*`) in every dispatched session, and those sessions run `permission_mode: bypassPermissions`
(`seldon.yaml` line 205). Seldon's own record shows that hook refusing tool calls under that mode: its `--deny-path`
guard is tried by planted controls every launch (SEL-054, AD-038-R44, `try_limits`). So the filing's question
splits in two.
- **WebFetch, WebSearch and MCP calls** can be held to the header per session by the existing tool gate. `none`
  refuses all three. An allowlist admits `WebFetch` whose URL host is on it, and refuses `WebSearch` (which no
  allowlist can name) and every MCP server not named.
- **Bash egress** (`curl`, `git push`, a script's sockets) cannot be held by a tool hook. Only Claude Code's sandbox
  (Seatbelt with a domain-limited proxy on macOS) could hold it. Whether that sandbox applies to a headless `claude
  -p` launch is not shown in this repository's record, and this task has `Network: none`, so it could not read the
  documentation.

**Ruling: fix, not yet filed.** The fix task has two Parts:
- (A) The tool gate enforces the header for WebFetch, WebSearch and `mcp__*`, and writes a `network_refused` event.
  `controls.py` stops reporting the network as "untried" for those tools.
- (B) For Bash, either the sandbox when its documentation (read under a `Network:` allowlist naming Claude Code's
  docs host) shows that it covers a headless launch, or else the filing's fallback: the dispatch log is read against
  the header after the session ends, and the result is recorded.

It is not filed here because of the four-task limit, and because its Part B needs a documentation read that this
task cannot make. It stays open for the next check-in. Expected Spend is 0.8M or less.

## Filing 7, `a16f4a24`: a seldon merge changed how the opt-in record is read, and every pass was refused for 57 minutes

**Read.**
- `seldon/core/qc.py` `_BASELINE_RE` (from SEL-083, `bc30ef77`) is still the one reader of an R9 record's baseline.
- SEL-086 added `parallel_findings` readings for a wrong window or an undated record, so a record that does not
  count is now named in `verify`.
- `seldon/commands/dispatch.py` `_pass` still returns `dispatch_refused` `parallel_not_opted_in` for every pass when
  `max_parallel > 1` and the opt-in does not count. That stops all dispatch, including the check-in that would
  notice it.
- The overlapping filing `2026-12-02_filing_from_factory_a_pass_that_cannot_read_its_opt_in_...` asks the same
  thing in its item 1, along with three other items.

**Ruling: fix.** AD-037-R9 says parallel dispatch "stays at 1". It does not say the dispatcher stops. A pass whose
opt-in does not count runs as the serial pass, which already runs each task in its own worktree, and records
`parallel_held_to_one` with the finding that names the record. The reader stays as strict as it is. The filing's
four items are handled like this:
- **Item 1 (silent withdrawal):** the event and the status line give notice, and a test of seldon's own records
  fails the gate if a reader change withdraws them.
- **Item 2:** answered by the hold to one lane.
- **Item 3:** the check-in can launch again, because the pass no longer refuses.
- **Item 4:** a zero-token read of every registered repository's opt-in.

The overlapping filing is not answered by this task; its other items wait for their own ruling.

**Task:** SEL-113 (`a0f91444`), `cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md`.
