"""SEL-314: how long each step of a pass and of a finish took, by name.

A pass that launches held the dispatch lease for a median of 199 s before it claimed its task on 2026-12-25, and no
record said which of its steps took the time (`docs/evidence/diag014/segments_per_day.txt`). A sensor only: nothing here
reads a time back, orders by it, or stops on it (the form of `host_load`, SEL-094).

**How it is used.** The holder of a lease opens a recording over its hold (`open_recording`), giving the function that
writes a finished step; for the dispatcher that is `dispatch.Lease.step`, one row in the lock journal. Code inside names
its steps with `@timed()` (the function's own name) or `with step("rebase")`. With no recording open both do nothing, so a
function that is a step of a pass costs its other callers nothing.

**What a step's seconds mean.** Its own time, without the steps inside it (gprof's "self seconds"), so the rows of one
recording add up to its wall time and a push inside a launch is counted once, as `push`. What no step names goes to the
recording's root (`pass`, `finish`), written when it closes: time without a name shows as that, never as a missing sum.
A `whole` step takes in everything under it: a session's wait is one row, not one per inspection tick.

A row is written when its step ends, so a process killed in the middle of a step leaves every step it finished. A step that
raises is timed too and its row names what it raised. A step under half a millisecond writes no row.
"""
from __future__ import annotations

import functools
import threading
import time
from contextlib import contextmanager
from typing import Callable

#: The steps' clock, and the lease's own hold and wait (`dispatch.Lease`): monotonic, so a clock set back cannot make a
#: step negative. Read through the module (`step_times.clock()`), so a test can put another in its place.
clock = time.monotonic

#: Seconds are written to the millisecond.
DECIMALS = 3


class _Frame:
    __slots__ = ("name", "started", "inside", "whole", "fields")

    def __init__(self, name: str, whole: bool = False, fields: dict | None = None):
        self.name, self.whole, self.fields = name, whole, fields or {}
        self.started, self.inside = clock(), 0.0


class Recording:
    """The steps of one hold. `write(step, seconds, **fields)` is called as each ends. Bound to the thread that opened
    it: a reader thread's work is not a step of the pass that waits for it."""

    def __init__(self, write: Callable, root: str):
        self.write, self.thread = write, threading.get_ident()
        self.stack = [_Frame(root)]

    def _end(self, raised: BaseException | None = None) -> None:
        frame = self.stack.pop()
        took = clock() - frame.started
        if self.stack:
            self.stack[-1].inside += took
        seconds = round(max(took - frame.inside, 0.0), DECIMALS)
        if seconds or raised is not None:
            self.write(frame.name, seconds, **frame.fields,
                       **({"raised": type(raised).__name__} if raised is not None else {}))


_open: list = []


def open_recording(write: Callable, root: str) -> Recording:
    """Record every step from here to `close_recording`. One inside another takes the steps until it closes."""
    rec = Recording(write, root)
    _open.append(rec)
    return rec


def close_recording(rec: Recording) -> None:
    """Write the root's own time and stop recording. Closing one that is already closed does nothing."""
    if rec in _open:
        _open.remove(rec)
        while rec.stack:
            rec._end()


@contextmanager
def step(name: str, *, whole: bool = False, **fields):
    """Time the body as the step `name`; `fields` go on its row. Nothing with no recording open in this thread."""
    rec = _open[-1] if _open else None
    if rec is None or rec.thread != threading.get_ident() or rec.stack[-1].whole:
        yield
        return
    rec.stack.append(_Frame(name, whole, fields))
    try:
        yield
    except BaseException as exc:
        rec._end(exc)
        raise
    else:
        rec._end()


def timed(name: str | None = None, *, whole: bool = False):
    """A function that is a step wherever it is called, by `name` or its own name without the leading underscore."""
    def wrap(fn):
        label = name or fn.__name__.lstrip("_")

        @functools.wraps(fn)
        def inner(*args, **kwargs):
            with step(label, whole=whole):
                return fn(*args, **kwargs)
        return inner
    return wrap
