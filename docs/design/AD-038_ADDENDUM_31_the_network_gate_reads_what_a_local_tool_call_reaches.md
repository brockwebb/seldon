# AD-038 ADDENDUM 31: the network gate reads what a local tool call reaches

**Date:** 2026-12-23. **Status:** Accepted. Decided in the task that builds it, SEL-279
(`cc_tasks/2026-12-23_SEL-279_the_machine_stop_the_reach_table_and_the_network_gate_each_read_the_fact_itself.md`), from
REVIEW-017 finding F-08. The operator may override it afterwards.
**Amends:** AD-038-R44 (Amendment 31.1) and AD-038-R45 (Amendment 31.2). No new ruling.
**Code:** `seldon/core/controls.py` (`_local_tool_reach`, `_workflow_scripts`, `egress_outside`, `_NETWORK_PLANTS`).
**Tests:** `tests/test_sel279_each_decision_reads_the_fact_itself.py`.

## 1. Why

SEL-274 made the gate admit only tools it knows to stay on the machine. It knows them by name, and three of those names
do not settle where a call goes. Under `Network: none`, REVIEW-017 found these admitted with no refusal and no record:

- `Monitor` with `ws: {url}`, which opens a WebSocket to any host.
- `Agent` with `isolation: "remote"`, which starts an agent in the cloud.
- `Monitor` with a command that fetches: the egress reader read Bash calls only, although its comment said both.

`Workflow` can ask for the second one. Its reference documents only `isolation: 'worktree'` for `agent()`, but the CLI
the dispatcher launches (2.1.357) holds the code path and its messages: "agent({isolation:'remote'}) is not available in
this build" and "Failed to create cloud session". What a build switches off, the next may switch on.

## 2. Prior art

### External

- **Complete mediation and fail-safe defaults** (Saltzer and Schroeder 1975, already the ground of ADDENDUM 24 and of
  AD-034 ADDENDUM 44): every access is checked, and what is not known to be permitted is refused. *Followed:* the check
  is on the access a call makes, and an isolation value the gate does not know is refused, not assumed local.
- **Audit review** (NIST SP 800-53 AU-6, ADDENDUM 24): *followed* for Monitor's commands, as for Bash's.
- saved receipt: f06e3ba7f0eac56b

  The graphs returned text that matches the words and is not about access control.

### Internal

- SEL-115 (ADDENDUM 24), SEL-136 and SEL-274 (AD-034 ADDENDUM 44, Amendment 44.5): the gate, and two earlier times its
  list of names was short. *Followed.* This is the third, so the name is no longer the whole test.
- PL-018: the guard reads text, so what a line or a script builds at run time is not seen. *Followed* as a stated limit.
- saved receipt: c34b6ef2f62f9e8d

## 3. The rulings, as amended

<a id="AD-038-R44-SEL-279"></a>Amendment 31.1, of AD-038-R44: Under a held Network header a call of a tool that stays on the machine is judged by its input as well as its name. A `Monitor` call with `ws` is admitted only when its URL's host is on the list, as a WebFetch is. An `Agent` or `Task` call that gives an `isolation` other than `worktree` is refused under any header. A `Workflow` call is refused under any header when its script gives `isolation` any value but the literal `worktree`, or when the gate cannot read the script (a saved workflow's name, an unreadable `scriptPath`). The session's log is read for the hosts of `Monitor` commands as it is for Bash commands, and `network_outside_header` names the tool.

<a id="AD-038-R45-SEL-279"></a>Amendment 31.2, of AD-038-R45: The network's planted controls include each of these forms and its harmless twin. Refused: a `Monitor` WebSocket under `none` and to an unlisted host, a remote `Agent` under `none` and under an allowlist, a remote `Task`, and a `Workflow` script that asks for a remote agent. Admitted: a `Monitor` WebSocket to the listed host, a plain `Monitor` command, a worktree `Agent`, and a `Workflow` script that asks for a worktree.

## 4. What this does not cover

- **A Workflow script that builds the option's name or value at run time** (`['iso' + 'lation']`), or runs another
  workflow by name from inside itself. A variable as the value is refused.
- **An agent type whose own definition file sets an isolation.** The call names the type, not the setting.
- **False refusals.** A prompt inside a Workflow script that holds `isolation:` or `, isolation,` as prose is refused.
  The reason quotes the text, so the session can reword it.

No tool the gate refused before is admitted now.
