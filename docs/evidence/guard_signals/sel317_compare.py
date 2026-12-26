"""Old guard against new on random lines built from the tests' own commands: nothing refused before may go through now.

    git show a03b8415:seldon/core/controls.py > "$TMPDIR/old_controls.py"
    PYTHONPATH=. python docs/evidence/guard_signals/sel317_compare.py "$TMPDIR/old_controls.py" <seed>

Runs none of them.
"""
import importlib.util, os, random, sys, time
from seldon.core import controls as N
from tests import test_a_session_stops_only_what_it_started as A, test_sel317_the_signal_guard_reads_a_changed_scratch_variable as B
spec = importlib.util.spec_from_file_location("seldon.core.old_controls", sys.argv[1]); O = importlib.util.module_from_spec(spec); spec.loader.exec_module(O)
from seldon.core.dispatch import scratch_home
os.environ["TMPDIR"] = str(scratch_home() / "x-1"); own = N._own_places("/r/.claude/worktrees/t")
rng = random.Random(int(sys.argv[2])); whole = [*A.REFUSED.values(), *A.GOES_THROUGH.values(), *B.RESET.values(), *B.SPELLINGS.values(), *B.GOES_THROUGH.values()]
words = sorted({w for c in whole for w in c.split(" ")}); n = admitted = wider = 0; end = time.time() + 45; slow = 0
while time.time() < end:
    k = rng.random()
    if k < .5: line = rng.choice([" ; ", " | ", " && ", "\n", " || "]).join(rng.choices(whole, k=rng.randint(1, 3)))
    elif k < .8:
        w = rng.choice(whole).split(" ")
        for _ in range(rng.randint(1, 3)): w.insert(rng.randrange(len(w) + 1), rng.choice(words))
        line = " ".join(w)
    else: line = " ".join(rng.choices(words, k=rng.randint(2, 9)))
    n += 1; t = time.perf_counter(); new = N._signal_reach(line, own)[0]; slow = max(slow, time.perf_counter() - t); old = O._signal_reach(line, own)[0]
    wider += bool(new and not old)
    if old and not new:
        admitted += 1
        if admitted < 12: print(repr(line), "|", old)
print(f"seed {sys.argv[2]}: {n} lines, refused before and through now {admitted}, newly refused {wider}, slowest {slow*1000:.0f} ms")
