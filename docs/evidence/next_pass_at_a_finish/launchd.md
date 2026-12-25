# What launchd does when it is asked to run a job (SEL-296, 2026-12-25)

A throwaway job, `local.sel296-probe`, was loaded on this machine, tried and removed (`launchd_probe.py`; its `job.sh`
wrote the time, its pid and one inherited variable, started a detached child and slept 2 s). `StartInterval` 60, no
`AbandonProcessGroup`.

| Tried | Seen |
|---|---|
| `launchctl kickstart` on an idle job | starts at once, in launchd's own environment: the caller's variable was not there |
| the same while the job runs | exit 0, and nothing happens, then or later (`runs` stayed 1). So the helper waits for the end |
| the same just after an exit | waited 7 s, then started 11 s after the previous start: `minimum runtime = 10` |
| the interval afterwards | still fires (`runs = 3`) |
| a detached child, once the job had ended | lived on and wrote its line, though the plist has no `AbandonProcessGroup` (ai-readiness-kg's has none) |
| `kickstart` on a job that is not loaded | exit 113, "Could not find service" |

`launchctl print` names the job's `working directory`. The helper starts a job only when that is the project the finish was
in, since a clone carries the same `launchd_label`.
