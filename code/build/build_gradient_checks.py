# -*- coding: utf-8 -*-
r"""Two checks before the spatial reading can be written into the paper.

CHECK 1, common pairs. The ring panels do not rest on the same pairs: 43 survive at 0-5 km, only 20 at
5-10 km, 45 at 60-80 km. Part of the apparent profile could then be pair composition rather than distance.
This restricts to the pairs that have BOTH arms populated in EVERY ring and re-estimates the profile on
that fixed set. Diagnostic, not a preferred specification.

CHECK 2, a levels aggregate. The 0-40 km net result collapsed a household-weighted mean of LOG income, which
is not an accounting identity for area income. This rebuilds the area outcome in levels, as a
population-weighted mean of real per-capita income across the districts of the area, and then logs it, so
the aggregate is a mean per-capita area outcome. Three weights are run: surveyed households, surveyed
persons, and fixed 2007 census population. The census weight is time-invariant and predates most treatment,
so it cannot respond to it.

Outputs: stacked_matched_ring_common_*.csv, stacked_matched_netlev.csv
"""
import os, sys
import pandas as pd, numpy as np, geopandas as gpd
from shapely.geometry import LineString, Point
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

B   = r"D:\Investigacion\LavaJato\data\processed\lavajato"
STA = r"D:\Investigacion\LavaJato\data\processed\stata"
GIS = r"D:\Investigacion\LavaJato\data\raw\gis"
M, WIN = 32718, (-4, 4)
RINGS = [("r0005", 0, 5), ("r0510", 5, 10), ("r1020", 10, 20),
         ("r2040", 20, 40), ("r4060", 40, 60), ("r6080", 60, 80)]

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
    m = (d > lo * 1000) & (d <= hi * 1000) if lo > 0 else (d <= hi * 1000)
    return set(int(u) for u in ubg[m].tolist() if pd.notna(u))

# ---- outcome data, levels and logs, plus weights ----
lev = pd.read_csv(os.path.join(B, "enaho_district_year.csv"))          # ing_pc_real, n_hog, n_per
hh = pd.read_csv(os.path.join(STA, "household_anexo2_panel.csv"),
                 usecols=["ubigeo", "year", "l_ing", "l_gas", "pov_rate"])
lab = pd.read_csv(os.path.join(STA, "labor_mechanism_district_year.csv"),
                  usecols=["ubigeo", "year", "l_indinc"])
pop = pd.read_csv(os.path.join(STA, "census_migration_district.csv"), usecols=["ubigeo", "pop07"])
dat = hh.merge(lab, on=["ubigeo", "year"], how="left") \
        .merge(lev[["ubigeo", "year", "ing_pc_real", "n_hog", "n_per"]], on=["ubigeo", "year"], how="left") \
        .merge(pop, on="ubigeo", how="left")
dat["gas_pc_real"] = np.exp(dat.l_gas)      # l_gas is the log of real per-capita consumption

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
    st = m.merge(dat, on="ubigeo", how="inner")
    st["evt"] = st.year - st.event_year
    st = st[(st.evt >= WIN[0]) & (st.evt <= WIN[1])]
    st["post"] = (st.evt >= 2).astype(int)
    st["treat_post"] = st.near_colluded * st.post
    st["dp"] = st.pair.astype(str) + "_" + st.ubigeo.astype(str)
    st["py"] = st.pair.astype(str) + "_" + st.year.astype(str)
    return st

# ================= CHECK 1: pairs present in every ring =================
sets = {}
for tag, lo, hi in RINGS:
    p = panel(membership(lo, hi))
    sets[tag] = set(p.pair.unique())
    print(f"  {tag}: {len(sets[tag])} pairs")
common = set.intersection(*sets.values())
print(f"\npairs with both arms populated in EVERY ring: {len(common)}  {sorted(common)}")

for tag, lo, hi in RINGS:
    p = panel(membership(lo, hi))
    p = p[p.pair.isin(common)]
    p.to_csv(os.path.join(STA, f"stacked_matched_common_{tag}.csv"), index=False, encoding="utf-8")
print(f"common-pair ring panels written for {len(RINGS)} rings")

# ================= CHECK 2: area aggregate in levels =================
m = membership(0, 40)
st = panel(m)
rows = []
for (pid, arm, yr), g in st.groupby(["pair", "near_colluded", "year"]):
    rec = dict(pair=pid, near_colluded=arm, year=yr, cmp_proc=g.cmp_proc.iat[0],
               event_year=g.event_year.iat[0], ndist=g.ubigeo.nunique())
    for wname, wcol in (("hog", "n_hog"), ("per", "n_per"), ("pop", "pop07")):
        for oname, ocol in (("ing", "ing_pc_real"), ("gas", "gas_pc_real")):
            v, w = g[ocol], g[wcol]
            ok = v.notna() & w.notna() & w.gt(0)
            rec[f"l_{oname}_{wname}"] = np.log(np.average(v[ok], weights=w[ok])) if ok.any() else np.nan
        v, w = g.pov_rate, g[wcol]
        ok = v.notna() & w.notna() & w.gt(0)
        rec[f"pov_{wname}"] = np.average(v[ok], weights=w[ok]) if ok.any() else np.nan
    rows.append(rec)
N = pd.DataFrame(rows)
N["evt"] = N.year - N.event_year
N["post"] = (N.evt >= 2).astype(int)
N["treat_post"] = N.near_colluded * N.post
N["dp"] = N.pair.astype(str) + "_" + N.near_colluded.astype(str)
N["py"] = N.pair.astype(str) + "_" + N.year.astype(str)
N.to_csv(os.path.join(STA, "stacked_matched_netlev.csv"), index=False, encoding="utf-8")
print(f"\nlevels aggregate: {N.pair.nunique()} pairs, {len(N)} area-year rows")
print("  weights: n_hog (surveyed households), n_per (surveyed persons), pop07 (fixed census population)")
print("\n==== build_gradient_checks DONE ====")
