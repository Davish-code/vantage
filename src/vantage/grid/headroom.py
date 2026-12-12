"""SYNTHETIC transformer headroom per candidate site (Round 1 'Gates and synthetic protocol').

Plain-language: we do not have the real spare capacity of each local transformer (the DISCOMs do not publish it), so each
candidate site gets a random headroom from a truncated normal (mean 150 kW, sd 50 kW, never below 20 kW). The draw is fixed by a
seed, so every run gives the same numbers. A stress case multiplies all headrooms by 0.5. Results that depend on it are
labelled SYNTHETIC in the app (is_synthetic, generator, seed, assumption_id)."""
import numpy as np
from vantage.params import HEADROOM

META = dict(is_synthetic=True, generator="truncated_normal", assumption_id="A-GRID-1")


def sample_headroom_kw(n, mu=HEADROOM["mu"], sigma=HEADROOM["sigma"], minimum=HEADROOM["minimum"], seed=HEADROOM["seed"], stress=1.0):
    """n headroom values in kW. Draws below `minimum` are re-drawn (truncation, not clipping), then x stress."""
    rng = np.random.default_rng(seed); out = rng.normal(mu, sigma, n)
    for _ in range(100):
        bad = out < minimum
        if not bad.any(): break
        out[bad] = rng.normal(mu, sigma, int(bad.sum()))
    out = np.maximum(out, minimum)
    return out * stress


def meta(seed=HEADROOM["seed"], stress=1.0):
    return dict(META, seed=seed, stress=stress, mu=HEADROOM["mu"], sigma=HEADROOM["sigma"], minimum=HEADROOM["minimum"])
