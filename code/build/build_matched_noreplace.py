# -*- coding: utf-8 -*-
r"""Matched design without replacement, so every competitive road is used at most once.

The reported design matches with replacement, so one comparison road can anchor many colluded packages and
the 43 baseline pairs rest on 8 independent roads. Here the assignment is optimal one-to-one: the same
canonical score (geography, award year, log reference value, terrain penalty) is minimised over a global
assignment, so the number of pairs equals the number of usable competitive roads.

Also emits a road-level collapse, one treatment-control contrast per comparison road, for exact inference.

Outputs: stacked_matched_norep.csv, pair_balance_norep.csv
"""
import sys, os
import pandas as pd, numpy as np, geopandas as gpd
from shapely.geometry import LineString, Point
from scipy.optimize import linear_sum_assignment
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

B   = r"D:\Investigacion\LavaJato\data\processed\lavajato"
STA = r"D:\Investigacion\LavaJato\data\processed\stata"
GIS = r"D:\Investigacion\LavaJato\data\raw\gis"
M = 32718
BAND = 10000.0
WIN = (-4, 4)
ZONE_PENALTY = 1.5
GEO_CAL, YR_CAL = 400_000.0, 5      # baseline calipers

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
print("pool | colluded", len(COL), "competitive", len(CMP))

def near(geom):
    d = np.array([cent[i].distance(geom) for i in range(len(cent))])
    return set(int(u) for u in ubg[d <= BAND].tolist() if pd.notna(u))

COL["nbset"] = COL.geom.apply(near)
CMP["nbset"] = CMP.geom.apply(near)

sd_yr  = (COL.yr.std() + CMP.yr.std()) / 2 or 1.0
sd_lvr = pd.concat([COL.lvr, CMP.lvr]).std() or 1.0
sd_geo = 150_000.0

# cost matrix, infeasible cells set to a large finite penalty
BIG = 1e6
C = np.full((len(COL), len(CMP)), BIG)
for i, c in COL.iterrows():
    g = np.hypot(CMP.rx - c.rx, CMP.ry - c.ry)
    yrgap = (CMP.yr - c.yr).abs()
    lvrgap = (CMP.lvr - c.lvr).abs()
    feas = (g <= GEO_CAL) & (yrgap <= YR_CAL)
    score = (g / sd_geo) + (yrgap / sd_yr) + (lvrgap / sd_lvr) + ZONE_PENALTY * (CMP.zone != c.zone)
    C[i, :] = np.where(feas, score, BIG)

ri, ci = linear_sum_assignment(C)
keep = [(int(a), int(b)) for a, b in zip(ri, ci) if C[a, b] < BIG / 2]
print("optimal one-to-one assignments:", len(keep))

rows, bal = [], []
for pid, (a, b) in enumerate(keep):
    rows.append((a, b, int(COL.loc[a, "yr"])))
    bal.append(dict(pair=pid, col_proc=COL.loc[a, "proc"], cmp_proc=CMP.loc[b, "proc"],
                    score=round(float(C[a, b]), 3)))
bdf = pd.DataFrame(bal)
bdf.to_csv(os.path.join(B, "pair_balance_norep.csv"), index=False, encoding="utf-8")

hh = pd.read_csv(os.path.join(STA, "household_anexo2_panel.csv"),
                 usecols=["ubigeo", "year", "l_ing", "l_gas", "pov_rate"])

mem = []
for pid, (a, b, ey) in enumerate(rows):
    t, k = COL.loc[a, "nbset"], CMP.loc[b, "nbset"]
    both = t & k
    for ub in (t - both):
        mem.append((pid, ub, 1, ey))
    for ub in (k - both):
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
st.to_csv(os.path.join(STA, "stacked_matched_norep.csv"), index=False, encoding="utf-8")
print("pairs with both arms:", st.pair.nunique(), "| comparison roads:", st.cmp_proc.nunique(),
      "| rows:", len(st))
print(bdf.to_string(index=False))
