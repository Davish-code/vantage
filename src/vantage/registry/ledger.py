"""kW ledger: how much charging POWER the registry knows about, and how much it has to guess.

Plain-language: counting plugs is not enough, because a 3.3 kW plug and a 60 kW plug are very different. For every class we say
how many stations have a known power, the installed kW we can add up from known values, and the kW we fill in with a typical
value (an ASSUMPTION, shown separately so nobody mistakes it for data)."""
TYPICAL_KW = {"ac_slow": 7.4, "dc_fast": 30.0}      # ASSUMED typical plug power when the source has none (assumption ids L-KW-AC, L-KW-DC)

def kw_ledger(stations):
    out = {}
    for cls in ("ac_slow", "dc_fast", "swap", "unknown"):
        rows = [r for r in stations if r["cls"] == cls]
        pts = sum(float(r["points"] or 1) for r in rows)
        known = [r for r in rows if r.get("power_kw_max") not in ("", None)]
        known_kw = sum(float(r["points"] or 1) * float(r["power_kw_max"]) for r in known)
        if cls == "unknown":     # type unknown: weight typical kW by the registry's own car/light shares (soft class)
            est = sum(float(r["points"] or 1) * (float(r.get("share_car") or 0.5) * TYPICAL_KW["dc_fast"] + float(r.get("share_light") or 0.5) * TYPICAL_KW["ac_slow"])
                      for r in rows if r not in known)
        else:
            est = sum(float(r["points"] or 1) for r in rows if r not in known) * TYPICAL_KW.get(cls, 0.0)
        out[cls] = dict(stations=len(rows), points=round(pts), stations_with_known_kw=len(known),
                        pct_stations_with_known_kw=round(100 * len(known) / max(len(rows), 1), 1),
                        installed_kw_from_data=round(known_kw), installed_kw_assumed=round(est), installed_kw_total=round(known_kw + est),
                        pct_kw_from_data=round(100 * known_kw / max(known_kw + est, 1e-9), 1) if (known_kw + est) else None)
    out["all"] = dict(stations=sum(v["stations"] for v in out.values()), points=sum(v["points"] for v in out.values()),
                      installed_kw_from_data=sum(v["installed_kw_from_data"] for v in out.values()),
                      installed_kw_assumed=sum(v["installed_kw_assumed"] for v in out.values()))
    out["assumptions"] = {"typical_kw_when_unknown": TYPICAL_KW, "swap_gets_no_kW": "battery swap is not a plug-power quantity", "unknown_class": "typical kW weighted by the registry share_car / share_light (soft class), always counted as ASSUMED",
                          "points_x_max_kw": "known kW = points x the station's highest listed plug power (upper-ish estimate)"}
    return out
