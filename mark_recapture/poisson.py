"""Exact Poisson confidence limits on a count, by bisection (stdlib only)."""
import math

TOL = 1e-9


def _log_cdf(r, lam):
    """log P(X <= r) for X ~ Poisson(lam). Sum the terms in log space."""
    if r < 0:
        return -math.inf
    if lam <= 0:
        return 0.0
    ln = math.log(lam)
    terms = [-lam + k * ln - math.lgamma(k + 1) for k in range(r + 1)]
    top = max(terms)
    return top + math.log(sum(math.exp(t - top) for t in terms))


def cdf(r, lam):
    """P(X <= r)."""
    return math.exp(_log_cdf(r, lam))


def _bisect(f, lo, hi, increasing):
    """Find lam in [lo, hi] where f(lam) crosses 0. Stop at width TOL."""
    for _ in range(200):
        if hi - lo <= TOL:
            break
        mid = (lo + hi) / 2
        if (f(mid) < 0) == increasing:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def limits(r, level=0.95):
    """Return (lower, upper) exact limits on the Poisson mean given count r."""
    if r < 0 or int(r) != r:
        raise ValueError("count must be a non-negative integer")
    if not 0 < level < 1:
        raise ValueError("level must be between 0 and 1")
    r = int(r)
    half = (1 - level) / 2
    top = r + 10 * math.sqrt(r) + 20
    while cdf(r, top) > half:  # widen the bracket until it holds the root
        top *= 2
    # upper: P(X <= r) falls as lam grows; solve P(X <= r) = a/2
    upper = _bisect(lambda lam: cdf(r, lam) - half, 0.0, top, increasing=False)
    if r == 0:
        return 0.0, upper
    # lower: P(X >= r) = 1 - P(X <= r-1) rises with lam; solve = a/2
    lower = _bisect(lambda lam: (1 - cdf(r - 1, lam)) - half, 0.0, top, increasing=True)
    return lower, upper
