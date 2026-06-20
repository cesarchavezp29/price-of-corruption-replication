# -*- coding: utf-8 -*-
r"""NON-CARTEL ROAD PLACEBO (referee concern 1): build identical district proximity exposure for the MTC
national road LP works tenders 2004-2016 that are NOT in the 78-process cartel set, so the regression can
separate the effect of being near a big road tender from the marginal effect of that tender being cartelized.
Geocode each non-cartel obra to district centroids the same way, build the 10km decay exposure, merge onto the
household panel. Output household_placebo_panel.csv for the horse-race regression.
"""
import sys, os, re, unicodedata
import pandas as pd, numpy as np, geopandas as gpd
from shapely.geometry import Point, LineString
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
LJ = r"D:\Investigacion\LavaJato\data\processed\lavajato"
SE = r"D:\Investigacion\LavaJato\data\processed\seace"
STA = r"D:\Investigacion\LavaJato\data\processed\stata"
GIS = r"D:\Investigacion\LavaJato\data\raw\gis"
M = 32718

def norm(s):
    return re.sub(r"[^a-z ]", " ", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower())

# INEI district centroids + name lookup
dist = gpd.read_file(os.path.join(GIS, "distritos_inei.shp")).to_crs(epsg=M)
dist["d_norm"] = dist.DISTRITO.map(lambda s: norm(s).strip())
dist["cent"] = dist.geometry.centroid
by_name = {}
for _, r in dist.iterrows():
    by_name.setdefault(r.d_norm, []).append(r.cent)
NAMES = set(by_name)

# non-cartel road tenders: LP/LPN works @ MTC/20, 2004-2016, excluding the 78 cartel (num+yr signature)
t = pd.read_csv(os.path.join(SE, "mtc_tenders_rich.csv"), dtype=str)
t["yr"] = pd.to_numeric(t["yr"], errors="coerce")
t["num"] = pd.to_numeric(t["num"], errors="coerce")
lp = t[(t.prefix.astype(str).str.upper().str.startswith("LP")) & (t.subunit.astype(str).str[:2] == "20")
       & (t.category.astype(str).str.lower() == "works") & (t.yr.between(2004, 2016))].copy()
cart = pd.read_csv(os.path.join(LJ, "indecopi_080_process_union_FROZEN_78.csv"))
cart_sig = set()
for _, r in cart.iterrows():
    m = re.search(r"(\d+)\D+(\d{4})", str(r.process_id_master))
    if m:
        cart_sig.add((int(m.group(1)), int(m.group(2))))
lp["sig"] = list(zip(lp.num.fillna(-1).astype(int), lp.yr.fillna(-1).astype(int)))
nc = lp[~lp.sig.isin(cart_sig)].drop_duplicates("ocid")
print(f"LP road works 2004-2016: {len(lp)} | non-cartel (excl. 78 signatures): {nc.shape[0]}")

# geocode each non-cartel obra: split endpoints, match tokens to district names
def geocode(obra):
    low = norm(obra)
    # candidate multi-word and single-word tokens against district names
    words = [w for w in low.split() if len(w) > 3]
    pts = []
    # try bigrams then unigrams
    cand = set()
    for i in range(len(words)):
        cand.add(words[i])
        if i + 1 < len(words):
            cand.add(words[i] + " " + words[i + 1])
    for c in cand:
        if c in by_name:
            pts.append(by_name[c][0])
    # dedup
    uniq = []
    for p in pts:
        if not any(p.equals(q) for q in uniq):
            uniq.append(p)
    return uniq

geoms, yrs = [], []
ngeo = 0
for _, r in nc.iterrows():
    pts = geocode(r.obra)
    if len(pts) >= 2:
        geoms.append(LineString(sorted(pts, key=lambda p: p.x))); ngeo += 1
    elif len(pts) == 1:
        geoms.append(pts[0]); ngeo += 1
    else:
        geoms.append(None)
    yrs.append(int(r.yr))
nc = nc.assign(geom=geoms, tyr=yrs)
ok = nc[nc.geom.notna()].copy()
print(f"non-cartel roads geocoded to >=1 district: {len(ok)}/{len(nc)}")

# district proximity exposure (10km decay + treat year + nearby road VALUE), identical to the cartel construction
cent = dist.cent.values
pg = list(ok.geom); py = ok.tyr.to_numpy()
pv = pd.to_numeric(ok["value"], errors="coerce").to_numpy(dtype=float)  # non-cartel road reference value
rows = []
for i in range(len(dist)):
    c = cent[i]
    d = np.array([c.distance(g) for g in pg])
    w10 = np.exp(-d / 10000.0)
    m10 = d <= 10000
    yy = py[m10]
    rows.append(dict(ubigeo=int(dist.iloc[i].UBIGEO), nc_proc_decay=round(float(w10.sum()), 4),
                     nc_n_10km=int(m10.sum()), nc_treat_year=int(yy.min()) if yy.size else 0,
                     nc_value_10km=float(np.nansum(pv[m10]))))
NC = pd.DataFrame(rows)
NC.to_csv(os.path.join(LJ, "noncartel_district_exposure.csv"), index=False, encoding="utf-8")
print("districts within 10km of a non-cartel road:", int((NC.nc_n_10km > 0).sum()))

# merge onto the cartel household panel
P = pd.read_csv(os.path.join(STA, "household_ma_panel_cartel.csv"))
P = P.merge(NC, on="ubigeo", how="left")
for c in ["nc_proc_decay", "nc_n_10km", "nc_treat_year", "nc_value_10km"]:
    P[c] = P[c].fillna(0)
P["nc_post"] = ((P.nc_treat_year > 0) & (P.year >= P.nc_treat_year + 2)).astype(int)
pos = P.nc_proc_decay[P.nc_proc_decay > 0]
P["ncz"] = P.nc_proc_decay / pos.std() if pos.std() > 0 else 0.0
P["ncz_o"] = P.ncz * P.nc_post
out = os.path.join(STA, "household_placebo_panel.csv")
P.to_csv(out, index=False, encoding="utf-8")
print("wrote", out, "| non-cartel exposed district-rows:", int((P.nc_n_10km > 0).sum()),
      "| unique districts:", int(P[P.nc_n_10km > 0].ubigeo.nunique()))
