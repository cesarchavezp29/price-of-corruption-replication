# -*- coding: utf-8 -*-
r"""Wide-window matched panels for the pre-trend diagnostics.

Same canonical matcher as build_matched_caliper_grid.py, geography, award year, log reference value and a
terrain penalty, with no pre-treatment outcome in the score. The only change is the event window, which runs
from k = -8 to k = +4 instead of -4 to +4, so the matched event study can be read further back.

Also emits, per matched pair, the pre-treatment level and slope of each household outcome on both arms, which
is what the balance table needs.

Outputs: stacked_matched_wide_g0.csv, stacked_matched_wide_g4.csv, matched_pre_balance.csv
"""
import sys, os
import pandas as pd, numpy as np, geopandas as gpd
from shapely.geometry import LineString, Point
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

B   = r"D:\Investigacion\LavaJato\data\processed\lavajato"
STA = r"D:\Investigacion\LavaJato\data\processed\stata"
GIS = r"D:\Investigacion\LavaJato\data\raw\gis"
M = 32718
BAND = 10000.0
WIN = (-8, 4)
ZONE_PENALTY = 1.5
RULES = {"g0": (400_000.0, 5, 99.0), "g4": (200_000.0, 4, 0.80)}

dist = gpd.read_file(os.path.join(GIS, "distritos_inei.shp")).to_crs(epsg=M)
dist["cent"] = dist.geometry.centroid
dist["ubigeo"] = pd.to_numeric(dist.UBIGEO, errors="coerce").astype("Int64")
cent, ubg = dist.cent.values, dist.ubigeo.values

ab = pd.read_csv(os.path.join(B, "anexo2_geocoded_ab.csv"))
zone = pd.read_csv(os.path.join(B, "anexo2_road_processes.csv"))[["proc", "sierra", "selva"]]
ab = ab.merge(zone, on="proc", how="left")

def mkgeom(r):
    if pd.notna(r.x2) and pd.notna(r.y2) and (r.x2, r.y2) != (r.x1, r.y1):
        return LineString([(r.x1, r.y1), (r.x2, r.y2)])
    return Point(r.x1, r.y1)

ab["geom"] = ab.apply(mkgeom, axis=1)
ab["rx"] = ab.geom.apply(lambda g: g.centroid.x)
ab["ry"] = ab.geom.apply(lambda g: g.centroid.y)
ab["lvr"] = np.log(pd.to_numeric(ab.vr, errors="coerce").clip(lower=1))
ab["yr"] = ab.yr.astype(int)
ab["zone"] = ab.sierra.fillna(0).astype(int) * 2 + ab.selva.fillna(0).astype(int)
COL = ab[ab.tipo == "Coludido"].reset_index(drop=True)
CMP = ab[ab.tipo == "Competitivo"].reset_index(drop=True)

def near(geom):
    d = np.array([cent[i].distance(geom) for i in range(len(cent))])
    return set(int(u) for u in ubg[d <= BAND].tolist() if pd.notna(u))

COL["nbset"] = COL.geom.apply(near)
CMP["nbset"] = CMP.geom.apply(near)

hh = pd.read_csv(os.path.join(STA, "household_anexo2_panel.csv"),
                 usecols=["ubigeo", "year", "l_ing", "l_gas", "pov_rate"])

sd_yr  = (COL.yr.std() + CMP.yr.std()) / 2 or 1.0
sd_lvr = pd.concat([COL.lvr, CMP.lvr]).std() or 1.0
sd_geo = 150_000.0

bal_rows = []
for tag, (geo_cal, yr_cal, lvr_cal) in RULES.items():
    rows, bal = [], []
    for _, c in COL.iterrows():
        g = np.hypot(CMP.rx - c.rx, CMP.ry - c.ry)
        yrgap = (CMP.yr - c.yr).abs()
        lvrgap = (CMP.lvr - c.lvr).abs()
        cal = (g <= geo_cal) & (yrgap <= yr_cal) & (lvrgap <= lvr_cal)
        if not cal.any():
            continue
        score = (g / sd_geo) + (yrgap / sd_yr) + (lvrgap / sd_lvr) + ZONE_PENALTY * (CMP.zone != c.zone)
        k = score.where(cal, np.inf).idxmin()
        rows.append((c.name, k, int(c.yr)))
        bal.append(dict(pair=len(rows) - 1, col_proc=c.proc, cmp_proc=CMP.loc[k, "proc"]))
    bdf = pd.DataFrame(bal)

    mem = []
    for pid, (ci, ki, ey) in enumerate(rows):
        t, k2 = COL.loc[ci, "nbset"], CMP.loc[ki, "nbset"]
        both = t & k2
        for ub in (t - both):
            mem.append((pid, ub, 1, ey))
        for ub in (k2 - both):
            mem.append((pid, ub, 0, ey))
    mem = pd.DataFrame(mem, columns=["pair", "ubigeo", "near_colluded", "event_year"]).dropna()
    mem["ubigeo"] = mem.ubigeo.astype(int)
    nt = mem[mem.near_colluded == 1].groupby("pair").ubigeo.nunique()
    nc = mem[mem.near_colluded == 0].groupby("pair").ubigeo.nunique()
    mem = mem[mem.pair.isin(nt.index.intersection(nc.index))]

    st = mem.merge(hh, on="ubigeo", how="inner")
    st["evt"] = st.year - st.event_year
    st = st[(st.evt >= WIN[0]) & (st.evt <= WIN[1])]
    st["post"] = (st.evt >= 2).astype(int)
    st["treat_post"] = st.near_colluded * st.post
    st["dp"] = st.pair.astype(str) + "_" + st.ubigeo.astype(str)
    st["py"] = st.pair.astype(str) + "_" + st.year.astype(str)
    st = st.merge(bdf[["pair", "cmp_proc"]], on="pair", how="left")
    st.to_csv(os.path.join(STA, f"stacked_matched_wide_{tag}.csv"), index=False, encoding="utf-8")
    print(f"{tag}: pairs {st.pair.nunique()}  roads {st.cmp_proc.nunique()}  rows {len(st)}  "
          f"evt {st.evt.min()} to {st.evt.max()}")

    # pre-treatment balance: level and slope on each arm, per outcome
    pre = st[st.evt < 0]
    for out in ["l_ing", "l_gas", "pov_rate"]:
        for arm, lab in [(1, "colluded"), (0, "competitive")]:
            d = pre[pre.near_colluded == arm]
            lvl = d[out].mean()
            slp = np.nan
            if d[out].notna().sum() > 2 and d.evt.nunique() > 1:
                x = d.evt.values.astype(float); y = d[out].values.astype(float)
                m = ~np.isnan(y)
                if m.sum() > 2: slp = np.polyfit(x[m], y[m], 1)[0]
            bal_rows.append(dict(rule=tag, outcome=out, arm=lab, pre_level=lvl, pre_slope=slp,
                                 n=int(d[out].notna().sum())))

pd.DataFrame(bal_rows).to_csv(os.path.join(B, "matched_pre_balance.csv"), index=False, encoding="utf-8")
print("\nwrote wide panels and matched_pre_balance.csv")
print(pd.DataFrame(bal_rows).round(4).to_string(index=False))
