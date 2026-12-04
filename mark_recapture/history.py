"""Turn per-animal capture histories into the counts form."""
from collections import namedtuple

from .checks import Finding
from .io import Session

Animal = namedtuple("Animal", "id history removed")


def parse(records):
    """Validate raw records. Return (animals, findings)."""
    animals, findings, seen, length = [], [], set(), None
    for aid, hist, rem in records:
        if aid in seen:
            findings.append(Finding("MRC007", "error", f"duplicate animal_id {aid}"))
            continue
        seen.add(aid)
        if not hist or set(hist) - {"0", "1"}:
            findings.append(Finding("MRC006", "error",
                                    f"{aid}: history {hist!r} has a character other than 0/1"))
            continue
        if length is None:
            length = len(hist)
        elif len(hist) != length:
            findings.append(Finding("MRC006", "error",
                                    f"{aid}: history length {len(hist)} differs from {length}"))
            continue
        removed = None
        if rem:
            if not rem.isdigit() or not 1 <= int(rem) <= len(hist):
                findings.append(Finding("MRC006", "error",
                                        f"{aid}: removed {rem!r} is not a session 1..{len(hist)}"))
                continue
            removed = int(rem)
            if "1" in hist[removed:]:
                findings.append(Finding("MRC008", "error",
                                        f"{aid}: seen after removal in session {removed}"))
        animals.append(Animal(aid, hist, removed))
    return animals, findings


def session_names(animals):
    n = len(animals[0].history) if animals else 0
    return [f"S{t + 1}" for t in range(n)]


def to_counts(animals, start=0, stop=None):
    """Counts rows for sessions start..stop-1 (0-based). Marks seen before start are ignored."""
    n = len(animals[0].history) if animals else 0
    stop = n if stop is None else stop
    rows = []
    for t in range(start, stop):
        caught = recaptured = removed_now = 0
        for a in animals:
            if a.removed is not None and t + 1 > a.removed:
                continue  # gone before this session
            if a.history[t] == "1":
                caught += 1
                if "1" in a.history[start:t]:
                    recaptured += 1
                if a.removed == t + 1:
                    removed_now += 1
        rows.append(Session(f"S{t + 1}", caught, recaptured, caught - removed_now))
    return rows
