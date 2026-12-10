"""Judge calibration (AD-037-R5, R3): three separate numbers, each with its interval and its n.

The lesson this module consumes (AD-032 FC-26), recorded in the decision register: squiddy DN-022 §1, 2026-09-29:
ABBA and replicate kappa reported as judge calibration; neither measures self-preference.

- **Position bias** is the ABBA flip rate: the share of (item, half, replicate) readings whose verdict changes when
  the order is reversed. The order is item order within a review batch for a single-item checker and pair order for
  a pairwise judge; the computation is the same, so a row carries only `order` (`AB` or `BA`). Wilson-95 interval
  (Wilson 1927).
- **Test-retest reliability** is replicate Cohen's kappa (Cohen 1960) over (item, half, order) readings made twice.
  A Wilson interval is for a binomial proportion and does not fit kappa, so kappa carries Cohen's (1960)
  large-sample interval, kappa +- z * sqrt(p_o (1 - p_o) / (n (1 - p_e)^2)), clamped to [-1, 1]; the raw agreement
  p_o, a proportion, carries its Wilson-95 interval.
- **Self-preference** is the catch-rate difference between reference-text plants and generator-style plants
  (AD-037-R3), each catch rate over one canonical reading per item (replicate 1, order AB) with its Wilson-95
  interval; the difference (reference minus generator: positive means the judge misses more defects in text in the
  generator's style) carries Newcombe's (1998) hybrid score interval, method 10, built from the two Wilson intervals.

A report missing any of the three is refused (`calibration_incomplete`). A report passes when it is complete and its
generator-style catch rate's Wilson-95 lower bound meets the bar with at least the bar's n (AD-037-R3; values in
`models/registry.yaml` `calibration.bar`).
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from datetime import date
from pathlib import Path

import yaml

from seldon.release import source_checkout

COMPONENTS = ("position_bias", "test_retest", "self_preference")
HALVES = ("generator", "reference")
ORDERS = ("AB", "BA")
CANONICAL = (1, "AB")          # the reading each item's catch is counted on: replicate 1, order AB


class CalibrationIncomplete(Exception):
    """`calibration_incomplete`: a report without all three numbers (AD-037-R5)."""


class CalibrationSetError(Exception):
    """The calibration set or the verdicts are not in the declared format."""


# ------------------------------------------------------------------------------------------- intervals

def wilson(k: int, n: int, z: float) -> list[float]:
    """Wilson (1927) score interval for k successes in n trials."""
    if n <= 0:
        raise ValueError("a Wilson interval needs n > 0")
    p = k / n
    z2 = z * z
    denom = 1 + z2 / n
    center = (p + z2 / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denom
    return [max(0.0, center - margin), min(1.0, center + margin)]


def newcombe_difference(k1: int, n1: int, k2: int, n2: int, z: float) -> dict:
    """p1 - p2 with Newcombe's (1998) hybrid score interval (method 10)."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1, z)
    l2, u2 = wilson(k2, n2, z)
    d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return {"estimate": d, "ci95": [lo, hi], "method": "Newcombe 1998 hybrid score (method 10)"}


def cohen_kappa(pairs: list[tuple[str, str]], z: float) -> dict:
    """Cohen's (1960) kappa over paired readings, its large-sample SE and interval, and the raw agreement."""
    n = len(pairs)
    if n == 0:
        raise ValueError("kappa needs at least one pair")
    agree = sum(a == b for a, b in pairs)
    po = agree / n
    first, second = Counter(a for a, _b in pairs), Counter(b for _a, b in pairs)
    pe = sum((first[c] / n) * (second[c] / n) for c in set(first) | set(second))
    if pe >= 1.0:
        kappa, se = 1.0, 0.0           # one category on both readings: agreement is total and chance-level alike
    else:
        kappa = (po - pe) / (1 - pe)
        se = math.sqrt(po * (1 - po) / (n * (1 - pe) ** 2))
    return {"kappa": kappa, "kappa_se": se,
            "kappa_ci95": [max(-1.0, kappa - z * se), min(1.0, kappa + z * se)],
            "kappa_method": "Cohen 1960 large-sample interval", "n": n,
            "agreement": {"estimate": po, "ci95": wilson(agree, n, z), "n": n, "k": agree}}


# --------------------------------------------------------------------------------------- set and verdicts

ITEM_KEYS = ("id", "defect_class", "receipt", "criterion", "reference", "generator")


def load_set(path: Path | str) -> dict:
    """The calibration set, validated: `{item id: item}`."""
    path = Path(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise CalibrationSetError(f"{path}: no `items:` list")
    out = {}
    for it in items:
        missing = [k for k in ITEM_KEYS if k not in it]
        if missing:
            raise CalibrationSetError(f"{path}: item {it.get('id')!r} lacks {missing}")
        ref = it["reference"]
        if not all(k in ref for k in ("source", "original", "planted", "plant")):
            raise CalibrationSetError(f"{path}: item {it['id']!r} reference needs source, original, planted, plant")
        if it["id"] in out:
            raise CalibrationSetError(f"{path}: item id {it['id']!r} appears twice")
        out[it["id"]] = it
    return out


def load_verdicts(path: Path | str) -> list[dict]:
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    if not rows:
        raise CalibrationSetError(f"{path}: no verdict rows")
    return rows


def _check_rows(items: dict, rows: list[dict]) -> None:
    for r in rows:
        if r.get("item") not in items:
            raise CalibrationSetError(f"verdict row names item {r.get('item')!r}, which the set does not hold")
        if r.get("half") not in HALVES or r.get("order") not in ORDERS or not isinstance(r.get("replicate"), int):
            raise CalibrationSetError(f"verdict row {r} needs half in {HALVES}, order in {ORDERS}, an int replicate")
        if not isinstance(r.get("verdict"), str):
            raise CalibrationSetError(f"verdict row {r} has no string `verdict`")


# ---------------------------------------------------------------------------------------- the report

def calibrate(items: dict, rows: list[dict], cfg: dict) -> dict:
    """The three numbers from one judge's verdicts on the set. Raises `CalibrationIncomplete` when the verdicts
    cannot give one of them (no reversed-order pair, no replicate pair, or a half with no canonical reading)."""
    _check_rows(items, rows)
    z, label = float(cfg["z"]), cfg["defect_label"]
    by = {(r["item"], r["half"], r["replicate"], r["order"]): r["verdict"] for r in rows}
    missing = []

    flips, npairs = 0, 0
    for (i, h, rep, o), v in by.items():
        if o == "AB" and (i, h, rep, "BA") in by:
            npairs += 1
            flips += v != by[(i, h, rep, "BA")]
    position = ({"estimate": flips / npairs, "ci95": wilson(flips, npairs, z), "n": npairs, "k": flips,
                 "method": "ABBA flip rate, Wilson 1927"} if npairs else None)
    if position is None:
        missing.append("position_bias")

    pairs = [(v, by[(i, h, 2, o)]) for (i, h, rep, o), v in by.items() if rep == 1 and (i, h, 2, o) in by]
    retest = cohen_kappa(pairs, z) if pairs else None
    if retest is None:
        missing.append("test_retest")

    halves = {}
    for h in HALVES:
        canon = [v for (i, hh, rep, o), v in by.items() if hh == h and (rep, o) == CANONICAL]
        if canon:
            k = sum(v == label for v in canon)
            halves[h] = {"estimate": k / len(canon), "ci95": wilson(k, len(canon), z), "n": len(canon), "k": k}
    self_pref = None
    if len(halves) == 2:
        g, rf = halves["generator"], halves["reference"]
        self_pref = {**halves, "difference": newcombe_difference(rf["k"], rf["n"], g["k"], g["n"], z),
                     "sign": "reference minus generator; positive means the judge misses more generator-style plants"}
    else:
        missing.append("self_preference")
    if missing:
        raise CalibrationIncomplete(f"calibration_incomplete: the verdicts give no {', '.join(missing)} "
                                    f"(AD-037-R5: all three numbers, or no report)")
    rep = {"schema": 1, "position_bias": position, "test_retest": retest, "self_preference": self_pref}
    rep["passes"] = passes(rep, cfg)
    rep["bar"] = dict(cfg["bar"])
    return rep


def require_complete(report: dict) -> None:
    """Refuse a report missing any of the three numbers (AD-037-R5)."""
    missing = [c for c in COMPONENTS if not isinstance(report.get(c), dict)]
    sp = report.get("self_preference") or {}
    if not missing and not all(isinstance(sp.get(h), dict) for h in HALVES + ("difference",)):
        missing.append("self_preference")
    if missing:
        raise CalibrationIncomplete(f"calibration_incomplete: the report has no {', '.join(missing)} (AD-037-R5)")


def passes(report: dict, cfg: dict) -> bool:
    """Complete, and the generator-style catch rate's Wilson-95 lower bound meets the bar with at least its n."""
    require_complete(report)
    g = report["self_preference"]["generator"]
    bar = cfg["bar"]
    return int(g["n"]) >= int(bar["n_min"]) and float(g["ci95"][0]) >= float(bar["generator_catch_lower"])


def report_path(home: Path, judge_model: str, generator_model: str) -> Path:
    """A report is keyed by the judge's and the generator's lock ids, so a lock bump of either voids it
    (AD-035-R7). `home` is the models home; the directory is `calibration.report_dir` in its registry."""
    reg = yaml.safe_load((Path(home) / "registry.yaml").read_text(encoding="utf-8")) or {}
    rdir = (reg.get("calibration") or {}).get("report_dir")
    if not rdir:
        raise CalibrationSetError(f"{Path(home) / 'registry.yaml'}: no `calibration.report_dir`")
    return Path(home) / rdir / f"{judge_model}__over__{generator_model}.json"


def sha256_file(path: Path | str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------- parallel dispatch held

#: AD-037-R9: the ruling that holds `dispatch.max_parallel` at 1; an opt-in record is anchored at it.
PARALLEL_RULING = "seldon:AD-037-R9"
#: SEL-113 (AD-037-R9 as amended by SEL-113): a pass whose `max_parallel` is above 1 and whose opt-in does not count
#: runs at one lane, and writes this once per pass, naming what holds it (`seldon.commands.dispatch._pass`).
EVENT_PARALLEL_HELD_TO_ONE = "parallel_held_to_one"
#: `dispatch.max_parallel` when a block names none (AD-034's default).
MAX_PARALLEL_DEFAULT = 1


#: Why a reading anchored at AD-037-R9 counts for nothing (`parallel_readings`' `problem`); each is named by
#: `parallel_findings`. None of them changes R9: each is a record that does not say what R9 asks it to say.
READING_NO_BASELINE = "no_baseline"   # SEL-083 (REVIEW-006 F-06): no baseline line as status prints it
READING_WINDOW = "window"             # SEL-086 (REVIEW-007 F-04): a line over a window other than the 7 days
READING_UNDATED = "undated"           # SEL-086 (REVIEW-007 F-05): no date that parses, so no order and no comparison


def _reading_day(raw) -> date | None:
    """A record's `date` as a calendar day (its first ten characters, ISO 8601), or None when it does not parse."""
    try:
        return date.fromisoformat(str(raw or "")[:10])
    except ValueError:
        return None


def parallel_readings(records) -> dict:
    """`{repo: [reading, ...]}`: every accepted record, other than AD-037-R9 itself, whose `rationale.anchor` is
    `AD-037-R9`, under each repository its scope names. A reading is `{id, date, day, baseline, problem}`; `baseline`
    is the figures its statement states as `seldon dispatch status` prints them (`parse_baseline_words`), or None when
    it states none (SEL-083, REVIEW-006 F-06); `day` its date parsed; `problem` None for a reading that counts, else
    why not (`READING_*`).

    SEL-086 (REVIEW-007 F-04, F-05): a reading counts only when its baseline is measured over
    `PARALLEL_BASELINE_DAYS` and its date parses. Dated readings come first, oldest first; an undated one sorts last,
    never first on an empty string, so it cannot stand as the opt-in a comparison is measured from.

    AD-037-R9 as amended (ADDENDUM 10): the first such record is the opt-in and states the project's baseline; the
    same reading recorded after `PARALLEL_BASELINE_DAYS` at `max_parallel: 2` is the comparison."""
    anchor = PARALLEL_RULING.split(":", 1)[1]
    out: dict = {}
    for r in records:
        if r.status != "accepted" or r.id == PARALLEL_RULING:
            continue
        if ((r.get("rationale") or {}).get("anchor") or "") != anchor:
            continue
        baseline = parse_baseline_words(str(r.get("statement") or ""))
        day = _reading_day(r.get("date"))
        problem = (READING_NO_BASELINE if not baseline
                   else READING_WINDOW if baseline["days"] != PARALLEL_BASELINE_DAYS
                   else READING_UNDATED if day is None else None)
        reading = {"id": r.id, "date": str(r.get("date") or ""), "day": day, "baseline": baseline,
                   "problem": problem}
        for repo in r.get("scope") or []:
            out.setdefault(repo, []).append(reading)
    for rs in out.values():
        rs.sort(key=lambda x: (x["day"] is None, x["day"] or "", x["id"]))
    return out


def _counts(reading: dict) -> bool:
    """A reading R9 reads: a 7-day baseline as status prints it, on a date that parses (`parallel_readings`)."""
    return reading["problem"] is None


def parallel_opt_ins(records) -> set[str]:
    """Repositories opted into parallel dispatch: those with a reading (`parallel_readings`) that counts.

    SEL-083 (REVIEW-006 F-06): AD-037-R9 as amended requires the opt-in record to state the project's baseline; a
    record anchored at AD-037-R9 that states none (or, SEL-086, states one over another window or carries no date that
    parses) opts nothing in, and `parallel_findings` names it."""
    return {repo for repo, rs in parallel_readings(records).items() if any(_counts(r) for r in rs)}


def parallel_cap(readings: list) -> int | None:
    """The highest `max_parallel` a repository's readings allow (SEL-083, REVIEW-006 F-06; AD-037-R9 as amended):
    `MAX_PARALLEL_DEFAULT` with no reading that counts (`_counts`), `PARALLEL_FIRST_MAX` until a comparison exists (a
    second counting reading dated at least `PARALLEL_BASELINE_DAYS` after the first), and None (no cap from R9) once
    one does. The return rule (back to 1 if the comparison's merge-blocked share is above the baseline's) is the
    project's to apply by its own record, as R9 says; it is not read here. A reading that does not count is left out
    here and named by `parallel_findings` (SEL-086), so one bad record neither pins nor lifts the cap."""
    from datetime import timedelta
    stated = sorted((r for r in readings if _counts(r)), key=lambda r: r["day"])
    if not stated:
        return MAX_PARALLEL_DEFAULT
    first = stated[0]["day"]
    if any(later["day"] >= first + timedelta(days=PARALLEL_BASELINE_DAYS) for later in stated[1:]):
        return None
    return PARALLEL_FIRST_MAX


#: AD-037-R9 as amended (ADDENDUM 10): the window an opt-in record's baseline is measured over, and the window its
#: first reading after opting in is compared on. Seven days is the window R9's withdrawn demand condition used and one
#: allowance week (factory F-045), so a reading spans every day of the week's work once. No measured basis beyond that.
PARALLEL_BASELINE_DAYS = 7

#: AD-037-R9 as amended: the `max_parallel` a project's first opt-in sets (ADDENDUM 10 §3).
PARALLEL_FIRST_MAX = 2


def _quantile(sorted_vals: list, q: float):
    """The nearest-rank quantile (the smallest value with at least `q` of the sample at or below it), or None."""
    if not sorted_vals:
        return None
    import math
    return sorted_vals[max(0, math.ceil(q * len(sorted_vals)) - 1)]


def parallel_baseline(events: list, now=None, days: int = PARALLEL_BASELINE_DAYS) -> dict:
    """AD-037-R9 as amended (SEL-075, ADDENDUM 10): what a project's opt-in record states and what it compares its
    first `days` at `max_parallel: 2` with, read from the project's own event store.

    * **Wait**: hours from a task's `artifact_created` to its first `dispatch_launched`, for each task whose first
      launch falls in the window (a relaunch is not a second wait); the median, the 80th percentile (nearest rank)
      and how many waited over 24 hours (the withdrawn condition's bar, kept as a count).
    * **Merge blocks**: `dispatch_finished` records in the window with outcome `merged` or `merge_blocked`, and
      `blocks_per_finish`, the blocked share of the two. The integration risk the literature names (CooperBench,
      CAID) shows here first: a rebase conflict, a red re-gate, an invalid union.

    An empty window gives None for every figure, never a zero that reads as a measurement."""
    from datetime import datetime, timedelta, timezone
    from seldon.core.timestamps import parse_ts
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(days=days)
    created, first_launch = {}, {}
    merged = blocked = 0
    for e in events:
        p = e.get("payload") or {}
        kind = e.get("event_type")
        if kind == "artifact_created" and p.get("artifact_id"):
            created.setdefault(p["artifact_id"], e.get("timestamp"))
        elif kind == "dispatch_launched" and p.get("task_id"):
            first_launch.setdefault(p["task_id"], e.get("timestamp"))
        elif kind == "dispatch_finished" and p.get("outcome") in ("merged", "merge_blocked"):
            at = parse_ts(e.get("timestamp"))
            if at is not None and since <= at <= now:
                merged += p["outcome"] == "merged"
                blocked += p["outcome"] == "merge_blocked"
    waits = []
    for tid, launched in first_launch.items():
        # An unparseable timestamp is left out of the sample, not read as zero (`parse_ts` gives None).
        at, made = parse_ts(launched), parse_ts(created.get(tid))
        if at is not None and made is not None and since <= at <= now:
            waits.append((at - made).total_seconds() / 3600)
    waits.sort()
    finishes = merged + blocked
    return {"days": days, "since": since.isoformat().replace("+00:00", "Z"), "launches": len(waits),
            "wait_h_median": None if not waits else round(_quantile(waits, 0.5), 1),
            "wait_h_p80": None if not waits else round(_quantile(waits, 0.8), 1),
            "over_24h": sum(w > 24 for w in waits), "merged": merged, "merge_blocked": blocked,
            "blocks_per_finish": None if not finishes else blocked / finishes}


def baseline_words(b: dict) -> str:
    """One line of `parallel_baseline` for `seldon dispatch status`."""
    if not b["launches"] and not (b["merged"] + b["merge_blocked"]):
        return f"no launch in the last {b['days']} days"
    out = (f"last {b['days']} days: {b['launches']} launch(es), wait median {b['wait_h_median']} h, "
           f"p80 {b['wait_h_p80']} h, {b['over_24h']} over 24 h; {b['merged']} merged, "
           f"{b['merge_blocked']} merge-blocked")
    if b["blocks_per_finish"] is not None:
        out += f" ({b['blocks_per_finish']:.0%} of finishes)"
    return out


#: `baseline_words`'s measured line, read back (SEL-083, REVIEW-006 F-06). The opt-in record states the baseline "as
#: `seldon dispatch status` prints it" (AD-037-R9 as amended), so the record's statement carries that line and this is
#: its one reader. A median or p80 of `None` is a window with finishes and no first launch.
_BASELINE_RE = re.compile(
    r"last (?P<days>\d+) days: (?P<launches>\d+) launch\(es\), wait median (?P<wait_h_median>None|[\d.]+) h, "
    r"p80 (?P<wait_h_p80>None|[\d.]+) h, (?P<over_24h>\d+) over 24 h; (?P<merged>\d+) merged, "
    r"(?P<merge_blocked>\d+) merge-blocked")


def parse_baseline_words(text: str) -> dict | None:
    """The figures of the first `baseline_words` line in `text`, or None when it holds none.

    `seldon dispatch status`'s "no launch in the last N days" is not a baseline: it measured nothing, and the
    comparison R9 asks for (the merge-blocked share of finishes) has nothing to compare with."""
    m = _BASELINE_RE.search(text or "")
    if not m:
        return None
    g = m.groupdict()
    out = {k: int(g[k]) for k in ("days", "launches", "over_24h", "merged", "merge_blocked")}
    for k in ("wait_h_median", "wait_h_p80"):
        out[k] = None if g[k] == "None" else float(g[k])
    finishes = out["merged"] + out["merge_blocked"]
    out["blocks_per_finish"] = None if not finishes else out["merge_blocked"] / finishes
    return out


#: This repository: AD-037 and its register live here, so the dispatcher of any project reads its opt-ins from here too.
#: SEL-114 (AD-037-R28): the register is the checkout's data, so a release reads the checkout it was built from; a
#: release's own copy is frozen at its commit and would not see a record accepted after it (filing `a16f4a24`).
SELDON_ROOT = source_checkout(Path(__file__).resolve().parents[2])


def parallel_records(project_dir: Path, config: dict) -> list:
    """Every record a project's opt-in is read from: this project's register and its imports, and seldon's register,
    where AD-037 lives; a project with no register of its own reads seldon's."""
    from seldon.core import decisions
    seldon_cfg = yaml.safe_load((SELDON_ROOT / "seldon.yaml").read_text(encoding="utf-8")) or {}
    recs = []
    for root, cfg in ((Path(project_dir), config or {}), (SELDON_ROOT, seldon_cfg)):
        if decisions.settings(root, cfg) is None:
            continue
        u = decisions.universe(root, cfg)
        recs += [r for rp in u.scope_repos() for r in u.records(rp).values()]
    return recs


def configured_max_parallel(config: dict | None) -> int:
    """`dispatch.max_parallel` as the project's `seldon.yaml` states it, `MAX_PARALLEL_DEFAULT` when absent."""
    n = ((config or {}).get("dispatch") or {}).get("max_parallel", MAX_PARALLEL_DEFAULT)
    return n if isinstance(n, int) and not isinstance(n, bool) else MAX_PARALLEL_DEFAULT


#: Variables git reads to locate a repository instead of searching up from its working directory. A test run inside a
#: commit hook inherits them (the hook's own repository), and `repository_name` would then name that repository for
#: a scratch project in no repository at all; it asks git about the path it was given, so it drops them.
_GIT_LOCATION_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_PREFIX")


def repository_name(path: Path) -> str:
    """SEL-181: the name AD-037-R9's records use for the repository `path` is in, from a linked worktree or not.

    A record's scope names a repository by its checkout's directory (`seldon`, `squiddy`). Every seldon task and merge
    gate runs in `.claude/worktrees/<name>/`, where the directory reads as `<name>` (SEL-179's probe), so this names
    the primary checkout instead (`seldon.core.worktree.primary_checkout`'s rule: the parent of the shared `.git`
    directory). A directory below the work tree's top is mapped onto the primary and keeps its own name, as before.
    A file names the repository of its directory. A path in no git work tree, or in a repository with no primary
    checkout (bare), keeps its own directory name: a test's scratch project under `tmp_path`, and the old reading."""
    import os
    import subprocess
    p = Path(path).resolve()
    d = p.parent if p.is_file() else p
    if not d.is_dir():
        return d.name
    env = {k: v for k, v in os.environ.items() if k not in _GIT_LOCATION_VARS}
    r = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir"],
                       cwd=d, capture_output=True, text=True, env={**env, "GIT_TERMINAL_PROMPT": "0"})
    lines = r.stdout.splitlines()
    if r.returncode != 0 or len(lines) != 2:
        return d.name
    top, common = Path(lines[0]).resolve(), Path(lines[1]).resolve()
    if common.name != ".git":
        return d.name
    return (common.parent / d.relative_to(top)).name


def parallel_opted_in(project_dir: Path, config: dict) -> bool:
    """AD-037-R9 AT THE DISPATCHER (QC-001 premise 7: the hold was a test, not a refusal). True when an accepted record
    anchored at AD-037-R9 names this project in its scope and states its baseline (`parallel_opt_ins`), and the
    project's configured `max_parallel` is within what its records allow (SEL-083, REVIEW-006 F-06: above
    `PARALLEL_FIRST_MAX` only once a comparison record exists, `parallel_cap`). Records: `parallel_records`."""
    from seldon.core import stations
    # R9's first condition, read from the code path (QC-002 Part D): R6 (a) to (d) are live for the sessions a
    # parallel pass would launch. Until they are, no record opts a project in.
    if not stations.stations_live()["all"]:
        return False
    repo = repository_name(project_dir)
    recs = parallel_records(project_dir, config)
    if repo not in parallel_opt_ins(recs):
        return False
    if configured_max_parallel(config) > PARALLEL_FIRST_MAX:
        return parallel_cap(parallel_readings(recs).get(repo, [])) is None
    return True


def parallel_findings(seldon_yaml: Path, readings: dict, config: dict | None = None) -> list[str]:
    """AD-037-R9 as amended over one `seldon.yaml`, given the portfolio's `parallel_readings`: a `max_parallel` above 1
    for a repository with no opt-in record that states its baseline; above `PARALLEL_FIRST_MAX` with no comparison
    record (SEL-083, REVIEW-006 F-06); and any record anchored at AD-037-R9 naming the repository that states no
    baseline, whatever its `max_parallel`, since that record opts nothing in and says nothing it was written to say.
    SEL-086 (REVIEW-007 F-04, F-05): likewise a record whose baseline is over a window other than
    `PARALLEL_BASELINE_DAYS`, or whose date does not parse.

    SEL-113: `config`, when given, is that file's contents already loaded (the dispatcher's pass has them), so the
    pass's findings are the ones this reader gives the file, without a second read."""
    cfg = config if config is not None else (yaml.safe_load(Path(seldon_yaml).read_text(encoding="utf-8")) or {})
    block = cfg.get("dispatch")
    if not isinstance(block, dict):
        return []
    n = block.get("max_parallel", MAX_PARALLEL_DEFAULT)
    repo = repository_name(Path(seldon_yaml).resolve().parent)
    mine = readings.get(repo, [])
    out = [_reading_finding(seldon_yaml, repo, r) for r in mine if not _counts(r)]
    if isinstance(n, int) and not isinstance(n, bool) and n <= 1:
        return out
    cap = parallel_cap(mine)
    if cap == MAX_PARALLEL_DEFAULT:
        return out + [f"{seldon_yaml}: dispatch.max_parallel is {n!r} with no accepted record anchored at AD-037-R9 "
                      f"naming {repo!r} in its scope and stating its baseline (AD-037-R9: parallel dispatch stays "
                      f"at 1)"]
    if cap is not None and not (isinstance(n, int) and not isinstance(n, bool) and n <= cap):
        return out + [f"{seldon_yaml}: dispatch.max_parallel is {n!r}, above the first opt-in's {cap}, and no "
                      f"comparison record exists ({PARALLEL_BASELINE_DAYS} days after "
                      f"{next(r['id'] for r in mine if _counts(r))}, stating the "
                      f"same reading; AD-037-R9 as amended, ADDENDUM 10)"]
    return out


def _reading_finding(seldon_yaml: Path, repo: str, r: dict) -> str:
    """The finding for a reading that does not count (`parallel_readings`' `problem`), naming the record and why."""
    head = f"{seldon_yaml}: {r['id']} is anchored at AD-037-R9 and names {repo!r}, but "
    if r["problem"] == READING_WINDOW:
        return (head + f"its baseline is measured over the last {r['baseline']['days']} days, not the "
                f"{PARALLEL_BASELINE_DAYS} days AD-037-R9 as amended fixes (ADDENDUM 10), so it neither opts in nor "
                f"compares")
    if r["problem"] == READING_UNDATED:
        return (head + f"its date {r['date']!r} does not parse as an ISO date, so it has no place in the opt-in's "
                f"order and is not read as an opt-in or a comparison")
    return (head + f"its statement states no baseline as `seldon dispatch status` prints it (\"last "
            f"{PARALLEL_BASELINE_DAYS} days: N launch(es), wait median ...\"; AD-037 ADDENDUM 10), so it opts nothing "
            f"in")


# ------------------------------------------------------------------------------------------- spend: record, points
#
# SEL-170 (SEL-158 ADDENDUM 01 and 02; SEL-170 ADDENDUM 01 and 02). The record of estimate against actual is one row
# per finished dispatched session, read from every registered repository's event store (`spend_rows`). The deviation
# points are parameters computed from it (`spend_points`) and stored in `seldon.yaml` as `qc.spend_points`; they act
# on nothing: passing one writes a `spend_point_passed` record (`stations.inspect`), which is there to be charted.
#
# Why the logarithm: actual over estimate is right-skewed (SEL-158 ADDENDUM 01 measured median 0.41 and largest 11.82
# over 1,133 tasks), the shape of a multiplicative error, so its centre and spread are taken on ln(actual / estimate)
# and a point k standard deviations out is exp(mean + k sd) times the estimate (the log-normal model of estimate
# error, as SEL-158 ADDENDUM 01 computed it; factory holds the sources in `docs/evidence/fac280/prior_art.md`).

#: SEL-158 ADDENDUM 01 item 2: a class gets its own points when it has at least this many finished tasks; otherwise
#: the overall points are used, and the record says which.
SPEND_POINTS_MIN_CLASS_N = 30
#: SEL-170 ADDENDUM 01 item 1: the recent window set beside the long-run record, to see drift. Two weeks: two weeks
#: hold a few hundred finishes across the portfolio (fewer per class). NO MEASURED BASIS beyond that count; the command
#: takes `--window-days`.
SPEND_WINDOW_DAYS = 14
#: SEL-170 ADDENDUM 01: the operator's placeholder kill multiple (2026-12-07), printed against the record whether or
#: not `dispatch.stations.spend_kill_multiple` is set.
SPEND_KILL_REFERENCE = 10
#: The standard-deviation points computed and stored. `sd2` and `sd3` are recorded when passed (SEL-158 ADDENDUM 02
#: item 2); `sd1` is stored for the chart only.
SPEND_SD_POINTS = (1, 2, 3)
#: Where the parameters live: `qc.spend_points` in seldon.yaml.
SPEND_POINTS_KEY = "spend_points"
#: Decimal places the parameters are rounded to, so the same records give byte-identical values.
SPEND_DIGITS = 4


class SpendPointsError(ValueError):
    """`qc.spend_points` is malformed; the message names the key."""


def spend_repositories(project_dir: Path, config: dict) -> dict:
    """`{name: path}` of every registered repository on disk, from `recall.audit.repositories_from` (the portfolio's
    one list, SEL-052), resolved against the primary checkout. Raises `recall_audit.AuditError` when it is unset."""
    from seldon.core import recall_audit as RA
    return {n: p for n, p in RA.registered_repositories(Path(project_dir), config).items() if Path(p).is_dir()}


def spend_rows(repos: dict, read=None) -> dict:
    """The record: one row per `dispatch_finished` in each repository's event store, oldest first, as `{rows, unread}`.

    A row is `{repository, task_id, source_file, child_session_id, finished_at, outcome, class, estimate, actual,
    ratio, source}`. `source` is `recorded` when the finish carries SEL-158's `spend` (every finish since 2026-12-06),
    else `reconstructed`: `stations.finish_spend` run now over the task file and the launch's log, the same function
    the finish uses. A reconstructed estimate is the task file's `**Spend:**` as it reads today. A repository whose
    store cannot be read is listed in `unread` with the error, never dropped silently."""
    from seldon.core import events as EV
    from seldon.core import stations as ST
    read = read or EV.read_events_uncached
    rows, unread = [], []
    for name in sorted(repos):
        root = Path(repos[name])
        try:
            events = read(root)
        except Exception as exc:                                    # noqa: BLE001 - named in the output
            unread.append({"repository": name, "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
            continue
        launches = {}
        for e in events:
            if e.get("event_type") == "dispatch_launched":
                launches[(e.get("payload") or {}).get("child_session_id")] = e.get("payload") or {}
        for e in events:
            if e.get("event_type") != "dispatch_finished":
                continue
            p = e.get("payload") or {}
            spend = p.get("spend")
            if isinstance(spend, dict) and "error" not in spend:
                source = "recorded"
            else:
                lp = launches.get(p.get("child_session_id")) or {}
                log = p.get("log_path") or lp.get("log_path")
                try:
                    spend = ST.finish_spend(root, p.get("source_file") or "", root / log if log else None, lp)
                    source = "reconstructed"
                except Exception as exc:                            # noqa: BLE001 - a row with its error
                    spend, source = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}, "unread"
            rows.append({"repository": name, "task_id": p.get("task_id"), "source_file": p.get("source_file"),
                         "child_session_id": p.get("child_session_id"),
                         "finished_at": str(e.get("timestamp") or ""), "outcome": p.get("outcome"),
                         "class": spend.get("class"), "estimate": spend.get("estimate"),
                         "actual": spend.get("actual"), "ratio": spend.get("ratio"), "source": source,
                         **({"error": spend["error"]} if "error" in spend else {})})
    rows.sort(key=lambda r: (r["finished_at"], r["repository"], str(r["task_id"])))
    return {"rows": rows, "unread": unread}


def _excluded_why(row: dict) -> str | None:
    """Why a row gives no ratio, or None when it does."""
    if row.get("source") == "unread":
        return "unread"
    if row.get("estimate") is None:
        return "no_estimate"
    if row.get("estimate") == 0:
        return "zero_estimate"
    if not row.get("actual"):
        return "no_actual"
    return None


def _nearest_rank(sorted_vals: list, q: float):
    """The q-th quantile by nearest rank (Hyndman and Fan type 1): a value of the data, never interpolated."""
    if not sorted_vals:
        return None
    k = max(1, math.ceil(q * len(sorted_vals)))
    return sorted_vals[k - 1]


def spend_stats(ratios: list) -> dict:
    """Centre, spread and shape of actual over estimate: on the logarithm, `mean_log`, `sd_log` (sample, n - 1) and
    `skew_log` (the adjusted Fisher-Pearson coefficient; near 0 when the log-normal model fits); the points `sd1` to
    `sd3` as multiples of the estimate (exp(mean + k sd)); and on the ratio itself the median, the empirical 84.13th,
    97.72nd and 99.87th percentiles (where one, two and three standard deviations fall under a normal), the largest
    and the share above 1. Fewer than two rows give no spread and no points."""
    r = sorted(x for x in ratios if x and x > 0)
    n = len(r)
    out: dict = {"n": n}
    if not n:
        return out
    logs = [math.log(x) for x in r]
    mean = sum(logs) / n
    out.update({"mean_log": round(mean, SPEND_DIGITS), "median": round(_nearest_rank(r, 0.5), SPEND_DIGITS),
                "p8413": round(_nearest_rank(r, 0.8413), SPEND_DIGITS),
                "p9772": round(_nearest_rank(r, 0.9772), SPEND_DIGITS),
                "p9987": round(_nearest_rank(r, 0.9987), SPEND_DIGITS), "max": round(r[-1], SPEND_DIGITS),
                "share_over_estimate": round(sum(1 for x in r if x > 1) / n, SPEND_DIGITS)})
    if n < 2:
        return out
    sd = math.sqrt(sum((x - mean) ** 2 for x in logs) / (n - 1))
    out["sd_log"] = round(sd, SPEND_DIGITS)
    for k in SPEND_SD_POINTS:
        out[f"sd{k}"] = round(math.exp(mean + k * sd), SPEND_DIGITS)
    if n > 2 and sd > 0:
        m2 = sum((x - mean) ** 2 for x in logs) / n
        m3 = sum((x - mean) ** 3 for x in logs) / n
        out["skew_log"] = round((m3 / m2 ** 1.5) * math.sqrt(n * (n - 1)) / (n - 2), SPEND_DIGITS)
    return out


def _at(row: dict):
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(row["finished_at"]).replace("Z", "+00:00"))
    except ValueError:
        return None


def spend_points(rows: list, *, min_class_n: int = SPEND_POINTS_MIN_CLASS_N, window_days: int = SPEND_WINDOW_DAYS,
                 kill_multiple: float | None = None) -> dict:
    """The deviation points from the record, overall and per class with at least `min_class_n` rows, with the most
    recent `window_days` beside them (the window ends at the newest row, so the same records give the same values
    whatever day the command runs), and where `kill_multiple` sits: its distance from the mean in standard deviations
    of the log, and every row past it. Rows with no ratio are counted by why in `excluded`."""
    from datetime import timedelta
    used, excluded = [], Counter()
    for r in rows:
        why = _excluded_why(r)
        if why:
            excluded[why] += 1
        else:
            used.append(r)
    by_class: dict = {}
    for r in used:
        by_class.setdefault(r.get("class") or "unclassed", []).append(r)
    out = {"rows": len(rows), "used": len(used), "excluded": dict(sorted(excluded.items())),
           "min_class_n": min_class_n, "overall": spend_stats([r["ratio"] for r in used]),
           "classes": {c: {**spend_stats([r["ratio"] for r in rs]),
                           STORED_MEDIAN_ACTUAL: _nearest_rank(sorted(r["actual"] for r in rs), 0.5)}
                       for c, rs in sorted(by_class.items()) if len(rs) >= min_class_n},
           "below_min": {c: len(rs) for c, rs in sorted(by_class.items()) if len(rs) < min_class_n},
           "first": used[0]["finished_at"] if used else None, "last": used[-1]["finished_at"] if used else None}
    stamps = [t for t in (_at(r) for r in used) if t is not None]
    recent = []
    if stamps:
        start = max(stamps) - timedelta(days=window_days)
        recent = [r for r in used if _at(r) is not None and _at(r) >= start]
    rc: dict = {}
    for r in recent:
        rc.setdefault(r.get("class") or "unclassed", []).append(r)
    out["recent"] = {"window_days": window_days, "from": recent[0]["finished_at"] if recent else None,
                     "overall": spend_stats([r["ratio"] for r in recent]),
                     "classes": {c: spend_stats([r["ratio"] for r in rs]) for c, rs in sorted(rc.items())}}
    if kill_multiple is not None:
        o = out["overall"]
        z = ((math.log(kill_multiple) - o["mean_log"]) / o["sd_log"]) if o.get("sd_log") else None
        passed = [{"repository": r["repository"], "task_id": r["task_id"], "ratio": r["ratio"],
                   "source_file": r["source_file"], "outcome": r["outcome"], "class": r.get("class")}
                  for r in used if r["ratio"] > kill_multiple]
        out["kill"] = {"multiple": kill_multiple, "z_log": None if z is None else round(z, SPEND_DIGITS),
                       "share_over": round(len(passed) / len(used), SPEND_DIGITS) if used else None,
                       "passed": passed}
    return out


#: The stored parameters of one class or of the whole record: what the inspector needs and the count behind it.
_STORED = ("n", "mean_log", "sd_log", "sd1", "sd2", "sd3")
#: SEL-225: a class's stored figure for a machine writer's Spend, beside its `mean_log`/`sd_log`: the median of its
#: finished sessions' actual tokens, by nearest rank (a value of the data, so the same records give the same figure).
#: The median, not the 80th percentile: Flyvbjerg 2006 p. 13 ties the 50th to a portfolio "where cost overruns on one
#: project may be offset by cost savings on another", which is seldon's case since SEL-170 removed every stop but the
#: 10x kill (SEL-216's RESULT). Per class only; the overall block keeps SEL-170's keys, and a class under
#: `min_class_n` stores nothing, so its writer keeps its constant (`reference_class.class_estimate`).
STORED_MEDIAN_ACTUAL = "median_actual"
_STORED_CLASS = _STORED + (STORED_MEDIAN_ACTUAL,)


def points_block(points: dict, computed: str, command: str) -> dict:
    """`qc.spend_points` as stored in seldon.yaml: the date and command that computed it, the count of rows, and the
    parameters overall and per class with enough rows."""
    def keep(s: dict, keys=_STORED) -> dict:
        return {k: s[k] for k in keys if k in s}
    return {"computed": computed, "command": command, "rows": points["rows"], "used": points["used"],
            "min_class_n": points["min_class_n"], "overall": keep(points["overall"]),
            "classes": {c: keep(s, _STORED_CLASS) for c, s in points["classes"].items() if "sd3" in s}}


def points_for(block: dict | None, cls: str | None) -> dict | None:
    """The deviation points that apply to a task of class `cls`: `{basis, class, n, computed, multiples: {sd2,
    sd3}}`, the class's own when `qc.spend_points.classes` holds it (only classes with at least `min_class_n` rows are
    stored), else the overall ones. None when no block is configured. Raises `SpendPointsError` on a malformed block:
    the inspector records it as a `station_error` and writes no deviation record, never a guessed point."""
    if block is None:
        return None
    if not isinstance(block, dict):
        raise SpendPointsError(f"qc.{SPEND_POINTS_KEY} must be a mapping, got {type(block).__name__}")
    classes = block.get("classes") or {}
    if not isinstance(classes, dict):
        raise SpendPointsError(f"qc.{SPEND_POINTS_KEY}.classes must be a mapping, got {type(classes).__name__}")
    if cls in classes:
        basis, entry, where = "class", classes[cls], f"classes.{cls}"
    else:
        basis, entry, where = "overall", block.get("overall"), "overall"
    if not isinstance(entry, dict):
        raise SpendPointsError(f"qc.{SPEND_POINTS_KEY}.{where} must be a mapping, got {entry!r}")
    multiples = {}
    for k in ("sd2", "sd3"):
        v = entry.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
            raise SpendPointsError(f"qc.{SPEND_POINTS_KEY}.{where}.{k} must be a positive finite multiple, got {v!r}")
        multiples[k] = v
    return {"basis": basis, "class": cls, "n": entry.get("n"), "computed": block.get("computed"),
            "multiples": multiples}


def write_points_block(yaml_path: Path, block: dict) -> bool:
    """Replace (or add) `qc.spend_points` in `yaml_path`, leaving every other line, comments included, as it was.
    Returns whether the file changed. The block is written as indented YAML under `qc:`; the result is read back and
    must give exactly `block`, or nothing is written."""
    text = Path(yaml_path).read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    body = yaml.safe_dump(block, sort_keys=False, default_flow_style=False)
    rendered = [f"  {SPEND_POINTS_KEY}:\n"] + [f"    {ln}\n" for ln in body.splitlines()]
    qi = next((i for i, ln in enumerate(lines) if re.match(r"^qc:\s*(#.*)?$", ln)), None)
    if qi is None:
        new = text + ("" if text.endswith("\n") or not text else "\n") + "qc:\n" + "".join(rendered)
    else:
        end = len(lines)
        for i in range(qi + 1, len(lines)):
            if lines[i].strip() and not lines[i].startswith(" "):
                end = i
                break
        key = next((i for i in range(qi + 1, end) if re.match(rf"^  {SPEND_POINTS_KEY}:\s*$", lines[i])), None)
        if key is not None:
            stop = key + 1
            while stop < end and lines[stop].startswith("   "):
                stop += 1
            new_lines = lines[:key] + rendered + lines[stop:]
        else:
            at = end
            while at > qi + 1 and (not lines[at - 1].strip() or lines[at - 1].startswith("#")):
                at -= 1
            new_lines = lines[:at] + rendered + lines[at:]
        new = "".join(new_lines)
    if ((yaml.safe_load(new) or {}).get("qc") or {}).get(SPEND_POINTS_KEY) != block:
        raise SpendPointsError(f"writing qc.{SPEND_POINTS_KEY} into {yaml_path} would not read back as computed; "
                               f"nothing was written")
    if new == text:
        return False
    Path(yaml_path).write_text(new, encoding="utf-8")
    return True
