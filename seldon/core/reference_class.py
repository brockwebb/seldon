"""Registration prints a task's reference class beside its own estimate, from a command the project declares
(SEL-066, factory filing 9ba1d312).

    # seldon.yaml
    registration:
      reference_class:
        command: ["{python}", "../factory/scripts/estimate.py", "{task}", "--from-state"]
        timeout_s: 30          # optional

**Why a declared command.** factory owns the rules that class a task and the record of actuals they are read
against (`factory/scripts/estimate.py`, `lessons.yaml`); seldon owns no copy of them, and its code neither imports nor
names factory. The command is opaque, exactly as `dispatch.premises` checks and `desktop_commit.scan.command` are:
the project's configuration says what to run, and seldon runs it with the task file's absolute path in place of
`{task}`, from the primary checkout. Its words resolve as the hive's commands do (`hive.resolve_argv`; SEL-071,
REVIEW-002 F-17): `{python}` is the interpreter running seldon, and a relative path (`../factory/...`, as the program
or as a `./` / `../` argument) names a sibling of the primary checkout, so the tracked block names no machine's
paths.

**Printing only.** factory's ask, and reference class forecasting's own caution (Flyvbjerg 2006, "From Nobel Prize
to project management"; from memory and unverified): the class's figures are shown beside the author's estimate and
never replace it. Nothing is refused on them. A command that exits 2 (factory's "cannot read"), any other non-zero
exit, a timeout or a program that cannot start is printed as `not read`, with its reason, and registration goes on.
A malformed block is printed as such, never raised: a typo in a printing aid must not stop a task being filed.

**Seldon's own class figure (SEL-225).** Beside factory's printed command, seldon now reads a figure of its own: the
class's median actual, stored by `seldon qc spend-points --write` in `qc.spend_points.classes.<class>.median_actual`
(`qc.STORED_MEDIAN_ACTUAL`), under the class every finish records (`stations.task_class`). This is reference class
forecasting's step 1 to 3 on seldon's own record (Flyvbjerg 2006, "From Nobel Prize to project management", held at
`factory/corpus/inbox/flyvbjerg2006nobel.pdf`, excerpts in `docs/evidence/sel216/flyvbjerg2006_excerpts.txt`): the
class, its distribution, and the 50th percentile for a portfolio whose overruns and underruns offset (p. 13). Two
uses, neither a refusal:
- **Machine writers** (`machine_spend`): a return's default Spend (`returns.default_spend`) and a spend
  investigation's (`spend_investigation`) are the class's stored median, so a writer with no author cannot depart
  from its class. A class under `min_class_n`, or no stored block, keeps the writer's constant, and the Basis says so.
- **Registration** (`registration_spend`): the author's figure, the class median and their ratio (the departure) are
  recorded on the task's `artifact_created`. Nothing is refused on them: SEL-216 found a refusal would refuse
  factory's templated tasks first, whose writers still write constants. The refusal is the next step, opened when
  factory's templates take the stored median.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

#: `seldon.yaml` keys.
BLOCK_KEY = "registration"
KEY = "reference_class"
#: The placeholder replaced by the task file's absolute path.
TASK_PLACEHOLDER = "{task}"
#: How long the command may run. **No measured basis beyond one reading**: factory's `--from-state` read is a file
#: parse; its live build is "about five seconds" (estimate.py's docstring). Thirty seconds leaves room for both.
TIMEOUT_S_DEFAULT = 30
#: The longest output printed; the class table is a dozen lines.
OUTPUT_MAX_CHARS = 2000

HEADER = "Reference class (printed beside the task's own Spend; the estimate stays the author's, nothing is refused):"


def settings(project_dir: Path, config: dict) -> dict | None:
    """`{command, timeout_s}` or None when no command is declared. Raises ValueError on a malformed block."""
    block = ((config or {}).get(BLOCK_KEY) or {}).get(KEY)
    if block is None:
        return None
    if not isinstance(block, dict):
        raise ValueError(f"{BLOCK_KEY}.{KEY} must be a mapping {{command, timeout_s}}, got {block!r}")
    command = block.get("command")
    if not isinstance(command, list) or not command or not all(isinstance(c, str) and c for c in command):
        raise ValueError(f"{BLOCK_KEY}.{KEY}.command must be a non-empty list of strings, got {command!r}")
    if TASK_PLACEHOLDER not in command:
        raise ValueError(f"{BLOCK_KEY}.{KEY}.command must carry {TASK_PLACEHOLDER} where the task file's path goes")
    timeout = block.get("timeout_s", TIMEOUT_S_DEFAULT)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValueError(f"{BLOCK_KEY}.{KEY}.timeout_s must be a positive number of seconds, got {timeout!r}")
    # Against the PRIMARY checkout (`worktree.anchor`), as the hive's commands are (SEL-063 F-29): `../factory` names
    # the sibling checkout beside the primary, and a worktree under `.claude/worktrees/` has no such sibling. One
    # resolver (`hive.resolve_argv`, lexical, so a venv interpreter's symlink is kept) for `{python}`, the program word
    # and `./` / `../` arguments (SEL-071 F-17); before, only the program word was resolved.
    from seldon.core import hive as HV
    from seldon.core import worktree as WT
    base = WT.anchor(Path(project_dir))
    return {"command": HV.resolve_argv(command, base, f"{BLOCK_KEY}.{KEY}.command"), "timeout_s": timeout,
            "cwd": str(base)}


def render(project_dir: Path, config: dict, task_path: Path, run=subprocess.run) -> str | None:
    """The lines registration prints, or None when the project declares no command."""
    try:
        s = settings(Path(project_dir), config)
    except ValueError as exc:
        return f"Reference class: not read: configuration invalid: {exc}"
    if s is None:
        return None
    task = str(Path(task_path).resolve())
    argv = [task if c == TASK_PLACEHOLDER else c for c in s["command"]]
    try:
        r = run(argv, cwd=s["cwd"], capture_output=True, text=True, timeout=s["timeout_s"])
    except subprocess.TimeoutExpired:
        return f"Reference class: not read: `{' '.join(argv)}` ran past {s['timeout_s']} s"
    except OSError as exc:
        return f"Reference class: not read: `{argv[0]}` could not start: {exc}"
    if r.returncode != 0:
        why = (r.stderr or r.stdout or "").strip().splitlines()
        return f"Reference class: not read (exit {r.returncode}): {why[-1][:300] if why else 'no output'}"
    body = (r.stdout or "").strip()[:OUTPUT_MAX_CHARS]
    return HEADER + ("\n" + "\n".join(f"  {ln}" for ln in body.splitlines()) if body else " (the command printed "
                                                                                          "nothing)")


# ------------------------------------------------------------------------------------- SEL-225: the class median

#: The properties registration records on a task's `artifact_created` from its Spend and its class (SEL-225). Owned by
#: registration (`cc._REGISTRATION_OWNED_PROPERTIES`): a caller's `properties=` cannot overwrite them.
#: - `spend_estimate`: the author's figure, `**Spend:**` read as tokens;
#: - `spend_class`: `stations.task_class` of the file, the class its finish will record;
#: - `spend_class_median`, `spend_class_n`, `spend_class_stored`: the class's stored median actual, its count and
#:   the date `qc.spend_points` was computed, when the class has one;
#: - `spend_departure`: `spend_estimate / spend_class_median`, rounded to `DEPARTURE_DIGITS` (above 1: the author
#:   expects more than the class's median; below 1: less);
#: - `spend_class_error`: why a stored block could not be read, instead of a guessed figure.
REGISTRATION_SPEND_PROPERTIES = ("spend_estimate", "spend_class", "spend_class_median", "spend_class_n",
                                 "spend_class_stored", "spend_departure", "spend_class_error")
#: Decimal places of the recorded departure ratio: the spend points' own (`qc.SPEND_DIGITS`).
DEPARTURE_DIGITS = 4
#: The longest stored-block error recorded on a registration.
ERROR_MAX_CHARS = 300


def class_estimate(block, cls: str | None) -> dict:
    """The stored median actual of class `cls` in `block` (`qc.spend_points` as seldon.yaml holds it), as `{class,
    tokens, n, computed, min_class_n, stored, error}`. `tokens` is None, and `stored` False, when there is no block,
    the class is under `min_class_n` (only classes with enough rows are stored), or the block cannot be read; `error`
    then names what could not be read. Never raises: a writer falls back to its constant and says why."""
    out = {"class": cls, "tokens": None, "n": None, "computed": None, "min_class_n": None, "stored": False,
           "error": None}
    if block is None:
        return out
    from seldon.core import qc as QC
    key = f"qc.{QC.SPEND_POINTS_KEY}"
    if not isinstance(block, dict):
        return {**out, "error": f"{key} must be a mapping, got {type(block).__name__}"}
    out.update(computed=block.get("computed"), min_class_n=block.get("min_class_n"))
    classes = block.get("classes") or {}
    if not isinstance(classes, dict):
        return {**out, "error": f"{key}.classes must be a mapping, got {type(classes).__name__}"}
    entry = classes.get(cls)
    if entry is None:
        return out
    if not isinstance(entry, dict):
        return {**out, "error": f"{key}.classes.{cls} must be a mapping, got {entry!r}"[:ERROR_MAX_CHARS]}
    median = entry.get(QC.STORED_MEDIAN_ACTUAL)
    if median is None:
        return {**out, "error": f"{key}.classes.{cls} carries no {QC.STORED_MEDIAN_ACTUAL} (stored before SEL-225; "
                                f"rerun `seldon qc spend-points --write`)"}
    if isinstance(median, bool) or not isinstance(median, int) or median <= 0:
        return {**out, "error": f"{key}.classes.{cls}.{QC.STORED_MEDIAN_ACTUAL} must be a positive whole number of "
                                f"tokens, got {median!r}"[:ERROR_MAX_CHARS]}
    return {**out, "tokens": median, "n": entry.get("n"), "stored": True}


def machine_spend(block, cls: str, constant_line: str, what: str | None = None) -> str:
    """The `**Spend:**` value a machine writer writes for a task of class `cls`: the class's stored median with a
    Basis naming the class, its n and the date stored; else `constant_line` (the writer's constant, as it read before
    SEL-225) followed by why the constant stands. `what` is the writer's own words for the work, kept in the Basis."""
    est = class_estimate(block, cls)
    if est["stored"]:
        return (f"est. {est['tokens']:,} tokens. Basis: the class `{cls}`'s median actual over {est['n']} finished "
                f"sessions, stored {est['computed']} in qc.spend_points by `seldon qc spend-points --write` "
                f"(SEL-225)" + (f"; {what}." if what else "."))
    if est["error"]:
        why = f"The class `{cls}`'s stored median is unread ({est['error']}), so this constant stands (SEL-225)."
    elif block is None:
        why = (f"No qc.spend_points is stored in this project's seldon.yaml, so this constant stands for the class "
               f"`{cls}` (SEL-225).")
    else:
        why = (f"The class `{cls}` has fewer than {est['min_class_n']} finished sessions in qc.spend_points (stored "
               f"{est['computed']}), so this constant stands (SEL-225).")
    return f"{constant_line.rstrip()} {why}"


def registration_spend(text: str, rel_path: str, config: dict) -> dict:
    """The `REGISTRATION_SPEND_PROPERTIES` registration records for a task file: its Spend in tokens and class always
    (when the Spend reads), the class's stored median and the departure when the class has one, the read error when
    the block cannot be read. Empty when the Spend does not read as tokens (registration's static checks say so).
    Refuses nothing."""
    from seldon.core import dispatch as D
    from seldon.core import qc as QC
    from seldon.core import stations as ST
    estimate = D.spend_tokens(D.parse_headers(text or "")[D.HEADER_SPEND])
    if estimate is None:
        return {}
    cls = ST.task_class(text, rel_path)
    props = {"spend_estimate": estimate, "spend_class": cls}
    est = class_estimate(((config or {}).get("qc") or {}).get(QC.SPEND_POINTS_KEY), cls)
    if est["stored"]:
        props.update(spend_class_median=est["tokens"], spend_class_n=est["n"], spend_class_stored=est["computed"],
                     spend_departure=round(estimate / est["tokens"], DEPARTURE_DIGITS))
    elif est["error"]:
        props["spend_class_error"] = est["error"][:ERROR_MAX_CHARS]
    return props


def registration_line(props: dict) -> str | None:
    """The line registration prints for `registration_spend`'s properties, or None when there are none."""
    if not props:
        return None
    head = (f"Spend against the class (SEL-225; recorded, nothing is refused): est. {props['spend_estimate']:,}, "
            f"class `{props['spend_class']}`")
    if "spend_class_median" in props:
        return (f"{head}, median actual {props['spend_class_median']:,} over {props['spend_class_n']} (stored "
                f"{props['spend_class_stored']}): departure {props['spend_departure']}x")
    if "spend_class_error" in props:
        return f"{head}: class median unread ({props['spend_class_error']})"
    return f"{head}: no stored median for this class"
