from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from neo4j import Driver, Session

from seldon.core.events import read_events, read_events_since
from seldon.core.graph import (
    change_state,
    create_artifact,
    create_link,
    remove_link,
    update_artifact,
)

logger = logging.getLogger(__name__)

_META_KEY = "sync_point"

#: Every node label Seldon writes, and therefore the exact scope of a rebuild's
#: wipe. `:Artifact` covers every projected artifact — `create_artifact` writes
#: it alongside the artifact type on every node it creates — and the three
#: `_*Meta` labels are Seldon's bookkeeping: the sync point, the ontology
#: replica epoch, and the master epoch on an ontology master database.
#:
#: A label absent from this set is a co-tenant's, and a rebuild must not touch
#: it. Adding a node label to Seldon without adding it here would leave orphans
#: behind a rebuild, which is why `create_artifact` is the single creation path.
SELDON_OWNED_LABELS = (
    "Artifact",
    # AD-033-R10 / SEL-002 ADDENDUM 01: the register's projection. Every Decision node also
    # carries :Artifact (create_artifact's double label), so a rebuild already clears it; it is
    # named here so the set states every label a Seldon write creates, which is what 029-A asks.
    "Decision",
    "_SeldonMeta",
    "_OntologyReplicaMeta",
    "_OntologyMeta",
)

# Event types that carry ontology state. Their payloads hold only counts and the
# master epoch, not the terms themselves, so they cannot be projected from the
# payload alone — replay restores them by re-running the ontology sync against
# the master database once, after the event loop. See _restore_ontology.
_ONTOLOGY_EVENT_TYPES = frozenset({"ontology_synced", "ontology_ingested"})

# Event types that are deliberately audit-only: they record that something
# happened, but project no graph state. Recognised here so replay does not warn
# about them. An unrecognised type is still a real warning — that is the signal
# an emitter was added without a replay decision being made.
#
# `link_case_migrated` records that a relationship stored in non-canonical case
# was deleted by the rel-type case migration. It projects nothing on purpose:
# replay creates only the canonical (uppercase) spelling — `link_created` above
# uppercases unconditionally — so the non-canonical edge never exists in a
# replayed graph and there is nothing for this event to remove. Projecting it as
# a `link_removed` would be actively wrong: that path also uppercases, so replay
# would delete the canonical edge the migration just established.
#
# `legacy_event_id_assigned` records that a pre-envelope log record was given a
# deterministic derived id (see seldon/core/legacy_events.py). It is audit-only
# *deliberately*, for two reasons. First, it describes a property of the event
# log, not of the research domain — there is no artifact type it could project
# to, and inventing one would put log-maintenance bookkeeping into the same
# graph as the science. Second, `read_events` re-derives every legacy id on
# every read from the line's own content, so replay never needs to consult
# these records; they exist to freeze the derivation for audit and to detect
# tampering (`seldon verify` cross-checks them). Listing the type here rather
# than letting it fall through to the `else` branch is the whole point: nine
# migration records would otherwise emit nine WARNINGs on every single replay,
# which trains an operator to ignore replay warnings — precisely the signal
# this set exists to keep meaningful.
#
# The five `dispatch_*` / `cadence_*` types are the standing dispatcher's log (DN-006
# decisions 7 and 8). Each records an assertion the dispatcher made — this task was eligible
# under these criteria at this time; this period was due and nothing had served it — and each
# projects no graph state of its own, because the state they refer to is already projected by
# the `artifact_state_changed` of the claim and by the `artifact_created` of the registration.
# They were emitted without being listed here when `seldon dispatch` shipped, which meant a
# replay logged one WARNING per dispatch: exactly the noise this set exists to keep out.
_AUDIT_ONLY_EVENT_TYPES = frozenset(
    {
        "paper_fix",
        "link_case_migrated",
        "legacy_event_id_assigned",
        "dispatch_launched",
        "dispatch_finished",
        "dispatch_refused",
        "dispatch_observed_stop",
        "cadence_created",
        # AD-035 R2: the model lock moved. The lock FILE is the state; the event is its audit
        # trail (old and new ids, the evidence file), and there is no graph node to project.
        "models_lock_bumped",
        # RECALL-001: what registration listed for a task, and what its RESULT says it used. The chart reads
        # them; there is no graph node to project.
        "recall_listed",
        "recall_used",
        # SEL-246: what factory's context manager's reader pushed to a session and failed to read, folded at its finish.
        "recall_pushed",
        # SEL-088 (AD-036-R38): the verdict work the dispatcher filed for a held note, a filing registration refused,
        # and a note still held once its filings ran out. The filed task's own `artifact_created` is its node.
        "prior_art_work_filed",
        "prior_art_work_refused",
        "prior_art_work_exhausted",
        # SEL-170: the investigation the dispatcher filed for a session stopped at the spend kill point, or a filing
        # registration refused. The filed task's own `artifact_created` is its node.
        "spend_investigation_filed",
        "spend_investigation_refused",
        # SEL-130 (AD-036-R47): what the graph look at registration showed a task; `seldon go` reads it.
        "filing_look_listed",
        # SEL-034 (AD-038-R25) and SEL-096 (AD-040-R4): a kept session's lines were discarded. The record projects
        # nothing itself; under `common_dir` replay applies it by skipping the lines it withdraws (`withdrawn_ids`).
        "events_discarded",
        # SEL-098 (AD-034-R46): a merge round waited on a kept branch's held paths, or waited `kept_hold_s` and went on.
        "kept_hold_waited",
        "kept_hold_lapsed",
        # SEL-113 (AD-037-R9 as amended): a pass whose parallel opt-in does not count ran at one lane.
        "parallel_held_to_one",
        # SEL-115 (AD-038-R44 as amended by ADDENDUM 24): a network call the tool gate refused, a Bash command in a
        # finished session's log that named a host off its header, and a log that could not be read for it.
        "network_refused",
        "network_outside_header",
        "network_read_failed",
    }
)

#: The `events_discarded` payload key that says its `event_ids` are lines still in the store, withdrawn by this record
#: rather than kept out of it (SEL-096, AD-040-R4). Only such a record makes replay skip lines: under the tracked
#: placement the discarded lines never reached main's store, so the same rule there skips nothing.
WITHDRAWN_IN_STORE_KEY = "withdrawn_in_store"


def withdrawn_ids(events) -> set:
    """The ids of store lines a compensating `events_discarded` record withdrew (AD-040-R4).

    A store line is never removed. When a withdrawn, superseded or rejected task's session wrote to the shared store
    (`event_store.placement: common_dir`), its lines stay, and one `events_discarded` record carrying
    `withdrawn_in_store: true` names them; replay skips their effects, so a rebuild equals the rebuild of a store that
    never held them. Helland, "Immutability Changes Everything" (CIDR 2015): "Corrections can be made but only by
    making new entries in the ledger"; Fowler, "Retroactive Event" (2005), for an event that reverses earlier ones.
    The record may follow the lines it names, so replay reads the whole log for these ids before it applies any."""
    out: set = set()
    for e in events:
        if e.get("event_type") != "events_discarded":
            continue
        p = e.get("payload") or {}
        if p.get(WITHDRAWN_IN_STORE_KEY):
            out.update(x for x in (p.get("event_ids") or []) if x)
    return out


def get_sync_point(session: Session) -> Optional[str]:
    """
    Return the last synced event_id from the _SeldonMeta node.
    Returns None if no sync point has been set (fresh database).
    """
    result = session.run(
        "MATCH (m:_SeldonMeta {key: $key}) RETURN m.last_event_id AS id",
        key=_META_KEY,
    ).single()
    if result is None:
        return None
    return result["id"]


def set_sync_point(session: Session, event_id: str) -> None:
    """
    Upsert the sync point in the _SeldonMeta node.
    Uses MERGE to ensure only one sync_point node exists.
    """
    session.run(
        "MERGE (m:_SeldonMeta {key: $key}) "
        "SET m.last_event_id = $event_id, m.synced_at = $now",
        key=_META_KEY,
        event_id=event_id,
        now=datetime.now(timezone.utc).isoformat(),
    )


def _apply_event(session: Session, event: Dict[str, Any]) -> bool:
    """
    Apply a single event to the Neo4j projection.
    Each event_type maps to one or more Cypher operations.

    Returns True if this event requires an ontology restore after the replay
    loop completes (see _restore_ontology); False otherwise.
    """
    event_type = event["event_type"]
    payload = event.get("payload", {})

    if event_type == "artifact_created":
        props = {
            "artifact_id": payload["artifact_id"],
            "state": payload.get("to_state", "proposed"),
            "authority": event.get("authority", "accepted"),
            "created_by": event.get("actor", "human"),
        }
        props.update(payload.get("properties", {}))
        create_artifact(session, payload["artifact_type"], props)

    elif event_type == "artifact_updated":
        update_artifact(session, payload["artifact_id"], payload.get("properties", {}))

    elif event_type == "artifact_state_changed":
        change_state(session, payload["artifact_id"], payload["to_state"])

    elif event_type == "link_created":
        create_link(
            session,
            payload["from_id"],
            payload["to_id"],
            payload["rel_type"].upper(),
            payload.get("properties", {}),
        )

    elif event_type == "link_removed":
        remove_link(
            session,
            payload["from_id"],
            payload["to_id"],
            payload["rel_type"].upper(),
        )

    elif event_type in _ONTOLOGY_EVENT_TYPES:
        # Cannot be projected from the payload — signal a post-loop restore.
        return True

    elif event_type in _AUDIT_ONLY_EVENT_TYPES:
        logger.debug("Audit-only event_type '%s' — no graph projection", event_type)

    else:
        logger.warning("Unknown event_type '%s' — skipped during sync", event_type)

    return False


def _restore_ontology(project_path: Path, driver: Driver, database: str) -> None:
    """
    Restore ontology state after a replay that saw ontology events.

    Ontology events record only counts and the master epoch, so the terms cannot
    be rebuilt from the event log. The ontology's source of truth is the master
    database, and `seldon ontology sync` is the code path that pulls from it —
    so replay reuses that path rather than duplicating its logic.

    Runs once per replay regardless of how many ontology events were seen: the
    sync is idempotent and converges on the current master epoch, so replaying
    each event separately would repeat identical work.

    Failure here is logged, not raised. A rebuild that restored every artifact
    but could not reach the master ontology is degraded, not lost, and
    `seldon verify` reports the epoch mismatch. Raising would discard a
    successful artifact replay over a recoverable condition.
    """
    # Imported lazily: seldon.commands.ontology imports from seldon.core, so a
    # module-level import here would be circular.
    from seldon.commands.ontology import _do_sync
    from seldon.config import load_project_config

    try:
        config = load_project_config(project_path)
    except Exception as exc:
        logger.warning("Ontology restore skipped — could not load config: %s", exc)
        return

    try:
        result = _do_sync(driver, database, project_path, config, emit_event=False)
    except Exception as exc:
        logger.warning(
            "Ontology restore failed: %s. Artifacts were replayed successfully; "
            "run `seldon ontology sync` to finish restoring the ontology.",
            exc,
        )
        return

    logger.info(
        "Ontology restored to epoch %s (%s terms)",
        result.get("epoch"),
        result.get("terms"),
    )


def full_replay(
    project_path: Path,
    driver: Driver,
    database: str,
) -> int:
    """
    Replay ALL events from the JSONL log into a clean Neo4j database.

    DESTRUCTIVE on the Seldon graph in the target database: every node Seldon
    authored is deleted before replay begins. Use only on project databases
    (seldon_<slug>), never on shared databases.

    Scoped to Seldon's own labels rather than issuing `MATCH (n) DETACH DELETE
    n`. A project database may co-tenant a domain knowledge graph beside the
    Seldon artifact graph under disjoint labels, and an unscoped wipe destroys
    it — data this event log cannot replay and Seldon never owned. The scope is
    exhaustive by construction: `seldon.core.graph.create_artifact` is the only
    thing that creates an artifact node and it always writes `:Artifact`, and
    the three `_*Meta` labels are the whole of Seldon's bookkeeping.

    Returns the number of events replayed.
    """
    events = read_events(project_path)
    if not events:
        logger.info("full_replay: no events to replay")
        return 0

    with driver.session(database=database) as session:
        # Clear Seldon's own graph — destructive, project DB only. Any
        # co-tenant graph in the same database is left untouched.
        deleted = 0
        for label in SELDON_OWNED_LABELS:
            summary = session.run(
                f"MATCH (n:{label}) DETACH DELETE n"
            ).consume()
            deleted += summary.counters.nodes_deleted
        logger.info(
            "full_replay: cleared %d Seldon node(s) from database '%s'",
            deleted,
            database,
        )

        needs_ontology_restore = False
        skip = withdrawn_ids(events)
        for event in events:
            if event.get("event_id") in skip:
                continue
            if _apply_event(session, event):
                needs_ontology_restore = True

        set_sync_point(session, events[-1]["event_id"])

    # After the session closes — _do_sync opens its own session.
    if needs_ontology_restore:
        _restore_ontology(project_path, driver, database)

    logger.info("full_replay: replayed %d events into '%s'", len(events), database)
    return len(events)


def incremental_sync(
    project_path: Path,
    driver: Driver,
    database: str,
) -> int:
    """
    Replay only events that have not yet been synced to Neo4j.

    Reads the current sync point from _SeldonMeta, then replays all events
    appended after that point. If no sync point exists, falls back to full_replay.

    Returns the number of new events applied.
    """
    with driver.session(database=database) as session:
        sync_point = get_sync_point(session)

    if sync_point is None:
        logger.info("incremental_sync: no sync point found, falling back to full_replay")
        return full_replay(project_path, driver, database)

    new_events = read_events_since(project_path, sync_point)
    if not new_events:
        logger.info("incremental_sync: no new events since '%s'", sync_point)
        return 0

    # A withdrawn line already applied before its record arrived stays applied here; the live compensation the record
    # was written with (AD-038-R25's transitions, updates and unlinks, themselves events) is what walks it back.
    skip = withdrawn_ids(read_events(project_path))
    with driver.session(database=database) as session:
        needs_ontology_restore = False
        for event in new_events:
            if event.get("event_id") in skip:
                continue
            if _apply_event(session, event):
                needs_ontology_restore = True
        set_sync_point(session, new_events[-1]["event_id"])

    if needs_ontology_restore:
        _restore_ontology(project_path, driver, database)

    logger.info(
        "incremental_sync: applied %d new events into '%s'", len(new_events), database
    )
    return len(new_events)
