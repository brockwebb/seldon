"""SEL-094: the machine's load, read where a gate, a check or a session starts and ends.

SEL-079 measured one test at 38 s median on a quiet store and 74 s on a loaded one; factory DN-013 (section 4.1)
calls load an assignable cause (Shewhart) and asks that it be on the record before any limit is split by it. The
reading is the kernel's one-minute load average (`os.getloadavg()[0]`, `load1`) and the host's CPU count, recorded
side by side so a reader can normalise (load per CPU). Read only, at no cost; nothing here judges it.
"""
from __future__ import annotations

import os


def load1() -> float | None:
    """The one-minute load average, or None where the platform cannot say (`os.getloadavg` raises OSError)."""
    try:
        return round(os.getloadavg()[0], 2)
    except (OSError, AttributeError):
        return None


def cpu_count() -> int | None:
    return os.cpu_count()


def start() -> dict:
    """The fields a record carries at its start: `load1_start` and `cpu_count`."""
    return {"load1_start": load1(), "cpu_count": cpu_count()}


def end(started: dict | None = None) -> dict:
    """`started` (from `start()`, or None when the start was not read) with `load1_end` now."""
    out = dict(started) if started else {"load1_start": None, "cpu_count": cpu_count()}
    out["load1_end"] = load1()
    return out
