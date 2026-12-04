"""Read the two CSV input forms. Return rows plus findings."""
import csv
from collections import namedtuple

from .checks import Finding

Session = namedtuple("Session", "session caught recaptured released")
COUNT_COLUMNS = ("session", "caught", "recaptured")
HISTORY_COLUMNS = ("animal_id", "history", "removed")


def _open(path):
    return open(path, newline="", encoding="utf-8-sig")


def _missing(fieldnames, required):
    cols = [c.strip() for c in (fieldnames or [])]
    return [c for c in required if c not in cols]


def _count(text):
    """Parse a non-negative integer. Return None when the text is not one."""
    try:
        value = int(text.strip())
    except (ValueError, AttributeError):
        return None
    return value if value >= 0 else None


def read_counts(path):
    """Read a counts CSV. Return (rows, findings); rows is empty after an error."""
    with _open(path) as f:
        reader = csv.DictReader(f)
        missing = _missing(reader.fieldnames, COUNT_COLUMNS)
        if missing:
            return [], [Finding("MRC002", "error", "missing column: " + ", ".join(missing))]
        rows, findings = [], []
        for line, rec in enumerate(reader, start=2):
            rec = {(k or "").strip(): v for k, v in rec.items()}
            name = (rec["session"] or "").strip() or f"line {line}"
            vals, bad = {}, False
            for col in ("caught", "recaptured", "released_marked"):
                text = rec.get(col)
                if col == "released_marked" and (text is None or not text.strip()):
                    vals[col] = None  # default: released = caught
                    continue
                n = _count(text or "")
                if n is None:
                    bad = True
                    findings.append(Finding(
                        "MRC002", "error",
                        f"{name}: {col} = {text!r} is not a non-negative integer"))
                vals[col] = n
            if not bad:
                rel = vals["released_marked"]
                rows.append(Session(name, vals["caught"], vals["recaptured"],
                                    vals["caught"] if rel is None else rel))
        return ([] if findings else rows), findings


def read_history(path):
    """Read a history CSV. Return (records, findings); a record is (id, history, removed)."""
    with _open(path) as f:
        reader = csv.DictReader(f)
        missing = _missing(reader.fieldnames, HISTORY_COLUMNS)
        if missing:
            return [], [Finding("MRC002", "error", "missing column: " + ", ".join(missing))]
        recs = []
        for rec in reader:
            rec = {(k or "").strip(): (v or "").strip() for k, v in rec.items()}
            recs.append((rec["animal_id"], rec["history"], rec["removed"]))
        return recs, []


def sniff(path):
    """Return 'history' or 'counts' from the header line."""
    with _open(path) as f:
        head = f.readline()
    return "history" if "animal_id" in head else "counts"
