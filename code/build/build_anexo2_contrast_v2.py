# -*- coding: utf-8 -*-
r"""DECISIVE contrast build on the VERIFIED db (indecopi_resolution_080_2021_verified_database.xlsx).
Process typology from Anexo2_571 (modal tipo_proceso), valor_referencial from Processes_112 (road size),
SEACE obra for geocoding. Builds district exposure to coludido vs competitivo road tenders AND a VR-weighted
total-road-size exposure, so the contrast can be run with a road-size control (the check that killed the dose).
Output household_anexo2_panel_v2.csv.
"""
import sys, os, re, unicodedata
import pandas as pd, numpy as np, geopandas as gpd
from shapely.geometry import LineString
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAW = r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021\indecopi_resolution_080_2021_verified_database.xlsx"
SE  = r"D:\Investigacion\LavaJato\data\processed\seace"
STA = r"D:\Investigacion\LavaJato\data\processed\stata"
GIS = r"D:\Investigacion\LavaJato\data\raw\gis"
B   = r"D:\Investigacion\LavaJato\data\processed\lavajato"
M = 32718

def pnum(s):
    m = re.search(r"(?:LPN|LP)\D*?(\d+)", str(s)); return int(m.group(1)) if m else None
def pyr(s):
    m = re.search(r"-(\d{4})", str(s)); return int(m.group(1)) if m else None
def psub(s):
    m = re.search(r"MTC/?(\d+)", str(s)); return m.group(1) if m else None

# --- typology (verified Anexo2_571) ---
a = pd.read_excel(RAW, sheet_name="Anexo2_571")
a["pn"] = a.procedimiento.astype(str).str.strip()
typ = a.groupby("pn").agg(tipo=("tipo_proceso", lambda s: s.dropna().mode().iloc[0] if not s.dropna().mode().empty else None)).reset_index()
typ["num"] = typ.pn.map(pnum); typ["yr"] = typ.pn.map(pyr); typ["sub"] = typ.pn.map(psub)
road = typ[(typ["sub"] == "20") & typ.num.notna() & typ.yr.notna()].copy()
road["num"] = road.num.astype(int); road["yr"] = road.yr.astype(int)

# --- VR (verified Processes_112) ---
p = pd.read_excel(RAW, sheet_name="Processes_112")
p["num"] = p.proceso.map(pnum); p["yr"] = p.proceso.map(pyr); p["sub"] = p.proceso.map(psub)
p20 = p[(p["sub"] == "20")].dropna(subset=["num", "yr"]).copy()
p20["num"] = p20.num.astype(int); p20["yr"] = p20.yr.astype(int)
p20["vr_mill"] = p20.valor_referencial_pen / 1e6
road = road.merge(p20[["num", "yr", "vr_mill"]].drop_duplicates(["num", "yr"]), on=["num", "yr"], how="left")
road["vr_mill"] = road.vr_mill.fillna(road.vr_mill.median())  # fill the 57 not-in-112 with median size

# --- SEACE obra for geocoding ---
t = pd.read_csv(os.path.join(SE, "mtc_tenders_rich.csv"), dtype=str)
t["num"] = pd.to_numeric(t["num"], errors="coerce"); t["yr"] = pd.to_numeric(t["yr"], errors="coerce")
t20 = t[(t.subunit.astype(str).str[:2] == "20") & (t.prefix.astype(str).str.upper().str.startswith("LP"))]
t20 = t20.dropna(subset=["num", "yr"]).drop_duplicates(["num", "yr"])
t20["num"] = t20.num.astype(int); t20["yr"] = t20.yr.astype(int)
road = road.merge(t20[["num", "yr", "obra"]], on=["num", "yr"], how="left")
print("verified MTC/20 road:", len(road), "| tipo:", road.tipo.value_counts(dropna=False).to_dict(),
      "| with obra:", int(road.obra.notna().sum()))

# --- geocode ---
def norm(s): return re.sub(r"[^a-z ]", " ", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower())
dist = gpd.read_file(os.path.join(GIS, "distritos_inei.shp")).to_crs(epsg=M)
dist["cent"] = dist.geometry.centroid
by_name = {}
for _, r in dist.iterrows(): by_name.setdefault(norm(r.DISTRITO).strip(), []).append(r.cent)
def geocode(obra):
    w = [x for x in norm(obra).split() if len(x) > 3]
    cand = set(w) | {f"{w[i]} {w[i+1]}" for i in range(len(w) - 1)}
    pts = [by_name[c][0] for c in cand if c in by_name]
    uq = []
    for q in pts:
        if not any(q.equals(z) for z in uq): uq.append(q)
    return uq
geoms = []
for _, r in road.iterrows():
    pts = geocode(r.obra) if pd.notna(r.obra) else []
    geoms.append(LineString(sorted(pts, key=lambda z: z.x)) if len(pts) >= 2 else (pts[0] if pts else None))
road["geom"] = geoms
ok = road[road.geom.notna()].copy()
print("geocoded:", len(ok), "| coludido", int((ok.tipo == "Coludido").sum()), "competitivo", int((ok.tipo == "Competitivo").sum()))

# --- district exposure: coludido / competitivo / VR-weighted total road size ---
cent = dist.cent.values
def expo(sub):
    gg = list(sub.geom); yy = sub.yr.to_numpy(); vv = sub.vr_mill.to_numpy()
    dec = np.zeros(len(dist)); ty = np.zeros(len(dist)); nn = np.zeros(len(dist)); vrd = np.zeros(len(dist))
    for i in range(len(dist)):
        d = np.array([cent[i].distance(g) for g in gg])
        wt = np.exp(-d / 10000.0)
        dec[i] = wt.sum(); vrd[i] = (wt * vv).sum()
        m = d <= 10000; nn[i] = m.sum()
        ty[i] = yy[m].min() if m.any() else 0
    return dec, nn, ty.astype(int), vrd
col_dec, col_n, col_ty, _ = expo(ok[ok.tipo == "Coludido"])
cmp_dec, cmp_n, cmp_ty, _ = expo(ok[ok.tipo == "Competitivo"])
_, _, _, vr_all = expo(ok)  # VR-weighted exposure to ALL road tenders (the size control)
E = pd.DataFrame(dict(ubigeo=pd.to_numeric(dist.UBIGEO, errors="coerce").astype("Int64"),
                      col_decay=col_dec, col_n10=col_n, col_ty=col_ty,
                      cmp_decay=cmp_dec, cmp_n10=cmp_n, cmp_ty=cmp_ty, vr_size=vr_all))

P = pd.read_csv(os.path.join(STA, "household_ma_panel_cartel.csv")).merge(E, on="ubigeo", how="left")
for c in ["col_decay", "col_n10", "col_ty", "cmp_decay", "cmp_n10", "cmp_ty", "vr_size"]: P[c] = P[c].fillna(0)
P["any_ty"] = P[["col_ty", "cmp_ty"]].replace(0, np.nan).min(axis=1).fillna(0).astype(int)
P["road_post"] = ((P.any_ty > 0) & (P.year >= P.any_ty + 2)).astype(int)
for pre, ty, dec in [("col", "col_ty", "col_decay"), ("cmp", "cmp_ty", "cmp_decay")]:
    P[f"{pre}_post"] = ((P[ty] > 0) & (P.year >= P[ty] + 2)).astype(int)
    sd = P[dec][P[dec] > 0].std()
    P[f"{pre}_z"] = P[dec] / sd if sd and sd > 0 else 0.0
    P[f"{pre}_o"] = P[f"{pre}_z"] * P[f"{pre}_post"]
sd = P.vr_size[P.vr_size > 0].std()
P["vr_z"] = P.vr_size / sd if sd and sd > 0 else 0.0
P["vr_o"] = P.vr_z * P.road_post
P.to_csv(os.path.join(STA, "household_anexo2_panel_v2.csv"), index=False, encoding="utf-8")
print("districts: coludido-exp", int(P[P.col_n10 > 0].ubigeo.nunique()),
      "| competitivo-exp", int(P[P.cmp_n10 > 0].ubigeo.nunique()),
      "| both", int(P[(P.col_n10 > 0) & (P.cmp_n10 > 0)].ubigeo.nunique()))
