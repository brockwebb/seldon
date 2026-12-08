"""`seldon recall --query "<text>"`: the record that answers a question, at the turn of need (AD-036-R50, SEL-178R).

Prints at most `recall.top_n` one-line hits with ids, by code and with no model call: the record tier of the prior-art
internal arm (AD-036-R48) first, then RECALL-001's lexical candidates. It is the tool behind factory DN-024 row 5
("the coordinator searches the record before it asks the operator a question or states a number"), and what a hook
would run if a coordinator ran in Claude Code; it installs no hook. The logic is `seldon.core.record_recall`.
"""
from __future__ import annotations

import json
from pathlib import Path

import click

from seldon.config import load_project_config
from seldon.core import prior_art as pa
from seldon.core import record_recall as RR
from seldon.core.recall import RecallError


def report_logged(found: RR.Found, project_dir: Path) -> None:
    """Say on stderr when the run's log line was left uncommitted, and why (AD-036-R11: never silently)."""
    c = found.logged or {}
    if not found.logged or c.get("committed") or c.get("reason") in ("nothing_to_commit", "not_a_work_tree"):
        return
    detail = f" ({c['stderr']})" if c.get("stderr") else ""
    click.echo(f"recall: log line in {project_dir} NOT committed: {c.get('reason')}{detail}", err=True)


@click.command("recall")
@click.option("--query", "query", required=True, help="The question, in a few words (every word is matched).")
@click.option("--project", "project", default=None,
              help="The project to search from (default: the project at or above the working directory).")
@click.option("--json", "as_json", is_flag=True, help="Print the result as JSON.")
def recall_command(query, project, as_json):
    """Print the records that answer QUERY: at most recall.top_n lines with ids (AD-036-R50)."""
    try:
        project_dir = pa.calling_project(project, None, Path.cwd())
        found = RR.for_query(project_dir, load_project_config(project_dir), query)
    except (RecallError, pa.PriorArtError) as exc:
        raise click.ClickException(str(exc))
    report_logged(found, project_dir)
    if as_json:
        click.echo(json.dumps(found.as_payload(), indent=1, default=str))
        return
    click.echo(RR.render(found, f"Recall for {query!r}"))
