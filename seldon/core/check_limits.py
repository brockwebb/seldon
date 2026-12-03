"""SEL-095 (AD-034 ADDENDUM 23, factory DN-013 sections 4.1 to 4.5): a check's time limit is computed from the
check's own recorded passing durations, as a point to look and a point to stop.

The hand limit `dispatch.stations.check_timeout_s` (1,800 s, an assumption) stopped squiddy's kit pass three times on
2026-12-01, though 66 of the ledger's 70 passing kit passes ran longer than it (median 3,894 s) and the kit pass has
its own ceiling of 10,800 s. DN-013 decides the rule; this module computes it. Pure apart from reading the files a
nested ceiling names: no event is written here (the check runner writes the look rows, `stations._run_watched`).

* **The category** (DN-013 4.1) is the repository and the check's command with paths, ids, hashes and dates masked
  (`mask_command`). No catch-all class is a category: a command with no history has no samples and is in its first
  run. A path is masked to its shape, not to one token (SEL-108, REVIEW-009 F-06): a directory, a file with its
  suffix and a node id bound different amounts of work, and the samples a category pools must be exchangeable for
  `min_samples`' 1/(n + 1) argument to hold (RFC 6298 likewise keeps one estimator per path). A shell's `-c` string
  is masked word by word as a command of its own.
* **The samples** (DN-013 4.2) are the category's recorded passing durations, in time order, from the event store's
  Stop-gate (`stop_gate`) and re-gate (`dispatch_regated`) records. A run that was stopped or timed out is not a
  sample (RFC 6298 section 3, Karn). For a check that runs work with its own declared ledger (a squiddy kit pass), the
  ledger's passing runs are samples too, read only, and a ledger run that one of the check's own samples already
  spans is not counted twice.
* **The point to look** is RFC 6298's timer (section 2): `SRTT <- R`, `RTTVAR <- R/2` on the first sample;
  `RTTVAR <- (1 - beta) RTTVAR + beta |SRTT - R'|`, then `SRTT <- (1 - alpha) SRTT + alpha R'`; look at
  `SRTT + K RTTVAR`, floor 1 s (section 2.4). With no samples the look is the hand limit (section 2.1's 1 s before
  any measurement, here the configured `check_timeout_s`).
* **The point to stop** is `2 x the longest passing sample` (Berndt, Baltes and Bach 2024, eq. 4) at
  `min_samples` (20) or more samples; below that, `max(hand, 2 x the longest)`: data may loosen the hand limit,
  never tighten it (DN-013 4.5). It is never below the look (the stop is where the look's back-off ends) and, after
  consecutive limit stops of the category with no pass between, it is backed off by `backoff` per stop (RFC 6298
  section 5.5 and 5.7, Karn and Partridge 1987: a timed-out run gives no sample, so the backed-off timer is kept
  until a run passes; without it a lasting slowdown would make the category unpassable).
* **Nesting** (DN-013 4.4): a check whose command runs work with its own declared ceiling (`nested_ceilings`; the
  default names squiddy's kit pass and its `kit.yaml` `wall_clock_ceiling_seconds`) is never stopped below that
  ceiling. `stop_hook_limit` applies the same rule one level up: the Stop hook's timeout is never below the sum of
  the stops of the checks (and the scoped gate) it runs.

Every constant is named config (`CHECK_LIMIT_DEFAULTS`, `dispatch.stations.check_limit`) with its basis.
"""
from __future__ import annotations

import json
import math
import re
import shlex
from pathlib import Path
from typing import Iterable

import yaml

from seldon.core.timestamps import parse_ts

# ------------------------------------------------------------------------------------------- the records

#: One look at a running check (DN-013 4.3): its signs of life, the limits and their basis, the verdict and action.
EVENT_LIMIT_LOOK = "limit_look"
#: The end of a check that was looked at: `passed`, `failed` or `stopped`, with its total duration (DN-013 4.3).
EVENT_LIMIT_OUTCOME = "limit_outcome"
#: A check stopped at its point to stop while still moving.
REASON_LIMIT_STOP = "limit_stop"
#: A check stopped because it made no progress (no output line) for longer than its gap stop: a hang.
REASON_LIMIT_HANG = "limit_hang"
#: The limit's name as the look rows give it.
LIMIT_NAME = "dispatch.stations.check_limit"
#: The kind (DN-013 4.6) every category here has.
KIND_CHECK = "check"

VERDICT_MOVING = "moving"
VERDICT_NOT_MOVING = "not_moving"
VERDICT_DEAD = "dead"
ACTION_KEPT = "kept_waiting"
ACTION_STOPPED = "stopped"
ACTION_ENDED = "ended"

OUTCOME_PASSED = "passed"
OUTCOME_FAILED = "failed"
OUTCOME_STOPPED = "stopped"

# ------------------------------------------------------------------------------------------- the config

#: `dispatch.stations.check_limit` defaults. Each value's basis is stated; each is overridable per project.
CHECK_LIMIT_DEFAULTS = {
    # RFC 6298 section 2.3: `RTO <- SRTT + max (G, K*RTTVAR)` "where K = 4". DN-013 4.2.
    "k": 4,
    # RFC 6298 section 2.3: alpha = 1/8, the weight of a new sample in SRTT. DN-013 4.2.
    "alpha": 0.125,
    # RFC 6298 section 2.3: beta = 1/4, the weight of a new deviation in RTTVAR. DN-013 4.2.
    "beta": 0.25,
    # RFC 6298 section 2.4: "Whenever RTO is computed, if it is less than 1 second, then the RTO SHOULD be rounded up
    # to 1 second." DN-013 4.2: no look is taken before 1 s. The stop is never below the look, so it is the stop's
    # floor too.
    "look_floor_s": 1.0,
    # RFC 6298 section 5.5: `RTO <- RTO * 2`. DN-013 4.3: the next look comes after twice the previous wait; and a
    # category's stop is doubled per consecutive limit stop with no pass between (section 5.7, Karn).
    "backoff": 2,
    # Berndt, Baltes and Bach 2024, eq. 4: "the new max duration cannot be larger than twice the value of the highest
    # previous execution time". DN-013 4.4.
    "stop_factor": 2,
    # DN-013 4.5: the computed stop replaces the hand limit at n >= 20 passing runs; below it may only loosen it. If
    # runs are exchangeable the next exceeds all n with chance 1/(n + 1), under 5% at 20 (order statistics).
    "min_samples": 20,
    # DN-013 4.4 (nesting): commands that run work with their own declared ceiling. `match` is a regular expression
    # searched in the command; `ceiling` is `<path>#<key>` in the check's tree (else the primary checkout); `ledger`,
    # when given, names that work's own record of passing runs, read only, as extra samples (DN-013 4.6, the check
    # row). The default is squiddy's kit pass (squiddy `squiddy/kit.yaml`: `wall_clock_ceiling_seconds`, 10,800 s;
    # `pass_ledger`, `kit/ledger/passes.jsonl`, whose `kit_suite_pass` rows with `payload.passed` are passing passes
    # timed by `payload.started_utc` to `payload.finished_utc`). It applies only where the command matches and the
    # file exists.
    "nested_ceilings": [
        # `python -m squiddy.kitpass record-pass` (every squiddy task's form) or the console script's
        # `squiddy kit record-pass` (the ledger's own `provenance.source`).
        {"match": r"(?:^|\s)(?:squiddy\.kitpass|squiddy\s+kit)\s+record-pass\b",
         "ceiling": "squiddy/kit.yaml#wall_clock_ceiling_seconds",
         "ledger": {"path": "squiddy/kit.yaml#pass_ledger", "type": "kit_suite_pass", "passed": "payload.passed",
                    "started": "payload.started_utc", "finished": "payload.finished_utc"}},
    ],
}

_LEDGER_KEYS = ("path", "type", "passed", "started", "finished")


class CheckLimitConfigError(ValueError):
    """A `dispatch.stations.check_limit` value is malformed."""


def load_config(block) -> dict:
    """`dispatch.stations.check_limit` over `CHECK_LIMIT_DEFAULTS`, validated. Unknown keys refuse (a misspelt
    constant would otherwise silently be the default)."""
    block = {} if block is None else block
    if not isinstance(block, dict):
        raise CheckLimitConfigError(f"dispatch.stations.check_limit must be a mapping, got {block!r}")
    unknown = sorted(set(block) - set(CHECK_LIMIT_DEFAULTS))
    if unknown:
        raise CheckLimitConfigError(f"dispatch.stations.check_limit has unknown key(s) {unknown}; "
                                    f"known: {sorted(CHECK_LIMIT_DEFAULTS)}")
    out = {**CHECK_LIMIT_DEFAULTS, **block}
    for key in ("k", "look_floor_s", "stop_factor"):
        v = out[key]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
            raise CheckLimitConfigError(f"dispatch.stations.check_limit.{key} must be a positive finite number, "
                                        f"got {v!r}")
    for key in ("alpha", "beta"):
        v = out[key]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 < v <= 1:
            raise CheckLimitConfigError(f"dispatch.stations.check_limit.{key} must be in (0, 1], got {v!r}")
    v = out["backoff"]
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 1:
        raise CheckLimitConfigError(f"dispatch.stations.check_limit.backoff must be a finite number of at least 1, "
                                    f"got {v!r}")
    v = out["min_samples"]
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        raise CheckLimitConfigError(f"dispatch.stations.check_limit.min_samples must be a whole number of at least "
                                    f"1, got {v!r}")
    nested = out["nested_ceilings"]
    if not isinstance(nested, list):
        raise CheckLimitConfigError(f"dispatch.stations.check_limit.nested_ceilings must be a list, got {nested!r}")
    for i, n in enumerate(nested):
        where = f"dispatch.stations.check_limit.nested_ceilings[{i}]"
        if not isinstance(n, dict) or not isinstance(n.get("match"), str) or not _is_ref(n.get("ceiling")):
            raise CheckLimitConfigError(f"{where} needs `match` (a regular expression) and `ceiling` "
                                        f"(`<path>#<key>`), got {n!r}")
        extra = sorted(set(n) - {"match", "ceiling", "ledger"})
        if extra:
            raise CheckLimitConfigError(f"{where} has unknown key(s) {extra}")
        try:
            re.compile(n["match"])
        except re.error as exc:
            raise CheckLimitConfigError(f"{where}.match {n['match']!r} does not compile: {exc}") from exc
        led = n.get("ledger")
        if led is not None and (not isinstance(led, dict) or set(led) != set(_LEDGER_KEYS)
                                or not _is_ref(led["path"]) or not all(isinstance(led[k], str) for k in _LEDGER_KEYS)):
            raise CheckLimitConfigError(f"{where}.ledger must be a mapping of exactly {list(_LEDGER_KEYS)} "
                                        f"(`path` as `<path>#<key>`), got {led!r}")
    return out


def _is_ref(value) -> bool:
    return isinstance(value, str) and value.count("#") == 1 and all(value.split("#"))


# ------------------------------------------------------------------------------------------- the category

#: A token is a path when it has a directory part, a pytest node id, or one of these suffixes.
_PATH_SUFFIXES = (".py", ".md", ".yaml", ".yml", ".json", ".jsonl", ".txt", ".toml", ".sh", ".csv", ".log", ".xml")
#: A file's suffix, kept in its mask (`<file.py>`): the kind of file is part of the work a command does.
_SUFFIX = re.compile(r"\.[A-Za-z0-9]{1,8}$")
#: Shells whose `-c` string is itself a command (SEL-108): it is re-split and its words masked, not masked whole.
_SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh"})
#: A shell's option word that carries `-c` (`-c`, `-ec`, `-lc`).
_SHELL_C = re.compile(r"^-[A-Za-z]*c[A-Za-z]*$")
_MASKS = (
    (re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"), "<id>"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?"), "<date>"),
    # Task, finding and decision ids: SEL-095, REVIEW-006-F1, AD-034-R11, FAC-159.
    (re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]*\d[A-Z0-9]*)+\b"), "<id>"),
    # A hash or short id: seven or more hex digits, at least one of them a digit, so a plain word is left alone.
    (re.compile(r"\b(?=[0-9a-fA-F]*\d)[0-9a-fA-F]{7,64}\b"), "<hash>"),
)


def _is_path(token: str) -> bool:
    # A URL is not a path; nor is a string with whitespace (a `python -c` program, a quoted pattern): it is a
    # program or a pattern, and masking it whole would pool every program into one category (SEL-108).
    if "://" in token or re.search(r"\s", token):
        return False
    return "/" in token or "::" in token or token.endswith(_PATH_SUFFIXES)


def _path_shape(token: str) -> str:
    """The mask of a path (SEL-108): its shape, which bounds the work a command does on it, and nothing of its name.
    `<node>` a pytest node id (one test), `<dir>` a directory (`tests/`: every file under it), `<file.py>` a file
    with its suffix, `<path>` a path whose text does not say which (`/opt/anaconda3/bin/python`, `seldon/core`)."""
    if "::" in token:
        return "<node>"
    if token.endswith("/"):
        return "<dir>"
    m = _SUFFIX.search(token.rsplit("/", 1)[-1])
    if m and m.start() > 0:
        return f"<file{m.group(0)}>"
    return "<path>"


def _mask_token(token: str) -> str:
    if token.startswith("--") and "=" in token:
        opt, value = token.split("=", 1)
        return f"{opt}={_mask_token(value)}"
    if _is_path(token):
        return _path_shape(token)
    for pat, sub in _MASKS:
        token = pat.sub(sub, token)
    return token


def _is_shell(token: str) -> bool:
    return token.rsplit("/", 1)[-1] in _SHELLS


def _quote(masked: str) -> str:
    # The key is read, never run: a token is quoted only where a space or a quote would make the join ambiguous.
    return shlex.quote(masked) if re.search(r"[\s'\"]", masked) or not masked else masked


def mask_command(command: str) -> str:
    """The command with paths, ids, hashes and dates masked (DN-013 4.1, AD-034-R50), its tokens re-joined with
    single spaces: the part of a category key that names the thing bounded. A path is masked to its shape
    (`_path_shape`), one mask per path, so the count of path arguments is kept; a shell's `-c` string is re-split and
    masked as a command of its own (SEL-108). Two runs of `pytest tests/test_a.py -q` and `pytest tests/test_b.py -q`
    are one category; `pytest tests/ -q` (a directory) is another, and `-k a` and `-k b` are two."""
    try:
        tokens = shlex.split(command)
    except ValueError:
        tokens = command.split()
    out = []
    for i, t in enumerate(tokens):
        if i >= 2 and _SHELL_C.match(tokens[i - 1]) and _is_shell(tokens[i - 2]):
            out.append(_quote(mask_command(t)))
        else:
            out.append(_quote(_mask_token(t)))
    return " ".join(out)


def category(repository: str, command: str) -> str:
    """The category key (DN-013 4.1): repository, kind and masked command."""
    return f"{repository}|{KIND_CHECK}|{mask_command(command)}"


def repository_of(project_dir: Path) -> str:
    """The repository part of a key: the primary checkout's directory name (each project has its own event store)."""
    return Path(project_dir).resolve().name


# ------------------------------------------------------------------------------------------- the samples

def _row_sample(row: dict, ts: str) -> tuple | None:
    """`(ts, seconds, ended_at)` for a check row that is a sample, else None. Karn (RFC 6298 section 3): a run that
    was stopped or timed out is ambiguous and never a sample."""
    if not isinstance(row, dict) or row.get("outcome") != "pass" or row.get("timed_out") or row.get("limit_reason"):
        return None
    s = row.get("seconds")
    if isinstance(s, bool) or not isinstance(s, (int, float)) or not math.isfinite(s) or s < 0:
        return None
    return (row.get("started_at") or ts, float(s), row.get("ended_at"))


def _record_rows(event: dict):
    """The check rows a Stop-gate or re-gate record carries, each with the record's time."""
    p = event.get("payload") or {}
    ts = event.get("timestamp") or ""
    t = event.get("event_type")
    if t == "stop_gate":
        for part in p.get("parts") or []:
            for r in (part or {}).get("checks") or []:
                yield ts, r
    elif t == "dispatch_regated":
        for r in p.get("checks") or []:
            yield ts, r


def store_history(events: Iterable[dict], repository: str) -> dict:
    """`{category: {"samples": [(ts, seconds, ended_at)], "stops": [ts]}}` from the event store, each list in time
    order: the passing check durations of the Stop-gate and re-gate records, and the times of the category's limit
    stops (`limit_outcome` rows with outcome `stopped`), which `limit_for` backs the stop off by."""
    hist: dict = {}
    for e in events:
        t = e.get("event_type")
        if t in ("stop_gate", "dispatch_regated"):
            for ts, r in _record_rows(e):
                s = _row_sample(r, ts)
                if s is None or not r.get("command"):
                    continue
                hist.setdefault(category(repository, r["command"]), {"samples": [], "stops": []})["samples"].append(s)
        elif t == EVENT_LIMIT_OUTCOME:
            p = e.get("payload") or {}
            if p.get("outcome") == OUTCOME_STOPPED and p.get("category"):
                hist.setdefault(p["category"], {"samples": [], "stops": []})["stops"].append(
                    p.get("ended_at") or e.get("timestamp") or "")
    for h in hist.values():
        h["samples"].sort(key=lambda x: _sort_key(x[0]))
        h["stops"].sort(key=_sort_key)
    return hist


def _sort_key(ts: str):
    d = parse_ts(ts) if ts else None
    return (d is None, d.timestamp() if d else 0.0)


def _dig(obj, dotted: str):
    for k in dotted.split("."):
        if not isinstance(obj, dict):
            return None
        obj = obj.get(k)
    return obj


def read_ref(ref: str, roots: list) -> tuple:
    """`(value, file, root)` of `<path>#<key>` in the first root that holds the file; `(None, None, None)` when no
    root does.
    Raises CheckLimitConfigError when the file exists and the key does not read (a declared ceiling must be read
    or the failure named, never silently ignored)."""
    rel, key = ref.split("#", 1)
    for root in roots:
        if root is None:
            continue
        f = Path(root) / rel
        if f.is_file():
            try:
                data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError) as exc:
                raise CheckLimitConfigError(f"{f}: does not read as YAML: {exc}") from exc
            value = _dig(data, key)
            if value is None:
                raise CheckLimitConfigError(f"{f}: has no key {key!r}")
            return value, f, Path(root)
    return None, None, None


def ledger_samples(ledger: dict, roots: list) -> list:
    """The passing runs of a nested work's own ledger, `(ts, seconds, None)` in time order, read only."""
    rel, _f, root = read_ref(ledger["path"], roots)
    if rel is None:
        return []
    # The ledger path the ref holds (squiddy's `pass_ledger`) is relative to the checkout root the ref was read in.
    target = Path(rel) if Path(rel).is_absolute() else root / rel
    if not target.is_file():
        return []
    out = []
    with target.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue    # a torn last line is the ledger's own concern; it is not a sample
            if row.get("type") != ledger["type"] or _dig(row, ledger["passed"]) is not True:
                continue
            a, b = parse_ts(_dig(row, ledger["started"]) or ""), parse_ts(_dig(row, ledger["finished"]) or "")
            if a is None or b is None or b < a:
                continue
            out.append((a.isoformat(), (b - a).total_seconds(), b.isoformat()))
    out.sort(key=lambda x: _sort_key(x[0]))
    return out


def _spanned(ledger_run: tuple, own: list) -> bool:
    """Whether one of the check's own samples spans this ledger run (the same run, recorded twice)."""
    a, b = parse_ts(ledger_run[0]), parse_ts(ledger_run[2] or "")
    if a is None or b is None:
        return False
    for ts, _s, end in own:
        sa, sb = parse_ts(ts), parse_ts(end or "")
        if sa is not None and sb is not None and sa <= a and b <= sb:
            return True
    return False


# ------------------------------------------------------------------------------------------- the computation

def rto(samples: list, cfg: dict) -> dict:
    """RFC 6298 section 2 over `samples` (seconds, in time order): `{n, srtt, rttvar, look_s}`; `look_s` None with
    no samples."""
    srtt = rttvar = None
    for r in samples:
        if srtt is None:
            srtt, rttvar = r, r / 2
        else:
            rttvar = (1 - cfg["beta"]) * rttvar + cfg["beta"] * abs(srtt - r)
            srtt = (1 - cfg["alpha"]) * srtt + cfg["alpha"] * r
    if srtt is None:
        return {"n": 0, "srtt": None, "rttvar": None, "look_s": None}
    return {"n": len(samples), "srtt": round(srtt, 3), "rttvar": round(rttvar, 3),
            "look_s": round(max(cfg["look_floor_s"], srtt + cfg["k"] * rttvar), 3)}


def nested_for(command: str, cfg: dict) -> dict | None:
    """The first `nested_ceilings` entry whose `match` the command carries, or None."""
    for n in cfg["nested_ceilings"]:
        if re.search(n["match"], command):
            return n
    return None


def limit_for(command: str, *, repository: str, hand_s: float, cfg: dict, history: dict,
              tree: Path | None = None, primary: Path | None = None) -> dict:
    """The computed limit of one check: its category, the look and the stop, and what they came from.

    `history` is `store_history`'s map; `tree` is where the check runs (a nested ceiling is read there first) and
    `primary` the project's primary checkout (a nested ledger is read there first: it is the record of passes)."""
    cat = category(repository, command)
    h = history.get(cat) or {"samples": [], "stops": []}
    own = list(h["samples"])
    out = {"name": LIMIT_NAME, "kind": KIND_CHECK, "category": cat, "hand_s": hand_s}
    nest = nested_for(command, cfg)
    extra: list = []
    if nest is not None:
        roots = [tree, primary]
        try:
            ceiling, src, _root = read_ref(nest["ceiling"], roots)
            if ceiling is not None:
                if isinstance(ceiling, bool) or not isinstance(ceiling, (int, float)) or not math.isfinite(ceiling) \
                        or ceiling <= 0:
                    raise CheckLimitConfigError(f"{src}: {nest['ceiling']} is not a positive number: {ceiling!r}")
                out["nested"] = {"ceiling_s": float(ceiling), "ref": nest["ceiling"], "file": str(src)}
            if nest.get("ledger"):
                extra = [r for r in ledger_samples(nest["ledger"], [primary, tree]) if not _spanned(r, own)]
                out["ledger_samples"] = len(extra)
        except (CheckLimitConfigError, OSError) as exc:
            # Recorded on the limit and so on every look row and check row: the nesting rule could not be applied.
            out["nested_error"] = str(exc)
    samples = sorted(own + extra, key=lambda x: _sort_key(x[0]))
    seconds = [s for _ts, s, _e in samples]
    timer = rto(seconds, cfg)
    n = timer["n"]
    longest = max(seconds) if seconds else None
    if n >= cfg["min_samples"]:
        stop, basis = cfg["stop_factor"] * longest, "computed"
    elif n:
        stop, basis = max(hand_s, cfg["stop_factor"] * longest), "hand_or_loosened"
    else:
        stop, basis = hand_s, "hand"
    look = timer["look_s"] if n else hand_s
    # Karn (RFC 6298 section 5.5, 5.7): each limit stop since the category's last passing sample doubles the stop.
    last_pass = samples[-1][0] if samples else ""
    backed = [t for t in h["stops"] if _sort_key(t) > _sort_key(last_pass)] if last_pass else list(h["stops"])
    if backed:
        stop *= cfg["backoff"] ** len(backed)
        out["backed_off"] = len(backed)
    stop = max(stop, look)
    if out.get("nested") and stop < out["nested"]["ceiling_s"]:
        stop, out["nested"]["raised_from_s"] = out["nested"]["ceiling_s"], round(stop, 3)
    look = min(look, stop)
    out.update(n=n, srtt=timer["srtt"], rttvar=timer["rttvar"], longest_s=None if longest is None else round(longest, 3),
               look_s=round(look, 3), stop_s=round(stop, 3), basis=basis, backoff=cfg["backoff"],
               # DN-013 4.4: the gap stop is 2 x the longest recorded gap between progress marks; no check records
               # its gaps yet (`max_gap_s` on the outcome row starts that record), so until it does the gap stop is
               # the point to stop (the task's Part B step 1).
               gap_stop_s=round(stop, 3), gap_basis="stop")
    return out


def limits_for(commands: Iterable[str], *, project_dir: Path, scfg: dict, events: list,
               tree: Path | None = None) -> dict:
    """`{command: limit_for(...)}` for each command, over one read of the history."""
    cfg = load_config(scfg.get("check_limit"))
    repo = repository_of(project_dir)
    history = store_history(events, repo)
    return {c: limit_for(c, repository=repo, hand_s=float(scfg["check_timeout_s"]), cfg=cfg, history=history,
                         tree=tree, primary=Path(project_dir)) for c in commands}


def stop_hook_limit(configured_s: int, stops: list, gate_s: float | None = None) -> dict:
    """DN-013 4.4's nesting rule one level up: the Stop hook's timeout is never below the sum of the stops of what it
    runs (`stops`, `(command, stop_s)` for each check of each Part, and the scoped gate's timeout `gate_s` when the
    project declares slices). Where the configured `stop_gate_timeout_s` would be below that sum, the hook's limit is
    raised to it, and `reason` says so."""
    required = sum(s for _c, s in stops) + (gate_s or 0)
    timeout = max(int(configured_s), int(math.ceil(required)))
    out = {"configured_s": int(configured_s), "required_s": round(required, 3), "timeout_s": timeout,
           "raised": timeout > int(configured_s), "checks": [{"command": c, "stop_s": s} for c, s in stops]}
    if gate_s:
        out["gate_s"] = gate_s
    if out["raised"]:
        out["reason"] = (f"stop_gate_timeout_s {int(configured_s)} s is below the sum of the stops of the "
                         f"{len(stops)} check(s){' and the scoped gate' if gate_s else ''} the Stop hook runs "
                         f"({out['required_s']} s); raised to {timeout} s (DN-013 4.4, AD-034 ADDENDUM 23)")
    return out
