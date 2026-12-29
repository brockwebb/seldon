from __future__ import annotations

from pathlib import Path

import click

from seldon.config import (
    load_project_config,
    get_neo4j_driver,
    get_sections_dir,
    get_shared_ontology_sources,
    missing_shared_ontology_dir,
    shared_ontology_vocabularies,
)
from seldon.domain.loader import load_domain_config
from seldon.paper.glossary_check import (
    find_vocabulary_rule_files,
    get_term_definitions,
    load_vocabulary_rules,
    scan_section,
)
from seldon.paper.qc import (
    load_qc_config,
    load_style_config,
    run_tier2,
    run_tier3,
    format_violations,
)
from seldon.paper.copyedit import (
    load_copyedit_config,
    parse_bib_keys,
    run_copyedit,
)
from seldon.paper.build import build_paper


def _get_domain_config(config: dict):
    domain_name = config["project"].get("domain", "research")
    domain_yaml = Path(__file__).parent.parent / "domain" / f"{domain_name}.yaml"
    return load_domain_config(domain_yaml)


@click.group("paper")
def paper_group():
    """Paper authoring: prose QC and graph-driven manuscript assembly."""
    pass


@paper_group.command("audit")
@click.argument("files", nargs=-1, type=click.Path(exists=True))
@click.option("--tier", type=click.Choice(["2", "3"]), default=None,
              help="Run only Tier 2 (prose) or Tier 3 (style) checks.")
@click.option("--qc-config", "qc_config_path", default=None, type=click.Path(),
              help="Override Tier 2 config path.")
@click.option("--style-config", "style_config_path", default=None, type=click.Path(),
              help="Override Tier 3 config path.")
def paper_audit(files, tier, qc_config_path, style_config_path):
    """Check markdown prose for quality (Tier 2) and style (Tier 3) violations.

    FILES defaults to paper/sections/*.md relative to the current directory.
    """
    project_dir = Path.cwd()

    # Resolve files
    if files:
        paths = [Path(f) for f in files]
    else:
        default_dir = project_dir / "paper" / "sections"
        if not default_dir.exists():
            click.echo(f"No files provided and {default_dir} does not exist.", err=True)
            raise SystemExit(1)
        paths = sorted(default_dir.glob("*.md"))
        if not paths:
            click.echo(f"No .md files found in {default_dir}.", err=True)
            raise SystemExit(1)

    # Load configs
    qc_config = load_qc_config(Path(qc_config_path) if qc_config_path else None)
    style_config = load_style_config(Path(style_config_path) if style_config_path else None)

    run_tier2_checks = tier in (None, "2")
    run_tier3_checks = tier in (None, "3")

    tier2_violations = []
    tier3_violations = []

    for path in paths:
        text = path.read_text()
        if run_tier2_checks:
            tier2_violations.extend(run_tier2(text, qc_config, filename=str(path)))
        if run_tier3_checks:
            tier3_violations.extend(run_tier3(text, style_config, filename=str(path)))

    if run_tier2_checks:
        click.echo(format_violations(tier2_violations, "TIER 2: Prose Quality"))
    if run_tier3_checks:
        click.echo(format_violations(tier3_violations, "TIER 3: Style Preferences"))

    # Exit 1 if any Tier 2 violations
    if run_tier2_checks and tier2_violations:
        raise SystemExit(1)


@paper_group.command("copyedit")
@click.argument("files", nargs=-1, type=click.Path(exists=True))
@click.option("--bib", default=None, type=click.Path(exists=True),
              help="Path to references.bib for orphaned citation checks.")
@click.option("--cross-file", is_flag=True, default=False,
              help="Check for duplicates across files, not just within each file.")
@click.option("--copyedit-config", default=None, type=click.Path(),
              help="Override copyedit config path.")
def paper_copyedit(files, bib, cross_file, copyedit_config):
    """Check markdown for mechanical copy-edit defects (Tier 0).

    Catches: duplicate sentences/paragraphs, orphaned references/citations,
    formatting artifacts, heading hierarchy gaps, leftover markers.

    FILES defaults to paper/sections/*.md relative to the current directory.
    """
    project_dir = Path.cwd()

    # Resolve files
    if files:
        paths = [Path(f) for f in files]
    else:
        default_dir = project_dir / "paper" / "sections"
        if not default_dir.exists():
            click.echo(f"No files provided and {default_dir} does not exist.", err=True)
            raise SystemExit(1)
        paths = sorted(default_dir.glob("*.md"))
        if not paths:
            click.echo(f"No .md files found in {default_dir}.", err=True)
            raise SystemExit(1)

    config = load_copyedit_config(Path(copyedit_config) if copyedit_config else None)

    # Parse bib keys if provided (or auto-detect)
    bib_keys = None
    if bib:
        bib_keys = parse_bib_keys(Path(bib))
    else:
        auto_bib = project_dir / "paper" / "references.bib"
        if auto_bib.exists():
            bib_keys = parse_bib_keys(auto_bib)

    # Build cross-file heading sections map
    all_heading_sections: set[str] = set()
    for p in paths:
        import re as _re
        fname_match = _re.match(r"(\d+)_", p.stem)
        if fname_match:
            all_heading_sections.add(str(int(fname_match.group(1))))

    # Global sentence index for cross-file duplicate detection
    global_sentences: dict[str, list[str]] | None = {} if cross_file else None

    violations = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        violations.extend(run_copyedit(
            text, config, filename=str(path),
            bib_keys=bib_keys,
            heading_sections=all_heading_sections,
            global_sentences=global_sentences,
        ))

    click.echo(format_violations(violations, "TIER 0: Copy Edit"))

    if violations:
        raise SystemExit(1)


@paper_group.command("sync")
@click.option("--register-untracked", is_flag=True, default=False,
              help="Auto-create PaperSection artifacts for untracked section files.")
@click.option("--dry-run", is_flag=True, default=False,
              help="Show what would change without writing anything.")
@click.option("--auto-stale", is_flag=True, default=False,
              help="Automatically transition changed sections to stale if in review or published state.")
def paper_sync(register_untracked, dry_run, auto_stale):
    """Reconcile section files on disk with graph state.

    Detects content changes, updates CITES edges for added/removed references,
    and optionally transitions changed sections to stale. Run after editing sections.
    """
    from seldon.paper.sync import sync_all
    from seldon.config import get_sections_dir

    project_dir = Path.cwd()
    config = load_project_config()
    sections_dir = get_sections_dir(config, project_dir)

    driver = get_neo4j_driver(config)
    domain_config = _get_domain_config(config)
    database = config["neo4j"]["database"]

    try:
        results = sync_all(
            driver=driver,
            database=database,
            project_dir=project_dir,
            domain_config=domain_config,
            sections_dir=sections_dir,
            dry_run=dry_run,
            auto_stale=auto_stale,
            register_untracked=register_untracked,
        )
    finally:
        driver.close()

    if not results:
        click.echo(f"No section files found in {sections_dir}.")
        return

    click.echo("PAPER SYNC REPORT")
    click.echo("═" * 50)
    click.echo()

    col_width = max(len(r.filename) for r in results) + 3
    counts = {"updated": 0, "untracked": 0, "unchanged": 0, "registered": 0, "snapshot": 0}

    for r in results:
        counts[r.status] = counts.get(r.status, 0) + 1
        name_col = r.filename.ljust(col_width, ".")

        if r.status == "unchanged":
            click.echo(f"  {name_col} unchanged")
        elif r.status == "snapshot":
            click.echo(f"  {name_col} snapshot (hash frozen at registration; drift not synced)")
        elif r.status == "untracked":
            click.echo(f"  {name_col} untracked (no PaperSection artifact)")
        elif r.status == "registered":
            click.echo(f"  {name_col} REGISTERED")
        elif r.status == "updated":
            parts = []
            if r.refs_added:
                parts.append(f"{len(r.refs_added)} ref{'s' if len(r.refs_added) != 1 else ''} added")
            if r.refs_removed:
                parts.append(f"{len(r.refs_removed)} ref{'s' if len(r.refs_removed) != 1 else ''} removed")
            if r.state_changed:
                parts.append("→ stale")
            detail = f" ({', '.join(parts)})" if parts else ""
            prefix = "[dry-run] " if dry_run else ""
            click.echo(f"  {name_col} {prefix}UPDATED{detail}")
            if r.suspected_oob:
                click.echo(
                    f"  {'':>{col_width}} ⚠ SUSPECTED OUT-OF-BAND EDIT "
                    f"(section was '{r.prior_state}') — was this change tracked via a CC task?",
                    err=True,
                )
        # SEL-077 (REVIEW-004 F-10): a retired reference is noted whatever the section's status; it was printed for
        # an updated section only, so a registered or unchanged section linked to a retired Result said nothing.
        for ref in r.refs_retired:
            click.echo(f"  {'':>{col_width}} note: {ref} is retired; the reference resolves to it")

    click.echo()
    summary_parts = []
    if counts.get("updated"):
        summary_parts.append(f"{counts['updated']} updated")
    if counts.get("registered"):
        summary_parts.append(f"{counts['registered']} registered")
    if counts.get("untracked"):
        summary_parts.append(f"{counts['untracked']} untracked")
    if counts.get("unchanged"):
        summary_parts.append(f"{counts['unchanged']} unchanged")
    if counts.get("snapshot"):
        summary_parts.append(f"{counts['snapshot']} snapshot")
    click.echo(f"Summary: {', '.join(summary_parts)}")


@paper_group.command("register")
@click.argument("files", nargs=-1, type=click.Path(exists=True))
@click.option("--all", "register_all", is_flag=True, default=False,
              help="Register all section files from configured sections directory.")
def paper_register(files, register_all):
    """Register section files as PaperSection artifacts.

    Creates PaperSection artifacts with name, title, file_path, and content_hash.
    Skips files that already have a PaperSection artifact.

    Provide FILE paths explicitly, or use --all to discover *.md in the sections directory.
    """
    from seldon.paper.sync import get_paper_section_artifacts, _register_section
    from seldon.config import get_sections_dir

    project_dir = Path.cwd()
    config = load_project_config()
    driver = get_neo4j_driver(config)
    domain_config = _get_domain_config(config)
    database = config["neo4j"]["database"]

    try:
        if register_all:
            sections_dir = get_sections_dir(config, project_dir)
            if not sections_dir.exists():
                click.echo(f"Error: {sections_dir} does not exist.", err=True)
                raise SystemExit(1)
            paths = sorted(sections_dir.glob("*.md"))
        elif files:
            paths = [Path(f) for f in files]
        else:
            click.echo("Error: specify files or use --all.", err=True)
            raise SystemExit(1)

        if not paths:
            click.echo("No section files found.")
            return

        existing = get_paper_section_artifacts(driver, database)
        registered = 0
        skipped = 0

        for path in paths:
            if path.stem in existing or str(path) in existing:
                click.echo(f"  {path.name} ... skipped (already registered)")
                skipped += 1
                continue
            artifact_id = _register_section(
                driver, database, project_dir, domain_config, path, actor="human"
            )
            click.echo(f"  {path.name} ... registered ({artifact_id[:8]})")
            registered += 1

    finally:
        driver.close()

    click.echo(f"\nRegistered {registered}, skipped {skipped}.")


def _get_downstream_tree(session, root_id: str, max_depth: int) -> dict:
    """
    BFS reverse traversal from root_id: find all artifacts that depend on it.

    "Impact" of an artifact = everything that points to it (directly or transitively).
    An edge ``dependent -[REL]-> target`` means ``dependent`` depends on ``target``.
    So to find impact of ``root``, we walk incoming edges — what points to root,
    then what points to those, and so on.

    Returns a dict:
        {
            "nodes": {artifact_id: {"artifact": {...}, "rel_type": str,
                                    "parent_id": str, "depth": int}},
            "root_children": [artifact_id, ...]   # direct dependents of root
        }

    Nodes reachable via multiple paths are de-duplicated (first path wins).
    "parent_id" here means "the node this dependent was reached from" — the node
    *closer to the root* in the reverse-traversal tree.
    """
    from collections import deque

    visited: dict = {}  # artifact_id -> node data
    queue: deque = deque()

    def _query_incoming(node_id: str):
        """Return list of (dependent_artifact_dict, rel_type_str) pointing to node_id."""
        records = session.run(
            "MATCH (dep:Artifact)-[r]->(a:Artifact {artifact_id: $id}) "
            "RETURN dep, type(r) AS rel",
            id=node_id,
        ).data()
        return [(dict(rec["dep"]), rec["rel"].lower()) for rec in records]

    # Seed: direct dependents of root (depth 1)
    for dep, rel in _query_incoming(root_id):
        dep_id = dep["artifact_id"]
        if dep_id not in visited:
            visited[dep_id] = {
                "artifact": dep,
                "rel_type": rel,
                "parent_id": root_id,
                "depth": 1,
            }
            queue.append((dep_id, 1))

    # BFS for transitive dependents
    while queue:
        current_id, depth = queue.popleft()
        if depth >= max_depth:
            continue
        for dep, rel in _query_incoming(current_id):
            dep_id = dep["artifact_id"]
            # Avoid root (cycles) and already-visited nodes
            if dep_id != root_id and dep_id not in visited:
                visited[dep_id] = {
                    "artifact": dep,
                    "rel_type": rel,
                    "parent_id": current_id,
                    "depth": depth + 1,
                }
                queue.append((dep_id, depth + 1))

    root_children = [nid for nid, n in visited.items() if n["parent_id"] == root_id]

    return {"nodes": visited, "root_children": root_children}


def _render_tree(tree: dict, root_name: str) -> list[str]:
    """Render the impact tree as ASCII-art lines."""
    nodes = tree["nodes"]
    root_children = tree["root_children"]

    lines = [f"Impact analysis for: {root_name}"]

    def _render_children(child_ids, prefix=""):
        for i, cid in enumerate(child_ids):
            is_last = (i == len(child_ids) - 1)
            node = nodes[cid]
            artifact = node["artifact"]
            connector = "└──" if is_last else "├──"
            a_type = artifact.get("artifact_type", "Artifact")
            name = artifact.get("name", cid[:8])
            rel = node["rel_type"]
            state = artifact.get("state", "")
            state_str = f" → {state.upper()}" if state else ""
            lines.append(f"  {prefix}{connector} {a_type}: {name} ({rel}){state_str}")

            # Recurse into children
            child_prefix = prefix + ("    " if is_last else "│   ")
            child_ids_of_node = [
                nid for nid, n in nodes.items()
                if n["parent_id"] == cid
            ]
            _render_children(child_ids_of_node, child_prefix)

    _render_children(root_children)
    return lines


def _blast_radius_summary(tree: dict) -> str:
    """Produce a 'Blast radius: N sections, M figures, ...' summary line."""
    nodes = tree["nodes"]
    if not nodes:
        return "Blast radius: 0 dependents"

    counts: dict[str, int] = {}
    for node in nodes.values():
        a_type = node["artifact"].get("artifact_type", "Artifact")
        counts[a_type] = counts.get(a_type, 0) + 1

    type_labels = {
        "PaperSection": "section",
        "Figure": "figure",
        "Table": "table",
        "Result": "result",
        "Script": "script",
    }
    parts = []
    for a_type, count in sorted(counts.items()):
        label = type_labels.get(a_type, a_type.lower())
        plural = "s" if count != 1 else ""
        parts.append(f"{count} {label}{plural}")

    return f"Blast radius: {', '.join(parts)}"


@paper_group.command("impact")
@click.argument("artifact_name")
@click.option("--depth", default=10, show_default=True,
              help="Maximum traversal depth.")
def paper_impact_command(artifact_name, depth):
    """Show downstream impact of an artifact — what would be affected if it changed.

    ARTIFACT_NAME is the 'name' property of any artifact in the graph.

    Traverses all incoming dependency edges up to --depth hops and displays a tree
    of affected artifacts plus a blast-radius summary by type.
    """
    from seldon.core.graph import resolve_any_artifact_by_name, retired_state

    config = load_project_config()
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]

    try:
        with driver.session(database=database) as session:
            try:
                # SEL-071 (REVIEW-002 F-14): a retired artifact still has a downstream; it is resolved when no
                # live one holds the name, and its state is said.
                artifact = resolve_any_artifact_by_name(session, artifact_name)
            except ValueError as e:
                click.echo(f"Error: {e}", err=True)
                raise SystemExit(1)
            if artifact is None:
                click.echo(
                    f"Error: no artifact with name='{artifact_name}' found.", err=True
                )
                raise SystemExit(1)
            state = retired_state(artifact)
            if state:
                click.echo(f"Note: '{artifact_name}' is {state} "
                           f"({artifact.get('artifact_type', 'artifact')} {str(artifact['artifact_id'])[:8]}); "
                           f"no live artifact holds the name.")

            tree = _get_downstream_tree(session, artifact["artifact_id"], max_depth=depth)
    finally:
        driver.close()

    lines = _render_tree(tree, artifact_name)
    for line in lines:
        click.echo(line)
    click.echo()
    click.echo(_blast_radius_summary(tree))


@paper_group.command("context")
@click.argument("section_name")
@click.option("--format", "output_format", type=click.Choice(["text", "yaml"]),
              default="text", show_default=True,
              help="Output format: human-readable text or machine-readable YAML.")
def paper_context_command(section_name, output_format):
    """Show structured context for drafting or revising a section.

    Queries the graph for SECTION_NAME and outputs its semantic anchor properties,
    assumes/assumed-by relationships, cross-references, and sibling sections.
    """
    from seldon.paper.context import get_section_context, format_context_text, format_context_yaml

    config = load_project_config()
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]

    try:
        ctx = get_section_context(driver, database, section_name)
    finally:
        driver.close()

    if ctx is None:
        click.echo(
            f"Error: no PaperSection with name='{section_name}' found in graph.", err=True
        )
        raise SystemExit(1)

    section = ctx["section"]
    has_anchors = bool(section.get("core_argument") or section.get("claims"))
    if not has_anchors:
        click.echo(
            f"Note: No anchor properties set for '{section_name}'. "
            "Run anchor population first to fill core_argument and claims.",
            err=True,
        )

    if output_format == "yaml":
        click.echo(format_context_yaml(ctx))
    else:
        click.echo(format_context_text(ctx))


@paper_group.command("build")
@click.option("--skip-qc", is_flag=True, default=False,
              help="Skip Tier 2 and Tier 3 QC. Tier 1 structural checks always run.")
@click.option("--strict", is_flag=True, default=False,
              help="Treat Tier 2 warnings as errors.")
@click.option("--output", "output_path", default=None, type=click.Path(),
              help="Override output .qmd path.")
@click.option("--no-render", is_flag=True, default=False,
              help="Resolve references and run QC but do not call Quarto.")
@click.option("--qc-config", "qc_config_path", default=None, type=click.Path(),
              help="Override Tier 2 config path.")
@click.option("--style-config", "style_config_path", default=None, type=click.Path(),
              help="Override Tier 3 config path.")
@click.option("--allow-proposed", is_flag=True, default=False,
              help="Render Results still in 'proposed' state as '<value> (proposed)' "
                   "instead of failing the build (SI-03). Draft builds only — the "
                   "summary lists every Result rendered this way.")
def paper_build(skip_qc, strict, output_path, no_render, qc_config_path, style_config_path,
                allow_proposed):
    """Resolve graph references, run QC, assemble .qmd, and render via Quarto."""
    project_dir = Path.cwd()
    paper_dir = project_dir / "paper"

    exit_code = build_paper(
        project_dir=project_dir,
        paper_dir=paper_dir,
        output_path=Path(output_path) if output_path else None,
        skip_qc=skip_qc,
        strict=strict,
        no_render=no_render,
        qc_config_path=Path(qc_config_path) if qc_config_path else None,
        style_config_path=Path(style_config_path) if style_config_path else None,
        allow_proposed=allow_proposed,
    )
    raise SystemExit(exit_code)


@paper_group.command("check-units-fallback")
@click.argument("files", nargs=-1, type=click.Path())
@click.option("--project-dir", "project_dir", default=None, type=click.Path(),
              help="Project root holding seldon.yaml. Defaults to the current "
                   "directory.")
@click.option("--files-from", "files_from", default=None, type=click.Path(),
              help="Read the file list from this file, one path per line "
                   "(use '-' for stdin). Intended for `git ls-files | grep ...`, "
                   "so the measurement covers TRACKED content only.")
@click.option("--verbose", is_flag=True, default=False,
              help="List every file, not only those with a non-zero tally.")
def paper_check_units_fallback(files, project_dir, files_from, verbose):
    """Count SI-09 transitional units-fallback resolutions. Read-only.

    TRANSITIONAL (AD-028). This measures the removal condition for the units
    fallback in seldon/paper/build.py: the fallback may be deleted once every
    project reports zero. Unlike `paper build`, it reads any file list — token
    prose lives in docs/ and cc_tasks/ as well as paper/sections/ — writes no
    output, and never invokes Quarto.

    Exit code: 0 = measured zero, 1 = measured non-zero, 2 = not measurable.
    """
    import sys

    from seldon.paper.build import check_units_fallback

    root = Path(project_dir) if project_dir else Path.cwd()

    paths = [Path(f) for f in files]
    if files_from:
        raw = (
            sys.stdin.read() if files_from == "-"
            else Path(files_from).read_text(encoding="utf-8")
        )
        paths.extend(Path(line.strip()) for line in raw.splitlines() if line.strip())
    if not paths:
        sections_dir = root / "paper" / "sections"
        paths = sorted(sections_dir.glob("*.md")) if sections_dir.is_dir() else []

    # A relative path in the list is relative to the project, not to wherever
    # the command happens to have been invoked from.
    paths = [p if p.is_absolute() else root / p for p in paths]

    report = check_units_fallback(root, paths)

    click.echo(f"project:  {report.project_dir}")
    if not report.measured:
        click.echo("database: (none)")
        click.echo(f"RESULT:   NOT MEASURABLE — {report.error}")
        raise SystemExit(2)

    click.echo(f"database: {report.database}")
    click.echo(f"files:    {len(report.files)}   result tokens: {report.tokens}")
    click.echo(f"named artifacts in graph: {report.named_artifacts}")
    click.echo(f"unnamed Results reachable only by units: {report.index_keys}")

    for f in report.files:
        if verbose or f.resolutions or f.ambiguities:
            click.echo(
                f"  {f.path}: tokens={f.tokens} "
                f"si09_resolved={f.resolutions} si09_ambiguous={f.ambiguities} "
                f"si01_unresolved={f.unresolved}"
            )

    total = report.resolutions + report.ambiguities
    click.echo(
        f"RESULT:   SI-09 resolutions={report.resolutions} "
        f"ambiguities={report.ambiguities} "
        f"(SI-01 unresolved tokens: {report.unresolved})"
    )
    raise SystemExit(1 if total else 0)


@paper_group.command("glossary")
@click.option(
    "--format", "fmt",
    type=click.Choice(["markdown", "appendix"]),
    default="markdown",
    help="Output format. 'markdown' emits a plain definition list; "
         "'appendix' wraps it as a numbered appendix section.",
)
@click.option(
    "--output", "output_path",
    default=None,
    type=click.Path(),
    help="Write output to this file instead of stdout.",
)
def paper_glossary(fmt, output_path):
    """Generate a reader-facing glossary from the shared ontology.

    Reads controlled vocabulary terms from shared_ontology vocabulary_rules.yaml
    files, filters to terms that actually appear in paper section files, extracts
    definitions from the vocabulary markdown files, and emits a formatted glossary
    suitable for inclusion as an appendix.

    This is a build artifact — do not commit it as a hand-edited file. Regenerate
    whenever paper content or ontology changes.
    """
    project_dir = Path.cwd()
    config = load_project_config(project_dir)

    vocab_paths = get_shared_ontology_sources(config, project_dir)
    if not vocab_paths:
        click.echo(
            "Error: shared_ontology not configured in seldon.yaml. "
            "Add shared_ontology.source and shared_ontology.vocabularies to enable this command.",
            err=True,
        )
        raise SystemExit(1)

    missing = missing_shared_ontology_dir(config, project_dir)
    if missing:
        click.echo(
            f"Error: shared_ontology.source names {missing}, which does not exist. "
            "Correct shared_ontology.source in seldon.yaml.",
            err=True,
        )
        raise SystemExit(1)

    rule_paths = find_vocabulary_rule_files(vocab_paths)
    if not rule_paths:
        click.echo(
            "Error: no vocabulary_rules.yaml found alongside vocabulary files. "
            "At least one vocabulary_rules.yaml is required.",
            err=True,
        )
        raise SystemExit(1)

    # Load term names (from rules) and definitions (from vocabulary markdown)
    terms, banned, exemptions = load_vocabulary_rules(rule_paths)
    definitions = get_term_definitions(vocab_paths)

    # Scan sections to find which terms are actually used
    sections_dir = get_sections_dir(config, project_dir)
    section_paths = sorted(sections_dir.glob("*.md")) if sections_dir.exists() else []

    used_terms: set[str] = set()
    for sf in section_paths:
        found, _ = scan_section(sf, terms, banned, exemptions)
        used_terms.update(found.keys())

    if not used_terms:
        click.echo(
            "Warning: no controlled vocabulary terms found in section files. "
            "Glossary will be empty.",
            err=True,
        )

    # Build glossary output
    sorted_terms = sorted(used_terms, key=str.lower)
    lines: list[str] = []

    if fmt == "appendix":
        lines += [
            "## Appendix: Glossary of Terms",
            "",
            "Definitions for controlled vocabulary terms used in this paper. "
            "Sourced from the Seldon shared ontology (AD-017).",
            "",
        ]
    else:
        lines += [
            "# Glossary",
            "",
            "Controlled vocabulary terms used in this paper.",
            "",
        ]

    for term in sorted_terms:
        defn = definitions.get(term, "")
        lines.append(f"**{term}**")
        if defn:
            lines.append(f": {defn}")
        lines.append("")

    if not sorted_terms:
        lines.append("*No controlled vocabulary terms found in section files.*")
        lines.append("")

    # As the project wrote it: a relative source keeps this machine's folders out of a paper.
    source = Path(config["shared_ontology"]["source"])
    named = ", ".join(str(source / v) for v in shared_ontology_vocabularies(config))
    lines.append(
        f"*Generated by `seldon paper glossary`. "
        f"Source: {named}.*"
    )

    text = "\n".join(lines)

    if output_path:
        Path(output_path).write_text(text + "\n", encoding="utf-8")
        click.echo(f"Written to {output_path}")
    else:
        click.echo(text)


@paper_group.command("fix")
@click.argument("file", type=click.Path(exists=True))
@click.option("--find", "find_text", required=True, help="Exact text to find.")
@click.option("--replace", "replace_text", required=True, help="Replacement text (empty string for deletion).")
@click.option("--confirm", is_flag=True, default=False, help="Skip confirmation prompt (auto-apply).")
@click.option("--no-build", is_flag=True, default=False, help="Skip post-edit build cycle.")
def paper_fix(file, find_text, replace_text, confirm, no_build):
    """Apply a single mechanical fix to a section file with event capture.

    Enforces single-match (find text must appear exactly once), shows a diff,
    prompts for confirmation, captures the edit as an event, and optionally
    runs the paper build cycle.
    """
    import subprocess
    from seldon.core.events import append_event, make_event

    file_path = Path(file)
    project_dir = Path.cwd()

    content = file_path.read_text(encoding="utf-8")
    count = content.count(find_text)

    if count == 0:
        click.echo(f"Error: Text not found in {file}.", err=True)
        raise SystemExit(1)
    if count > 1:
        click.echo(
            f"Error: Text appears {count} times in {file}. "
            "Use a longer/more specific --find string to match exactly once.",
            err=True,
        )
        raise SystemExit(1)

    # Show diff context
    idx = content.index(find_text)
    lines = content.splitlines(keepends=True)
    line_no = content[:idx].count("\n") + 1
    start = max(0, line_no - 4)
    end = min(len(lines), line_no + 3)

    click.echo(f"\n--- {file} (line {line_no}) ---")
    click.echo("BEFORE:")
    for i in range(start, end):
        prefix = ">> " if i + 1 == line_no else "   "
        click.echo(f"  {prefix}{i + 1}: {lines[i].rstrip()}")

    new_content = content.replace(find_text, replace_text, 1)
    new_lines = new_content.splitlines(keepends=True)
    click.echo("AFTER:")
    for i in range(start, min(len(new_lines), end)):
        prefix = ">> " if i + 1 == line_no else "   "
        click.echo(f"  {prefix}{i + 1}: {new_lines[i].rstrip()}")

    if not confirm:
        if not click.confirm("\nApply this fix?", default=False):
            click.echo("Aborted.")
            raise SystemExit(0)

    # Apply
    file_path.write_text(new_content, encoding="utf-8")

    # Capture event
    try:
        event = make_event(
            event_type="paper_fix",
            actor="human",
            authority="accepted",
            payload={
                "file": str(file_path),
                "find": find_text[:200],
                "replace": replace_text[:200],
                "diff_chars": len(replace_text) - len(find_text),
            },
        )
        append_event(project_dir, event)
    except Exception:
        pass  # Event capture is best-effort

    click.echo(f"Fixed: {file} — {abs(len(replace_text) - len(find_text))} characters changed.")

    if not no_build:
        click.echo("Running build cycle...")
        # check_glossary.py
        glossary_script = project_dir / "paper" / "check_glossary.py"
        if glossary_script.exists():
            subprocess.run(["python", str(glossary_script)], cwd=str(project_dir))
        # seldon paper sync
        subprocess.run(["seldon", "paper", "sync"], cwd=str(project_dir))
        # seldon paper build --no-render
        result = subprocess.run(
            ["seldon", "paper", "build", "--no-render"],
            cwd=str(project_dir),
        )
        click.echo(f"Build: {'clean' if result.returncode == 0 else 'failed'}")
