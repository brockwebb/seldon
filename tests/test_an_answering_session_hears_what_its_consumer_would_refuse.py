"""SEL-335 (AD-036 ADDENDUM 35): an answering session hears, before it ends, what its consumer's registration would
refuse in its return.

The incident: squiddy SQ-267's `## For critical-thinking-ai` section set a Touches header whose value was a sentence.
The Stop gate passed the section; 46 seconds later the merged finish was refused `concurrency_undeclared` by the
consumer's registration, and a second task had to be filed to change one line. The Stop gate, `seldon cc return
--dry-run` and the real run now judge the return as it would be written, with the consumer's own static checks.

The consumer here is a real repository with its own graph, a `dispatch:` block, a token band and a Parts baseline, so
what refuses is its own configuration.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch_worktree as W
from seldon.commands.cc import cc_group, register_task_file
from seldon.config import load_project_config
from seldon.core import dispatch as D
from seldon.core import returns as RT
from seldon.core import stations as Q
from seldon.core.events import append_event, make_event
from tests.dispatch_scaffold import NEO4J_DB, add_task, git, make_project, register, run_cli
from tests.test_friction002_stop_hook_gate import CHILD, _part_complete, _records
from tests.test_sel008_cross_project_waits_and_block_reason import domain_config, other_db  # noqa: F401  (fixtures)
from tests.test_sel013r_answers_files_its_return import _repo
from tests.test_sel023_filing_kind_hand_dispatch_file_and_push import FILING, _numbered_consumer_task, _write
from tests.test_sel124_answering_session_stops_with_its_consumer_section import _stop

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

FILING_STEM = "2026-12-25_consumer_filing_asks_for_a_link"
REL = "cc_tasks/t.md"
#: SQ-267's own line, as first committed.
SENTENCE = "nothing in `graphs/`; this is an answer, and it asks for no change."
GOOD = "**Title:** apply what proj landed\n**Touches:** docs/evidence/x/\n"

#: header, the value a section gives it, the consumer's reason code.
REFUSED = [
    ("Touches", SENTENCE, "concurrency_undeclared"),
    ("Exclusive", "perhaps", "concurrency_undeclared"),
    ("Spend", "a little", "spend_unreadable"),
    ("Spend", "est. 90M tokens. Basis: a guess.", "above_band"),
    ("Network", "whatever it takes", "network_undeclared"),
    ("Parts", "A 0.6, B 0.6.", "parts_undeclared"),
    ("Model", "no-such-model-9", "model_not_in_lock"),
    ("Framework layer served (DN-005 §5 rule 1)", "yes", "framework_layer_names_no_layer"),
    ("Found in", "somewhere", "found_in_unparsable"),
    ("Dispatch", "sometimes", "dispatch_unparsable"),
]


class Pair:
    """`proj`, answering a filing `consumer` filed into it, and `consumer`, whose dispatcher judges what it is sent."""

    def __init__(self, tmp_path, driver, dc, other):
        self.p = make_project(tmp_path)
        self.config = load_project_config(self.p)
        self.consumer = c = _repo(tmp_path / "consumer", "consumer", other, origin=True)
        _numbered_consumer_task(c, driver, dc)
        doc = yaml.safe_load((c / "seldon.yaml").read_text(encoding="utf-8"))
        doc["dispatch"] = {k: v for k, v in self.config["dispatch"].items() if k != "gate_command"}
        doc["qc"] = {"parts_baseline": "parts_baseline.txt"}
        _write(c, "seldon.yaml", yaml.safe_dump(doc, sort_keys=False))
        _write(c, "parts_baseline.txt", "# none\n")
        _write(c, "controls.yaml", yaml.safe_dump({"spend": {"daily_tokens": 55_000_000}}))
        git(c, "add", "-A")
        git(c, "commit", "-q", "-m", "its dispatcher")
        register_task_file(project_dir=self.p, config=self.config, driver=driver, database=NEO4J_DB,
                           domain_config=dc, session_id=None, actor="desktop", allow_untracked=True,
                           task_path=_write(self.p, f"cc_tasks/{FILING_STEM}.md", FILING))
        add_task(self.p, "t", f"**Answers:** proj:{FILING_STEM}\n**Parts:** A 1.0.\n")
        self.tid = register(self.p, driver, dc, "t", "2026-12-25T00:00:00Z")

    def result(self, headers: str, tree: Path | None = None) -> None:
        tree = tree or self.p
        _write(tree, "cc_tasks/t_RESULT.md",
               f"# RESULT\n\nLanded.\n\n## For consumer\n\n{headers}\n1. Apply it.\n")
        git(tree, "add", "cc_tasks/t_RESULT.md")
        git(tree, "commit", "-q", "-m", "RESULT", "--", "cc_tasks/t_RESULT.md")

    def reading(self) -> dict:
        text = (self.p / REL).read_text(encoding="utf-8")
        return Q.answers_section_reading(self.p, text, self.p, REL, self.tid)

    def finish(self) -> dict:
        return W.file_return_at_merge(self.p, self.config, {
            "task_id": self.tid, "source_file": REL, "result_path": "cc_tasks/t_RESULT.md"})

    def consumer_now(self) -> tuple:
        """What a reading may not change there: the tree, the commit, the task files and the store."""
        c = self.consumer
        return (git(c, "status", "--porcelain").stdout, git(c, "rev-parse", "HEAD").stdout,
                sorted(f.name for f in (c / "cc_tasks").iterdir()), (c / "seldon_events.jsonl").read_bytes(),
                (c / ".seldon").exists())


@pytest.fixture
def pair(tmp_path, neo4j_driver, domain_config, other_db):  # noqa: F811
    return Pair(tmp_path, neo4j_driver, domain_config, other_db)


def _names(text: str, header: str, code: str) -> bool:
    return f"**{header}:**" in text and code in text


def test_a_header_the_consumer_refuses_is_refused_by_the_gate_the_dry_run_and_the_finish(pair):
    """Every header in one project pair: each refusal leaves the consumer as it was, which is asserted after each."""
    before = pair.consumer_now()
    for header, value, code in REFUSED:
        said = f"{header}: {value}"
        pair.result(f"**{header}:** {value}\n")

        gate = pair.reading()
        assert gate["outcome"] == "fail" and gate["consumer"] == "consumer", (said, gate)
        assert _names(gate["message"], header, code) and RT.PROTOCOL_LINE in gate["message"], (said, gate)
        assert value[:20] in gate["message"], (said, "the value it read is shown")

        dry = run_cli(pair.p, cc_group, ["return", REL, "--dry-run"])
        assert dry.exit_code == 1 and _names(dry.output, header, code), (said, dry.output)

        done = pair.finish()
        assert done["refusal"].startswith("return_unfiled: ") and _names(done["refusal"], header, code), (said, done)
        assert pair.consumer_now() == before, (said, "a refusal and a reading write nothing in the consumer")


def test_the_stop_hook_holds_the_session_and_its_words_name_the_header(pair):
    """SQ-267, through the hook as the CLI runs it."""
    p = pair.p
    _write(p, "logs/dispatch/t.log", "")
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted", {
        "task_id": "task-0001-t", "source_file": REL, "child_session_id": CHILD, "log_path": "logs/dispatch/t.log",
        "launched_at": "2026-12-25T00:00:00Z", "permission_mode": "auto"}))
    wt = p / ".claude" / "worktrees" / "w"
    git(p, "worktree", "add", "-q", "-b", "worktree-w", str(wt))
    _part_complete(p)
    pair.result(f"**Touches:** {SENTENCE}\n", wt)
    decision = _stop(p, wt)
    assert decision is not None and decision["decision"] == "block", decision
    assert _names(decision["reason"], "Touches", "concurrency_undeclared"), decision["reason"]
    assert "is not a repository-relative path glob" in decision["reason"], "the consumer's words, uncut"
    assert _records(p, Q.EVENT_STOP_GATE)[-1]["payload"]["answers_section"]["outcome"] == "fail"

    pair.result(GOOD, wt)
    assert _stop(p, wt) is None, "the corrected line lets it end"


def test_a_section_the_consumer_accepts_passes_and_takes_no_number(pair):
    pair.result(GOOD)
    before = pair.consumer_now()
    assert pair.reading() == {"outcome": "pass", "consumer": "consumer"}
    dry = run_cli(pair.p, cc_group, ["return", REL, "--dry-run"])
    assert dry.exit_code == 0 and "_SQ-042_apply_what_proj_landed.md" in dry.output, dry.output
    assert pair.consumer_now() == before
    done = pair.finish()
    assert done["status"] == "written" and "refusal" not in done, done
    assert "_SQ-042_apply_what_proj_landed.md" in done["rel_path"], "the number the readings saw was still free"


def test_a_return_already_filed_is_not_judged_again(pair):
    """The finish reports the return the session filed; it writes no other, so there is nothing to judge."""
    pair.result(GOOD)
    assert pair.finish()["status"] == "written"
    pair.result(f"**Touches:** {SENTENCE}\n")
    assert pair.reading()["outcome"] == "pass"


@pytest.mark.parametrize("gone", ["controls.yaml", "parts_baseline.txt"])
def test_a_consumer_whose_configuration_cannot_be_read_never_holds_the_session(pair, gone):
    pair.result(GOOD)
    (pair.consumer / gone).unlink()
    gate = pair.reading()
    assert gate["outcome"] == "unrunnable" and gone in gate["error"], gate
    assert gone in pair.finish()["refusal"], "the finish still judges the return"
