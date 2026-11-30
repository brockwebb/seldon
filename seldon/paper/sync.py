"""
Paper sync module — reconciles PaperSection files on disk with graph state.

Run after editing section markdown files to:
- Detect content changes via SHA-256 hash comparison
- Update CITES edges for added/removed {{result:...}} and {{cite:...}} references
- Create REFERENCES_FIGURE / REFERENCES_TABLE edges from subsection tokens
- Transition states to stale when content changes (review/published → stale)
- Register untracked section files as new PaperSection artifacts

Note: At the parent section level, only result/cite references are tracked as CITES
edges. Figure and table references are tracked as REFERENCES_FIGURE / REFERENCES_TABLE
edges at the subsection level (## headings).
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from neo4j import Driver

from seldon.core import graph as graph_module
from seldon.core.artifacts import (
    create_artifact,
    create_link,
    remove_link,
    transition_state,
    update_artifact,
)
from seldon.domain.loader import DomainConfig
from seldon.paper.build import REFERENCE_PATTERN
from seldon.paper.numbering import XREF_PATTERN


# Ref types trackable as CITES edges from PaperSection
# (domain config: cites from_types=[PaperSection, Figure], to_types=[Result, Citation])
CITES_REF_TYPES = {"result": "Result", "cite": "Citation"}

# Relationship types allowed for f-string interpolation in _get_ref_edges
_ALLOWED_REL_TYPES = {"references_figure", "references_table"}

# States that should auto-transition to stale when content changes
STALE_ON_EDIT = {"review", "published"}


@dataclass
class SyncResult:
    """Outcome of syncing a single section file against its graph artifact."""

    filename: str
    status: str  # "unchanged" | "updated" | "untracked" | "registered" | "snapshot"
    refs_added: list = field(default_factory=list)
    refs_removed: list = field(default_factory=list)
    state_changed: bool = False
    artifact_id: Optional[str] = None
    suspected_oob: bool = False   # True when review/published section changed without --auto-stale
    prior_state: Optional[str] = None  # State before the hash change, for diagnostic output
    # SEL-071 (REVIEW-002 F-14): references that resolved to a superseded or withdrawn artifact, as
    # "<type>:<name> (<state>)". They are linked, as before SEL-067 hid retired artifacts, and reported here.
    refs_retired: list = field(default_factory=list)


def compute_file_hash(path: Path) -> str:
    """Return SHA-256 hex digest of the file content."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scan_references(text: str) -> set:
    """
    Extract {{type:name:field}} reference tokens, returning set of "type:name" keys.

    Only includes result and cite types (those trackable as CITES edges from
    a PaperSection node). Figure references are excluded from edge tracking.
    """
    refs = set()
    for match in REFERENCE_PATTERN.finditer(text):
        ref_type = match.group(1)
        name = match.group(2)
        if ref_type in CITES_REF_TYPES:
            refs.add(f"{ref_type}:{name}")
    return refs


def _slugify_heading(text: str) -> str:
    """Convert a heading string to a lowercase underscore slug."""
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower())
    return slug.strip("_")


def _parse_subsections(file_path: Path, parent_name: str, parent_depth: int) -> list[dict]:
    """
    Parse ## headings from a section file into structured subsection dicts.

    Returns list of dicts with keys:
        name, title, sequence, depth, content_hash, tokens (results/figures/tables)

    Only ## headings are parsed. ### and deeper are ignored.
    Files with no ## headings return [].
    """
    text = file_path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)

    # Find line indices of all ## headings (not ### or deeper)
    heading_lines = []
    for i, line in enumerate(lines):
        if re.match(r"^## [^#]", line):
            heading_lines.append(i)

    if not heading_lines:
        return []

    subsections = []
    for i, start_idx in enumerate(heading_lines):
        end_idx = heading_lines[i + 1] if i + 1 < len(heading_lines) else len(lines)
        seq = i + 1
        heading_text = lines[start_idx].lstrip("#").strip()
        # Hash includes the heading line: heading renames trigger subsection updates
        body_lines = lines[start_idx:end_idx]
        body_text = "".join(body_lines)

        content_hash = hashlib.sha256(body_text.encode("utf-8")).hexdigest()

        # Extract result and cite tokens from REFERENCE_PATTERN matches
        result_names = []
        cite_names = []
        for m in REFERENCE_PATTERN.finditer(body_text):
            ref_type = m.group(1)
            name = m.group(2)
            if ref_type == "result" and name not in result_names:
                result_names.append(name)
            elif ref_type == "cite" and name not in cite_names:
                cite_names.append(name)

        # Extract figure and table tokens (XREF_PATTERN: {{figure:NAME}} etc.)
        figure_names = []
        table_names = []
        for m in XREF_PATTERN.finditer(body_text):
            token_type = m.group(1)
            name = m.group(2)
            if token_type == "figure" and name not in figure_names:
                figure_names.append(name)
            elif token_type == "table" and name not in table_names:
                table_names.append(name)

        subsections.append({
            "name": f"{parent_name}:{_slugify_heading(heading_text)}",
            "title": heading_text,
            "sequence": seq,
            "depth": parent_depth + 1,
            "content_hash": content_hash,
            "tokens": {
                "results": result_names,
                "cites": cite_names,
                "figures": figure_names,
                "tables": table_names,
            },
        })

    return subsections


def _get_existing_subsections(driver, database: str, parent_id: str) -> dict:
    """
    Return existing subsection artifacts linked to parent via CONTAINS_SECTION.

    Returns dict keyed by subsection name → artifact dict (all node properties).
    """
    with driver.session(database=database) as session:
        records = session.run(
            "MATCH (p:Artifact {artifact_id: $pid})-[:CONTAINS_SECTION]->(c:Artifact) "
            "RETURN c",
            pid=parent_id,
        ).data()
    return {dict(r["c"])["name"]: dict(r["c"]) for r in records}


def _create_token_edges(
    driver, database, project_dir, domain_config, sub_id, tokens, actor,
):
    """Create CITES, REFERENCES_FIGURE, and REFERENCES_TABLE edges from subsection tokens."""
    # CITES edges for result and cite tokens
    for ref_name in tokens["results"]:
        target = _find_artifact_by_name(driver, database, ref_name)
        if target is not None:
            create_link(
                project_dir=project_dir, driver=driver, database=database,
                domain_config=domain_config,
                from_id=sub_id, to_id=target["artifact_id"],
                from_type="PaperSection", to_type="Result",
                rel_type="cites", actor=actor, authority="accepted",
            )
    for ref_name in tokens["cites"]:
        target = _find_artifact_by_name(driver, database, ref_name)
        if target is not None:
            create_link(
                project_dir=project_dir, driver=driver, database=database,
                domain_config=domain_config,
                from_id=sub_id, to_id=target["artifact_id"],
                from_type="PaperSection", to_type="Citation",
                rel_type="cites", actor=actor, authority="accepted",
            )
    # REFERENCES_FIGURE edges for figure tokens
    for fig_name in tokens["figures"]:
        target = _find_artifact_by_name(driver, database, fig_name)
        if target is not None:
            create_link(
                project_dir=project_dir, driver=driver, database=database,
                domain_config=domain_config,
                from_id=sub_id, to_id=target["artifact_id"],
                from_type="PaperSection", to_type="Figure",
                rel_type="references_figure", actor=actor, authority="accepted",
            )
    # REFERENCES_TABLE edges for table tokens
    for tbl_name in tokens["tables"]:
        target = _find_artifact_by_name(driver, database, tbl_name)
        if target is not None:
            create_link(
                project_dir=project_dir, driver=driver, database=database,
                domain_config=domain_config,
                from_id=sub_id, to_id=target["artifact_id"],
                from_type="PaperSection", to_type="Table",
                rel_type="references_table", actor=actor, authority="accepted",
            )


def _reconcile_token_edges(
    driver, database, project_dir, domain_config, sub_id, tokens, actor,
):
    """Reconcile CITES, REFERENCES_FIGURE, and REFERENCES_TABLE edges for an updated subsection."""
    # --- CITES edges (results + cites) ---
    existing_cites = _get_cites_edges(driver, database, sub_id)
    new_result_refs = {f"result:{r}" for r in tokens["results"]}
    new_cite_refs = {f"cite:{c}" for c in tokens["cites"]}
    new_cites_refs = new_result_refs | new_cite_refs

    for ref_key in sorted(new_cites_refs - set(existing_cites.keys())):
        ref_type, ref_name = ref_key.split(":", 1)
        target = _find_artifact_by_name(driver, database, ref_name)
        if target is not None:
            create_link(
                project_dir=project_dir, driver=driver, database=database,
                domain_config=domain_config,
                from_id=sub_id, to_id=target["artifact_id"],
                from_type="PaperSection", to_type=CITES_REF_TYPES[ref_type],
                rel_type="cites", actor=actor, authority="accepted",
            )
    for ref_key in sorted(set(existing_cites.keys()) - new_cites_refs):
        remove_link(
            project_dir=project_dir, driver=driver, database=database,
            from_id=sub_id, to_id=existing_cites[ref_key],
            rel_type="cites", actor=actor, authority="accepted",
        )

    # --- REFERENCES_FIGURE edges ---
    existing_figs = _get_ref_edges(driver, database, sub_id, "references_figure")
    new_figs = set(tokens["figures"])
    for fig_name in sorted(new_figs - set(existing_figs.keys())):
        target = _find_artifact_by_name(driver, database, fig_name)
        if target is not None:
            create_link(
                project_dir=project_dir, driver=driver, database=database,
                domain_config=domain_config,
                from_id=sub_id, to_id=target["artifact_id"],
                from_type="PaperSection", to_type="Figure",
                rel_type="references_figure", actor=actor, authority="accepted",
            )
    for fig_name in sorted(set(existing_figs.keys()) - new_figs):
        remove_link(
            project_dir=project_dir, driver=driver, database=database,
            from_id=sub_id, to_id=existing_figs[fig_name],
            rel_type="references_figure", actor=actor, authority="accepted",
        )

    # --- REFERENCES_TABLE edges ---
    existing_tbls = _get_ref_edges(driver, database, sub_id, "references_table")
    new_tbls = set(tokens["tables"])
    for tbl_name in sorted(new_tbls - set(existing_tbls.keys())):
        target = _find_artifact_by_name(driver, database, tbl_name)
        if target is not None:
            create_link(
                project_dir=project_dir, driver=driver, database=database,
                domain_config=domain_config,
                from_id=sub_id, to_id=target["artifact_id"],
                from_type="PaperSection", to_type="Table",
                rel_type="references_table", actor=actor, authority="accepted",
            )
    for tbl_name in sorted(set(existing_tbls.keys()) - new_tbls):
        remove_link(
            project_dir=project_dir, driver=driver, database=database,
            from_id=sub_id, to_id=existing_tbls[tbl_name],
            rel_type="references_table", actor=actor, authority="accepted",
        )


def _sync_subsections(
    driver,
    database: str,
    project_dir: Path,
    domain_config,
    parent_artifact: dict,
    subsections: list[dict],
    dry_run: bool = False,
    auto_stale: bool = False,
    actor: str = "human",
) -> None:
    """
    Create, update, or deprecate subsection PaperSection nodes based on parsed headings.

    - New subsections are created and linked via contains_section.
    - Existing unchanged subsections (same content_hash) are skipped.
    - Existing changed subsections have their content_hash updated.
    - Subsections present in graph but absent from file are marked deprecated.
    """
    parent_id = parent_artifact["artifact_id"]
    existing = _get_existing_subsections(driver, database, parent_id)
    parsed_names = {s["name"] for s in subsections}

    for sub in subsections:
        name = sub["name"]
        if name in existing:
            stored_hash = existing[name].get("content_hash")
            if stored_hash == sub["content_hash"]:
                continue  # Unchanged — skip
            if not dry_run:
                update_artifact(
                    project_dir=project_dir,
                    driver=driver,
                    database=database,
                    artifact_id=existing[name]["artifact_id"],
                    properties={"content_hash": sub["content_hash"]},
                    actor=actor,
                    authority="accepted",
                )
                # Reconcile token-based edges for updated subsection
                _reconcile_token_edges(
                    driver=driver, database=database, project_dir=project_dir,
                    domain_config=domain_config, sub_id=existing[name]["artifact_id"],
                    tokens=sub["tokens"], actor=actor,
                )
        else:
            if not dry_run:
                sub_id = create_artifact(
                    project_dir=project_dir,
                    driver=driver,
                    database=database,
                    domain_config=domain_config,
                    artifact_type="PaperSection",
                    properties={
                        "name": name,
                        "title": sub["title"],
                        "sequence": sub["sequence"],
                        "depth": sub["depth"],
                        "content_hash": sub["content_hash"],
                    },
                    actor=actor,
                    authority="accepted",
                )
                create_link(
                    project_dir=project_dir,
                    driver=driver,
                    database=database,
                    domain_config=domain_config,
                    from_id=parent_id,
                    to_id=sub_id,
                    from_type="PaperSection",
                    to_type="PaperSection",
                    rel_type="contains_section",
                    actor=actor,
                    authority="accepted",
                )
                # Create token-based edges from new subsection
                _create_token_edges(
                    driver=driver, database=database, project_dir=project_dir,
                    domain_config=domain_config, sub_id=sub_id,
                    tokens=sub["tokens"], actor=actor,
                )

    # Deprecate subsections no longer in the file
    for name, artifact in existing.items():
        if name not in parsed_names and not artifact.get("deprecated"):
            if not dry_run:
                update_artifact(
                    project_dir=project_dir,
                    driver=driver,
                    database=database,
                    artifact_id=artifact["artifact_id"],
                    properties={"deprecated": True},
                    actor=actor,
                    authority="accepted",
                )


def get_paper_section_artifacts(driver: Driver, database: str) -> dict:
    """
    Load all PaperSection artifacts from the graph.

    Returns a dict keyed by both 'name' and 'file_path' for flexible lookup.
    If a section has both, it appears under both keys (same dict value).
    """
    with driver.session(database=database) as session:
        records = session.run(
            "MATCH (a:Artifact:PaperSection) RETURN a"
        ).data()

    result = {}
    for r in records:
        artifact = dict(r["a"])
        if artifact.get("name"):
            result[artifact["name"]] = artifact
        if artifact.get("file_path"):
            result[artifact["file_path"]] = artifact
    return result


def _get_cites_edges(driver: Driver, database: str, artifact_id: str) -> dict:
    """
    Return existing outgoing CITES edges from a PaperSection.

    Returns dict keyed by "reftype:name" → target artifact_id.
    """
    with driver.session(database=database) as session:
        records = session.run(
            "MATCH (s:Artifact {artifact_id: $id})-[:CITES]->(t:Artifact) "
            "RETURN t.artifact_id AS target_id, t.artifact_type AS target_type, "
            "t.name AS target_name",
            id=artifact_id,
        ).data()

    edges = {}
    for r in records:
        target_name = r.get("target_name")
        target_type = r.get("target_type", "")
        if not target_name:
            continue
        for ref_type, art_type in CITES_REF_TYPES.items():
            if art_type == target_type:
                edges[f"{ref_type}:{target_name}"] = r["target_id"]
                break
    return edges


def _get_ref_edges(driver: Driver, database: str, artifact_id: str, rel_type: str) -> dict:
    """
    Return existing outgoing edges of a given relationship type from a PaperSection.

    Returns dict keyed by target name → target artifact_id.
    """
    if rel_type not in _ALLOWED_REL_TYPES:
        raise ValueError(f"Unsupported rel_type: {rel_type!r}")
    neo4j_rel = rel_type.upper()
    with driver.session(database=database) as session:
        records = session.run(
            f"MATCH (s:Artifact {{artifact_id: $id}})-[:{neo4j_rel}]->(t:Artifact) "
            "RETURN t.artifact_id AS target_id, t.name AS target_name",
            id=artifact_id,
        ).data()

    return {r["target_name"]: r["target_id"] for r in records if r.get("target_name")}


def _find_artifact_by_name(driver: Driver, database: str, name: str) -> Optional[dict]:
    """Find any artifact by its name property: the live one, else a retired one (SEL-071, REVIEW-002 F-14). A paper
    that names a superseded Result still cites it; `_retired_references` reports it. Returns artifact dict or None."""
    with driver.session(database=database) as session:
        return graph_module.resolve_any_artifact_by_name(session, name)


def _retired_references(driver: Driver, database: str, keys) -> list:
    """`"<type>:<name> (<state>)"` for each reference key (`type:name`) whose artifact is retired, sorted."""
    out = []
    for key in sorted(set(keys)):
        _type, name = key.split(":", 1)
        state = graph_module.retired_state(_find_artifact_by_name(driver, database, name))
        if state:
            out.append(f"{key} ({state})")
    return out


def _subsection_reference_keys(subsections: list) -> list:
    """Every `type:name` a set of parsed subsections references, in the form `scan_references` gives."""
    kinds = (("results", "result"), ("cites", "cite"), ("figures", "figure"), ("tables", "table"))
    return [f"{kind}:{name}" for sub in subsections for field_, kind in kinds for name in sub["tokens"][field_]]


def _section_retired(driver: Driver, database: str, section_path: Path, artifact: Optional[dict]) -> list:
    """A section file's retired references (`_retired_references`), whatever its sync status (SEL-077, REVIEW-004
    F-10): the references an updated section reconciles, read the same way for one that is unchanged, a snapshot,
    just registered or untracked. A section with `##` subsections is read at subsection level, as the update reads it;
    one without, by `scan_references` over its text."""
    name = (artifact or {}).get("name") or section_path.stem
    subsections = _parse_subsections(section_path, name, (artifact or {}).get("depth") or 0)
    own = set() if subsections else scan_references(section_path.read_text())
    return _retired_references(driver, database, [*own, *_subsection_reference_keys(subsections)])


def _extract_title(section_path: Path) -> str:
    """Extract the first # heading from a markdown file, or use stem as fallback."""
    text = section_path.read_text()
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return section_path.stem


def _register_section(
    driver: Driver,
    database: str,
    project_dir: Path,
    domain_config: DomainConfig,
    section_path: Path,
    actor: str,
) -> str:
    """
    Create a new PaperSection artifact for an untracked section file.

    Stores content_hash and creates initial CITES edges for any references
    found in the file, so the artifact is fully synced immediately after registration.
    """
    name = section_path.stem
    title = _extract_title(section_path)
    content_hash = compute_file_hash(section_path)

    artifact_id = create_artifact(
        project_dir=project_dir,
        driver=driver,
        database=database,
        domain_config=domain_config,
        artifact_type="PaperSection",
        properties={
            "name": name,
            "title": title,
            "file_path": str(section_path),
            "content_hash": content_hash,
        },
        actor=actor,
        authority="accepted",
    )

    # Create initial CITES edges for references found in the file
    text = section_path.read_text()
    for ref_key in sorted(scan_references(text)):
        ref_type, ref_name = ref_key.split(":", 1)
        target = _find_artifact_by_name(driver, database, ref_name)
        if target is None:
            continue
        create_link(
            project_dir=project_dir,
            driver=driver,
            database=database,
            domain_config=domain_config,
            from_id=artifact_id,
            to_id=target["artifact_id"],
            from_type="PaperSection",
            to_type=CITES_REF_TYPES[ref_type],
            rel_type="cites",
            actor=actor,
            authority="accepted",
        )

    return artifact_id


def sync_section(
    driver: Driver,
    database: str,
    project_dir: Path,
    domain_config: DomainConfig,
    section_path: Path,
    artifact: Optional[dict],
    dry_run: bool = False,
    auto_stale: bool = False,
    register_untracked: bool = False,
    actor: str = "human",
) -> SyncResult:
    """
    Sync a single section file against its PaperSection artifact.

    Returns a SyncResult describing what changed (or would change in dry_run mode).
    When dry_run=True, no JSONL events are written and no graph mutations occur.
    """
    filename = section_path.name

    if artifact is None:
        if register_untracked and not dry_run:
            artifact_id = _register_section(
                driver, database, project_dir, domain_config, section_path, actor
            )
            return SyncResult(
                filename=filename,
                status="registered",
                artifact_id=artifact_id,
                refs_retired=_section_retired(driver, database, section_path, None),
            )
        return SyncResult(filename=filename, status="untracked",
                          refs_retired=_section_retired(driver, database, section_path, None))

    # AD-027: a snapshot artifact's content_hash is the identity of the file as it
    # stood at registration. Sync (and therefore `verify --fix`) must never rewrite it.
    if artifact.get("snapshot") is True:
        return SyncResult(
            filename=filename,
            status="snapshot",
            artifact_id=artifact["artifact_id"],
            refs_retired=_section_retired(driver, database, section_path, artifact),
        )

    current_hash = compute_file_hash(section_path)
    stored_hash = artifact.get("content_hash")

    if stored_hash == current_hash:
        # SEL-077 (REVIEW-004 F-10): an unchanged section still cites what it cited, and a Result retired since its
        # last edit is linked to it all the same, so its retired references are reported as an updated section's are.
        return SyncResult(
            filename=filename,
            status="unchanged",
            artifact_id=artifact["artifact_id"],
            refs_retired=_section_retired(driver, database, section_path, artifact),
        )

    # Hash changed — reconcile references and subsections
    text = section_path.read_text()
    parent_depth = artifact.get("depth") or 0
    subsections = _parse_subsections(
        section_path, artifact.get("name", section_path.stem), parent_depth
    )
    has_subsections = len(subsections) > 0

    # When subsections exist, references are tracked at subsection level
    current_refs = set() if has_subsections else scan_references(text)
    existing_edges = _get_cites_edges(driver, database, artifact["artifact_id"])
    existing_ref_keys = set(existing_edges.keys())

    added_refs = sorted(current_refs - existing_ref_keys)
    removed_refs = sorted(existing_ref_keys - current_refs)

    current_state = artifact.get("state", "proposed")
    state_changed_would = current_state in STALE_ON_EDIT and auto_stale
    suspected_oob = current_state in STALE_ON_EDIT and not auto_stale

    if not dry_run:
        for ref_key in added_refs:
            ref_type, ref_name = ref_key.split(":", 1)
            target = _find_artifact_by_name(driver, database, ref_name)
            if target is None:
                continue
            create_link(
                project_dir=project_dir,
                driver=driver,
                database=database,
                domain_config=domain_config,
                from_id=artifact["artifact_id"],
                to_id=target["artifact_id"],
                from_type="PaperSection",
                to_type=CITES_REF_TYPES[ref_type],
                rel_type="cites",
                actor=actor,
                authority="accepted",
            )

        for ref_key in removed_refs:
            target_id = existing_edges[ref_key]
            remove_link(
                project_dir=project_dir,
                driver=driver,
                database=database,
                from_id=artifact["artifact_id"],
                to_id=target_id,
                rel_type="cites",
                actor=actor,
                authority="accepted",
            )

        update_artifact(
            project_dir=project_dir,
            driver=driver,
            database=database,
            artifact_id=artifact["artifact_id"],
            properties={"content_hash": current_hash},
            actor=actor,
            authority="accepted",
        )

        if state_changed_would:
            transition_state(
                project_dir=project_dir,
                driver=driver,
                database=database,
                domain_config=domain_config,
                artifact_id=artifact["artifact_id"],
                artifact_type="PaperSection",
                current_state=current_state,
                new_state="stale",
                actor=actor,
                authority="accepted",
            )

    _sync_subsections(
        driver=driver,
        database=database,
        project_dir=project_dir,
        domain_config=domain_config,
        parent_artifact=artifact,
        subsections=subsections,
        dry_run=dry_run,
        auto_stale=auto_stale,
        actor=actor,
    )

    return SyncResult(
        filename=filename,
        status="updated",
        refs_added=added_refs,
        refs_removed=removed_refs,
        state_changed=state_changed_would,
        artifact_id=artifact["artifact_id"],
        suspected_oob=suspected_oob,
        prior_state=current_state,
        refs_retired=_retired_references(driver, database,
                                         [*current_refs, *_subsection_reference_keys(subsections)]),
    )


def sync_all(
    driver: Driver,
    database: str,
    project_dir: Path,
    domain_config: DomainConfig,
    paper_dir: Path = None,
    dry_run: bool = False,
    auto_stale: bool = False,
    register_untracked: bool = False,
    actor: str = "human",
    sections_dir: Path = None,
) -> list:
    """
    Discover section files and sync each against graph state.

    Section files are discovered from sections_dir/*.md.
    If sections_dir is not provided, falls back to paper_dir/sections/.
    Returns list of SyncResult for all sections found.
    """
    if sections_dir is None:
        if paper_dir is None:
            return []
        sections_dir = paper_dir / "sections"
    if not sections_dir.exists():
        return []

    section_paths = sorted(sections_dir.glob("*.md"))
    section_artifacts = get_paper_section_artifacts(driver, database)

    results = []
    for path in section_paths:
        # Look up by stem name first, then by full file path
        artifact = (
            section_artifacts.get(path.stem)
            or section_artifacts.get(str(path))
        )
        result = sync_section(
            driver=driver,
            database=database,
            project_dir=project_dir,
            domain_config=domain_config,
            section_path=path,
            artifact=artifact,
            dry_run=dry_run,
            auto_stale=auto_stale,
            register_untracked=register_untracked,
            actor=actor,
        )
        results.append(result)
    return results
