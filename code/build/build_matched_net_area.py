# -*- coding: utf-8 -*-
r"""Net spatial accounting around each matched pair, and rings extended beyond 40 km.

Two questions, one build.

  NET   Is the loss inside 0-10 km paid for by the gain at 20-40 km? Every district within 0-40 km of a road
        is collapsed into one observation per road-year, weighted by surveyed households, so the unit is the
        whole local area rather than a district. The same stacked difference-in-differences then compares the
        colluded area with its matched competitive area. A negative aggregate means a net local loss. Zero
        means the activity moved. Positive would mean something else again.

  FAR   Does the positive 20-40 km effect return toward zero further out? If this is reallocation over a few
        tens of kilometres it must. If 40-80 km is also large and positive, the design is picking up
        something broader than the road, and flat pre-slopes would not save it.

Same 43 baseline pairs, tender dates, window and lag as everywhere else. Collapsing uses household counts as
weights, so a district of 40 surveyed households does not count the same as one of 4.

Outputs: stacked_matched_net0040 (collapsed), and ring panels r4060, r6080, r4080.
"""
import os, sys
import pandas as pd, numpy as np, geopandas as gpd
from shapely.geometry import LineString, Point
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

B   = r"D:\Investigacion\LavaJato\data\processed\lavajato"
STA = r"D:\Investigacion\LavaJato\data\processed\stata"
GIS = r"D:\Investigacion\LavaJato\data\raw\gis"
DOC = r"D:\Investigacion\LavaJato\docs"
M, WIN = 32718, (-4, 4)

dist = gpd.read_file(os.path.join(GIS, "distritos_inei.shp")).to_crs(epsg=M)
dist["cent"] = dist.geometry.centroid
dist["ubigeo"] = pd.to_numeric(dist.UBIGEO, errors="coerce").astype("Int64")
cent, ubg = dist.cent.values, dist.ubigeo.values

ab = pd.read_csv(os.path.join(B, "anexo2_geocoded_ab.csv"))
def mkgeom(r):
    if pd.notna(r.x2) and pd.notna(r.y2) and (r.x2, r.y2) != (r.x1, r.y1):
        return LineString([(r.x1, r.y1), (r.x2, r.y2)])
    return Point(r.x1, r.y1)
ab["geom"] = ab.apply(mkgeom, axis=1)
ab["yr"] = ab.yr.astype(int)
GEO, YR = dict(zip(ab.proc, ab.geom)), dict(zip(ab.proc, ab.yr))

bal = pd.read_csv(os.path.join(B, "pair_balance_g0.csv"))
need = sorted(set(bal.col_proc) | set(bal.cmp_proc))
D = {p: np.array([c.distance(GEO[p]) for c in cent]) for p in need}

def ring_set(proc, lo, hi):
    d = D[proc]
    m = (d > lo) & (d <= hi) if lo > 0 else (d <= hi)
    return set(int(u) for u in ubg[m].tolist() if pd.notna(u))

hh = pd.read_csv(os.path.join(STA, "household_anexo2_panel.csv"),
                 usecols=["ubigeo", "year", "l_ing", "l_gas", "pov_rate", "n_hog"])
lab = pd.read_csv(os.path.join(STA, "labor_mechanism_district_year.csv"),
                  usecols=["ubigeo", "year", "l_indinc"])
hh = hh.merge(lab, on=["ubigeo", "year"], how="left")
OUT = ["l_ing", "l_gas", "pov_rate", "l_indinc"]


def membership(lo, hi):
    mem = []
    for pid, r in bal.iterrows():
        t, k = ring_set(r.col_proc, lo, hi), ring_set(r.cmp_proc, lo, hi)
        both = t & k
        for ub in (t - both):
            mem.append((pid, ub, 1, YR[r.col_proc], r.cmp_proc))
        for ub in (k - both):
            mem.append((pid, ub, 0, YR[r.col_proc], r.cmp_proc))
    m = pd.DataFrame(mem, columns=["pair", "ubigeo", "near_colluded", "event_year", "cmp_proc"]).dropna()
    m["ubigeo"] = m.ubigeo.astype(int)
    nt = m[m.near_colluded == 1].groupby("pair").ubigeo.nunique()
    nc = m[m.near_colluded == 0].groupby("pair").ubigeo.nunique()
    return m[m.pair.isin(nt.index.intersection(nc.index))]


def panel(m):
    st = m.merge(hh, on="ubigeo", how="inner")
    st["evt"] = st.year - st.event_year
    st = st[(st.evt >= WIN[0]) & (st.evt <= WIN[1])]
    st["post"] = (st.evt >= 2).astype(int)
    st["treat_post"] = st.near_colluded * st.post
    return st


# ---------------- NET: collapse 0-40 km to one observation per road-year ----------------
m = membership(0.0, 40_000.0)
st = panel(m)
st = st[st.n_hog.notna() & st.n_hog.gt(0)]

def wmean(g, col):
    v = g[col]
    w = g.n_hog
    ok = v.notna() & w.notna()
    return np.average(v[ok], weights=w[ok]) if ok.any() else np.nan

rows = []
for (pid, arm, yr), g in st.groupby(["pair", "near_colluded", "year"]):
    rows.append(dict(pair=pid, near_colluded=arm, year=yr,
                     cmp_proc=g.cmp_proc.iat[0], event_year=g.event_year.iat[0],
                     n_hog=g.n_hog.sum(), ndist=g.ubigeo.nunique(),
                     **{c: wmean(g, c) for c in OUT}))
N = pd.DataFrame(rows)
N["evt"] = N.year - N.event_year
N["post"] = (N.evt >= 2).astype(int)
N["treat_post"] = N.near_colluded * N.post
N["dp"] = N.pair.astype(str) + "_" + N.near_colluded.astype(str)   # unit = pair-arm area
N["py"] = N.pair.astype(str) + "_" + N.year.astype(str)
N.to_csv(os.path.join(STA, "stacked_matched_net0040.csv"), index=False, encoding="utf-8")
print(f"NET 0-40 km collapsed: {N.pair.nunique()} pairs | {len(N)} area-year rows | "
      f"median districts per area {N.ndist.median():.0f}")

# ---------------- FAR rings ----------------
for tag, lo, hi in (("r4060", 40_000.0, 60_000.0), ("r6080", 60_000.0, 80_000.0),
                    ("r4080", 40_000.0, 80_000.0)):
    s = panel(membership(lo, hi))
    s["dp"] = s.pair.astype(str) + "_" + s.ubigeo.astype(str)
    s["py"] = s.pair.astype(str) + "_" + s.year.astype(str)
    s.to_csv(os.path.join(STA, f"stacked_matched_{tag}.csv"), index=False, encoding="utf-8")
    print(f"  {tag} {int(lo/1000)}-{int(hi/1000)} km: pairs {s.pair.nunique():2d} | "
          f"districts {s.ubigeo.nunique():3d} "
          f"({s[s.near_colluded==1].ubigeo.nunique()} treated / "
          f"{s[s.near_colluded==0].ubigeo.nunique()} control) | rows {len(s)}")

print("\n==== build_matched_net_area DONE ====")
