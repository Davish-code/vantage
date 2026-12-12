"""Queue model for charging stations (Erlang C, M/M/c).

Plain-language: cars arrive at random, each one takes a plug for a while.
If all plugs are busy, the next car waits. Erlang C gives the chance of
waiting and the average wait for c plugs and an offered load of a Erlangs
(a = arrivals per hour x hours per session).
"""
import math


def erlang_c(c, a):
    """Probability that an arriving EV has to wait (c plugs, a Erlangs)."""
    if c <= 0:
        return 1.0
    if a <= 0:
        return 0.0
    if a >= c:
        return 1.0
    b = 1.0
    for k in range(1, int(c) + 1):          # Erlang B by stable recursion
        b = a * b / (k + a * b)
    return b / (1.0 - (a / c) * (1.0 - b))


def mean_wait_min(c, a, session_min, cs2=1.0):
    """Average wait in minutes. Infinite if the station is overloaded (a >= c).
    cs2 = squared variability of charging time. cs2 = 1 is plain M/M/c; the Allen-Cunneen correction multiplies the wait by (1 + cs2) / 2."""
    if a >= c:
        return math.inf
    return erlang_c(c, a) * session_min / (c - a) * (1.0 + cs2) / 2.0


def station_ok(c, a, session_min, max_wait_min, cs2=1.0):
    """A station is 'adequate' if it is not overloaded and the average wait is short."""
    return a < c and mean_wait_min(c, a, session_min, cs2) <= max_wait_min
