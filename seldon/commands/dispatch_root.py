"""The `seldon dispatch` group and the actor its events carry (SEL-281).

A leaf: it imports no other command module. `dispatch`, `dispatch_worktree` and `dispatch_stations` each register
commands on the group. While the group lived in `dispatch`, `dispatch_stations` had to import `dispatch`, whose last
lines import `dispatch_worktree`, which reads `dispatch_stations.holder_inspector` at import: the cycle broke whenever
`dispatch_stations` was the first of the three imported.
"""
from __future__ import annotations

import click

#: Actor on every event the dispatcher writes. Not `human` and not `cc`: a dispatch is an
#: assertion the MACHINE made, and a log that attributed it to a person would misdescribe the
#: one thing the dispatcher exists to change.
ACTOR = "dispatcher"


@click.group("dispatch")
def dispatch_group():
    """The standing dispatcher: a registered task with a clean gate no longer waits."""
