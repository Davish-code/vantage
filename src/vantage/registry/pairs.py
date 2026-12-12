"""Candidate record pairs for hand-labelling, and the matcher's decision on them.

Plain-language: the registry merges two charger records into one station when they are closer than 50 m. To measure how often that
is right we ask people to look at pairs of records on a map and say 'same station' or 'different'. We pick pairs of nearby records
(0-300 m) in distance bands so that the hard cases (50-150 m) are well covered, and remember how many pairs each band really has,
so results can be weighted back to the true mix."""
import random
from collections import defaultdict
from vantage.registry.resolve import haversine_m
from vantage.registry.resolve import DIST_M

BANDS = [("0-50 m", 0, 50), ("50-100 m", 50, 100), ("100-150 m", 100, 150), ("150-300 m", 150, 300)]

def band_of(d):
    for name, lo, hi in BANDS:
        if lo <= d < hi: return name
    return None

def candidate_pairs(rows, max_m=300.0):
    cell = 0.004; b = defaultdict(list)
    for i, r in enumerate(rows): b[(int(r["lat"] / cell), int(r["lon"] / cell))].append(i)
    out = []
    for (x, y), idx in b.items():
        near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in b.get((x + dx, y + dy), [])]
        for i in idx:
            for j in near:
                if j > i:
                    d = haversine_m(rows[i]["lat"], rows[i]["lon"], rows[j]["lat"], rows[j]["lon"])
                    if d < max_m: out.append((i, j, d))
    return sorted(out, key=lambda t: (t[0], t[1]))

def stratified_sample(pairs, total=200, seed=11):
    """Take all pairs of the thin bands first, then fill from the thick bands in proportion to a floor of 25% each."""
    rng = random.Random(seed); by = defaultdict(list)
    for p in pairs: by[band_of(p[2])].append(p)
    for v in by.values(): rng.shuffle(v)
    take = {n: 0 for n, _, _ in BANDS}; names = [n for n, _, _ in BANDS]
    # round-robin so every band gets a fair share; small bands are taken whole
    while sum(take.values()) < total and any(take[n] < len(by[n]) for n in names):
        for n in names:
            if sum(take.values()) >= total: break
            if take[n] < len(by[n]): take[n] += 1
    chosen = []
    for n in names:
        for p in by[n][:take[n]]: chosen.append((p, n, len(by[n]) / max(take[n], 1)))
    rng.shuffle(chosen)
    return chosen          # [((i, j, d), band, weight)]

def matcher_says_same(d, dist_m=DIST_M):
    return d < dist_m
