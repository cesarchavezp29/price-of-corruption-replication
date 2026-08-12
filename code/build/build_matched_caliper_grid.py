# -*- coding: utf-8 -*-
r"""Caliper grid for the matched road-package design (referee: guard against specification search).

The paper reports a baseline match and one tighter match. Because the tighter rule was chosen after
checking which calipers still leave an estimable sample, we show the whole monotone ladder from loose to
tight rather than two hand-picked points. Nothing else changes across rungs: same 10 km band, same -4..+4
window, same two-year post lag, same estimator, same score. Only the admissible comparison set moves.

Emits one stacked panel per rung plus a summary of pairs, anchors and match quality.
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
WIN = (-4, 4)
ZONE_PENALTY = 1.5

# monotone loose -> tight ladder. rung 0 is the paper's baseline, rung 4 is the reported tighter rule.
GRID = [
    ("g0", 400_000.0, 5, 99.0),
    ("g1", 300_000.0, 5, 1.20),
    ("g2", 250_000.0, 5, 1.00),
    ("g3", 250_000.0, 4, 0.80),
    ("g4", 200_000.0, 4, 0.80),
    ("g5", 150_000.0, 4, 0.80),
]

dist = gpd.read_file(os.path.join(GIS, "distritos_inei.shp")).to_crs(epsg=M)
dist["cent"] = dist.geometry.centroid
dist["ubigeo"] = pd.to_numeric(dist.UBIGEO, errors="coerce").astype("Int64")
cent = dist.cent.values
ubg = dist.ubigeo.values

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
print("pool | coludido", len(COL), "competitivo", len(CMP))

def near(geom):
    d = np.array([cent[i].distance(geom) for i in range(len(cent))])
    return set(int(u) for u in ubg[d <= BAND].tolist() if pd.notna(u))

# precompute once, reused by every rung
COL["nbset"] = COL.geom.apply(near)
CMP["nbset"] = CMP.geom.apply(near)

hh = pd.read_csv(os.path.join(STA, "household_anexo2_panel.csv"),
                 usecols=["ubigeo", "year", "l_ing", "l_gas", "pov_rate"])

def pre_income(nb, yr):
    if not nb:
        return np.nan
    s = hh[(hh.ubigeo.isin(nb)) & (hh.year < yr)]["l_ing"]
    return float(s.mean()) if len(s) else np.nan

COL["pre_ing"] = [pre_income(nb, y) for nb, y in zip(COL.nbset, COL.yr)]
CMP["pre_ing"] = [pre_income(nb, y) for nb, y in zip(CMP.nbset, CMP.yr)]

sd_yr  = (COL.yr.std() + CMP.yr.std()) / 2 or 1.0
sd_lvr = pd.concat([COL.lvr, CMP.lvr]).std() or 1.0
sd_pre = pd.concat([COL.pre_ing, CMP.pre_ing]).std() or 1.0
sd_geo = 150_000.0

summary = []
for tag, geo_cal, yr_cal, lvr_cal in GRID:
    rows, bal = [], []
    for _, c in COL.iterrows():
        g = np.hypot(CMP.rx - c.rx, CMP.ry - c.ry)
        yrgap = (CMP.yr - c.yr).abs()
        lvrgap = (CMP.lvr - c.lvr).abs()
        cal = (g <= geo_cal) & (yrgap <= yr_cal) & (lvrgap <= lvr_cal)
        if not cal.any():
            continue
        pregap = (CMP.pre_ing - c.pre_ing).abs()
        pregap = pregap.fillna(pregap.max() if pregap.notna().any() else 0.0)
        score = (g / sd_geo) + (yrgap / sd_yr) + (lvrgap / sd_lvr) \
                + ZONE_PENALTY * (CMP.zone != c.zone)
        score = score.where(cal, np.inf)
        k = score.idxmin()
        rows.append((c.name, k, int(c.yr)))
        bal.append(dict(pair=len(rows) - 1, col_proc=c.proc, cmp_proc=CMP.loc[k, "proc"],
                        geo_km=round(float(g[k]) / 1000, 1),
                        lvr_gap=round(float(lvrgap[k]), 2),
                        zone_match=int(CMP.loc[k, "zone"] == c.zone)))
    bdf = pd.DataFrame(bal)
    bdf.to_csv(os.path.join(B, f"pair_balance_{tag}.csv"), index=False, encoding="utf-8")

    mem = []
    for pid, (ci, ki, ey) in enumerate(rows):
        t = COL.loc[ci, "nbset"]; k = CMP.loc[ki, "nbset"]
        both = t & k
        for ub in (t - both):
            mem.append((pid, ub, 1, ey))
        for ub in (k - both):
            mem.append((pid, ub, 0, ey))
    mem = pd.DataFrame(mem, columns=["pair", "ubigeo", "near_colluded", "event_year"]).dropna()
    mem["ubigeo"] = mem.ubigeo.astype(int)
    nt = mem[mem.near_colluded == 1].groupby("pair").ubigeo.nunique()
    nc = mem[mem.near_colluded == 0].groupby("pair").ubigeo.nunique()
    keep = nt.index.intersection(nc.index)
    mem = mem[mem.pair.isin(keep)]

    st = mem.merge(hh, on="ubigeo", how="inner")
    st["evt"] = st.year - st.event_year
    st = st[(st.evt >= WIN[0]) & (st.evt <= WIN[1])]
    st["post"] = (st.evt >= 2).astype(int)
    st["treat_post"] = st.near_colluded * st.post
    st["dp"] = st.pair.astype(str) + "_" + st.ubigeo.astype(str)
    st["py"] = st.pair.astype(str) + "_" + st.year.astype(str)
    st = st.merge(bdf[["pair", "cmp_proc"]], on="pair", how="left")
    st.to_csv(os.path.join(STA, f"stacked_matched_{tag}.csv"), index=False, encoding="utf-8")

    summary.append(dict(tag=tag, geo_km=int(geo_cal / 1000), yr_cal=yr_cal,
                        lvr_cal=(None if lvr_cal > 10 else lvr_cal),
                        pairs=len(keep), anchors=bdf.cmp_proc.nunique() if len(bdf) else 0,
                        med_geo=bdf.geo_km.median() if len(bdf) else np.nan,
                        med_lvr=bdf.lvr_gap.median() if len(bdf) else np.nan,
                        zone_share=round(bdf.zone_match.mean(), 3) if len(bdf) else np.nan,
                        rows=len(st)))
    print(f"{tag}: geo<={int(geo_cal/1000)}km yr<={yr_cal} lvr<={lvr_cal} | "
          f"pairs={len(keep)} anchors={summary[-1]['anchors']} rows={len(st)} "
          f"med_geo={summary[-1]['med_geo']} med_lvr={summary[-1]['med_lvr']}")

pd.DataFrame(summary).to_csv(os.path.join(B, "caliper_grid_summary.csv"), index=False, encoding="utf-8")
print("wrote caliper_grid_summary.csv and stacked_matched_g*.csv")
