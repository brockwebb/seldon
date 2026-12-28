from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from neo4j import Session


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def create_artifact(
    session: Session,
    artifact_type: str,
    properties: Dict[str, Any],
) -> None:
    """
    Create a node with double-label pattern: :Artifact:<artifact_type>.

    artifact_type is used as the second label directly. Properties dict
    must include 'artifact_id' and 'state'.

    Note: Neo4j driver does not support parameterized labels, so artifact_type
    is injected via string formatting. It must be validated by domain config
    before reaching this function.
    """
    props = dict(properties)
    props.setdefault("artifact_type", artifact_type)
    props.setdefault("created_at", _now_iso())

    cypher = f"CREATE (a:Artifact:{artifact_type} $props)"
    session.run(cypher, props=props)


def update_artifact(
    session: Session,
    artifact_id: str,
    properties: Dict[str, Any],
) -> None:
    """SET additional properties on an existing artifact node."""
    session.run(
        "MATCH (a:Artifact {artifact_id: $id}) SET a += $props",
        id=artifact_id,
        props=properties,
    )


def change_state(
    session: Session,
    artifact_id: str,
    new_state: str,
) -> None:
    """
    Update the state property on an artifact node.

    State machine validation must be performed by core/state.py BEFORE
    calling this function. This function only writes to Neo4j.
    """
    session.run(
        "MATCH (a:Artifact {artifact_id: $id}) SET a.state = $state",
        id=artifact_id,
        state=new_state,
    )


def create_link(
    session: Session,
    from_id: str,
    to_id: str,
    rel_type: str,
    properties: Dict[str, Any],
) -> None:
    """
    Project a directed relationship between two artifact nodes: one edge per `(from, rel_type, to)`.

    rel_type is validated by domain config before reaching this function.
    Uses uppercase convention (e.g., GENERATED_BY).

    SEL-101 (REVIEW-008 F-13): `MERGE`, not `CREATE`. A repeated `link_created` for a pair that already has the edge
    asserts a fact the graph holds, and projects to nothing; the first assertion's properties stay (`ON CREATE`). The
    projection already treated the relation as a set: `remove_link` (one `link_removed`) deletes every copy. Before,
    every repetition (a replay of a log holding two, two concurrent `issue update` runs) added a copy; SEL-085 checked
    first in one caller (`plan_trace_writes`) and `seldon issue dedupe-links` repairs the copies an older projection
    left. Evidence that no relation means anything by its multiplicity: the live graph's repeated pairs, 2026-12-02,
    were 78 `REMEDIATED_BY` pairs with no properties, and no other type (`docs/evidence/sel101/`, by
    `scripts/sel101/duplicate_edges.py`).
    """
    props = dict(properties)
    props.setdefault("created_at", _now_iso())
    cypher = (
        f"MATCH (a:Artifact {{artifact_id: $from_id}}), "
        f"(b:Artifact {{artifact_id: $to_id}}) "
        f"MERGE (a)-[r:{rel_type}]->(b) "
        f"ON CREATE SET r = $props"
    )
    session.run(cypher, from_id=from_id, to_id=to_id, props=props)


def remove_link(
    session: Session,
    from_id: str,
    to_id: str,
    rel_type: str,
) -> None:
    """Delete a specific directed relationship between two artifacts."""
    cypher = (
        f"MATCH (a:Artifact {{artifact_id: $from_id}})"
        f"-[r:{rel_type}]->"
        f"(b:Artifact {{artifact_id: $to_id}}) "
        f"DELETE r"
    )
    session.run(cypher, from_id=from_id, to_id=to_id)


# ---------------------------------------------------------------------------
# Relationship-type case canonicalisation
# ---------------------------------------------------------------------------
#
# UPPERCASE is the canonical spelling of a relationship type, and it is
# canonical *by construction*, not by convention: every sanctioned write path
# uppercases before the type reaches Neo4j —
# ``seldon.core.artifacts.create_link`` and ``remove_link`` both call
# ``rel_type.upper()``, and event replay in ``seldon.core.sync._apply_event``
# does the same. The domain config declares type names in lowercase; that
# lowercase name is what the JSONL event records and what validation matches,
# but it is never what the graph stores.
#
# A relationship stored in any other case therefore cannot have come from a
# sanctioned write. It is graph-only drift, and it is invisible: every
# type-filtered query in this codebase names the uppercase form, so a
# lowercase twin is silently skipped rather than reported.

#: Relationship type names are interpolated into Cypher (the driver cannot
#: parameterise them), so anything that reaches interpolation is checked
#: against this first.
_REL_TYPE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def canonical_rel_type(rel_type: str) -> str:
    """Return the canonical (uppercase) spelling of a relationship type.

    Args:
        rel_type: Relationship type name in any case.

    Returns:
        The uppercase form actually written to Neo4j by every sanctioned path.
    """
    return rel_type.upper()


def _assert_safe_rel_type(rel_type: str) -> None:
    """Reject a relationship type name that is unsafe to interpolate into Cypher.

    Args:
        rel_type: Candidate relationship type name.

    Raises:
        ValueError: If the name is empty or contains anything but an initial
            letter/underscore followed by letters, digits or underscores.
    """
    if not rel_type or not _REL_TYPE_RE.match(rel_type):
        raise ValueError(f"Invalid relationship type name: {rel_type!r}")


def find_noncanonical_rel_types(session: Session) -> List[Dict[str, Any]]:
    """Return every relationship type in the database stored in non-canonical case.

    Args:
        session: Open Neo4j session bound to the database to audit.

    Returns:
        One dict per offending type, sorted by type name, with keys
        ``rel_type`` (as stored), ``canonical`` (the uppercase form it should
        have) and ``count`` (how many relationships carry it). Empty list when
        the database is clean.
    """
    records = session.run(
        "MATCH (:Artifact)-[r]->(:Artifact) "
        "RETURN type(r) AS rel_type, count(r) AS cnt ORDER BY rel_type"
    ).data()
    return [
        {
            "rel_type": rec["rel_type"],
            "canonical": canonical_rel_type(rec["rel_type"]),
            "count": rec["cnt"],
        }
        for rec in records
        if rec["rel_type"] != canonical_rel_type(rec["rel_type"])
    ]


def get_relationships_of_type(
    session: Session,
    rel_type: str,
) -> List[Dict[str, Any]]:
    """Return every relationship whose type matches ``rel_type`` exactly.

    Type matching in Cypher is case-sensitive, so this returns only the exact
    spelling asked for — which is the point: it is how the non-canonical twin
    of a canonical type is enumerated before migration.

    Args:
        session: Open Neo4j session.
        rel_type: Exact relationship type name.

    Returns:
        One dict per relationship with keys ``from_id``, ``to_id`` and
        ``properties``. Endpoint ids are ``None`` for non-Artifact nodes.

    Raises:
        ValueError: If ``rel_type`` is not a safe identifier.
    """
    _assert_safe_rel_type(rel_type)
    cypher = (
        f"MATCH (a:Artifact)-[r:{rel_type}]->(b:Artifact) "
        f"RETURN a.artifact_id AS from_id, b.artifact_id AS to_id, "
        f"properties(r) AS properties "
        f"ORDER BY from_id, to_id"
    )
    return [dict(rec) for rec in session.run(cypher).data()]


def relationship_exists(
    session: Session,
    from_id: str,
    to_id: str,
    rel_type: str,
) -> bool:
    """Return True if a relationship of exactly this type joins the two artifacts.

    Args:
        session: Open Neo4j session.
        from_id: Source artifact_id.
        to_id: Target artifact_id.
        rel_type: Exact relationship type name.

    Returns:
        True when at least one such relationship exists.

    Raises:
        ValueError: If ``rel_type`` is not a safe identifier.
    """
    _assert_safe_rel_type(rel_type)
    cypher = (
        f"MATCH (a:Artifact {{artifact_id: $from_id}})-[r:{rel_type}]->"
        f"(b:Artifact {{artifact_id: $to_id}}) "
        f"RETURN count(r) AS cnt"
    )
    record = session.run(cypher, from_id=from_id, to_id=to_id).single()
    return bool(record and record["cnt"] > 0)


def get_artifact(
    session: Session,
    artifact_id: str,
) -> Optional[Dict[str, Any]]:
    """Return artifact properties dict, or None if not found."""
    result = session.run(
        "MATCH (a:Artifact {artifact_id: $id}) RETURN a",
        id=artifact_id,
    ).single()
    if result is None:
        return None
    return dict(result["a"])


def get_artifacts_by_type(
    session: Session,
    artifact_type: str,
) -> List[Dict[str, Any]]:
    """Return all artifacts with the given type label."""
    cypher = f"MATCH (a:Artifact:{artifact_type}) RETURN a"
    records = session.run(cypher).data()
    return [dict(r["a"]) for r in records]


def get_artifacts_by_state(
    session: Session,
    state: str,
) -> List[Dict[str, Any]]:
    """Return all artifacts with the given state value."""
    records = session.run(
        "MATCH (a:Artifact {state: $state}) RETURN a",
        state=state,
    ).data()
    return [dict(r["a"]) for r in records]


def get_neighbors(
    session: Session,
    artifact_id: str,
    rel_type: Optional[str] = None,
    direction: str = "both",
) -> List[Dict[str, Any]]:
    """
    Return 1-hop neighbors of the given artifact.

    direction: 'both' | 'out' | 'in'
    rel_type: if provided, filter by relationship type (e.g., 'GENERATED_BY')
    """
    rel_clause = f"[r:{rel_type}]" if rel_type else "[r]"
    if direction == "out":
        pattern = f"(a:Artifact {{artifact_id: $id}})-{rel_clause}->(b:Artifact)"
    elif direction == "in":
        pattern = f"(b:Artifact)-{rel_clause}->(a:Artifact {{artifact_id: $id}})"
    else:  # both
        pattern = f"(a:Artifact {{artifact_id: $id}})-{rel_clause}-(b:Artifact)"

    records = session.run(f"MATCH {pattern} RETURN DISTINCT b", id=artifact_id).data()
    return [dict(r["b"]) for r in records]


def get_provenance_chain(
    session: Session,
    artifact_id: str,
) -> List[Dict[str, Any]]:
    """
    Recursive upstream traversal — all ancestors reachable via any relationship.

    Uses Cypher variable-length path: (start)-[*]->(ancestor)
    """
    records = session.run(
        "MATCH (start:Artifact {artifact_id: $id})-[*]->(ancestor:Artifact) "
        "RETURN DISTINCT ancestor",
        id=artifact_id,
    ).data()
    return [dict(r["ancestor"]) for r in records]


def get_dependents(
    session: Session,
    artifact_id: str,
) -> List[Dict[str, Any]]:
    """
    Recursive downstream traversal — all artifacts that depend on this one.

    Uses Cypher variable-length path: (dependent)-[*]->(target)
    """
    records = session.run(
        "MATCH (dependent:Artifact)-[*]->(target:Artifact {artifact_id: $id}) "
        "RETURN DISTINCT dependent",
        id=artifact_id,
    ).data()
    return [dict(r["dependent"]) for r in records]


def get_stale_artifacts(session: Session) -> List[Dict[str, Any]]:
    """Return all artifacts in 'stale' state."""
    records = session.run(
        "MATCH (a:Artifact {state: 'stale'}) RETURN a"
    ).data()
    return [dict(r["a"]) for r in records]


def graph_stats(session: Session) -> Dict[str, Any]:
    """Return summary counts: total nodes, by_type, by_state, total_relationships."""
    total = session.run(
        "MATCH (a:Artifact) RETURN count(a) AS total"
    ).single()["total"]

    by_type_records = session.run(
        "MATCH (a:Artifact) RETURN a.artifact_type AS type, count(a) AS cnt"
    ).data()

    by_state_records = session.run(
        "MATCH (a:Artifact) RETURN a.state AS state, count(a) AS cnt"
    ).data()

    rel_count = session.run(
        "MATCH (:Artifact)-[r]->(:Artifact) RETURN count(r) AS total"
    ).single()["total"]

    return {
        "total_nodes": total,
        "total_relationships": rel_count,
        "by_type": {r["type"]: r["cnt"] for r in by_type_records if r["type"]},
        "by_state": {r["state"]: r["cnt"] for r in by_state_records if r["state"]},
    }


ALLOWED_LOOKUP_PROPERTIES = {"name", "path", "description", "term_id"}

#: SEL-067 (seldon 066e5b69; ai-readiness-kg `cc_tasks/2026-09-07_scan_run_2_RESULT.md` section 7.5): the states that
#: say an artifact was overtaken (`superseded`) or its premise failed (`withdrawn`), the same pair AD-028 asks a reason
#: for (`artifacts.REASON_REQUIRED_STATES`). Name resolution skips an artifact in one of them unless the caller widens
#: it, because a twin that was retired must not keep its name unresolvable for ever. They are matched on the node's
#: `state` whether or not the type's state machine declares them: ai-readiness-kg retired Figure and Script twins by
#: setting `state=superseded` as a property (its RESULT section 7.7), and those nodes are what resolution has to skip.
#: `retired` (SEL-357): the source left. A governed document that moved leaves a retired node with the name its
#: successor now holds.
RETIRED_STATES = ("superseded", "withdrawn", "retired")


def find_artifact_by_property(
    session: Session,
    artifact_type: str,
    property_name: str,
    property_value: str,
    include_superseded: bool = False,
) -> Optional[Dict[str, Any]]:
    """Find a single artifact by type and a unique property value.

    An artifact in a ``RETIRED_STATES`` state is not a candidate unless ``include_superseded`` is true (SEL-067).

    Returns the artifact dict, or None if not found.
    Raises ValueError if multiple matches found.
    Raises ValueError if property_name is not in ALLOWED_LOOKUP_PROPERTIES.
    """
    if property_name not in ALLOWED_LOOKUP_PROPERTIES:
        raise ValueError(
            f"Cannot search by property '{property_name}'. "
            f"Allowed: {ALLOWED_LOOKUP_PROPERTIES}"
        )
    if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', artifact_type):
        raise ValueError(f"Invalid artifact_type: '{artifact_type}'")
    cypher = (
        f"MATCH (a:Artifact:{artifact_type}) "
        f"WHERE a.{property_name} = $value "
        f"AND ($widen OR NOT coalesce(a.state, '') IN $retired) "
        f"RETURN a"
    )
    records = session.run(cypher, value=property_value, widen=include_superseded,
                          retired=list(RETIRED_STATES)).data()
    if len(records) == 0:
        return None
    if len(records) > 1:
        raise ValueError(
            f"Multiple {artifact_type} artifacts with {property_name}='{property_value}'. "
            f"Use --script-id with the exact UUID."
        )
    return dict(records[0]["a"])


def find_any_artifact_by_name(
    session: Session,
    name: str,
    include_superseded: bool = False,
) -> Optional[Dict[str, Any]]:
    """Find any artifact by its 'name' property across all types.

    An artifact in a ``RETIRED_STATES`` state is not a candidate unless ``include_superseded`` is true (SEL-067).

    Returns the artifact dict, or None if not found.
    Raises ValueError if multiple matches found.
    """
    records = session.run(
        "MATCH (a:Artifact) WHERE a.name = $name "
        "AND ($widen OR NOT coalesce(a.state, '') IN $retired) RETURN a",
        name=name, widen=include_superseded, retired=list(RETIRED_STATES),
    ).data()
    if len(records) == 0:
        return None
    if len(records) > 1:
        raise ValueError(
            f"Multiple artifacts with name='{name}'. Use --from-id with the exact UUID."
        )
    return dict(records[0]["a"])


def resolve_any_artifact_by_name(session: Session, name: str) -> Optional[Dict[str, Any]]:
    """An artifact named ``name``: the live one, or, when no live artifact holds the name, a retired one
    (SEL-071, REVIEW-002 F-14).

    For a caller that resolves a name it did not choose (a paper's ``{{result:NAME}}``, ``seldon paper impact NAME``,
    an Issue's ``--affects NAME``). SEL-067 hid retired artifacts from ``find_any_artifact_by_name`` so a live
    replacement and its superseded twin are not ambiguous; for these callers that turned a retired artifact into
    "not found". A live hit still wins, so the twins stay unambiguous, and a retired hit is returned for the caller to
    report by its state (``retired_state``).

    Raises ValueError if several live artifacts, or (with none live) several retired ones, hold the name.
    """
    live = find_any_artifact_by_name(session, name)
    if live is not None:
        return live
    return find_any_artifact_by_name(session, name, include_superseded=True)


def retired_state(artifact: Optional[Dict[str, Any]]) -> Optional[str]:
    """The artifact's state when it is one of ``RETIRED_STATES``, else None."""
    state = (artifact or {}).get("state")
    return state if state in RETIRED_STATES else None


def live_namesakes(
    session: Session,
    artifact_type: str,
    name: str,
    open_states: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Artifacts of ``artifact_type`` already named ``name`` that still hold the name (SEL-067, seldon 814e95d7).

    ``open_states`` None: any state but ``RETIRED_STATES`` holds it (a type such as Figure has no terminal state, so
    every live twin is a duplicate). A list: only those states hold it, for a caller that has the type's state machine
    and wants a terminal namesake (a deprecated Script) to release the name too. Oldest first, so the first is the
    one a refused caller is pointed at.
    """
    if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', artifact_type):
        raise ValueError(f"Invalid artifact_type: '{artifact_type}'")
    records = session.run(
        f"MATCH (a:Artifact:{artifact_type}) WHERE a.name = $name "
        f"AND NOT coalesce(a.state, '') IN $retired "
        f"AND ($any_open OR a.state IN $open) "
        f"RETURN a ORDER BY a.created_at",
        name=name, retired=list(RETIRED_STATES), any_open=open_states is None, open=list(open_states or []),
    ).data()
    return [dict(r["a"]) for r in records]


def create_indexes(session: Session) -> None:
    """Create indexes on Artifact nodes. Called once during `seldon init`."""
    session.run(
        "CREATE INDEX artifact_id IF NOT EXISTS FOR (a:Artifact) ON (a.artifact_id)"
    )
    session.run(
        "CREATE INDEX artifact_type IF NOT EXISTS FOR (a:Artifact) ON (a.artifact_type)"
    )
    session.run(
        "CREATE INDEX artifact_state IF NOT EXISTS FOR (a:Artifact) ON (a.state)"
    )
