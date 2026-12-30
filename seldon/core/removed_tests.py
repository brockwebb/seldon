"""SEL-363 (factory filing c04cc96e): the tests a branch removed or newly skips that its task's texts do not say by name.

A sensor, not a gate: a finish carries the list (`tests_removed_unsaid`) and the Stop gate tells the session once. It
refuses nothing and does not judge whether a removal was right. Of 2,501 merges, 72 removed a test; 65 said so in some
wording, and only 5 had a task file that names every one, so a refusal would have held 67 merges to catch 7 that lost
nothing (`docs/evidence/deleted_tests/README.md`).

The comparison is that count's (`docs/evidence/deleted_tests/count.py`): parsed code on both sides of the whole branch,
not diff lines. Its prior art is wshobson/agents `tools/verified/judge.py`, which refuses where this names.

What it does not see: a test that stays and checks less, a dropped `parametrize` case, a test left out by configuration, a
skip inside a helper or fixture, a conditional `pytest.skip` that lost its condition, a `__test__` set on one function or
inherited from another class, and tests that are not Python.
"""
from __future__ import annotations

import ast
import difflib
import re
from collections import Counter
from pathlib import Path

from seldon.core import worktree as WT

#: The field of a `dispatch_finished` and of a `stop_gate` record.
FIELD = "tests_removed_unsaid"
REMOVED, SKIPPED = "removed", "skipped"
#: How many tests the line names; the rest are counted (one merge on record, CTAI-157, removed 241).
SHOWN = 5
#: Two bodies at least this alike (difflib's ratio) are one test under a new name. From the count's hand sample: below it,
#: the pairs were different tests.
RENAMED_AT = 0.7
#: pytest's own default names for a test file (`python_files`).
TEST_FILE = re.compile(r"(^|/)(test_[^/]*|[^/]*_test)\.py$")
SKIP_WORDS = {"skip", "skipif", "xfail", "importorskip", "skipIf", "skipUnless", "expectedFailure", "skipTest", "SkipTest"}
#: pytest collects nothing of a module or class that sets this to False. Counted as a skip word of its own.
NOT_COLLECTED = "__test__"
SKIP_OWNERS = {"pytest", "mark", "unittest", "self", "case"}        # `x.skip` of anything else is not a skip
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_ASSIGNS = (ast.Assign, ast.AnnAssign)                               # `pytestmark = ...` and `pytestmark: list = ...`
_BLOCKS = (ast.If, ast.Try, ast.With)


class NotCompared(RuntimeError):
    """The branch could not be compared, and why. Never read as "nothing was removed"."""


def _skips(node: ast.AST, marks: dict) -> Counter:
    """The skip and xfail words under `node`; a name in `marks` (`needs_db = pytest.mark.skipif(...)`) counts as its own."""
    out = Counter()
    for n in ast.walk(node):
        if isinstance(n, ast.Attribute):
            owner = n.value.attr if isinstance(n.value, ast.Attribute) else getattr(n.value, "id", None)
            if owner in SKIP_OWNERS and n.attr in SKIP_WORDS:
                out[n.attr] += 1
        elif isinstance(n, ast.Name):
            if n.id in marks:
                out += marks[n.id]
            elif n.id in SKIP_WORDS - {"skip", "xfail"}:            # those two are ordinary variable names too
                out[n.id] += 1
    return out


def _targets(node: ast.AST) -> set:
    """The names an assignment gives a value; an annotation alone (`x: int`) gives none."""
    if getattr(node, "value", None) is None:
        return set()
    return {t.id for t in getattr(node, "targets", None) or [node.target] if isinstance(t, ast.Name)}


def _statements(body: list):
    """The statements of a module or class, those under an `if`, `try` or `with` included: pytest collects them too."""
    for n in body:
        yield n
        if isinstance(n, _BLOCKS):
            inner = [*n.body, *getattr(n, "orelse", []), *getattr(n, "finalbody", [])]
            for h in getattr(n, "handlers", []):
                inner += h.body
            yield from _statements(inner)


def _applied(body: list, marks: dict) -> Counter:
    """What a module or class skips for every test in it: its `pytestmark`, a bare `pytest.skip(...)`, an
    `importorskip`, a `__test__ = False`. A mark that is only given a name there skips nothing until a test wears it."""
    out = Counter()
    for n in _statements(body):
        if isinstance(n, ast.Expr) or (isinstance(n, _ASSIGNS) and "pytestmark" in _targets(n)):
            out += _skips(n, marks)
        elif isinstance(n, _ASSIGNS) and NOT_COLLECTED in _targets(n):
            out[NOT_COLLECTED] += isinstance(n.value, ast.Constant) and n.value.value is False
        elif isinstance(n, _ASSIGNS) and _skips(n, {})["importorskip"]:
            out["importorskip"] += 1
    return out


def _tests(text: str | None) -> dict:
    """`{"Class::test_name": (its body as text, the skip words that act on it)}`; raises SyntaxError or ValueError."""
    if text is None:
        return {}
    tree = ast.parse(text)
    marks = {name: words for n in _statements(tree.body) if isinstance(n, _ASSIGNS)
             for name in _targets(n) - {"pytestmark"} if (words := _skips(n.value, {})) and not words["importorskip"]}
    out = {}

    def walk(body, prefix, outer):
        for n in _statements(body):
            if isinstance(n, ast.ClassDef):
                own = sum((_skips(d, marks) for d in n.decorator_list), _applied(n.body, marks))
                walk(n.body, f"{prefix}{n.name}::", outer + own)
            elif isinstance(n, _FUNCTIONS) and n.name.startswith("test"):
                out[prefix + n.name] = (ast.unparse(ast.Module(body=n.body, type_ignores=[])), outer + _skips(n, marks))

    walk(tree.body, "", _applied(tree.body, marks))
    return out


def _name(test: str) -> str:
    return test.split("::")[-1]


def _pairs(removed: list, added: list) -> dict:
    """`{removed key: added key}`: which added test each removed one became. Both lists hold `(key, body)`, a key being
    `(file, Class::name)`. An added test stands for at most one removed test: equal bodies first, then the most alike,
    down to `RENAMED_AT`; between equals the one of the same name. The order is git's own for renamed files (diffcore:
    exact matches, then by similarity, each target used once)."""
    out, by_body = {}, {}
    for new, body in added:
        by_body.setdefault(body, []).append(new)
    for same_name in (True, False):
        for old, body in removed:
            free = by_body.get(body, [])
            hit = next((n for n in free if not same_name or _name(n[1]) == _name(old[1])), None)
            if old not in out and hit:
                out[old] = hit
                free.remove(hit)
    taken, found = set(out.values()), []
    left = [(old, body) for old, body in removed if old not in out]
    for new, text in added:
        if new in taken:
            continue
        m = difflib.SequenceMatcher(None, autojunk=False)
        m.set_seq2(text)                                            # its index is kept between comparisons
        for old, body in left:
            m.set_seq1(body)
            if m.real_quick_ratio() >= RENAMED_AT and m.quick_ratio() >= RENAMED_AT and (r := m.ratio()) >= RENAMED_AT:
                found.append((-r, _name(old[1]) != _name(new[1]), old, new))
    for _r, _other_name, old, new in sorted(found):
        if old not in out and new not in taken:
            out[old] = new
            taken.add(new)
    return out


def _changed(repo: Path, fork: str, tip: str) -> list:
    """`[(status, test file)]` between the two commits; a renamed file is one deleted and one added."""
    r = WT.git(repo, "diff", "--name-status", "--no-renames", "-z", fork, tip, "--", "*.py")
    if r.returncode != 0:
        raise NotCompared(f"git diff {fork[:12]} {tip[:12]}: {r.stderr.strip()[:200]}")
    cells = r.stdout.split("\0")
    return [(st, f) for st, f in zip(cells[::2], cells[1::2]) if TEST_FILE.search(f)]


def compare(repo: Path, base: str, tip: str) -> list:
    """`[{test, how, file_gone}]`: the tests of the commit the branch left `base` at that `tip` no longer has (`removed`)
    or has with a skip or xfail it did not have (`skipped`). A test that moved to another file, or stands under a new name
    with the same or nearly the same body (`_pairs`), is not removed; its skips are compared as well, and a new one is
    named under the new id. `test` is pytest's own id, `file::Class::name`."""
    r = WT.git(repo, "merge-base", base, tip)
    fork = r.stdout.strip()
    if r.returncode != 0 or not fork:
        raise NotCompared(f"git merge-base {base} {tip}: {r.stderr.strip()[:200] or 'no common ancestor'}")
    sides = {}
    for status, f in _changed(repo, fork, tip):
        pair = []
        for ref, absent in ((fork, "A"), (tip, "D")):
            data = None if status == absent else WT.show(repo, ref, f)
            if data is None and status != absent:
                raise NotCompared(f"{f} at {ref[:12]} could not be read")
            try:
                pair.append(_tests(None if data is None else data.decode("utf-8", "replace")))
            except (SyntaxError, ValueError, RecursionError) as exc:
                raise NotCompared(f"{f} at {ref[:12]} could not be parsed: {exc}") from exc
        sides[f] = (status, *pair)
    became = _pairs([((f, t), text) for f, (_, old, new) in sides.items() for t, (text, _) in old.items() if t not in new],
                    [((f, t), text) for f, (_, old, new) in sides.items() for t, (text, _) in new.items() if t not in old])
    out = []
    for f, (status, old, new) in sides.items():
        for t, (_text, skips) in old.items():
            at, now = (f, t) if t in new else became.get((f, t), (None, None))
            if at is None:
                out.append({"test": f"{WT.spelled(f)}::{t}", "how": REMOVED, "file_gone": status == "D"})
            elif sides[at][2][now][1] - skips:
                out.append({"test": f"{WT.spelled(at)}::{now}", "how": SKIPPED, "file_gone": False})
    return out


def _says(texts: list, name: str) -> bool:
    """Whether a text holds `name` as a whole word: `test_a_twice` does not say `test_a`."""
    return any(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", t) for t in texts)


def unsaid(repo: Path, base: str, tip: str, task_rel: str, result_rel: str) -> list:
    """`[{test, how}]`: what `compare` finds that the task file, an addendum of it or the RESULT, as `tip` holds them, does
    not say. A test is said by its function's name; its file's name is enough only when the branch deletes the whole file
    (SEL-363 ADDENDUM 01: a text names a test file for many other reasons). So this is "not said by name", not "said
    nowhere"."""
    from seldon.core import dispatch as D
    found = compare(repo, base, tip)
    if not found:
        return []
    texts = [data.decode("utf-8", "replace") for rel in (task_rel, *D.addenda_on(repo, tip, task_rel), result_rel)
             if (data := WT.show(repo, tip, rel)) is not None]
    return [{"test": r["test"], "how": r["how"]} for r in found
            if not _says(texts, _name(r["test"]))
            and not (r["file_gone"] and _says(texts, Path(r["test"].split("::")[0]).stem))]


def of_finish(repo: Path, finish: dict, main: str) -> list:
    """`unsaid` for the branch a `dispatch_finished` ends: the commit that landed against the main it was put onto, or a
    branch that did not land against `main`."""
    from seldon.core.stations import finish_landed
    if finish_landed(finish):
        merge = finish.get("merge") or {}
        base, tip = merge.get("merged_onto"), merge.get("commit")
        if not base or not tip:
            raise NotCompared("the merge record has no `merged_onto` or no `commit`")
    else:
        base, tip = main, finish.get("branch")
        if not tip:
            raise NotCompared("this launch has no branch on its finish")
    return unsaid(repo, base, tip, finish["source_file"], finish["result_path"])


def line(rows: list) -> str:
    """The one line the pass's log and the Stop gate give: the count and the first few."""
    shown = ", ".join(f"{r['test']} ({r['how']})" for r in rows[:SHOWN])
    more = f" (+{len(rows) - SHOWN} more)" if len(rows) > SHOWN else ""
    return (f"{len(rows)} test(s) this branch removed or newly skips are not said by name in the task file, an addendum or "
            f"the RESULT (they may be said in other words): {shown}{more}")


def ask(rows: list) -> str:
    """What the Stop gate tells the session, once per launch."""
    return (f"SEL-363 stop gate: {line(rows)}. Nothing is refused for this. If the RESULT is to say so, add a sentence "
            f"with each function's name and what became of it (when a whole test file went, the file's name is enough), "
            f"commit it, and end again. This is asked once; the next Stop does not ask again.")
