"""SEL-183: summarise a cProfile of one pytest run: cumulative time of named entry points (inclusive), and the
in-process time not spent waiting on a child process."""
import pstats
import sys

p = pstats.Stats(sys.argv[1])
st = p.stats  # (file, line, func) -> (cc, nc, tt, ct, callers)
total = max(v[3] for v in st.values())


def cum(pred):
    """Max cumulative over matching functions (inclusive; nested matches are not summed)."""
    vals = [(k, v[3], v[1]) for k, v in st.items() if pred(k)]
    return vals


def show(label, pred, top=3):
    vals = sorted(cum(pred), key=lambda x: -x[1])[:top]
    for k, ct, nc in vals:
        print(f"  {label}: {ct:7.2f} s  calls={nc:5d}  {k[2]} ({k[0].split('/')[-1]}:{k[1]})")


print(f"profile total (max cumulative) {total:.2f} s")
# Time blocked on children: Popen.wait/communicate and select/poll waits.
waits = [(k, v) for k, v in st.items() if k[2] in ("_wait", "communicate", "_communicate", "wait")
         and "subprocess" in k[0]]
print("waiting on children (subprocess.py, tottime of _wait/_communicate etc.):")
for k, v in sorted(waits, key=lambda kv: -kv[1][3])[:4]:
    print(f"  {v[3]:7.2f} s cum  calls={v[1]}  {k[2]}")
sel = sum(v[2] for k, v in st.items() if k[2] in ("<method 'select' of 'select.poll' objects>",
                                                  "<built-in method select.select>",
                                                  "<method 'poll' of 'select.poll' objects>"))
wpid = sum(v[2] for k, v in st.items() if "waitpid" in k[2])
rd = sum(v[2] for k, v in st.items() if k[2] in ("<built-in method posix.read>",))
fork = sum(v[2] for k, v in st.items() if "fork_exec" in k[2])
sleep = sum(v[2] for k, v in st.items() if "time.sleep" in k[2])
sock = sum(v[2] for k, v in st.items() if "recv_into" in k[2] or "sendall" in k[2] or "'recv'" in k[2])
print(f"tottime: select/poll {sel:.2f}  waitpid {wpid:.2f}  posix.read {rd:.2f}  fork_exec {fork:.2f}  "
      f"time.sleep {sleep:.2f}  socket (Neo4j bolt) {sock:.2f}")
print("entry points (inclusive):")
for name in ("make_project", "project", "install", "install_commit_gate", "clean_test_db", "create_artifact",
             "_register", "dispatch_once", "_pass", "_controls_gate", "try_limits", "_launch_inplace",
             "_run", "_reconcile", "evaluate_queue", "evaluate", "static_checks", "parse_network",
             "load_dispatch_config", "append_events", "read_events", "tree_state", "is_tracked", "worktree_state",
             "disk_state", "finish_session", "_merge", "plan_launches", "advance_stuck", "_stuck"):
    show(name, lambda k, n=name: k[2] == n, top=1)
