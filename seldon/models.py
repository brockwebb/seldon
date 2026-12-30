"""Model selection: the registry, the lock, the accessor, the launch block and the receipt (AD-035).

    seldon models show                  # the registry's roles and the lock's ids
    seldon models resolve <role> [--json]
    seldon models prompt <file> --role <role> [--generator <role>] [--json]
    seldon models refresh [--force] [--version V] [--no-commit]
    seldon models hold --run NAME [--by X] -- CMD ...

**Why this exists.** Before AD-035 a model was named three ways on this machine: an alias in a
config, an id typed into a task file from a Desktop session's memory, and whatever the CLI binary
resolved at launch. The binary pin silently pinned the model generation (alias resolution lives in
the binary), and the CLI can substitute a model without any record this machine keeps. This module
is the one place a model id comes from.

**The shape is a lockfile** (npm `package-lock.json`, Cargo `Cargo.lock`, Poetry `poetry.lock`):

- `models/registry.yaml` is intent: role to a family or to a named model, plus the parameters the
  role runs with (R1; AD-035-R9). Its `models:` catalog is each model's parameter profile: which
  parameters it takes and which values (AD-035-R10, R11).
- `models/models.lock.yaml` is resolution: family to model id, plus the CLI that resolved it, the
  date and the evidence file. Only :func:`refresh` writes it (R2), by asking Anthropic's own
  resolver, the newest CLI, one probe per family alias, plus one probe per model a role names,
  recorded under `models:` with whether it was served exactly (AD-035-R10).
- :func:`resolve` is the only way code on this machine gets a model id (R1).
- :func:`resolve_prompt` picks a prompt's version for the model a role resolves to, or the usual prompt (AD-035-R16).
- :func:`launch_spec` is what a launcher needs to obey R3 and R6: the lock's CLI, `--model <id>`,
  the four `ANTHROPIC_DEFAULT_*_MODEL` variables, and `switchModelsOnFlag: false`.
- :func:`check_receipt` compares the served model against the requested one and raises
  :class:`ModelSubstituted` (`model_substituted`) on a mismatch (R6).
- **A run holds the lock** (R7, implemented by AD-035 ADDENDUM 03, SEL-009). :func:`refresh` defers, writing one
  `lock_refresh_deferred` line, while :func:`lock_holders` finds a live dispatcher lease in a `refresh.holders`
  repository or a run hold taken by :func:`hold` (R13). The day its cache keys on turns over at
  `refresh.cache_boundary_utc` (R14). A project's tiered-pilot declaration is read by :func:`pilot_declaration` (R15).

**Where the files are.** `$SELDON_MODELS_HOME` when set; otherwise the `models/` directory beside
this package in the seldon checkout. A non-editable install has no such directory and fails loudly
naming the variable, so no process ever reads a stale copy packaged with an old install.

**Dependencies.** Standard library and PyYAML only, so `import seldon.models` costs nothing in a
repository that otherwise has no use for Seldon's graph.
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

#: Overrides where the registry and lock are read from. Tests point it at a fixture directory.
MODELS_HOME_ENV = "SELDON_MODELS_HOME"
REGISTRY_FILE = "registry.yaml"
LOCK_FILE = "models.lock.yaml"
#: The event `refresh` appends to the seldon event store when an id or the CLI version changes.
EVENT_LOCK_BUMPED = "models_lock_bumped"
#: The named failure R6 requires when the served model is not the requested one.
SUBSTITUTED = "model_substituted"
#: AD-035-R12: a role naming a model the lock does not mark available. Never a fallback.
UNAVAILABLE = "model_unavailable"
#: AD-035-R10 and MODEL-003 ADDENDUM 02 section 2: the catalog holds Anthropic model ids only.
ANTHROPIC_PREFIX = "claude-"
#: Keys of a `roles:` row that are not launch parameters. Every other key is a parameter, and must
#: be one the role's model supports, with a value it supports (AD-035-R11).
ROLE_NON_PARAM_KEYS = ("family", "model", "uses")

#: R3: one variable per family, so CLI background work and any alias the CLI resolves internally
#: follow the lock too (code.claude.com/docs/en/model-config, read 2026-10-09).
FAMILY_ENV = {
    "opus": "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "sonnet": "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "haiku": "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "fable": "ANTHROPIC_DEFAULT_FABLE_MODEL",
}
#: R6: a safety-classifier flag becomes a visible refusal instead of a silent re-run on another
#: model. Passed through `--settings`, which takes inline JSON.
LAUNCH_SETTINGS = {"switchModelsOnFlag": False}
#: AD-035 ADDENDUM 05: a model the vendor refuses this account ends the request, instead of the CLI picking another
#: model (code.claude.com/docs/en/model-config, "When a model is not available to your account", read 2026-12-29; CLI
#: 2.1.285 or later). Every launch and every lock probe carries it, over any inherited value.
ACCESS_FALLBACK_OFF = {"CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK": "1"}
#: The CLI's own `error` on the message it writes when the vendor refuses the model (seen on 2.1.358).
_MODEL_REFUSED_ERROR = "model_not_found"
EFFORT_LEVELS = ("low", "medium", "high", "xhigh", "max")
#: The registry value AD-035 allowed and AD-036-R8 refuses: it passed no `--effort` flag, so the
#: level was whatever the served model's own default was. Kept as a name only for the refusal.
EFFORT_DEFAULT = "default"
#: The CLI reads this variable as an explicit effort choice of the same rank as `--effort`
#: (code.claude.com/docs/en/model-config, read 2026-10-09). A launch sets it to the declared level
#: so an inherited value cannot disagree with the flag.
EFFORT_ENV = "CLAUDE_CODE_EFFORT_LEVEL"
#: Variables a probe child must not inherit: credentials (subscription OAuth only, DD-007), the
#: session identity of a parent Claude Code session, and any family pin, which would make the probe
#: read back the old lock instead of the binary's own alias table.
_PROBE_SCRUB_EXACT = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_MODEL",
                      "ANTHROPIC_SMALL_FAST_MODEL", "CLAUDECODE", "CLAUDE_PID", "CLAUDE_EFFORT",
                      *FAMILY_ENV.values())
_PROBE_SCRUB_PREFIX = ("CLAUDE_CODE_",)
#: The literal model ids this machine uses: `claude-<family>-<digits>...`.
MODEL_ID_RE = re.compile(r"\bclaude-(?:opus|sonnet|haiku|fable)-\d[\w.\-\[\]]*")
#: CLI family aliases, which R4 forbids as configuration values.
ALIASES = tuple(FAMILY_ENV)
REGISTRY_REQUIRED_REFRESH = ("npm_package", "install_root", "bin_relpath", "families",
                             "probe_prompt", "probe_timeout_s", "npm_timeout_s", "cache",
                             "evidence_dir", "commit_branch", "auto_on_register",
                             "auto_on_dispatch", "documented_default_effort", "cache_boundary_utc",
                             "holders", "holds_dir")
#: AD-035-R13 (SEL-009): the event a refresh appends instead of touching the lock while a run holds it.
EVENT_REFRESH_DEFERRED = "lock_refresh_deferred"
#: AD-035-R14: `HH:MM`, UTC.
_BOUNDARY_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")
#: A run hold's name is one path segment under `holds_dir`.
_RUN_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
#: AD-035-R15: the keys of a project's `models.pilot` declaration, and the values `full_on` may name.
PILOT_KEYS = ("cost_calls", "cost_band", "content_sample", "full_on")
PILOT_REQUIRED = ("cost_calls", "content_sample", "full_on")
PILOT_FULL_ON = ("major", "minor", "band_tripped")


class ModelsError(Exception):
    """The registry or the lock is missing, malformed or does not answer. Fatal: no call is made."""


class JudgeUncalibrated(ModelsError):
    """`judge_uncalibrated`: a judge with no passing calibration report on its current lock entry (AD-037-R5)."""


class UnknownRole(ModelsError):
    """A launcher asked for a role the registry does not hold."""


class ModelUnavailable(ModelsError):
    """`model_unavailable`: a role names a model the lock does not mark available (AD-035-R12).

    The role is not resolved to anything else: falling back to the family head would be the silent
    substitution R6 exists to stop.
    """

    reason = UNAVAILABLE

    def __init__(self, role: str, model: str, entry: dict | None, lock_path: Path):
        self.role, self.model, self.entry = role, model, dict(entry or {})
        if not entry:
            why = (f"{lock_path} has no `models:` entry for it; run `seldon models refresh --force`, "
                   f"which probes every model a role names")
        else:
            why = (f"the lock's last probe was served {entry.get('served')!r} "
                   f"(evidence {entry.get('evidence')}){': ' + entry['error'] if entry.get('error') else ''}")
        super().__init__(f"{UNAVAILABLE}: role {role!r} names {model!r}, which the lock does not mark "
                         f"available: {why}. It is not resolved to another model (AD-035-R12)")


class PromptUnusable(ModelsError):
    """AD-035-R16: a prompt file that is missing, unreadable, not UTF-8 or empty. Never skipped for another file."""


class ModelSubstituted(Exception):
    """R6: the served model is not the requested one. The unit stops; its output is not used.

    `reason` is always ``model_substituted``; `receipt` carries requested, served and side models.
    """

    reason = SUBSTITUTED

    def __init__(self, receipt: dict):
        self.receipt = dict(receipt)
        served = receipt.get("served")
        detail = ("the envelope names no served model" if served is None
                  else f"served {served!r}")
        super().__init__(f"{SUBSTITUTED}: requested {receipt.get('requested')!r}, {detail} "
                         f"(AD-035 R6)")


# ------------------------------------------------------------------------------ the files

def models_home() -> Path:
    """The directory holding `registry.yaml` and `models.lock.yaml`."""
    env = os.environ.get(MODELS_HOME_ENV)
    if env:
        home = Path(env).expanduser()
        if not (home / REGISTRY_FILE).is_file():
            raise ModelsError(f"{MODELS_HOME_ENV}={env} holds no {REGISTRY_FILE}")
        return home
    # SEL-114 (AD-037-R28): the lock is the checkout's data; a release reads it from the checkout it was built from.
    from seldon.release import source_checkout
    home = source_checkout(Path(__file__).resolve().parent.parent) / "models"
    if not (home / REGISTRY_FILE).is_file():
        raise ModelsError(
            f"no model registry at {home}: this seldon is not a source checkout. Set "
            f"{MODELS_HOME_ENV} to the seldon repository's models/ directory (AD-035 R1).")
    return home


def _home(home: Path | None) -> Path:
    return Path(home) if home is not None else models_home()


def load_registry(home: Path | None = None) -> dict:
    """The registry, validated.

    Every role names a known family or a model in the `models:` catalog (AD-035-R9), and every
    parameter it declares is one its model's profile supports, with a supported value (AD-035-R11).
    A role whose model takes effort levels names one (AD-036-R8).
    """
    path = _home(home) / REGISTRY_FILE
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    roles = data.get("roles")
    if not isinstance(roles, dict) or not roles:
        raise ModelsError(f"{path}: no `roles:` mapping")
    refresh_cfg = data.get("refresh")
    if not isinstance(refresh_cfg, dict):
        raise ModelsError(f"{path}: no `refresh:` block")
    missing = [k for k in REGISTRY_REQUIRED_REFRESH if k not in refresh_cfg]
    if missing:
        raise ModelsError(f"{path}: refresh block missing {missing}")
    _check_documented_defaults(path, refresh_cfg["documented_default_effort"],
                               refresh_cfg["families"])
    _check_hold_config(path, refresh_cfg)
    heads = {f: r["model"] for f, r in refresh_cfg["documented_default_effort"]["families"].items()}
    catalog = _check_catalog(path, data.get("models"), heads)
    for name, row in roles.items():
        _check_role(path, name, row, catalog, heads)
    _check_checker(path, data.get(CHECKER_ROLE), roles)
    _check_calibration(path, data.get("calibration"))
    return data


def registry_holds_dir(home: Path | None = None) -> Path:
    """`refresh.holds_dir` read alone: the rest of the registry is not checked (SEL-279, REVIEW-017 F-06).

    A tolerant reader (Fowler 2011): it takes the one field it needs. A release reads the registry from the live
    checkout (:func:`models_home`), so a value only newer code accepts fails :func:`load_registry` in the release that
    is running; what needs only this key (the machine's stop file, the usage-limit record) must not fail with it.

    Raises:
        ModelsError: the file cannot be read as YAML, or the key is missing or not a non-empty string.
    """
    path = _home(home) / REGISTRY_FILE
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ModelsError(f"{path}: refresh.holds_dir cannot be read: {type(exc).__name__}: {exc}") from exc
    block = data.get("refresh") if isinstance(data, dict) else None
    value = block.get("holds_dir") if isinstance(block, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ModelsError(f"{path}: refresh.holds_dir must be a directory path, got {value!r}")
    return Path(value).expanduser()


def _check_hold_config(path: Path, cfg: dict) -> None:
    """AD-035-R13 and R14: the boundary is `HH:MM` UTC, `holders` is a list of paths, `holds_dir` is a path."""
    boundary = cfg["cache_boundary_utc"]
    if not isinstance(boundary, str) or not _BOUNDARY_RE.match(boundary):
        raise ModelsError(f"{path}: refresh.cache_boundary_utc must be HH:MM in UTC (00:00 to 23:59), "
                          f"got {boundary!r}")
    holders = cfg["holders"]
    if not isinstance(holders, list) or not all(isinstance(h, str) and h.strip() for h in holders):
        raise ModelsError(f"{path}: refresh.holders must be a list of repository paths, got {holders!r}")
    if not isinstance(cfg["holds_dir"], str) or not cfg["holds_dir"].strip():
        raise ModelsError(f"{path}: refresh.holds_dir must be a directory path, got {cfg['holds_dir']!r}")


def _check_catalog(path: Path, catalog, heads: dict) -> dict:
    """AD-035-R10: the `models:` catalog, keyed by Anthropic model id, one parameter profile each.

    Each entry names its family (the id must start `claude-<family>-`, so a non-Anthropic id cannot
    enter, MODEL-003 ADDENDUM 02 section 2) and `supported_params`, a mapping of parameter name to
    the values the model accepts (`effort: []` when it takes none). `default_effort`, when given,
    is the model's documented default, used only when a task names the id instead of a role. The
    family heads the documented-default table was read for have entries too.
    """
    if not isinstance(catalog, dict) or not catalog:
        raise ModelsError(f"{path}: no `models:` catalog (AD-035-R10)")
    for mid, entry in catalog.items():
        if not isinstance(entry, dict):
            raise ModelsError(f"{path}: models.{mid} is not a mapping")
        fam = entry.get("family")
        if fam not in FAMILY_ENV:
            raise ModelsError(f"{path}: models.{mid} family {fam!r} is not one of {sorted(FAMILY_ENV)}")
        if not str(mid).startswith(f"{ANTHROPIC_PREFIX}{fam}-"):
            raise ModelsError(f"{path}: models.{mid} does not start with {ANTHROPIC_PREFIX}{fam}-: the "
                              f"catalog holds Anthropic model ids of the family it names (AD-035-R10)")
        params = entry.get("supported_params")
        if not isinstance(params, dict) or not all(isinstance(v, list) for v in params.values()):
            raise ModelsError(f"{path}: models.{mid} needs `supported_params`, a mapping of parameter "
                              f"to the list of values the model accepts (AD-035-R10)")
        bad = [v for v in params.get("effort", []) if v not in EFFORT_LEVELS]
        if bad:
            raise ModelsError(f"{path}: models.{mid} effort values {bad} are not CLI levels {EFFORT_LEVELS}")
        default = entry.get("default_effort")
        if default is not None and default not in params.get("effort", []):
            raise ModelsError(f"{path}: models.{mid} default_effort {default!r} is not in its "
                              f"supported effort {params.get('effort', [])}")
    absent = sorted(m for m in heads.values() if m not in catalog)
    if absent:
        raise ModelsError(f"{path}: the family heads {absent} have no `models:` entry (AD-035-R10)")
    return catalog


def _role_model(name: str, row: dict, heads: dict) -> tuple:
    """`(family, catalog id, named)`: the model whose profile a role is checked against.

    A role naming a model is checked against that model. A role naming a family is checked at load
    against the head the documented-default table was read for; `resolve_role` checks it again
    against whatever head the lock serves, when the catalog has that head.
    """
    if "model" in row:
        return None, row["model"], True
    return row["family"], heads[row["family"]], False


def _check_role(path: Path, name: str, row, catalog: dict, heads: dict) -> None:
    """AD-035-R9 (family xor model), R11 (declared parameters against the profile), AD-036-R8."""
    if not isinstance(row, dict):
        raise ModelsError(f"{path}: role {name!r} is not a mapping")
    if ("family" in row) == ("model" in row):
        raise ModelsError(f"{path}: role {name!r} must name exactly one of `family` or `model` "
                          f"(AD-035-R9)")
    if "family" in row and row["family"] not in FAMILY_ENV:
        raise ModelsError(f"{path}: role {name!r} family {row.get('family')!r} is not one "
                          f"of {sorted(FAMILY_ENV)}")
    if "model" in row and row["model"] not in catalog:
        raise ModelsError(f"{path}: role {name!r} names model {row['model']!r}, which has no entry "
                          f"in the `models:` catalog; add its measured profile first (AD-035-R10)")
    _fam, mid, _named = _role_model(name, row, heads)
    _check_params(f"{path}: role {name!r}", row, mid, catalog[mid])


def _check_params(where: str, row: dict, mid: str, entry: dict) -> None:
    """Every declared parameter is supported by `mid`'s profile; effort is named when it has levels."""
    supported = entry["supported_params"]
    effort = row.get("effort")
    if effort == EFFORT_DEFAULT:
        raise ModelsError(f"{where} effort 'default' is refused (AD-036-R8): name one of "
                          f"{supported.get('effort') or EFFORT_LEVELS}, the level the role is to run at")
    if supported.get("effort") and effort is None:
        raise ModelsError(f"{where} names no effort; {mid} takes {supported['effort']}, so the role "
                          f"names the level it runs at (AD-036-R8)")
    for key, value in row.items():
        if key in ROLE_NON_PARAM_KEYS:
            continue
        if key not in supported:
            raise ModelsError(f"{where} declares parameter {key!r}, which model {mid} does not "
                              f"support (its profile: {sorted(supported)}) (AD-035-R11)")
        if value not in supported[key]:
            raise ModelsError(f"{where} {key} {value!r} is not supported by model {mid}, which "
                              f"takes {supported[key]} (AD-035-R11; AD-036-R8)")


def role_family(reg: dict, role: str) -> str:
    """A role's family: the one it names, or its named model's catalog family (AD-035-R9)."""
    row = reg["roles"][role]
    return reg["models"][row["model"]]["family"] if "model" in row else row["family"]


def named_models(home: Path | None = None, reg: dict | None = None) -> list:
    """Every model id a role names directly (AD-035-R9), sorted: what `refresh` probes beyond the families."""
    reg = reg if reg is not None else load_registry(home)
    return sorted({row["model"] for row in reg["roles"].values() if "model" in row})


#: AD-037-R2: the role resolved relative to a generator role, the next tier above it.
CHECKER_ROLE = "checker"
CALIBRATION_REQUIRED = ("report_dir", "set", "z", "defect_label", "bar")


def _check_checker(path: Path, block, roles: dict) -> None:
    """The `checker:` block names an effort and one tier per family, each a known family."""
    if CHECKER_ROLE in roles:
        raise ModelsError(f"{path}: `{CHECKER_ROLE}` is the `{CHECKER_ROLE}:` block, not a row of `roles:` (AD-037-R2)")
    if not isinstance(block, dict):
        raise ModelsError(f"{path}: no `{CHECKER_ROLE}:` block (AD-037-R2)")
    if block.get("effort") not in EFFORT_LEVELS:
        raise ModelsError(f"{path}: `{CHECKER_ROLE}.effort` must be one of {EFFORT_LEVELS}")
    tiers = block.get("tiers")
    if not isinstance(tiers, dict) or sorted(tiers) != sorted(FAMILY_ENV):
        raise ModelsError(f"{path}: `{CHECKER_ROLE}.tiers` must name exactly {sorted(FAMILY_ENV)}")
    for fam, row in tiers.items():
        if not isinstance(row, dict) or row.get("family") not in FAMILY_ENV:
            raise ModelsError(f"{path}: `{CHECKER_ROLE}.tiers.{fam}` needs a `family` in {sorted(FAMILY_ENV)}")


def _check_calibration(path: Path, block) -> None:
    """The `calibration:` block (AD-037-R3, R5): where reports live, the set, and the bar."""
    if not isinstance(block, dict):
        raise ModelsError(f"{path}: no `calibration:` block (AD-037-R5)")
    missing = [k for k in CALIBRATION_REQUIRED if k not in block]
    bar = block.get("bar") or {}
    missing += [f"bar.{k}" for k in ("generator_catch_lower", "n_min") if k not in bar]
    if missing:
        raise ModelsError(f"{path}: `calibration:` lacks {missing}")


def _check_documented_defaults(path: Path, table, families: list) -> None:
    """AD-036-R8: the documented default effort table names its source and date and one row per
    family the lock resolves, each with the model it was read for and a known level."""
    if not isinstance(table, dict) or not table.get("source") or not table.get("retrieved"):
        raise ModelsError(f"{path}: refresh.documented_default_effort needs `source` and "
                          f"`retrieved` (AD-036-R8)")
    rows = table.get("families")
    if not isinstance(rows, dict) or sorted(rows) != sorted(families):
        raise ModelsError(f"{path}: refresh.documented_default_effort.families must name exactly "
                          f"{sorted(families)}")
    for fam, row in rows.items():
        if (not isinstance(row, dict) or row.get("effort") not in EFFORT_LEVELS
                or not str(row.get("model") or "").startswith(f"claude-{fam}-")):
            raise ModelsError(f"{path}: documented_default_effort row {fam!r} needs a "
                              f"claude-{fam}-* `model` and an `effort` in {EFFORT_LEVELS}")


def documented_default_effort(family: str, home: Path | None = None) -> str:
    """The family's documented default effort (registry `refresh.documented_default_effort`)."""
    return load_registry(home)["refresh"]["documented_default_effort"]["families"][family]["effort"]


def load_lock(home: Path | None = None) -> dict:
    """The lock, validated: every family the registry uses has an id, and the CLI is named."""
    home = _home(home)
    path = home / LOCK_FILE
    if not path.is_file():
        raise ModelsError(f"no {LOCK_FILE} at {home}; run `seldon models refresh` (AD-035 R2)")
    lock = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    fams = lock.get("families")
    if not isinstance(fams, dict) or not fams:
        raise ModelsError(f"{path}: no `families:` mapping")
    for fam, row in fams.items():
        if not isinstance(row, dict) or not isinstance(row.get("model"), str) or not row["model"]:
            raise ModelsError(f"{path}: family {fam!r} names no model id")
    cli = lock.get("cli") or {}
    if not cli.get("version") or not cli.get("path"):
        raise ModelsError(f"{path}: `cli.version` and `cli.path` are required")
    # AD-035-R10: `models:` is optional (a lock written before it, or a registry naming no model).
    named = lock.get("models")
    if named is not None:
        if not isinstance(named, dict):
            raise ModelsError(f"{path}: `models:` is not a mapping")
        for mid, row in named.items():
            if not isinstance(row, dict) or not isinstance(row.get("available"), bool):
                raise ModelsError(f"{path}: models.{mid} needs `available: true|false`")
    return lock


def available_models(home: Path | None = None, lock: dict | None = None) -> dict:
    """`{model id: entry}` for every named model the lock marks available (AD-035-R12)."""
    lock = lock if lock is not None else load_lock(home)
    return {m: r for m, r in (lock.get("models") or {}).items() if r.get("available") is True}


def lock_ids(home: Path | None = None) -> dict:
    """`{family: model id}` from the lock."""
    return {fam: row["model"] for fam, row in load_lock(home)["families"].items()}


def role_names(home: Path | None = None) -> list:
    return sorted(load_registry(home)["roles"])


# --------------------------------------------------------------------------- the accessor

@dataclass(frozen=True)
class Resolution:
    """What a role resolves to today."""

    role: str
    family: str
    effort: str | None
    model: str
    cli_path: str
    cli_version: str
    resolved_on: str
    evidence: str | None = None
    #: AD-037-R2: a Fable checker reads an authorship-obfuscated text, since nothing sits above Fable.
    obfuscate: bool = False
    #: AD-035-R9: the role names this model id rather than following its family's head.
    named: bool = False


def resolve_role(role: str, home: Path | None = None, *, generator: str | None = None) -> Resolution:
    """The role's family, effort, model id and the CLI that resolved it.

    `checker` (AD-037-R2) resolves relative to the generator role whose work it reads: the next tier above that
    role's family, from the registry's `checker.tiers`. It needs `generator`; no other role takes one."""
    home = _home(home)
    reg = load_registry(home)
    roles = reg["roles"]
    obfuscate = False
    if role == CHECKER_ROLE:
        if not generator:
            raise ModelsError(f"role {CHECKER_ROLE!r} resolves relative to a generator role: pass generator=<role> "
                              f"(AD-037-R2)")
        if generator not in roles:
            raise UnknownRole(f"generator role {generator!r} is not in {home / REGISTRY_FILE}; the roles are "
                              f"{sorted(roles)} (AD-035 R1)")
        # AD-037-R2 maps by family. A role naming a model is read by its catalog family (an opus model by
        # fable), and that needs no lock: the checker is defined whether or not the generator is served.
        gen_fam = role_family(reg, generator)
        tier = reg[CHECKER_ROLE]["tiers"][gen_fam]
        fam, effort, obfuscate = tier["family"], reg[CHECKER_ROLE]["effort"], bool(tier.get("obfuscate", False))
        params = {"effort": effort}
    else:
        if generator is not None:
            raise ModelsError(f"only role {CHECKER_ROLE!r} resolves relative to a generator; {role!r} was given "
                              f"generator={generator!r}")
        if role not in roles:
            raise UnknownRole(f"role {role!r} is not in {home / REGISTRY_FILE}; the roles are "
                              f"{sorted(roles)} (AD-035 R1)")
        row = roles[role]
        effort = row.get("effort")
        if "model" in row:
            # AD-035-R9, R12: a named model resolves to itself while the lock marks it available,
            # and otherwise fails. It never falls back to the family head.
            lock = load_lock(home)
            model = row["model"]
            entry = (lock.get("models") or {}).get(model)
            if not entry or entry.get("available") is not True:
                raise ModelUnavailable(role, model, entry, home / LOCK_FILE)
            return Resolution(role=role, family=reg["models"][model]["family"], effort=effort,
                              model=model, cli_path=str(Path(lock["cli"]["path"]).expanduser()),
                              cli_version=str(lock["cli"]["version"]),
                              resolved_on=str(lock.get("resolved_on")),
                              evidence=entry.get("evidence") or lock.get("evidence"), named=True)
        fam, params = row["family"], row
    lock = load_lock(home)
    if fam not in lock["families"]:
        raise ModelsError(f"role {role!r} is family {fam!r}, which {home / LOCK_FILE} does not "
                          f"resolve; run `seldon models refresh`")
    model = lock["families"][fam]["model"]
    if model in reg["models"]:
        # AD-035-R11 again, against the head the lock serves today: an unsupported parameter fails
        # here rather than being dropped at launch. A head the catalog has no profile for yet is
        # named by `refresh` in the bump event (`profile_missing`).
        _check_params(f"role {role!r} (family {fam} -> {model})", params, model, reg["models"][model])
    return Resolution(role=role, family=fam, effort=effort, model=model,
                      cli_path=str(Path(lock["cli"]["path"]).expanduser()),
                      cli_version=str(lock["cli"]["version"]),
                      resolved_on=str(lock.get("resolved_on")),
                      evidence=lock.get("evidence"), obfuscate=obfuscate)


def resolve(role: str, home: Path | None = None, *, generator: str | None = None) -> str:
    """The model id for a role. AD-035 R1: the only way code on this machine gets one."""
    return resolve_role(role, home, generator=generator).model


#: AD-035-R16: `<stem>.for-<model id or family><suffix>`, beside `<stem><suffix>`, is that prompt's version for one model.
PROMPT_VERSION_MARK = ".for-"
#: Which file :func:`resolve_prompt` used: the exact model's version, its family's, or the usual prompt.
PROMPT_FOR_MODEL, PROMPT_FOR_FAMILY, PROMPT_DEFAULT = "model", "family", "default"


@dataclass(frozen=True)
class PromptResolution:
    """The prompt one call is to send, and what its record needs to say which file that was."""

    text: str
    path: str
    #: Of the file's bytes. `text` is those bytes decoded, line endings kept, so encoding it gives the same hash.
    sha256: str
    model: str
    #: `model`, `family` or `default`.
    used: str
    #: Paths of the `<stem>.for-*` files that name no known model or family, sorted: a misspelt name shows here.
    unknown: list


def _read_prompt(path: Path) -> tuple:
    """`(text, sha256 of the bytes)`, or :class:`PromptUnusable` naming the path."""
    try:
        data = path.read_bytes()
        text = data.decode("utf-8")
    except FileNotFoundError as exc:
        raise PromptUnusable(f"no prompt at {path} (AD-035-R16)") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise PromptUnusable(f"the prompt {path} cannot be read: {type(exc).__name__}: {exc} (AD-035-R16)") from exc
    if not text.strip():
        raise PromptUnusable(f"the prompt {path} is empty (AD-035-R16)")
    return text, hashlib.sha256(data).hexdigest()


def _known_prompt_names(home: Path, model: str, family: str) -> set:
    """Every model id and family a version may be named for: the registry's, and the ids the lock serves, because a
    refresh can move a family to a model the catalog has no entry for yet."""
    reg, lock = load_registry(home), load_lock(home)
    return {model, family, *reg["models"], *(e["family"] for e in reg["models"].values()), *reg["refresh"]["families"],
            *lock["families"], *(r["model"] for r in lock["families"].values()), *(lock.get("models") or {})}


def resolve_prompt(prompt: str | Path, role: str, home: Path | None = None, *,
                   generator: str | None = None) -> PromptResolution:
    """The prompt to send for `role`: its version for the role's model, else for the model's family, else `prompt`.

    AD-035-R16. The model comes from :func:`resolve_role`, `generator` included. A version is a whole file beside the
    usual one: `reviewer.for-<model id>.md`, `reviewer.for-<family>.md`. With no version the usual prompt is used and
    the answer says `default`. The usual prompt must be usable even when a version is used, and the file chosen is
    never passed over for the next one when it cannot be used. A `.for-` name nobody holds is listed, not refused:
    a refresh that retires a model would otherwise stop every call whose prompt has a version for it.

    Raises:
        PromptUnusable: the usual prompt or the version chosen is missing, unreadable, not UTF-8 or empty.
        ModelsError: the role does not resolve.
    """
    home, path = _home(home), Path(prompt)
    r = resolve_role(role, home, generator=generator)
    text, sha = _read_prompt(path)
    try:
        # Names as the folder lists them, not `exists()`: a disk that ignores case would find `for-Opus` as `for-opus`.
        beside = sorted(p.name for p in path.parent.iterdir() if p.name.startswith(path.stem + PROMPT_VERSION_MARK))
    except OSError as exc:
        raise PromptUnusable(f"the folder of the prompt {path} cannot be listed: {type(exc).__name__}: {exc} "
                             f"(AD-035-R16)") from exc

    def version(name: str) -> str:
        return f"{path.stem}{PROMPT_VERSION_MARK}{name}{path.suffix}"

    used, chosen = PROMPT_DEFAULT, path
    for name, kind in ((r.model, PROMPT_FOR_MODEL), (r.family, PROMPT_FOR_FAMILY)):
        if version(name) in beside:
            used, chosen = kind, path.parent / version(name)
            text, sha = _read_prompt(chosen)
            break
    known = {version(n) for n in _known_prompt_names(home, r.model, r.family)}
    return PromptResolution(text=text, path=str(chosen), sha256=sha, model=r.model, used=used,
                            unknown=[str(path.parent / n) for n in beside if n not in known])


def _require_calibration(home: Path, judge_model: str, generator_model: str) -> None:
    """Refuse a judge with no complete, passing calibration report for this judge id over this generator id."""
    from seldon.core import qc
    path = qc.report_path(home, judge_model, generator_model)
    if not path.is_file():
        raise JudgeUncalibrated(f"judge_uncalibrated: no calibration report for judge {judge_model} over generator "
                                f"{generator_model} at {path}; run `seldon qc calibrate-judge` (AD-037-R5; a lock "
                                f"bump voids a report, AD-035-R7)")
    report = json.loads(path.read_text(encoding="utf-8"))
    cfg = load_registry(home)["calibration"]
    try:
        ok = qc.passes(report, cfg)
    except qc.CalibrationIncomplete as exc:
        raise JudgeUncalibrated(f"judge_uncalibrated: {exc} ({path})") from exc
    if not ok:
        g = report["self_preference"]["generator"]
        raise JudgeUncalibrated(f"judge_uncalibrated: {path} is under the bar: generator-style catch rate Wilson-95 "
                                f"lower bound {float(g['ci95'][0]):.3f} with n {g['n']}; the bar is "
                                f"{cfg['bar']['generator_catch_lower']} with n >= {cfg['bar']['n_min']} (AD-037-R3)")


def resolve_judge(role: str, generator: str, home: Path | None = None) -> str:
    """The model id for `role` used as a reading judge of `generator`'s work, only with a passing calibration report
    for that judge id over that generator id (AD-037-R5). `role` may be `checker`, resolved over `generator`."""
    home = _home(home)
    judge = resolve(role, home, generator=generator if role == CHECKER_ROLE else None)
    _require_calibration(home, judge, resolve(generator, home))
    return judge


def launch_env(home: Path | None = None) -> dict:
    """R3: `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU,FABLE}_MODEL` from the lock, all four."""
    ids = lock_ids(home)
    missing = [f for f in FAMILY_ENV if f not in ids]
    if missing:
        raise ModelsError(f"the lock resolves no id for {missing}; run `seldon models refresh`")
    return {FAMILY_ENV[f]: ids[f] for f in FAMILY_ENV}


def settings_json(extra: dict | None = None) -> str:
    """The `--settings` value: R6's `switchModelsOnFlag: false`, merged over any caller settings."""
    merged = dict(extra or {})
    merged.update(LAUNCH_SETTINGS)
    return json.dumps(merged, separators=(",", ":"), sort_keys=True)


def launch_spec(role: str, home: Path | None = None) -> dict:
    """Everything a launcher needs to start a CLI call for `role` under R3 and R6.

    Returns ``{role, family, effort, model, cli_path, cli_version, resolved_on, evidence, env,
    args, settings}``. `args` is ``["--model", id, "--settings", json, "--effort", level]``:
    effort is always passed when the model takes one (AD-036-R8), and `env` carries the same level
    in ``CLAUDE_CODE_EFFORT_LEVEL`` beside the four family ids and :data:`ACCESS_FALLBACK_OFF`. A model whose profile is
    `effort: []` launches with neither, and `effort` None (AD-035-R11). A launcher execs
    ``cli_path`` with its own flags and `args`, with `env` laid over the child's environment, and
    records :func:`receipt` with ``effort=spec["effort"]``.

    The four `ANTHROPIC_DEFAULT_*_MODEL` variables always carry the family heads; for a role that
    names a model, `--model` carries that id and the R6 receipt compares the served id with it.
    """
    r = resolve_role(role, home)
    return _spec(role=r.role, family=r.family, effort=r.effort, model=r.model,
                 cli_path=r.cli_path, cli_version=r.cli_version, resolved_on=r.resolved_on,
                 evidence=r.evidence, home=home)


def _spec(*, role, family, effort, model, cli_path, cli_version, resolved_on, evidence,
          home) -> dict:
    env = {**launch_env(home), **ACCESS_FALLBACK_OFF}
    args = ["--model", model, "--settings", settings_json()]
    if effort is not None:
        env[EFFORT_ENV] = effort
        args += ["--effort", effort]
    return {"role": role, "family": family, "effort": effort, "model": model,
            "cli_path": cli_path, "cli_version": cli_version, "resolved_on": resolved_on,
            "evidence": evidence, "env": env, "args": args,
            "settings": dict(LAUNCH_SETTINGS)}


def launch_spec_for(target: str, home: Path | None = None) -> dict:
    """The launch block for a task's `**Model:**` value: a role, or an id equal to the lock's.

    A family head's id is launched as its family, at the family's documented default effort
    (AD-036-R8), with `role` None. An available named model's id (AD-035-R12) is launched at its
    catalog `default_effort`, and refused when its profile has effort levels but no documented
    default. Anything else fails loudly, because a header that names neither is refused at
    registration (R5).
    """
    home = _home(home)
    reg = load_registry(home)
    if target in reg["roles"]:
        return launch_spec(target, home)
    lock = load_lock(home)
    ids = lock_ids(home)
    fams = [f for f, m in ids.items() if m == target]
    if fams:
        fam, effort, evidence = fams[0], documented_default_effort(fams[0], home), lock.get("evidence")
    elif target in available_models(lock=lock) and target in reg["models"]:
        entry = reg["models"][target]
        fam, effort = entry["family"], entry.get("default_effort")
        if effort is None and entry["supported_params"].get("effort"):
            raise ModelsError(f"{target!r} has no documented `default_effort` in the catalog; name a "
                              f"role that declares its effort (AD-036-R8)")
        evidence = lock["models"][target].get("evidence")
    else:
        raise ModelsError(f"{target!r} is neither a role nor an id in the lock: {lock_quote(home)}")
    return _spec(role=None, family=fam, effort=effort,
                 model=target, cli_path=str(Path(lock["cli"]["path"]).expanduser()),
                 cli_version=str(lock["cli"]["version"]),
                 resolved_on=str(lock.get("resolved_on")), evidence=evidence,
                 home=home)


# ---------------------------------------------------------------------------- the receipt

def served_model(envelope: dict) -> str | None:
    """The model that ANSWERED: the `modelUsage` entry whose output tokens equal the envelope's
    top-level `usage`, else the one with the most output.

    Harvested from squiddy `model_client._answering_model` (S-007's positive control on CLI
    2.1.270): every `claude -p` invocation may also make a small side call to a Haiku model and
    list it first in `modelUsage`, so "the first key" stamps the wrong model.

    **It reads an envelope and nothing else, which holds only for a call that starts no subagent.** `modelUsage`
    counts subagents' tokens, so where they ran on another model and wrote more, this names their model (SEL-346).
    A caller that holds the call's stream passes :func:`own_turn_models` to :func:`receipt`, which then decides.
    """
    if not isinstance(envelope, dict):
        return None
    mu = envelope.get("modelUsage")
    if not isinstance(mu, dict):
        return None
    entries = [(k, v) for k, v in mu.items() if isinstance(v, dict)]
    if not entries:
        return None
    usage = envelope.get("usage") if isinstance(envelope.get("usage"), dict) else {}
    out = usage.get("output_tokens")
    if isinstance(out, (int, float)):
        match = [k for k, v in entries if int(v.get("outputTokens") or 0) == int(out)]
        if len(match) == 1:
            return match[0]
    return max(entries, key=lambda kv: (int(kv[1].get("outputTokens") or 0),
                                        int(kv[1].get("inputTokens") or 0)))[0]


#: The model name the CLI puts on a message it writes itself (a usage limit, a lost network, an expired sign-in).
#: No model served such a message. Over 3,123 kept launches it is the only name on a session's own turns that is not
#: a model (docs/evidence/served_model_of_a_session/survey.txt).
SYNTHETIC_MODEL = "<synthetic>"


def own_turn_models(text: str) -> list:
    """The models that served a session's OWN turns, in order of first appearance, from its stream-json output.

    An own turn is an `assistant` record with no `parent_tool_use_id`; the CLI sets that field on a subagent's
    messages. Messages the CLI wrote itself (:data:`SYNTHETIC_MODEL`) name no model and are left out.
    """
    seen: dict = {}
    for line in (text or "").splitlines():
        line = line.strip()
        if not line.startswith("{") or '"assistant"' not in line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict) or obj.get("type") != "assistant" or obj.get("parent_tool_use_id"):
            continue
        message = obj.get("message")
        model = message.get("model") if isinstance(message, dict) else None
        if model and model != SYNTHETIC_MODEL:
            seen.setdefault(model)
    return list(seen)


def model_refusal(text: str) -> dict | None:
    """`{status}` when a session's stream ends on the vendor refusing its model, else None (AD-035 ADDENDUM 05).

    The CLI writes that refusal itself, as an own :data:`SYNTHETIC_MODEL` turn whose `error` names it; an own turn a
    model answered after it means the session went on.
    """
    refused = False
    for line in (text or "").splitlines():
        if not line.startswith("{") or '"assistant"' not in line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and obj.get("type") == "assistant" and not obj.get("parent_tool_use_id"):
            message = obj.get("message")
            refused = (obj.get("error") == _MODEL_REFUSED_ERROR and isinstance(message, dict)
                       and message.get("model") == SYNTHETIC_MODEL)
    return {"status": (last_result_envelope(text) or {}).get("api_error_status")} if refused else None


def receipt(requested: str, envelope: dict, effort: str | None = None, own_turns: list | None = None) -> dict:
    """R6's record for one call: `{requested, served, side_models, ok, effort}`.

    `effort` is the level the launch passed (`launch_spec(...)["effort"]`, AD-036-R8). None records
    that the caller did not say, which a reader can see; it is never filled in by guessing.

    `own_turns` is :func:`own_turn_models` of the call's stream (AD-035 ADDENDUM 04). Where it names a model it
    decides: any own turn served by a model other than `requested` is a substitution, and `served` names the first
    such model. Without it, or where the envelope names no served model at all, the envelope is read as before.
    """
    served = served_model(envelope)
    if served is not None and own_turns:
        served = next((m for m in own_turns if m != requested), requested)
    mu = envelope.get("modelUsage") if isinstance(envelope, dict) else None
    side = sorted({*(mu if isinstance(mu, dict) else {}), *(own_turns or [])} - {served}) if served else []
    return {"requested": requested, "served": served, "side_models": side,
            "ok": served is not None and served == requested, "effort": effort}


def check_receipt(requested: str, envelope: dict, effort: str | None = None) -> dict:
    """The receipt, or :class:`ModelSubstituted` when the served model is not the requested one."""
    r = receipt(requested, envelope, effort)
    if not r["ok"]:
        raise ModelSubstituted(r)
    return r


def last_result_envelope(text: str) -> dict | None:
    """The final `{"type": "result", ...}` object of a CLI transcript.

    `--output-format json` prints one envelope; `--output-format stream-json` prints one JSON
    object per line and ends with the result. Either way the last parseable result object wins.
    """
    found = None
    for line in (text or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and (obj.get("type") == "result" or "modelUsage" in obj):
            found = obj
    if found is None:
        try:
            obj = json.loads(text)
            if isinstance(obj, dict):
                found = obj
        except (json.JSONDecodeError, TypeError):
            pass
    return found


# -------------------------------------------------------------------- the task-file gates (R5)

#: `**Model:** <value>`: the same bolded-header shape `seldon cc register` reads for Spend and
#: Network. The value is a role name or a model id equal to one of the lock's.
MODEL_HEADER_RE = re.compile(r"^\s*(?:[-*]\s+)?\*\*Model(?:\s*\([^)]*\))?\s*:\*\*[ \t]*(?P<v>[^\n]*)",
                             re.MULTILINE)
MODEL_GRAMMAR = ("`**Model:** <role>` naming a role in models/registry.yaml, or "
                 "`**Model:** <id>` equal to an id in models/models.lock.yaml")
_FENCE_RE = re.compile(r"^(?P<fence>```|~~~)[^\n]*\n(?P<body>.*?)^(?P=fence)[ \t]*$",
                       re.MULTILINE | re.DOTALL)
_CODE_MODEL_RE = re.compile(r"--model(?:\s+|=)(?P<v>[^\s\\`'\"]+|'[^']*'|\"[^\"]*\")")
#: A `--model` argument that is a placeholder, not a literal: `<id>`, `$MODEL`, `${X}`, `{model}`.
_PLACEHOLDER_RE = re.compile(r"^[<$({]|[>})]$")


def _clean(v: str) -> str:
    return v.strip().strip("`'\"*_").rstrip(".,;:").strip("`'\"")


def model_header(text: str) -> str | None:
    """The raw `**Model:**` header value, or None when the task has none (the header is optional)."""
    m = MODEL_HEADER_RE.search(text or "")
    return m.group("v").strip() if m else None


def code_block_models(text: str) -> list:
    """Every literal `--model` argument inside a fenced code block."""
    out = []
    for block in _FENCE_RE.finditer(text or ""):
        for m in _CODE_MODEL_RE.finditer(block.group("body")):
            v = _clean(m.group("v"))
            if v and not _PLACEHOLDER_RE.search(v):
                out.append(v)
    return out


def lock_quote(home: Path | None = None) -> str:
    """The lock, quoted for a refusal: `fable=claude-fable-5-1, ... (CLI 2.1.295, 2026-10-09)`."""
    lock = load_lock(home)
    ids = ", ".join(f"{f}={r['model']}" for f, r in sorted(lock["families"].items()))
    named = "; ".join(f"{m} available={r.get('available')} served={r.get('served')}"
                      for m, r in sorted((lock.get("models") or {}).items()))
    return (f"{ids}{'; named: ' + named if named else ''} "
            f"(CLI {lock['cli']['version']}, resolved {lock.get('resolved_on')})")


def check_task_models(text: str, home: Path | None = None) -> dict:
    """R5 and the Model header grammar against the current lock.

    Returns ``{ok, header, role, model, code_models, errors}``. `role` is the header's role when
    it names one; `model` is the id the header resolves to (the role's, or the id it names). Prose
    that cites history is not checked: only the header and fenced code blocks are read.
    """
    header = model_header(text)
    code = code_block_models(text)
    if header is None and not code:
        # Nothing to check, so nothing is read: a task that names no model never depends on the
        # lock being readable.
        return {"ok": True, "header": None, "role": None, "model": None, "code_models": [],
                "errors": []}
    home = _home(home)
    roles = load_registry(home)["roles"]
    # AD-035-R12: the family heads plus every named model the lock marks available.
    ids = set(lock_ids(home).values()) | set(available_models(home))
    errors = []
    role = model = None
    if header is not None:
        value = _clean(header.split()[0]) if header.split() else ""
        if value in roles:
            role = value
            try:
                model = resolve(value, home)
            except ModelUnavailable as exc:
                errors.append(f"Model header names role {value!r}: {exc}")
        elif value in ids:
            model = value
        elif value in ALIASES:
            errors.append(f"Model header names the alias {value!r}; a task names a role "
                          f"(AD-035 R4); expected {MODEL_GRAMMAR}")
        else:
            errors.append(f"Model header {header!r} does not parse; expected {MODEL_GRAMMAR}")
        stale = sorted({m.group(0).rstrip(".,;:)`") for m in MODEL_ID_RE.finditer(header)} - ids)
        if stale:
            errors.append(f"Model header names {stale}, not in the lock (AD-035 R5)")
    bad = [v for v in code if v not in ids]
    if bad:
        errors.append(f"code-block --model names {sorted(set(bad))}, not in the lock (AD-035 R5)")
    if errors:
        errors.append(f"the lock: {lock_quote(home)}")
    return {"ok": not errors, "header": header, "role": role, "model": model,
            "code_models": code, "errors": errors}


# ------------------------------------------------------------------------------- refresh (R2)

def _boundary_delta(boundary: str) -> _dt.timedelta:
    hours, minutes = (int(x) for x in boundary.split(":"))
    return _dt.timedelta(hours=hours, minutes=minutes)


def cache_day(now: _dt.datetime | None = None, boundary: str = "00:00") -> str:
    """AD-035-R14: the day the refresh cache keys on, the UTC date of `now - boundary`."""
    now = now or _dt.datetime.now(_dt.timezone.utc)
    return (now.astimezone(_dt.timezone.utc) - _boundary_delta(boundary)).date().isoformat()


def next_refresh_at(resolved_on: str, boundary: str) -> str:
    """AD-035-R14: the first instant a lock resolved on cache day `resolved_on` is no longer the day's, ISO Z."""
    day = _dt.datetime.fromisoformat(str(resolved_on)).replace(tzinfo=_dt.timezone.utc)
    at = day + _dt.timedelta(days=1) + _boundary_delta(boundary)
    return at.isoformat().replace("+00:00", "Z")


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat().replace("+00:00", "Z")


def probe_env(base: dict | None = None) -> dict:
    """A probe child's environment: no credentials, no parent session, no family pin, and no fallback to another model,
    which would be written into the lock (AD-035 ADDENDUM 05)."""
    env = dict(os.environ if base is None else base)
    for k in list(env):
        if k in _PROBE_SCRUB_EXACT or k.startswith(_PROBE_SCRUB_PREFIX):
            env.pop(k)
    env.update(ACCESS_FALLBACK_OFF)
    return env


def probe_command(cli_path: str, alias: str, prompt: str) -> list:
    """One minimal call: no tools, one turn, no session, no user settings, no MCP, R6's setting."""
    return [cli_path, "-p", prompt, "--model", alias, "--output-format", "json",
            "--tools", "", "--max-turns", "1", "--no-session-persistence",
            "--setting-sources", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
            "--settings", settings_json()]


def _default_runner(cmd: list, *, cwd: str | None, env: dict, timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)


@dataclass
class RefreshOutcome:
    """What a refresh did, as values."""

    status: str                      # cached | unchanged | bumped | written | skipped | deferred
    lock: dict
    evidence: str | None = None
    event: dict | None = None
    committed: str | None = None
    messages: list = field(default_factory=list)
    #: AD-035-R13: the live holders a deferral waited on, or a forced refresh overrode.
    holders: list = field(default_factory=list)


def _repo_root(home: Path) -> Path:
    return home.parent


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def _primary_root(root: Path) -> Path:
    """The primary checkout of the repository at `root` (a worktree's main tree), else `root` itself.

    `refresh.holders` names siblings (`../squiddy`); resolved against a worktree under `.claude/worktrees/` they would
    name nothing. The same anchoring AD-036 ADDENDUM 08 made for prior-art refs."""
    got = _git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if got.returncode != 0 or not got.stdout.strip():
        return root
    return Path(got.stdout.strip()).parent


# -------------------------------------------------------------------- holders of the lock (AD-035-R7, R13)

def _holds_dir(cfg: dict) -> Path:
    return Path(cfg["holds_dir"]).expanduser()


def _lease_row(repo: str, kind: str, body: dict, path: Path) -> dict:
    return {"repo": repo, "kind": kind, "holder": body.get("holder"), "task": body.get("task"),
            "pid": body.get("pid"), "path": str(path)}


def lock_holders(home: Path | None = None, reg: dict | None = None) -> list:
    """Every live holder of the lock (AD-035-R13): dispatcher leases in `refresh.holders`, then run holds.

    Rows are `{repo, kind, holder, task, pid, path}`, `kind` one of `dispatch_lease`, `worktree_lease`, `run_hold`.
    A dispatcher lease is live by the dispatcher's own rule (`seldon.core.dispatch.lease_is_held`, DD-022 PID
    liveness; a worktree lease by `worktree_holder_alive`). A lease naming THIS process is left out: the dispatcher
    refreshes at a launch while it holds its own pass lease, and that launch is the boundary R7 allows. A run hold is
    live while its flock is held, whoever holds it.

    Raises:
        ModelsError: a listed repository does not exist, or its `seldon.yaml` does not parse. Loud on purpose: a
            holder that cannot be read is a run that cannot be ruled out.
    """
    from seldon.core import dispatch as D        # lazy: `import seldon.models` stays cheap for other repositories

    home = _home(home)
    reg = reg or load_registry(home)
    cfg = reg["refresh"]
    primary = _primary_root(_repo_root(home))
    rows = []
    for rel in cfg["holders"]:
        repo = (primary / Path(rel).expanduser()).resolve()
        if not repo.is_dir():
            raise ModelsError(f"refresh.holders names {rel!r}, which resolves to {repo}, not a directory: fix "
                              f"{home / REGISTRY_FILE} (AD-035-R13)")
        conf = repo / "seldon.yaml"
        if not conf.is_file():
            continue
        try:
            block = (yaml.safe_load(conf.read_text(encoding="utf-8")) or {}).get("dispatch")
        except yaml.YAMLError as exc:
            raise ModelsError(f"{conf}: does not parse, so its dispatcher leases cannot be read: {exc}") from exc
        if not isinstance(block, dict) or not block.get("lease_file"):
            continue
        lease = repo / block["lease_file"]
        body = D.read_lease(lease)
        if D.lease_is_held(repo, block) and body.get("pid") != os.getpid():
            rows.append(_lease_row(str(repo), "dispatch_lease", body, lease))
        for w in D.worktree_leases(repo, block):
            if w["alive"] and w["body"].get("pid") != os.getpid():
                rows.append(_lease_row(str(repo), "worktree_lease", w["body"], repo / w["path"]))
    holds = _holds_dir(cfg)
    for path in sorted(holds.glob("*.lock")) if holds.is_dir() else []:
        if D.flock_held(path):
            body = D.read_lease(path)
            rows.append({"repo": None, "kind": "run_hold", "holder": body.get("by"), "task": body.get("run", path.stem),
                         "pid": body.get("pid"), "path": str(path)})
    return rows


@contextlib.contextmanager
def hold(run: str, by: str | None = None, home: Path | None = None):
    """Hold the lock for a run's whole life (AD-035-R7: "a run in flight keeps its lock entry to the end").

    An `fcntl.flock` on `<refresh.holds_dir>/<run>.lock`, the same guard as the dispatcher's lease, with a JSON body
    naming the run, who holds it, the PID and the CLI version the lock named when it began. `refresh` defers while it
    is held (R13). The kernel drops the flock when the holder dies, so a crashed run never holds the lock forever.

    Raises:
        ModelsError: the name is not one path segment, or another process already holds a run of that name.
    """
    import fcntl

    if not isinstance(run, str) or not _RUN_NAME_RE.match(run):
        raise ModelsError(f"run name {run!r} must be one path segment of letters, digits, '.', '_' or '-'")
    home = _home(home)
    holds = _holds_dir(load_registry(home)["refresh"])
    holds.mkdir(parents=True, exist_ok=True)
    path = holds / f"{run}.lock"
    try:
        cli_version = load_lock(home)["cli"]["version"]
    except ModelsError:
        cli_version = None
    fh = path.open("a+", encoding="utf-8")
    try:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ModelsError(f"run {run!r} is already held ({path}); a second run needs another name") from exc

        def write(body: dict) -> None:
            fh.seek(0)
            fh.truncate()
            fh.write(json.dumps(body, indent=1) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        acquired = _now()
        write({"run": run, "by": by, "pid": os.getpid(), "lock_cli_version": cli_version,
               "acquired_at": acquired})
        try:
            yield path
        finally:
            # The file is kept (stable inode for the flock, as the dispatcher's lease is) and records the release.
            write({"run": run, "by": by, "pid": None, "lock_cli_version": cli_version,
                   "acquired_at": acquired, "released_at": _now()})
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    finally:
        fh.close()


def _holder_key(rows: list) -> list:
    return sorted([r["kind"], r["repo"] or "", r["holder"] or "", str(r["task"] or ""), str(r["pid"])]
                  for r in rows)


def _already_deferred(root: Path, today: str, rows: list) -> bool:
    """Has this cache day already recorded a deferral on exactly these holders? Keeps R13 to one line per set."""
    from seldon.core.events import store_path

    store = store_path(root)
    if not store.is_file():
        return False
    last = None
    with store.open(encoding="utf-8") as fh:
        for line in fh:
            if EVENT_REFRESH_DEFERRED in line:
                try:
                    last = json.loads(line)
                except json.JSONDecodeError:
                    continue
    if not last or last.get("event_type") != EVENT_REFRESH_DEFERRED:
        return False
    p = last.get("payload") or {}
    return p.get("date") == today and _holder_key(p.get("holders") or []) == _holder_key(rows)


def refresh(*, home: Path | None = None, force: bool = False, version: str | None = None,
            commit: bool = True, runner: Callable | None = None,
            npm: Callable | None = None, today: str | None = None) -> RefreshOutcome:
    """R2: install the newest CLI into a versioned prefix, probe each family alias, write the lock.

    `runner(cmd, cwd=, env=, timeout=)` runs a command (default `subprocess.run`); tests pass a
    fake. `npm` is the same seam for the two npm commands. Nothing is written when every probe
    agrees with the current lock and the day is the same: re-running is idempotent. When an id or
    the CLI version changes, a `models_lock_bumped` event naming old and new is appended to the
    seldon event store. The lock, the evidence and the event are committed only on the configured
    branch. While a run holds the lock (:func:`lock_holders`) and `force` is not given, nothing is installed, probed
    or written but one `lock_refresh_deferred` line, and the status is `deferred` (AD-035-R7, R13).
    """
    home = _home(home)
    reg = load_registry(home)
    cfg = reg["refresh"]
    runner = runner or _default_runner
    npm = npm or runner
    today = today or cache_day(boundary=cfg["cache_boundary_utc"])
    old = None
    if (home / LOCK_FILE).is_file():
        old = load_lock(home)
    named = named_models(reg=reg)
    # A role added today names a model the lock has never probed: the day's cache does not cover it.
    unprobed = [m for m in named if m not in ((old or {}).get("models") or {})]
    if (old and not force and cfg["cache"] == "day" and str(old.get("resolved_on")) == today
            and Path(old["cli"]["path"]).expanduser().exists() and not unprobed):
        return RefreshOutcome(status="cached", lock=old,
                              messages=[f"lock resolved today ({today}); cached for the day"])

    if commit and old is not None:
        # AD-036-R11: an automatic writer writes only where it can commit. A refresh on another branch used to write
        # the lock and its evidence, refuse the commit and leave both dirty (2026-10-12: the main checkout was on
        # feat/SQ-010-repin, and refresh_2026-10-12.json waited a day for the operator). Checked before any probe,
        # so a refresh that could not commit also spends nothing; the current lock stands.
        why = _cannot_commit(_repo_root(home), cfg["commit_branch"])
        if why:
            return RefreshOutcome(status="skipped", lock=old,
                                  messages=[f"not refreshed: {why}; the current lock stands (AD-036-R11)"])

    # AD-035-R13, implementing R7: while a run holds the lock, the lock does not move. Checked before any npm or
    # probe call, so a deferral spends nothing. A first refresh (no lock) is never deferred: there is nothing to hold.
    holders = []
    if old is not None:
        try:
            holders = lock_holders(home, reg)
        except ModelsError:
            if not force:
                raise
            # The operator's `--force` overrides the gate it would have applied (gates bind the machine, not the
            # operator); a holder that cannot be read is then reported, not a refusal.
            holders = [{"repo": None, "kind": "unreadable", "holder": None, "task": None, "pid": None,
                        "path": None}]
    if holders and not force:
        root = _repo_root(home)
        msgs = [f"deferred: the lock is held by {len(holders)} run(s); the current lock (CLI "
                f"{old['cli']['version']}) stands (AD-035-R7, R13)"]
        msgs += [f"  {r['kind']} {r['repo'] or ''} {r['task'] or ''} {r['holder'] or ''} pid {r['pid']}".rstrip()
                 for r in holders]
        event = None
        if not _already_deferred(root, today, holders):
            from seldon.core.events import append_event, make_event
            # Appended, never committed here: a dispatcher pass may be working in the primary checkout, and its
            # reconciler commits every store line it finds (AD-038-R1).
            event = make_event(EVENT_REFRESH_DEFERRED, actor="seldon-models", authority="AD-035-R13",
                               payload={"date": today, "holders": holders,
                                        "lock_cli_version": old["cli"]["version"],
                                        "lock_resolved_on": str(old.get("resolved_on")), "lock": LOCK_FILE})
            append_event(root, event)
        return RefreshOutcome(status="deferred", lock=old, event=event, messages=msgs, holders=holders)

    pkg = cfg["npm_package"]
    if version is None:
        res = npm(["npm", "view", pkg, "version"], cwd=None, env=dict(os.environ),
                  timeout=int(cfg["npm_timeout_s"]))
        if res.returncode != 0 or not res.stdout.strip():
            raise ModelsError(f"`npm view {pkg} version` failed: {(res.stderr or '').strip()[:300]}")
        version = res.stdout.strip().splitlines()[-1].strip()
    prefix = Path(cfg["install_root"]).expanduser() / version
    cli_path = prefix / cfg["bin_relpath"]
    installed = False
    if not cli_path.exists():
        prefix.mkdir(parents=True, exist_ok=True)
        res = npm(["npm", "install", "--prefix", str(prefix), "--no-fund", "--no-audit",
                   f"{pkg}@{version}"], cwd=str(prefix), env=dict(os.environ),
                  timeout=int(cfg["npm_timeout_s"]))
        if res.returncode != 0 or not cli_path.exists():
            raise ModelsError(f"npm install of {pkg}@{version} into {prefix} failed: "
                              f"{(res.stderr or res.stdout or '').strip()[-500:]}")
        installed = True
    env = probe_env()
    got = runner([str(cli_path), "--version"], cwd=None, env=env, timeout=60)
    reported = (got.stdout or "").strip().split()[0] if (got.stdout or "").strip() else ""
    if got.returncode != 0 or reported != version:
        raise ModelsError(f"{cli_path} reports {reported!r}, expected {version!r}")

    probes = {}
    families = {}
    cwd = tempfile.mkdtemp(prefix="seldon-models-probe-")
    for fam in cfg["families"]:
        cmd = probe_command(str(cli_path), fam, cfg["probe_prompt"])
        started = _dt.datetime.now(_dt.timezone.utc)
        res = runner(cmd, cwd=cwd, env=env, timeout=int(cfg["probe_timeout_s"]))
        secs = round((_dt.datetime.now(_dt.timezone.utc) - started).total_seconds(), 3)
        envelope = None
        try:
            envelope = json.loads(res.stdout) if res.stdout else None
        except json.JSONDecodeError:
            envelope = last_result_envelope(res.stdout)
        served = served_model(envelope or {})
        probes[fam] = {"alias": fam, "argv": cmd, "exit_code": res.returncode, "seconds": secs,
                       "served": served,
                       "model_usage_keys": sorted((envelope or {}).get("modelUsage") or {}),
                       "envelope": envelope, "stderr_tail": (res.stderr or "")[-500:]}
        if res.returncode != 0 or served is None:
            raise ModelsError(f"probe {fam!r} failed (exit {res.returncode}): "
                              f"{(res.stderr or res.stdout or '').strip()[:300]}")
        if not served.startswith(f"claude-{fam}-"):
            raise ModelsError(f"probe {fam!r} was served {served!r}, not a {fam} model")
        families[fam] = {"alias": fam, "model": served}

    model_probes, named_lock = _probe_named(named, str(cli_path), cfg, runner, env, cwd)

    old_ids = {f: r["model"] for f, r in (old or {}).get("families", {}).items()}
    old_cli = str((old or {}).get("cli", {}).get("version") or "")
    new_ids = {f: r["model"] for f, r in families.items()}
    documented = _documented_in_lock(cfg["documented_default_effort"], new_ids)
    old_documented = (old or {}).get("documented_default_effort")
    old_named = _named_state((old or {}).get("models"))
    new_named = _named_state(named_lock)
    changed = (old is None or old_ids != new_ids or old_cli != version
               or old_documented != documented or old_named != new_named)
    root = _repo_root(home)
    evidence_rel = f"{cfg['evidence_dir']}/refresh_{today}.json"
    if (root / evidence_rel).exists():
        # A second refresh on one day (forced) never overwrites the first one's evidence.
        evidence_rel = f"{cfg['evidence_dir']}/refresh_{today}_{_now()[11:19].replace(':', '')}.json"
    evidence_path = root / evidence_rel
    for row in named_lock.values():
        row["evidence"] = evidence_rel
    lock = {"schema": 1, "resolved_on": today, "resolved_at": _now(),
            "cli": {"version": version, "path": str(cli_path), "npm_package": pkg},
            "families": families, "documented_default_effort": documented,
            "evidence": evidence_rel}
    if named_lock:
        lock["models"] = named_lock
    same_day_same = (old is not None and not changed and str(old.get("resolved_on")) == today)
    if same_day_same:
        return RefreshOutcome(status="unchanged", lock=old,
                              messages=["every probe agrees with the lock; nothing written"])

    evidence = {"refreshed_at": lock["resolved_at"], "date": today, "npm_package": pkg,
                "cli_version": version, "cli_path": str(cli_path), "installed_now": installed,
                "cli_version_reported": reported, "probe_cwd": cwd,
                "previous_lock": old, "probes": probes, "model_probes": model_probes,
                "lock": lock}
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(json.dumps(evidence, indent=1, sort_keys=True) + "\n",
                             encoding="utf-8")
    _write_lock(home, lock)
    event = None
    touched = [str((home / LOCK_FILE).relative_to(root)), evidence_rel]
    if changed:
        from seldon.core.events import append_event, make_event
        event = make_event(EVENT_LOCK_BUMPED, actor="seldon-models", authority="AD-035-R2",
                           payload={"old": {"families": old_ids, "cli_version": old_cli or None,
                                            "documented_default_effort": old_documented},
                                    "new": {"families": new_ids, "cli_version": version,
                                            "documented_default_effort": documented},
                                    "old_models": old_named, "new_models": new_named,
                                    "documented_default_effort_unverified": sorted(
                                        f for f, r in documented["families"].items()
                                        if not r["current"]),
                                    # AD-035-R11: a head the catalog has no parameter profile for.
                                    "profile_missing": sorted(
                                        m for m in new_ids.values() if m not in reg["models"]),
                                    "evidence": evidence_rel, "lock": LOCK_FILE})
        if holders:
            # AD-035-R13: `--force` refreshed while these runs held the lock; the bump says whose run it moved under.
            event["payload"]["forced_over_holders"] = holders
        append_event(root, event)
        from seldon.core.events import store_in_tree, store_relpath
        if store_in_tree(root):
            # SEL-096 (AD-040-R1): a common-directory store is sealed by the pass, never committed with the lock.
            # SEL-101 (F-08): the store's one path accessor; `store_in_tree` has validated the root's block.
            touched.append(store_relpath())
    committed = None
    msgs = []
    if commit:
        committed, why = _commit(root, touched, cfg["commit_branch"],
                                 f"models: lock {'bumped' if changed else 'rechecked'} "
                                 f"{today} (CLI {version}; AD-035 R2)")
        if why:
            msgs.append(f"not committed: {why}")
    return RefreshOutcome(status="bumped" if changed else "written", lock=lock,
                          evidence=evidence_rel, event=event, committed=committed,
                          messages=msgs, holders=holders)


def _probe_named(named: list, cli_path: str, cfg: dict, runner: Callable, env: dict,
                 cwd: str) -> tuple:
    """AD-035-R10: one probe per model a role names, `--model <id>`. `(probes, lock entries)`.

    Served must equal the id exactly; anything else, a non-zero exit, a timeout or an unreadable
    envelope is `available: false` with the reason. A failed probe never raises: the family probes
    and the lock stand without it, and the role naming it fails as `model_unavailable` (R12).
    """
    probes, entries = {}, {}
    for mid in named:
        cmd = probe_command(cli_path, mid, cfg["probe_prompt"])
        started = _dt.datetime.now(_dt.timezone.utc)
        envelope, served, error, code, stderr = None, None, None, None, ""
        try:
            res = runner(cmd, cwd=cwd, env=env, timeout=int(cfg["probe_timeout_s"]))
            code, stderr = res.returncode, (res.stderr or "")
            try:
                envelope = json.loads(res.stdout) if res.stdout else None
            except json.JSONDecodeError:
                envelope = last_result_envelope(res.stdout)
            served = served_model(envelope or {})
            if code != 0 or served is None:
                error = f"exit {code}: {(res.stderr or res.stdout or '').strip()[:300]}"
        except (subprocess.SubprocessError, OSError) as exc:
            error = f"{type(exc).__name__}: {exc}"
        secs = round((_dt.datetime.now(_dt.timezone.utc) - started).total_seconds(), 3)
        available = error is None and served == mid
        if error is None and not available:
            error = f"served {served!r}, not {mid!r}"
        probes[mid] = {"model": mid, "argv": cmd, "exit_code": code, "seconds": secs,
                       "served": served, "available": available, "error": error,
                       "model_usage_keys": sorted((envelope or {}).get("modelUsage") or {}),
                       "envelope": envelope, "stderr_tail": stderr[-500:]}
        entries[mid] = {"served": served, "available": available}
        if error:
            entries[mid]["error"] = error
    return probes, entries


def _named_state(models_block) -> dict:
    """What a lock's `models:` says, without its evidence path: the part a re-probe can change."""
    return {m: {"served": r.get("served"), "available": r.get("available")}
            for m, r in sorted((models_block or {}).items())}


def _documented_in_lock(table: dict, new_ids: dict) -> dict:
    """The registry's documented-default table as the lock records it (AD-036-R8): per family the
    level, the model it was documented for, and `current`, false when the lock now serves a model
    the table was not read for. A refresh cannot measure a documented default; it can only say
    whether the one on file is about the model being served."""
    return {"source": table["source"], "retrieved": str(table["retrieved"]),
            "families": {f: {"effort": r["effort"], "documented_for": r["model"],
                             "current": new_ids.get(f) == r["model"]}
                         for f, r in sorted(table["families"].items())}}


def _write_lock(home: Path, lock: dict) -> None:
    header = ("# The model lock: RESOLUTION, written only by `seldon models refresh` (AD-035 R1, R2).\n"
              "# Never edit by hand. Intent is in registry.yaml; this file is what the newest CLI's\n"
              "# own alias resolver served, one probe per family, with the evidence file named below.\n")
    tmp = home / f".{LOCK_FILE}.{uuid.uuid4().hex}.tmp"
    tmp.write_text(header + yaml.safe_dump(lock, sort_keys=False), encoding="utf-8")
    os.replace(tmp, home / LOCK_FILE)


def _cannot_commit(root: Path, branch: str) -> str | None:
    """Why a refresh here could not commit what it writes, or None. Outside a work tree nothing tracked is dirtied,
    so that is not a reason (the lock is then nobody's tracked file)."""
    if _git(root, "rev-parse", "--is-inside-work-tree").returncode != 0:
        return None
    current = _git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if current != branch:
        return f"checkout is on {current!r}, refresh commits only on {branch!r}"
    return None


def _commit(root: Path, paths: list, branch: str, message: str) -> tuple:
    """Path-scoped commit on `branch` only. Returns `(sha, None)` or `(None, why)`."""
    inside = _git(root, "rev-parse", "--is-inside-work-tree")
    if inside.returncode != 0:
        return None, f"{root} is not a git work tree"
    current = _git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if current != branch:
        return None, f"checkout is on {current!r}, refresh commits only on {branch!r}"
    add = _git(root, "add", "--", *paths)
    if add.returncode != 0:
        return None, f"git add failed: {add.stderr.strip()[:200]}"
    done = _git(root, "commit", "-m", message, "--", *paths)
    if done.returncode != 0:
        return None, f"git commit failed: {(done.stderr or done.stdout).strip()[:200]}"
    return _git(root, "rev-parse", "--short", "HEAD").stdout.strip(), None


def ensure_fresh(trigger: str, home: Path | None = None, **kw) -> str | None:
    """R2's "runs when a task is authored and when a run starts", cached for the day.

    `trigger` is `register` or `dispatch`; the registry's `auto_on_<trigger>` switches it. Returns
    None when the lock is current (or the switch is off), or a warning when the refresh failed: the
    current lock still stands, and an offline registration is not refused for it.
    """
    try:
        home = _home(home)
        if not load_registry(home)["refresh"].get(f"auto_on_{trigger}"):
            return None
        out = refresh(home=home, **kw)
        return "; ".join(out.messages) or None
    except (ModelsError, OSError, subprocess.SubprocessError) as exc:
        return f"WARNING: model lock not refreshed ({type(exc).__name__}: {exc}); using the current lock"


# ------------------------------------------------------------------- the project's pilot declaration (R15)

def pilot_declaration(project_dir: Path) -> dict | None:
    """AD-035-R15: a project's tiered-pilot declaration, `models.pilot` in its `seldon.yaml`, validated; None when absent.

    Seldon declares and validates; the consumer that pilots a CLI (squiddy's `pin_cli` and `squiddy pilot`) reads it
    and decides. The contract (SEL-009 RESULT, AD-035 ADDENDUM 03):

    - `cost_calls` (int >= 1): the first N calls on a new CLI are read against the recorded pilot's weighted cost per
      call;
    - `cost_band` (number > 1): the band is tripped when that ratio, new over recorded, is above it or below its
      inverse. Required when `full_on` names `band_tripped`; otherwise the cost line is recorded and gates nothing;
    - `content_sample` (int >= 1): the units re-run on the new CLI and compared on content with the recorded pilot;
    - `full_on` (list, any of `major`, `minor`, `band_tripped`): what escalates to the full pilot. `major` is a change
      in X of the CLI version X.Y.Z, `minor` a change in X or Y. A content comparison that fails ALWAYS escalates, so
      it is not a value here.

    Raises:
        ModelsError: `models` or `models.pilot` is not a mapping, a key is unknown or missing, or a value is out of range.
    """
    path = Path(project_dir) / "seldon.yaml"
    if not path.is_file():
        return None
    try:
        config = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ModelsError(f"{path}: does not parse: {exc}") from exc
    block = config.get("models")
    if block is None:
        return None
    if not isinstance(block, dict):
        raise ModelsError(f"{path}: `models:` must be a mapping")
    unknown = sorted(set(block) - {"pilot"})
    if unknown:
        raise ModelsError(f"{path}: unknown key(s) under `models:` {unknown}; known ['pilot'] (AD-035-R15)")
    decl = block.get("pilot")
    if decl is None:
        return None
    where = f"{path}: models.pilot"
    if not isinstance(decl, dict):
        raise ModelsError(f"{where} must be a mapping")
    unknown = sorted(set(decl) - set(PILOT_KEYS))
    if unknown:
        raise ModelsError(f"{where}: unknown key(s) {unknown}; known {list(PILOT_KEYS)}")
    missing = [k for k in PILOT_REQUIRED if k not in decl]
    if missing:
        raise ModelsError(f"{where}: missing {missing}")
    for key in ("cost_calls", "content_sample"):
        v = decl[key]
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            raise ModelsError(f"{where}.{key} must be a whole number of at least 1, got {v!r}")
    full_on = decl["full_on"]
    if not isinstance(full_on, list) or any(v not in PILOT_FULL_ON for v in full_on):
        raise ModelsError(f"{where}.full_on must be a list drawn from {list(PILOT_FULL_ON)}, got {full_on!r}")
    if "cost_band" in decl:
        band = decl["cost_band"]
        if isinstance(band, bool) or not isinstance(band, (int, float)) or band <= 1:
            raise ModelsError(f"{where}.cost_band must be a ratio above 1 (new over recorded weighted per call, "
                              f"either direction), got {band!r}")
    elif "band_tripped" in full_on:
        raise ModelsError(f"{where}: full_on names band_tripped, so cost_band is required")
    return decl


def which_cli() -> str | None:
    """The interactive `claude` on PATH, for `show` to report beside the lock's. Never launched."""
    return shutil.which("claude")


def show(home: Path | None = None, project_dir: Path | None = None) -> dict:
    """The registry's roles with what each resolves to, the lock, when it may next refresh and who holds it (R13,
    R14), and the project's pilot declaration (R15) when `project_dir` is given."""
    home = _home(home)
    reg = load_registry(home)
    cfg = reg["refresh"]
    try:
        lock = load_lock(home)
    except ModelsError as exc:
        lock = {"error": str(exc)}
    rows = []
    for name, row in sorted(reg["roles"].items()):
        if "model" in row:
            entry = (lock.get("models") or {}).get(row["model"]) or {}
            rows.append({"role": name, "family": reg["models"][row["model"]]["family"],
                         "effort": row.get("effort"), "model": row["model"], "named": True,
                         "available": entry.get("available") is True})
            continue
        model = (lock.get("families") or {}).get(row["family"], {}).get("model")
        rows.append({"role": name, "family": row["family"], "effort": row.get("effort"),
                     "model": model, "named": False, "available": model is not None})
    boundary = cfg["cache_boundary_utc"]
    refresh_info = {"cache_boundary_utc": boundary, "today": cache_day(boundary=boundary),
                    "next_eligible": (next_refresh_at(lock["resolved_on"], boundary)
                                      if lock.get("resolved_on") else None),
                    "triggers": ["seldon cc register", "dispatcher launch"]}
    try:
        refresh_info["holders"] = lock_holders(home, reg)
    except ModelsError as exc:
        refresh_info["holders_error"] = str(exc)
    out = {"home": str(home), "roles": rows, "lock": lock, "path_cli": which_cli(), "refresh": refresh_info}
    if project_dir is not None:
        out["project"] = str(project_dir)
        out["pilot"] = pilot_declaration(project_dir)
    return out


def as_json(obj: Any) -> str:
    return json.dumps(obj, indent=1, sort_keys=True, default=str)
