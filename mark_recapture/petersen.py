"""Lincoln-Petersen and Chapman estimates for two sessions."""
import math
from statistics import NormalDist

from . import poisson


def z_value(level):
    """Normal quantile from inv_cdf, rounded to 3 places (1.960, 1.645, 2.576).

    The table value makes the Schnabel reference limit 453.45 print as 453.5.
    """
    return round(NormalDist().inv_cdf(1 - (1 - level) / 2), 3)


def resolve_method(method, r):
    """`auto` picks Poisson below R = 50 and normal from R = 50."""
    if method == "auto":
        return "poisson" if r < 50 else "normal"
    return method


def lincoln_petersen(m, c, r):
    return None if r == 0 else m * c / r


def chapman(m, c, r):
    return (m + 1) * (c + 1) / (r + 1) - 1


def variance(m, c, r):
    """Seber variance of the Chapman estimate."""
    return (m + 1) * (c + 1) * (m - r) * (c - r) / ((r + 1) ** 2 * (r + 2))


def estimate(m, c, r, method="auto", level=0.95):
    """Return a dict with every printed quantity. Values are None when n/a."""
    method = resolve_method(method, r)
    mka = m + c - r
    out = {"m": m, "c": c, "r": r, "level": level, "ci_method": method, "mka": mka,
           "lincoln_petersen": lincoln_petersen(m, c, r), "chapman": None,
           "variance": None, "se": None, "ci_low": None, "ci_high": None,
           "clamped": False}
    if r == 0:
        return out
    n_c = chapman(m, c, r)
    var = variance(m, c, r)
    se = math.sqrt(max(var, 0.0))
    if method == "poisson":
        lo_r, hi_r = poisson.limits(r, level)
        low = (m + 1) * (c + 1) / (hi_r + 1) - 1
        high = (m + 1) * (c + 1) / (lo_r + 1) - 1
    else:
        z = z_value(level)
        low, high = n_c - z * se, n_c + z * se
    if low < mka:  # cannot be fewer than the distinct marked animals seen
        low, out["clamped"] = mka, True
    out.update(chapman=n_c, variance=var, se=se, ci_low=low, ci_high=high)
    return out
