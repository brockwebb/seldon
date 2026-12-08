| kind | regex | files | tests | test-seconds | share of 14,351 s |
|---|---|---:|---:|---:|---:|
| store_replay (HB-223 run-shared replayed brief) | `from tests import replay_once|\breplay_once\.(?:brief|replayed)\(|\bR\.(?:brief|replayed)\(` | 30 | 1912 | 7457 | 52.0% |
| fresh_assembly (orchestrator.assemble / cli.replay_brief / cli.main) | `\b(?:cli\.)?replay_brief\(|(?<![\w.])assemble\(|\borchestrator\.assemble\(|\bcli\.main\(` | 26 | 2030 | 8388 | 58.5% |
| live_page_run (web.BriefRun) | `\bBriefRun\(` | 8 | 795 | 6280 | 43.8% |
| chrome (headless Chrome) | `\brun_chrome\(|\bdump_live\(|from tests\.one_chrome import|xdist_group\(\s*["\']chrome["\']` | 18 | 1196 | 4645 | 32.4% |
| server_or_port (TestClient / bound socket) | `\bTestClient\(|xdist_group\(\s*["\']server_or_port["\']|\bsocket\.socket\(` | 22 | 1228 | 6613 | 46.1% |
| subprocess | `\bsubprocess\.(?:run|Popen|check_output|check_call)\(` | 68 | 1771 | 5144 | 35.8% |
| kill_resume (SIGKILL) | `\bSIGKILL\b|\bos\.kill(?:pg)?\(` | 11 | 471 | 2028 | 14.1% |
| threat_compute (threat.build) | `\bthreat\.build\(` | 5 | 444 | 1248 | 8.7% |
| engine_rederive (scichem.derive on held records) | `\b(?:SC|scichem)\.derive\(` | 4 | 206 | 558 | 3.9% |
| ics201_tool_assembly | `\bbuild_ics_201\b` | 19 | 894 | 1235 | 8.6% |
| committed_brief_parametrize (29 briefs) | `parametrize\(\s*["\']sid["\']\s*,\s*(?:_ids\(\)|BRIEFS|IDS|R\.committed_ids\(\))` | 10 | 1059 | 7046 | 49.1% |
| git_history_read | `["\']git["\']\s*,\s*["\'](?:log|show|diff|rev-list|ls-tree|cat-file)["\']` | 3 | 400 | 1169 | 8.1% |
| scratch_git_repo | `["\']git["\']\s*,\s*["\']init["\']` | 0 | 0 | 0 | 0.0% |

| kind | 2026-12-04 (b0c6a0b8) | 2026-11-20 (93f0beb8) | 2026-11-01 (bbb57ec0) |
|---|---:|---:|---:|
| store_replay (HB-223 run-shared replayed brief) | 30/201 | 0/175 | 0/75 |
| fresh_assembly (orchestrator.assemble / cli.replay_brief / cli.main) | 26/201 | 39/175 | 7/75 |
| live_page_run (web.BriefRun) | 8/201 | 7/175 | 0/75 |
| chrome (headless Chrome) | 18/201 | 15/175 | 0/75 |
| server_or_port (TestClient / bound socket) | 22/201 | 21/175 | 1/75 |
| subprocess | 68/201 | 60/175 | 24/75 |
| kill_resume (SIGKILL) | 11/201 | 11/175 | 9/75 |
| threat_compute (threat.build) | 5/201 | 5/175 | 0/75 |
| engine_rederive (scichem.derive on held records) | 4/201 | 3/175 | 0/75 |
| ics201_tool_assembly | 19/201 | 18/175 | 12/75 |
| committed_brief_parametrize (29 briefs) | 10/201 | 8/175 | 1/75 |
| git_history_read | 3/201 | 3/175 | 0/75 |
| scratch_git_repo | 0/201 | 0/175 | 0/75 |
