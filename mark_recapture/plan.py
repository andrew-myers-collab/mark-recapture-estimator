"""Sample-size planner: second-session size C for a target Chapman CI width."""
import math

from .petersen import variance, z_value

TARGETS = (0.25, 0.10, 0.05)


def half_width_ratio(n, m, c, level=0.95):
    """Chapman normal half-width / N with the expected R = M x C / N."""
    r = m * c / n
    return z_value(level) * math.sqrt(max(variance(m, c, r), 0.0)) / n


def sample_size(n, m, target, level=0.95):
    """First C (1..N) whose expected half-width is within target of N."""
    for c in range(1, n + 1):
        if half_width_ratio(n, m, c, level) <= target:
            return c
    return n


def plan(n, m, level=0.95):
    return [(t, sample_size(n, m, t, level)) for t in TARGETS]
