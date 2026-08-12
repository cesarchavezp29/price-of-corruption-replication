# -*- coding: utf-8 -*-
r"""Is the outer ring contaminated?

The 20-40 km placebo returns a significant effect of the opposite sign. Before reading that as a design
failure or as spatial displacement, test the mechanical explanation: at 20-40 km the rings are large, so a
district counted as a control because it sits far from its pair's competitive road may sit close to some
OTHER colluded road, and a district counted as treated may sit close to another competitive road.

Reports, for each ring, the share of treated and control districts that fall within 10 km of any road of
the opposite type anywhere in the geocoded pool.
"""
import os, sys
import pandas as pd, numpy as np, geopandas as gpd
from shapely.geometry import LineString, Point
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

B   = r"D:\Investigacion\LavaJato\data\processed\lavajato"
STA = r"D:\Investigacion\LavaJato\data\processed\stata"
GIS = r"D:\Investigacion\LavaJato\data\raw\gis"
M, NEAR = 32718, 10_000.0

dist = gpd.read_file(os.path.join(GIS, "distritos_inei.shp")).to_crs(epsg=M)
dist["cent"] = dist.geometry.centroid
dist["ubigeo"] = pd.to_numeric(dist.UBIGEO, errors="coerce").astype("Int64")
cent, ubg = dist.cent.values, dist.ubigeo.astype("Int64").values

ab = pd.read_csv(os.path.join(B, "anexo2_geocoded_ab.csv"))
def mkgeom(r):
    if pd.notna(r.x2) and pd.notna(r.y2) and (r.x2, r.y2) != (r.x1, r.y1):
        return LineString([(r.x1, r.y1), (r.x2, r.y2)])
    return Point(r.x1, r.y1)
ab["geom"] = ab.apply(mkgeom, axis=1)

def within_any(geoms):
    m = np.zeros(len(cent), dtype=bool)
    for g in geoms:
        m |= np.array([c.distance(g) for c in cent]) <= NEAR
    return set(int(u) for u, k in zip(ubg, m) if k and pd.notna(u))

near_col = within_any(ab.loc[ab.tipo == "Coludido", "geom"])
near_cmp = within_any(ab.loc[ab.tipo == "Competitivo", "geom"])
print(f"districts within {NEAR/1000:.0f} km of ANY colluded road: {len(near_col)}")
print(f"districts within {NEAR/1000:.0f} km of ANY competitive road: {len(near_cmp)}\n")

rows = []
for tag, lab in (("r0005", "0-5"), ("r0510", "5-10"), ("r1020", "10-20"), ("r2040", "20-40")):
    st = pd.read_csv(os.path.join(STA, f"stacked_matched_{tag}.csv"),
                     usecols=["ubigeo", "near_colluded"]).drop_duplicates()
    t = st[st.near_colluded == 1].ubigeo.unique()
    c = st[st.near_colluded == 0].ubigeo.unique()
    ct = np.mean([u in near_cmp for u in t]) if len(t) else np.nan   # treated also near a competitive road
    cc = np.mean([u in near_col for u in c]) if len(c) else np.nan   # control also near a colluded road
    rows.append(dict(ring=lab, treated=len(t), control=len(c),
                     treated_near_competitive=round(float(ct), 3),
                     control_near_colluded=round(float(cc), 3)))
    print(f"  {lab:>6s} km  treated {len(t):3d} ({ct:.1%} also within 10 km of a competitive road)  "
          f"control {len(c):3d} ({cc:.1%} also within 10 km of a colluded road)")

pd.DataFrame(rows).to_csv(os.path.join(r"D:\Investigacion\LavaJato\docs",
                                       "ring_contamination.csv"), index=False, encoding="utf-8")
print("\n==== check_ring_contamination DONE ====")
