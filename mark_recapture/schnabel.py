"""Schnabel multi-session estimate with the "+1" correction."""
import math

from . import poisson
from .petersen import resolve_method, z_value


def marked_at_large(rows):
    """M_t: marked animals at large before session t. M_1 = 0."""
    out, m = [], 0
    for row in rows:
        out.append(m)
        m = m + row.released - row.recaptured
    return out


def table(rows):
    """Per-session table: (session, C_t, R_t, M_t, C_t x M_t)."""
    return [(r.session, r.caught, r.recaptured, m, r.caught * m)
            for r, m in zip(rows, marked_at_large(rows))]


def estimate(rows, method="auto", level=0.95):
    tab = table(rows)
    s = sum(t[4] for t in tab)
    r = sum(t[2] for t in tab)
    method = resolve_method(method, r)
    mka = sum(row.caught - row.recaptured for row in rows)
    n_s = s / (r + 1)
    if method == "poisson":
        lo_r, hi_r = poisson.limits(r, level)
        low, high = s / (hi_r + 1), s / (lo_r + 1)
    else:
        z = z_value(level)
        r_lo, r_hi = r - z * math.sqrt(r), r + z * math.sqrt(r)
        low = s / (r_hi + 1)
        high = s / (r_lo + 1) if r_lo + 1 > 0 else None
    clamped = low < mka
    if clamped:
        low = mka
    return {"sessions": tab, "s": s, "r": r, "level": level, "ci_method": method,
            "schnabel": n_s, "raw": None if r == 0 else s / r, "ci_low": low,
            "ci_high": high, "mka": mka, "clamped": clamped}
