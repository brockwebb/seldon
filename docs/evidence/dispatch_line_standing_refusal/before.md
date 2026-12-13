# SEL-248 before: main's reader at `a31b71e3`, read 2026-12-13T20:22Z to 20:23Z

## `reproduce.py` on main

```
$ env -u ANTHROPIC_API_KEY -u ANTHROPIC_AUTH_TOKEN PYTHONPATH=. /opt/anaconda3/bin/python \
    docs/evidence/diag011/tools/reproduce.py seldon.yaml /tmp/sel248_before_repro
1. before the config is loaded, api_key_present() = None
2. load_project_config read /tmp/sel248_before_repro/.env
3. after it, api_key_present() = 'ANTHROPIC_API_KEY'  (the pass refuses)
4. dispatch_state = {'on': True, 'why': 'enabled, launchd job com.brock.seldon-dispatch loaded'}  (dispatch.enabled in the copied config: True)
REPRODUCED: the reader says on while every pass would refuse
EXIT=0

$ ... reproduce.py seldon.yaml /tmp/sel248_before_repro2 --fixed
... (steps 1 to 4 the same)
NOT FIXED: the reader does not say off for the key
EXIT=1
```

Read 2026-12-13T20:22:50Z.

## `dispatch_state` for each repository with a dispatcher job

`tools/read_repos.py`, with the base commit's `seldon/` package (`git archive a31b71e3 seldon` into
`/tmp/sel248_before_tree`), over `/Users/brock/GitHub`, keeping the repositories whose `dispatch.launchd_label` has a
plist in `~/Library/LaunchAgents` (nine). Minute 2026-12-13T20:23Z for every row. The last two columns are what the
change will add a read of; they hold names and counts only.

| repository | on | why | `dispatcher:` streaks | key names in `.env` |
|---|---|---|---|---|
| aacps-ai-policy | off | STOP file .seldon/DISPATCH_STOP present | none | none |
| ai-readiness-kg | off | STOP file .seldon/DISPATCH_STOP present | none | none |
| arnold | off | dispatch.enabled is false | none | none |
| critical-thinking-ai | on | enabled, launchd job loaded | none | none |
| factory | on | enabled, launchd job loaded | `environment_in_flight`, passes 1, first seen 20:20:39Z, not notified | none |
| hazbrief-mcp | off | STOP file .seldon/DISPATCH_STOP present | none | none |
| icsp_notebook | on | enabled, launchd job loaded | none | none |
| seldon | on | enabled, launchd job loaded | none | none |
| squiddy | on | enabled, launchd job loaded | none | none |

Raw lines: the JSON the tool printed is kept below, as read.

```
{"env_key_names": [], "label": "before", "minute": "2026-12-13T20:23Z", "on": false, "repo": "aacps-ai-policy", "streak_standing": [], "why": "STOP file /Users/brock/GitHub/aacps-ai-policy/.seldon/DISPATCH_STOP present"}
{"env_key_names": [], "label": "before", "minute": "2026-12-13T20:23Z", "on": false, "repo": "ai-readiness-kg", "streak_standing": [], "why": "STOP file /Users/brock/GitHub/ai-readiness-kg/.seldon/DISPATCH_STOP present"}
{"env_key_names": [], "label": "before", "minute": "2026-12-13T20:23Z", "on": false, "repo": "arnold", "streak_standing": [], "why": "dispatch.enabled is false"}
{"env_key_names": [], "label": "before", "minute": "2026-12-13T20:23Z", "on": true, "repo": "critical-thinking-ai", "streak_standing": [], "why": "enabled, launchd job com.brock.critical-thinking-ai-dispatch loaded"}
{"env_key_names": [], "label": "before", "minute": "2026-12-13T20:23Z", "on": true, "repo": "factory", "streak_standing": [{"first_seen": "2026-12-13T20:20:39.403490Z", "key": "dispatcher:environment_in_flight", "passes": 1}], "why": "enabled, launchd job com.brock.factory-dispatch loaded"}
{"env_key_names": [], "label": "before", "minute": "2026-12-13T20:23Z", "on": false, "repo": "hazbrief-mcp", "streak_standing": [], "why": "STOP file /Users/brock/GitHub/hazbrief-mcp/.seldon/DISPATCH_STOP present"}
{"env_key_names": [], "label": "before", "minute": "2026-12-13T20:23Z", "on": true, "repo": "icsp_notebook", "streak_standing": [], "why": "enabled, launchd job com.brock.icsp-notebook-dispatch loaded"}
{"env_key_names": [], "label": "before", "minute": "2026-12-13T20:23Z", "on": true, "repo": "seldon", "streak_standing": [], "why": "enabled, launchd job com.brock.seldon-dispatch loaded"}
{"env_key_names": [], "label": "before", "minute": "2026-12-13T20:23Z", "on": true, "repo": "squiddy", "streak_standing": [], "why": "enabled, launchd job com.brock.squiddy-dispatch loaded"}
```

(`seldon_tree` dropped from each line: `/private/tmp/sel248_before_tree` in all nine.) The factory streak is the one
that made this session decide which streak entries give `off` (`hypothesis.md`, last section).
