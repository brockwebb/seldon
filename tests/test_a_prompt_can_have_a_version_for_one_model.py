"""SEL-365 (AD-035-R16): a prompt can have a version for one model, picked where the model is picked.

Each test makes its own prompt folder and reads the fixture registry and lock. Zero model calls.
"""
from __future__ import annotations

import hashlib
import json

import pytest
import yaml

from seldon import models as M
from seldon.commands.models import models_group
from seldon.core.sessions_port import split_runner
from tests.models_fixture import FIXTURE_IDS, write_models_home

#: The model the registry's `author` role names (MODEL-003).
PIN = "claude-opus-4-8"
OPUS = FIXTURE_IDS["opus"]


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = write_models_home(tmp_path)
    monkeypatch.setenv(M.MODELS_HOME_ENV, str(h))
    return h


@pytest.fixture
def folder(tmp_path, home):
    d = tmp_path / "workers"
    d.mkdir()
    (d / "reviewer.md").write_text("usual\n", encoding="utf-8")
    return d


def _version(folder, name: str, text: str | None = None):
    path = folder / f"reviewer.for-{name}.md"
    path.write_text(text if text is not None else f"for {name}\n", encoding="utf-8")
    return path


# ------------------------------------------------------------------------------------ the order

def test_with_no_version_the_usual_prompt_is_used_and_the_answer_says_default(folder):
    got = M.resolve_prompt(folder / "reviewer.md", "primary")
    assert (got.text, got.path, got.model, got.used, got.unknown) == (
        "usual\n", str(folder / "reviewer.md"), OPUS, "default", [])
    assert got.sha256 == hashlib.sha256(b"usual\n").hexdigest()


def test_a_role_naming_a_family_takes_the_familys_version(folder):
    path = _version(folder, "opus")
    got = M.resolve_prompt(folder / "reviewer.md", "primary")
    assert (got.text, got.path, got.used) == ("for opus\n", str(path), "family")
    assert got.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()


def test_the_exact_model_comes_before_its_family(folder):
    _version(folder, "opus")
    path = _version(folder, OPUS)
    got = M.resolve_prompt(folder / "reviewer.md", "primary")
    assert (got.path, got.model, got.used) == (str(path), OPUS, "model")


def test_a_role_naming_a_model_takes_that_models_version_and_not_the_family_heads(folder):
    _version(folder, OPUS)
    assert M.resolve_prompt(folder / "reviewer.md", "author").used == "default"
    _version(folder, "opus")
    assert M.resolve_prompt(folder / "reviewer.md", "author").used == "family"
    path = _version(folder, PIN)
    got = M.resolve_prompt(folder / "reviewer.md", "author")
    assert (got.path, got.model, got.used) == (str(path), PIN, "model")


def test_the_checker_takes_the_version_of_the_tier_above_its_generator(folder):
    _version(folder, "opus")
    path = _version(folder, "fable")
    got = M.resolve_prompt(folder / "reviewer.md", "checker", generator="primary")
    assert (got.path, got.model, got.used) == (str(path), FIXTURE_IDS["fable"], "family")
    with pytest.raises(M.ModelsError, match="generator"):
        M.resolve_prompt(folder / "reviewer.md", "checker")
    with pytest.raises(M.ModelsError, match="generator"):
        M.resolve_prompt(folder / "reviewer.md", "primary", generator="extractor")


def test_a_stem_that_holds_a_dot_keeps_it_and_does_not_mix_with_the_shorter_stem(folder):
    (folder / "reviewer.v2.md").write_text("usual v2\n", encoding="utf-8")
    path = folder / "reviewer.v2.for-opus.md"
    path.write_text("v2 for opus\n", encoding="utf-8")
    assert M.resolve_prompt(folder / "reviewer.v2.md", "primary").path == str(path)
    got = M.resolve_prompt(folder / "reviewer.md", "primary")
    assert (got.used, got.unknown) == ("default", [])


def test_the_hash_changes_with_one_byte_and_is_of_the_bytes_not_of_the_text_read(folder):
    prompt = folder / "reviewer.md"
    before = M.resolve_prompt(prompt, "primary").sha256
    prompt.write_bytes(b"usual\r\n")
    got = M.resolve_prompt(prompt, "primary")
    assert got.sha256 == hashlib.sha256(b"usual\r\n").hexdigest() != before
    assert got.text == "usual\r\n", "a line ending is part of the prompt"


# ------------------------------------------------------------------------------------ refusals

def test_no_usual_prompt_is_refused_by_path_also_when_a_version_exists(folder):
    _version(folder, "opus")
    (folder / "reviewer.md").unlink()
    with pytest.raises(M.PromptUnusable) as exc:
        M.resolve_prompt(folder / "reviewer.md", "primary")
    assert str(folder / "reviewer.md") in str(exc.value)


def test_a_folder_that_is_not_there_is_refused_by_path(folder):
    with pytest.raises(M.PromptUnusable, match="gone"):
        M.resolve_prompt(folder / "gone" / "reviewer.md", "primary")


@pytest.mark.parametrize("name", ["reviewer.md", "reviewer.for-opus.md"])
@pytest.mark.parametrize("content", [b"", b" \n\t\n", b"\xff\xfe\x00bad", None])
def test_an_empty_or_unreadable_file_is_refused_and_never_skipped(folder, name, content):
    path = folder / name
    path.unlink(missing_ok=True)
    if content is None:
        path.mkdir()  # there, and not readable as a file, whoever runs the test
    else:
        path.write_bytes(content)
    with pytest.raises(M.PromptUnusable) as exc:
        M.resolve_prompt(folder / "reviewer.md", "primary")
    assert str(path) in str(exc.value)


# ------------------------------------------------------------------------------------ names nobody holds

def test_a_misspelt_name_is_listed_whether_or_not_a_version_is_used(folder):
    wrong = [_version(folder, n) for n in ("opsu", "claude-opus-9-9")]
    other_suffix = folder / "reviewer.for-opus.txt"
    other_suffix.write_text("x", encoding="utf-8")
    listed = sorted(str(p) for p in [*wrong, other_suffix])
    got = M.resolve_prompt(folder / "reviewer.md", "primary")
    assert (got.used, got.unknown) == ("default", listed)
    _version(folder, "opus")
    got = M.resolve_prompt(folder / "reviewer.md", "primary")
    assert (got.used, got.unknown) == ("family", listed)


def test_a_name_in_the_wrong_case_is_listed_and_not_used_on_any_disk(folder):
    path = _version(folder, "Opus")
    got = M.resolve_prompt(folder / "reviewer.md", "primary")
    assert (got.used, got.unknown) == ("default", [str(path)])


def test_a_version_for_another_known_model_or_family_is_not_listed(folder):
    for name in ("sonnet", PIN, FIXTURE_IDS["haiku"]):
        _version(folder, name)
    got = M.resolve_prompt(folder / "reviewer.md", "primary")
    assert (got.used, got.unknown) == ("default", [])


def test_a_head_the_lock_serves_is_known_before_the_catalog_has_it(tmp_path, folder, monkeypatch):
    """A refresh moves a family to a model the catalog has no entry for yet: that id is no misspelling."""
    newer = "claude-opus-7-7"
    home = write_models_home(tmp_path / "newer", ids={**FIXTURE_IDS, "opus": newer})
    monkeypatch.setenv(M.MODELS_HOME_ENV, str(home))
    assert newer not in yaml.safe_load((home / M.REGISTRY_FILE).read_text())["models"]
    _version(folder, newer)
    got = M.resolve_prompt(folder / "reviewer.md", "primary")
    assert (got.used, got.unknown) == ("model", [])
    assert M.resolve_prompt(folder / "reviewer.md", "extractor").unknown == []


# ------------------------------------------------------------------------------------ the command

def _run(*args):
    return split_runner().invoke(models_group, ["prompt", *map(str, args)])


def test_the_command_prints_the_prompts_bytes_alone(folder):
    prompt = folder / "reviewer.md"
    prompt.write_bytes("caf\u00e9 \x1b[1mbold\x1b[0m\r\nno last newline".encode())
    out = _run(prompt, "--role", "primary")
    assert out.exit_code == 0
    assert out.stdout_bytes == prompt.read_bytes()
    assert out.stderr == ""


def test_the_command_names_a_misspelt_version_on_stderr_only(folder):
    path = _version(folder, "opsu")
    out = _run(folder / "reviewer.md", "--role", "primary")
    assert out.exit_code == 0 and out.stdout == "usual\n"
    assert str(path) in out.stderr


def test_the_commands_json_holds_every_field_and_the_checker_takes_a_generator(folder):
    path, wrong = _version(folder, "fable"), _version(folder, "opsu")
    out = _run(folder / "reviewer.md", "--role", "checker", "--generator", "primary", "--json")
    assert out.exit_code == 0
    assert json.loads(out.stdout) == {
        "text": "for fable\n", "path": str(path), "sha256": hashlib.sha256(b"for fable\n").hexdigest(),
        "model": FIXTURE_IDS["fable"], "used": "family", "unknown": [str(wrong)]}
    assert str(wrong) in out.stderr


def test_the_command_refuses_on_stderr_with_nothing_on_stdout(folder):
    out = _run(folder / "absent.md", "--role", "primary")
    assert out.exit_code == 1 and out.stdout == ""
    assert "absent.md" in out.stderr
    out = _run(folder / "reviewer.md", "--role", "no_such_role")
    assert out.exit_code == 1 and out.stdout == "" and "no_such_role" in out.stderr
