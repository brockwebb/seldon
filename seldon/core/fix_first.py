"""A fix for a fault that has recurred launches ahead of other work (SEL-162, AD-034 ADDENDUM 35).

**The class.** `dispatch.recurring_fix_first: {min_seen, register}` names one class of work once, in configuration, as
the coordination lane does (`seldon.core.lane`, AD-038-R40). A candidate is a member when its task file's
`**Failure class:**` line (factory DN-019 D3, the line a fix task already carries) reads:

- "seen before" at least `min_seen` times (default 2: a class seen once is an event, twice is a recurrence;
  the `fixing-a-fault` skill's "a thing seen once is noted, a thing seen repeatedly gets diagnosed");
- "change: removes the cause" (Lunney et al.'s Prevent, not Mitigate, Detect or Repair; DN-019 D3);
- and the failure-class register (`register`, factory's `state/failure_classes.json`) holds the line's key as a failure
  class, not a candidate group (FAC-272), whose own count of tasks (`instance_tasks`) is also at least `min_seen`.

No author sets a priority: the stated count is the author's, the register's is the measurement, and both must reach
the parameter. A task that claims the class (its line reaches `min_seen` and removes the cause) without the register
behind it is ordered as ordinary work, and one `dispatch_fix_first_ordinary` record per task, key and reason says why.

**The order** (`dispatch.fifo`): the coordination lane, then finished work waiting to land (SEL-142, AD-034 ADDENDUM 30),
then this class, then work he asked for (SEL-295, AD-034 ADDENDUM 52), then everything else; first filed within each
(DN-006 decision 9). Every project has the class (`DEFAULT`); `recurring_fix_first: false` turns it off.

**Prior art.** Expediting a class ahead of first-in-first-out is the queueing discipline Reinertsen lists beside FIFO
as "High Cost of Delay First" (QCon 2011, slide 23, held: factory_kg:reinertsen2011qcon); a recurring fault's cost of
delay is the recurrences while its fix waits (the after-action's 24 in 9 tasks). Lunney et al. 2017 (held:
factory_kg:lunney2017postmortemactions, p. 3): "outstanding P1 AIs have been open almost as long as outstanding P3 AIs",
the same finding as the after-action's 8.3 h against 8.4 h, where nothing told the two apart. The form, a class named
once by the operator rather than a priority per job, is the lane's (Slurm QOS; Kubernetes PriorityClass). Non-preemptive
priority-class queueing theory (Cobham 1954): *requires verification*, not held.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

#: The `seldon.yaml` key under `dispatch:`.
KEY = "recurring_fix_first"
#: The class of a project whose `seldon.yaml` does not name it (SEL-295, AD-034 ADDENDUM 52): on, with factory's
#: register, in the checkout beside the project's own. `recurring_fix_first: false` turns it off.
DEFAULT = {"min_seen": 2, "register": "../factory/state/failure_classes.json"}
#: The task-file header the class is read from (factory DN-019 D3).
HEADER = "Failure class"
#: A class seen once is an event; seen twice it has recurred (`fixing-a-fault`: "A thing seen once is noted. A thing
#: seen repeatedly gets `diagnosing-bugs`"). Tightened only from the data, never by an author (the task's step 2).
MIN_SEEN_DEFAULT = 2
#: DN-019 D3's change that removes the cause (Lunney et al.'s Prevent), the only change the class admits.
CHANGE_REMOVES = "removes the cause"
#: The key a row carries its judgement under.
ROW_KEY = "recurring_fix"
#: The one record that says why a claim is ordered as ordinary work.
EVENT_ORDINARY = "dispatch_fix_first_ordinary"

#: Why a claim is not a member.
NO_REGISTER_ENTRY = "no_register_entry"
REGISTER_COUNT_BELOW = "register_count_below_min_seen"
REGISTER_UNREADABLE = "register_unreadable"
#: What decided a member: the register, or (no register configured) the header alone.
BASIS_REGISTER = "register"
BASIS_HEADER = "header_only"

# Factory's `scripts/failure_classes.py` LINE_RE (DN-019 D3 as amended by FAC-246), read on the header's VALUE: the key,
# "seen before: <n>|first" with optional ids or words up to the `|`, the cause, and the change. Copied, not imported:
# factory is a consumer, and seldon reads a consumer's line the way that consumer's own parser does.
LINE_RE = re.compile(r"^\s*(?P<key>[^|]+?)\s*\|\s*seen before:\s*(?P<seen>first|\d+)"
                     r"(?:\s*\((?P<ids>[^)]*)\)|(?![\w.])[^|\n]*)?\s*\|\s*cause:\s*(?P<cause>.+?)\s*\|\s*change:\s*"
                     r"(?P<change>removes the cause|catches its effects)\s*\.?"
                     r"(?:\s*\|\s*sfv:\s*(?P<sfv>[^|\n]*?))?\s*\.?\s*$")


class FixFirstConfigError(ValueError):
    """`dispatch.recurring_fix_first` is malformed."""


def load(value, base: Path) -> dict | bool | None:
    """`dispatch.recurring_fix_first`, validated. None is no class; so is `false`, returned as `False` so that a second
    load of the same block (`DEFAULT` stands in for an absent key there) does not turn it back on. `register` resolves
    against `base`, the primary checkout (`worktree.anchor`), because factory's register is gitignored and exists only
    there."""
    if value is None or value is False:
        return value
    if not isinstance(value, dict):
        raise FixFirstConfigError(f"dispatch.{KEY} must be a mapping, got {value!r}")
    unknown = sorted(set(value) - {"min_seen", "register", "register_path"})
    if unknown:
        raise FixFirstConfigError(f"dispatch.{KEY} has unknown key(s) {unknown}: expected min_seen, register")
    n = value.get("min_seen", MIN_SEEN_DEFAULT)
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise FixFirstConfigError(f"dispatch.{KEY}.min_seen must be a whole number of at least 1, got {n!r}")
    reg = value.get("register")
    if reg is not None and (not isinstance(reg, str) or not reg.strip()):
        raise FixFirstConfigError(f"dispatch.{KEY}.register must be the failure-class register's path (relative to "
                                  f"the project), got {reg!r}")
    path = None if reg is None else (Path(reg) if Path(reg).is_absolute() else Path(base) / reg)
    return {"min_seen": n, "register": reg, "register_path": path}


def parse_line(value: str | None) -> dict | None:
    """The D3 line's key, count (0 for "first") and change, or None when the value is not such a line."""
    m = LINE_RE.match(value or "")
    if not m:
        return None
    return {"key": m.group("key").strip().strip("`"), "seen": 0 if m.group("seen") == "first" else int(m.group("seen")),
            "change": m.group("change")}


def read_register(path: Path | None) -> dict:
    """The register's failure classes by every key they carry: `{keys: {key: {id, tasks}}, classes, generated, error,
    path}`.

    Read fresh each pass (factory rewrites it every tick). An absent or unreadable register is not raised: the order
    is an expedite, not a gate, so a pass goes on and every claim it would have admitted is recorded as unreadable.
    `path` None is no register configured.

    SEL-273 (REVIEW-016 F-10): a register of any other shape than the one read here is unreadable too: the whole body
    is parsed once into typed entries (`_classes`; King 2019, Parse, don't validate) before anything is offered, so a
    wrong one offers no key at all. The entries were built outside the `try`, and one null in another repository's
    file stopped every pass here.

    SEL-213 (AD-034 ADDENDUM 36): `classes` is every failure class once, `{id, keys, instances, in_place}`, for the
    recurring-class hold's window: each instance's `{repo, code, at}` (factory's `instance_list`, `at` ISO UTC) and
    `cause.in_place`, when the cause's fix took effect. Candidate groups are left out here too (FAC-272)."""
    out = {"keys": {}, "classes": [], "generated": None, "error": None, "path": None if path is None else str(path)}
    if path is None:
        return out
    try:
        body = json.loads(Path(path).read_text(encoding="utf-8"))
        classes = _classes(_shaped(body, dict, "the register")["classes"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        out["error"] = f"{path}: {type(exc).__name__}: {exc}"
        return out
    out["generated"] = body.get("generated")
    for c in classes:
        entry = {"id": c["id"], "tasks": c.pop("tasks")}
        for k in c["keys"]:
            out["keys"].setdefault(k, entry)
        out["classes"].append(c)
    return out


def _shaped(value, kind: type, what: str):
    """`value` when it is a `kind`, else a TypeError naming `what`. A bool is not a count."""
    if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
        raise TypeError(f"{what} is {type(value).__name__}, not {kind.__name__}")
    return value


def _classes(value) -> list:
    """The register's failure classes as `{id, keys, tasks, in_place, instances}`, candidate groups left out (FAC-272).
    Raises TypeError on any other shape. A field that is absent or null is empty; `classes` itself is not optional."""
    out = []
    for n, c in enumerate(_shaped(value, list, "classes")):
        at = f"classes[{n}]"
        if _shaped(c, dict, at).get("candidate"):
            continue     # FAC-272: a candidate group is not a failure class; the lookup offers no key from it.

        def field(name: str, kind: type, empty):
            got = c.get(name)
            return empty if got is None else _shaped(got, kind, f"{at}.{name}")
        cid = _shaped(c.get("id"), str, f"{at}.id")
        keys = [_shaped(k, str, f"{at}.keys[]") for k in field("keys", list, [])]
        instances = [_shaped(i, dict, f"{at}.instance_list[]") for i in field("instance_list", list, [])]
        out.append({"id": cid, "keys": [k for k in dict.fromkeys([cid, *keys]) if k],
                    "tasks": field("instance_tasks", int, 0), "in_place": field("cause", dict, {}).get("in_place"),
                    "instances": [{k: i.get(k) for k in ("repo", "code", "at")} for i in instances if i.get("at")]})
    return out


def judge(value: str | None, fx: dict, register: dict) -> dict:
    """Whether a task whose `**Failure class:**` value is `value` is a member.

    `{member, claims, key, seen, change, register_tasks, basis, reason, detail}`. `claims` is whether the line itself
    reaches the class (count at least `min_seen`, removes the cause); `reason` is set only for a claim that is not a
    member, the case one record explains."""
    line = parse_line(value)
    out = {"member": False, "claims": False, "key": None, "seen": None, "change": None, "register_tasks": None,
           "basis": None, "reason": None, "detail": None}
    if line is None:
        return out
    out.update(key=line["key"], seen=line["seen"], change=line["change"])
    if line["seen"] < fx["min_seen"] or line["change"] != CHANGE_REMOVES:
        return out
    out["claims"] = True
    if fx["register_path"] is None:
        out.update(member=True, basis=BASIS_HEADER)
        return out
    if register.get("error"):
        out.update(reason=REGISTER_UNREADABLE, detail=register["error"])
        return out
    entry = register["keys"].get(line["key"])
    if entry is None:
        out.update(reason=NO_REGISTER_ENTRY,
                   detail=f"the register ({register['path']}, generated {register['generated']}) holds no failure "
                          f"class with key {line['key']!r}")
        return out
    out["register_tasks"] = entry["tasks"]
    if entry["tasks"] < fx["min_seen"]:
        out.update(reason=REGISTER_COUNT_BELOW,
                   detail=f"the register counts {entry['tasks']} task(s) in class {entry['id']!r}, below min_seen "
                          f"{fx['min_seen']}; the line says {line['seen']}")
        return out
    out.update(member=True, basis=BASIS_REGISTER)
    return out


def annotate(rows: list, project_dir: Path, fx: dict | None) -> set:
    """Judge every candidate row that has a task file; set `row[ROW_KEY]` on each that carries a `**Failure class:**`
    line, and return the members' task ids. `fx` None (no key) touches nothing and returns an empty set."""
    if not fx:
        return set()
    from seldon.core import dispatch as D
    register = read_register(fx["register_path"])
    members = set()
    for row in rows:
        if not row.get("candidate") or not row.get("source_file"):
            continue
        path = Path(project_dir) / row["source_file"]
        try:
            text = path.read_text(encoding="utf-8", errors="surrogateescape")
        except OSError:
            continue     # static_checks already made a missing file not a candidate; nothing to order.
        value = D._header_value(text, HEADER)
        if value is None:
            continue
        row[ROW_KEY] = judge(value, fx, register)
        if row[ROW_KEY]["member"]:
            members.add(row["task_id"])
    return members


def records_due(rows: list, events: list) -> list:
    """The payloads of the `EVENT_ORDINARY` records not yet written: one per task, key and reason (DN-006 decision 7,
    one record per episode, never one per pass)."""
    done = {(p.get("task_id"), p.get("key"), p.get("reason"))
            for e in events if e.get("event_type") == EVENT_ORDINARY for p in [e.get("payload") or {}]}
    out = []
    for row in rows:
        j = row.get(ROW_KEY)
        if not j or not j["claims"] or j["member"]:
            continue
        ident = (row.get("task_id"), j["key"], j["reason"])
        if ident in done:
            continue
        done.add(ident)
        out.append({"task_id": row.get("task_id"), "name": row.get("name"), "source_file": row.get("source_file"),
                    "key": j["key"], "seen": j["seen"], "reason": j["reason"], "detail": j["detail"],
                    "why": f"its **Failure class:** line claims recurring class {j['key']!r} (seen before "
                           f"{j['seen']}, removes the cause), but {j['detail']}; it is ordered as ordinary work, by "
                           f"when it was filed"})
    return out
