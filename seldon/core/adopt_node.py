"""`seldon artifact adopt`: a live node with no creating event is brought under the event store by appended lines
(SEL-236 Part B, AD-040-R4).

**Why.** `seldon rebuild` replays the store into an empty graph, so a node the store never created is deleted by it.
SEL-228 left seldon 7 such replay-check items: two DesignNotes written by raw Cypher on 2026-04-05, and their 5
`INFORMS` edges. Factory FAC-389 left 20: FAC-100 `afaa1f95` and FAC-92R `d6289696`, whose `artifact_created` lines
were removed by `git revert`s of their registration records while the store was a tracked file, and their 18 edges.
No command could write a creating event with an existing node's id: `seldon artifact create` always mints a new id.

**What it writes.** For each named node: one `artifact_created` carrying the node's id, type, live state and every
live property, then one `link_created` for each live edge between it and another artifact. All lines go in one append
and nothing is projected, because the graph already holds them. Replay applies line order and drops a line naming a
node not yet created (SEL-228, cause 2). Lines appended at the store's end come after every other node's creation.
Every creation in this append comes before every link in it. So replay now produces the node and its edges, and the
store's earlier lines that named the node are left as they are. Their effects are carried by the live properties.

**Prior art.** Terraform's `import`: state adopts an existing resource by its id, and nothing about the resource is
recreated. Event sourcing's compensating event (Fowler, "Event Sourcing", 2005; Helland, "Immutability Changes
Everything", CIDR 2015): the log is corrected only by new entries, never by editing old ones (AD-040-R4).

**What it refuses**, with nothing appended: an id the live graph does not hold; a node whose creating event replay
applies (it is not out-of-path state); an inherited type (`OntologyTerm`, restored by `seldon ontology sync`, not by
replay); a node with no readable type; a property value JSON cannot carry; and a live edge whose other end has no
creating event and is not adopted in the same call, because that `link_created` would replay to nothing. A node whose
creating event is an earlier adoption is reported `already adopted`, and nothing is appended for it. This makes a
second run a no-op.

**What replay makes differently from live, and replay-check does not compare:** a property's Neo4j temporal value is
stored as its ISO string, and a node with no `authority` or `created_by` gets the adoption event's (replay sets both
from the event). A label beyond `:Artifact:<type>` is reported, not written.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from seldon.core.events import make_event
from seldon.core.replay_check import INHERITED_ARTIFACT_TYPES, INTERNAL_LABELS
from seldon.core.sync import withdrawn_ids

#: Payload keys every adoption line carries; replay reads neither.
ADOPTED_KEY = "adopted"
REASON_KEY = "adoption_reason"
ARTIFACT_LABEL = "Artifact"


class AdoptError(ValueError):
    """A value the adoption cannot write as it reads it. Raised, never swallowed."""


def creating_events(events: Iterable[dict]) -> Dict[str, dict]:
    """`{artifact_id: event}` of every `artifact_created` replay applies (a withdrawn line is not one, AD-040-R4).

    The newest wins, so an id created twice is read by its last creation."""
    events = list(events)
    skip = withdrawn_ids(events)
    out: Dict[str, dict] = {}
    for e in events:
        if e.get("event_type") != "artifact_created" or e.get("event_id") in skip:
            continue
        aid = (e.get("payload") or {}).get("artifact_id")
        if aid:
            out[aid] = e
    return out


def event_ids_named(event: dict) -> set:
    """The artifact ids a line names: the one it acts on, a link's two ends, and a dispatcher record's task."""
    p = event.get("payload") or {}
    return {x for x in (p.get("artifact_id"), p.get("from_id"), p.get("to_id"), p.get("task_id"))
            if isinstance(x, str) and x}


def uncreated(events: List[dict], session, elsewhere: Dict[str, str], artifact_type: str = "ResearchTask") -> dict:
    """SEL-323: the artifacts of one type that this store never creates, sorted into what can be done about each.

    `elsewhere` is `{artifact_id: worktree}` of the creations a linked worktree's store still holds: they reach this
    store when that session's finish carries them, so adopting them now would create the node twice.

    `{"adoptable": [row], "in_worktree": [row], "gone": [row], "ends": [row], "unservable": [row]}`. A row is `{id,
    type, name, state, source_file, events, launches}`. `gone`: dispatcher records or typed lines name it and the live
    graph does not hold it, so there is nothing to adopt from. `ends`: what `adopt` needs in the same call, because an
    edge of an adoptable node ends there and it too has no creating event (followed until no new one appears).
    `unservable`: such an end that `adopt` refuses, an inherited type. Reads only."""
    created = creating_events(events)
    named: Dict[str, int] = {}
    launches: Dict[str, int] = {}
    typed: Dict[str, dict] = {}
    for e in events:
        p, kind = e.get("payload") or {}, e.get("event_type") or ""
        for aid in event_ids_named(e):
            named[aid] = named.get(aid, 0) + 1
        if p.get("artifact_type") == artifact_type and p.get("artifact_id"):
            typed.setdefault(p["artifact_id"], {})
        if artifact_type == "ResearchTask" and kind.startswith("dispatch_") and isinstance(p.get("task_id"), str):
            typed.setdefault(p["task_id"], {}).setdefault("source_file", p.get("source_file"))
            launches[p["task_id"]] = launches.get(p["task_id"], 0) + (kind == "dispatch_launched")
    live = {r["aid"]: r for r in session.run(
        "MATCH (n:Artifact) WHERE n.artifact_id IS NOT NULL AND (n.artifact_type = $t OR $t IN labels(n)) "
        "RETURN n.artifact_id AS aid, n.name AS name, n.state AS state, n.source_file AS source_file", t=artifact_type)}

    def row(aid: str, atype: Optional[str], props: Any) -> dict:
        return {"id": aid, "type": atype, "name": props.get("name"), "state": props.get("state"),
                "source_file": props.get("source_file") or typed.get(aid, {}).get("source_file"),
                "events": named.get(aid, 0), "launches": launches.get(aid, 0)}

    out: Dict[str, list] = {"adoptable": [], "in_worktree": [], "gone": [], "ends": [], "unservable": []}
    for aid in sorted((set(live) | set(typed)) - set(created)):
        r = row(aid, artifact_type, live.get(aid) or {})
        if aid in elsewhere:
            out["in_worktree"].append({**r, "worktree": elsewhere[aid]})
        else:
            out["adoptable" if aid in live else "gone"].append(r)
    have = set(created) | {r["id"] for r in out["adoptable"]}
    todo = [r["id"] for r in out["adoptable"]]
    while todo:
        _nodes, edges = read_live(session, todo)
        ends = {e[k] for e in edges for k in ("from_id", "to_id")} - have
        nodes, _edges = read_live(session, sorted(ends))
        todo = []
        for aid in sorted(ends):
            have.add(aid)
            atype = _type_of(nodes[aid])
            r = row(aid, atype, nodes[aid]["props"])
            if aid in elsewhere:
                out["unservable"].append({**r, "why": f"its creation is still in {elsewhere[aid]}"})
            elif atype is None or atype in INHERITED_ARTIFACT_TYPES:
                out["unservable"].append({**r, "why": "no single type" if atype is None else "an inherited type"})
            else:
                out["ends"].append(r)
                todo.append(aid)
    return out


def json_value(value: Any, where: str) -> Any:
    """A live property value as the store can hold it: a Neo4j temporal as its ISO string, a list item by item.
    Anything else that JSON cannot carry is refused by name, never coerced with `str()`."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [json_value(v, f"{where}[{i}]") for i, v in enumerate(value)]
    iso = getattr(value, "iso_format", None)
    if callable(iso):
        return iso()
    raise AdoptError(f"{where} is a {type(value).__name__}, which the event store cannot hold")


def read_live(session, ids: List[str]) -> tuple:
    """The live nodes named and every edge between one of them and another artifact: `(nodes, edges)`.

    `nodes` is `{id: {"labels", "props"}}` for the ids the graph holds. `edges` is `[{from_id, to_id, rel_type,
    from_type, to_type, props}]`. These are the same nodes and edges replay-check fingerprints: both ends carry
    `:Artifact`, neither carries an internal label, and both ends have an artifact id."""
    internal = list(INTERNAL_LABELS)
    nodes = {}
    for r in session.run("MATCH (n:Artifact) WHERE n.artifact_id IN $ids RETURN n.artifact_id AS aid, "
                         "labels(n) AS labels, properties(n) AS props", ids=ids):
        nodes[r["aid"]] = {"labels": list(r["labels"]), "props": dict(r["props"])}
    edges = [dict(r) for r in session.run(
        "MATCH (a:Artifact)-[r]->(b:Artifact) "
        "WHERE (a.artifact_id IN $ids OR b.artifact_id IN $ids) "
        "  AND NONE(l IN labels(a) WHERE l IN $internal) AND NONE(l IN labels(b) WHERE l IN $internal) "
        "  AND a.artifact_id IS NOT NULL AND b.artifact_id IS NOT NULL "
        "RETURN a.artifact_id AS from_id, b.artifact_id AS to_id, type(r) AS rel_type, "
        "       a.artifact_type AS from_type, b.artifact_type AS to_type, properties(r) AS props "
        "ORDER BY from_id, rel_type, to_id", ids=ids, internal=internal)]
    return nodes, edges


def _type_of(node: dict) -> Optional[str]:
    t = node["props"].get("artifact_type")
    if t:
        return t
    others = [label for label in node["labels"] if label != ARTIFACT_LABEL]
    return others[0] if len(others) == 1 else None


def plan(events: List[dict], nodes: Dict[str, dict], edges: List[dict], ids: List[str], *, actor: str,
         reason: str, session_id: Optional[str] = None) -> dict:
    """What adopting `ids` appends: `{append, adopted, already, refusals, extra_labels}`. Pure: no I/O.

    `refusals` is `[{id, why}]`. When it is not empty, the caller appends nothing: an adoption is whole or nothing.
    `append` is the creations first, then the links, each sorted, so the order replay needs holds within the append."""
    if not reason or not reason.strip():
        raise AdoptError("an adoption carries its reason (--reason): the store line says why it was written")
    created = creating_events(events)
    ids = list(dict.fromkeys(ids))
    refusals, already, todo = [], [], []
    for aid in ids:
        if aid not in nodes:
            refusals.append({"id": aid, "why": "the live graph holds no artifact with this id (give the full id)"})
            continue
        prior = created.get(aid)
        if prior is not None:
            if (prior.get("payload") or {}).get(ADOPTED_KEY):
                already.append(aid)
            else:
                refusals.append({"id": aid, "why": f"the store already creates it (event {prior.get('event_id')}, "
                                                    f"{prior.get('timestamp')}); it is not out-of-path state"})
            continue
        atype = _type_of(nodes[aid])
        if atype is None:
            refusals.append({"id": aid, "why": f"no artifact_type property and labels {nodes[aid]['labels']} name "
                                                f"no single type"})
            continue
        if atype in INHERITED_ARTIFACT_TYPES:
            refusals.append({"id": aid, "why": f"{atype} is inherited and restored by `seldon ontology sync`, not "
                                                f"by replay"})
            continue
        todo.append(aid)
    adopting = set(todo)
    exists_after = set(created) | adopting
    links, seen = [], set()
    for e in edges:
        if not ({e["from_id"], e["to_id"]} & adopting):
            continue
        key = (e["from_id"], e["rel_type"], e["to_id"])
        if key in seen:
            continue
        seen.add(key)
        missing = [end for end in (e["from_id"], e["to_id"]) if end not in exists_after]
        if missing:
            refusals.append({"id": next(iter({e["from_id"], e["to_id"]} & adopting)),
                             "why": f"its edge {e['from_id'][:8]} -[{e['rel_type']}]-> {e['to_id'][:8]} ends at "
                                    f"{', '.join(m[:8] for m in missing)}, which has no creating event; adopt it "
                                    f"in the same call, or the link replays to nothing"})
            continue
        links.append(e)
    out = {"append": [], "adopted": todo, "already": already, "refusals": refusals, "extra_labels": {}}
    if refusals:
        return out
    stamp = {ADOPTED_KEY: True, REASON_KEY: reason.strip()}
    for aid in todo:
        node = nodes[aid]
        atype = _type_of(node)
        props = {k: json_value(v, f"{aid[:8]}.{k}") for k, v in sorted(node["props"].items())}
        extra = sorted(set(node["labels"]) - {ARTIFACT_LABEL, atype})
        if extra:
            out["extra_labels"][aid] = extra
        out["append"].append(make_event(
            event_type="artifact_created", actor=actor, authority="accepted", session_id=session_id,
            payload={"artifact_id": aid, "artifact_type": atype, "properties": props, "from_state": None,
                     "to_state": node["props"].get("state"), **stamp}))
    for e in sorted(links, key=lambda x: (x["from_id"], x["rel_type"], x["to_id"])):
        props = {k: json_value(v, f"{e['from_id'][:8]}-[{e['rel_type']}]->{e['to_id'][:8]}.{k}")
                 for k, v in sorted((e.get("props") or {}).items())}
        out["append"].append(make_event(
            event_type="link_created", actor=actor, authority="accepted", session_id=session_id,
            payload={"from_id": e["from_id"], "to_id": e["to_id"], "from_type": e.get("from_type"),
                     "to_type": e.get("to_type"), "rel_type": e["rel_type"], "properties": props, **stamp}))
    return out


def adopt(project_dir, driver, database: str, ids: List[str], *, actor: str, reason: str, dry_run: bool = False,
          session_id: Optional[str] = None) -> dict:
    """Read the store and the live graph, plan, and append the plan's lines in one append unless refused or `dry_run`.
    The graph is never written: the lines describe what it already holds."""
    from seldon.core.events import append_events, read_events
    events = read_events(project_dir)
    with driver.session(database=database) as session:
        nodes, edges = read_live(session, list(ids))
    out = plan(events, nodes, edges, list(ids), actor=actor, reason=reason, session_id=session_id)
    out["written"] = False
    if out["append"] and not out["refusals"] and not dry_run:
        append_events(project_dir, out["append"])
        out["written"] = True
    return out
