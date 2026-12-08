"""The `seldon` command group: every subcommand, by name, and the module that defines it.

SEL-079: the subcommands load on first use, not at start. A git hook is `python -m seldon hooks <name>`, and every
commit in a seldon repository runs three of them; with each subcommand imported here at start, every hook paid for
the whole CLI (33 command modules and the Neo4j driver), about 2 s idle and 6 to 12 s under a gate's load, while
the hook needs `seldon.commands.hooks` alone. The dispatcher commits under the pass lease, so a merged task held
both leases for those imports (SEL-079 RESULT). The pattern is Click's own: a group subclass that overrides
`list_commands` and `get_command`, the two methods `click.MultiCommand` declares for resolving subcommands (held
copy: the installed Click 8.1.7, `click/core.py`, `MultiCommand.get_command`/`list_commands`, which `Group`
implements over its `commands` dict). Click's documentation describes it as "Lazily Loading Subcommands"
(https://click.palletsprojects.com/en/stable/complex/#lazily-loading-subcommands); SEL-079's Network line was
`none`, so that page is cited from memory and was not fetched. Its trade-off applies: an import error in one command
module surfaces when that command is used, not at every start; `tests/test_sel079_lazy_cli.py` resolves every name.

Read the commands through `list_commands`/`get_command` (Click's API for any group), not `main.commands`, which
holds only the ones loaded so far.
"""
from __future__ import annotations

import importlib

import click

#: Each subcommand's name and the `module:attribute` that defines it. One entry per command, as `main.add_command`
#: lines were before SEL-079; the names are the CLI's contract and do not change with how they load.
SUBCOMMANDS = {
    "init": "seldon.commands.init:init_command",
    "status": "seldon.commands.status:status_command",
    "rebuild": "seldon.commands.rebuild:rebuild_command",
    "artifact": "seldon.commands.artifact:artifact_group",
    "link": "seldon.commands.link:link_group",
    "result": "seldon.commands.result:result_group",
    "task": "seldon.commands.task:task_group",
    "briefing": "seldon.commands.session:briefing_command",
    "closeout": "seldon.commands.session:closeout_command",
    "paper": "seldon.commands.paper:paper_group",
    "docs": "seldon.commands.docs:docs_group",
    "go": "seldon.commands.go:go_command",
    "governed": "seldon.commands.governed:governed_group",
    "handoff": "seldon.commands.handoff:handoff_command",
    "ontology": "seldon.commands.ontology:ontology_group",
    "verify": "seldon.commands.verify:verify_command",
    "issue": "seldon.commands.issue:issue_group",
    "decision": "seldon.commands.decision:decision_group",
    "cc": "seldon.commands.cc:cc_group",
    "glossary": "seldon.commands.glossary:glossary_group",
    "audit-dispatch": "seldon.commands.audit_dispatch:audit_dispatch_command",
    "events": "seldon.commands.events:events_group",
    "dispatch": "seldon.commands.dispatch:dispatch_group",
    "cadence": "seldon.commands.cadence:cadence_group",
    "models": "seldon.commands.models:models_group",
    "prior-art": "seldon.commands.prior_art:prior_art_group",
    "recall": "seldon.commands.recall:recall_command",
    "hooks": "seldon.commands.hooks:hooks_group",
    "commit-governed": "seldon.commands.commit_governed:commit_governed_command",
    "qc": "seldon.commands.qc:qc_group",
    "mcp-call": "seldon.commands.mcp_call:mcp_call_command",
    "prune": "seldon.commands.prune:prune_group",
    "project": "seldon.commands.project:project_group",
    "req": "seldon.commands.req:req_group",
    "gate": "seldon.commands.gate:gate_group",
    "release": "seldon.commands.release:release_group",
}


class LazyGroup(click.Group):
    """A click group whose subcommands are imported when first named (Click's documented pattern).

    A command added with `add_command` (a test's probe) is listed and resolved as before; a lazy one is imported
    once, then held in `commands` like any other.
    """

    def __init__(self, *args, lazy_subcommands: dict | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.lazy_subcommands = dict(lazy_subcommands or {})

    def main(self, args=None, *rest, **kwargs):
        # SEL-114 (AD-037-R26): the first act of the `seldon` console script, before any subcommand's module is
        # imported, is to run one release from start to finish (`seldon.release.repin`). Only a call that reads its
        # arguments from the process (`args` None) can be the console script; click's runner passes them.
        if args is None:
            from seldon.release import repin
            repin()
        return super().main(args, *rest, **kwargs)

    def list_commands(self, ctx):
        return sorted(set(super().list_commands(ctx)) | set(self.lazy_subcommands))

    def get_command(self, ctx, cmd_name):
        if cmd_name not in self.commands and cmd_name in self.lazy_subcommands:
            self.add_command(self._load(cmd_name), cmd_name)
        return super().get_command(ctx, cmd_name)

    def _load(self, cmd_name: str) -> click.Command:
        module, attr = self.lazy_subcommands[cmd_name].split(":")
        cmd = getattr(importlib.import_module(module), attr)
        if not isinstance(cmd, click.Command):
            raise TypeError(f"seldon {cmd_name}: {module}:{attr} is {type(cmd).__name__}, not a click command")
        return cmd


@click.group(cls=LazyGroup, lazy_subcommands=SUBCOMMANDS)
@click.version_option()
def main():
    """Seldon — AI-assisted research artifact tracker."""
    pass
