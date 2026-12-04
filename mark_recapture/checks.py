"""Data checks. Each finding has a code, a severity, and a message."""
from collections import namedtuple

from .schnabel import marked_at_large


class Finding(namedtuple("Finding", "code severity message")):
    __slots__ = ()

    def __str__(self):
        return f"{self.code} {self.severity}: {self.message}"


def has_error(findings):
    return any(f.severity == "error" for f in findings)


def check_rows(rows, min_sessions=2):
    """MRC001, MRC003, MRC009 on a list of Session rows."""
    out = []
    if len(rows) < min_sessions:
        out.append(Finding("MRC003", "error",
                           f"{len(rows)} session(s); at least {min_sessions} needed"))
    for row, m in zip(rows, marked_at_large(rows)):
        if row.recaptured > row.caught:
            out.append(Finding("MRC001", "error",
                               f"{row.session}: recaptured {row.recaptured} > caught {row.caught}"))
        elif row.recaptured > m:
            out.append(Finding("MRC001", "error",
                               f"{row.session}: recaptured {row.recaptured} > marked at large {m:g}"))
        if row.released > row.caught:
            out.append(Finding("MRC009", "warning",
                               f"{row.session}: released_marked {row.released} > caught {row.caught}"))
    return out


def check_recaptures(r):
    """MRC004 and MRC005 on the recapture count used for an estimate."""
    if r == 0:
        return [Finding("MRC004", "warning",
                        "R = 0; the estimate and the upper limit are not defined (n/a)")]
    if r < 7:
        return [Finding("MRC005", "warning",
                        f"R = {r:g} < 7; Chapman bias is not negligible")]
    return []


def trend(rows):
    """Per-session Lincoln-Petersen estimates M_t x C_t / R_t (R_t > 0 only)."""
    return [(row.session, m * row.caught / row.recaptured)
            for row, m in zip(rows, marked_at_large(rows))
            if row.recaptured > 0 and m > 0]


def check_trend(rows):
    """MRC010: per-session estimates move by more than 50% (a hint, not a test)."""
    est = trend(rows)
    if len(est) >= 2 and est[0][1] > 0 and abs(est[-1][1] - est[0][1]) / est[0][1] > 0.5:
        text = ", ".join(f"{s} {v:.1f}" for s, v in est)
        return [Finding("MRC010", "info",
                        f"per-session estimates trend by more than 50% (closure doubt): {text}")]
    return []
