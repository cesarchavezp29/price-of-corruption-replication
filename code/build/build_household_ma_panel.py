r"""build_household_ma_panel.py -- household DIAGNOSTIC panel (referee green-light, treatment-measure robustness).

Merges the 4 treatment measures (log corridor km, conservative dlnMA, midpoint dlnMA, dT-to-market) onto the
ENAHO district-year welfare panel, keyed to CORRIDOR-SPECIFIC opening/construction dates (gvar_open/gvar_build),
with geometry rings (crossed/adjacent/far) and MdD / Lima-metro flags for the robustness cuts.
Also merges dlnMA onto the 2007->2017 census long-difference for the construction-employment re-estimation.
Outputs: data/processed/stata/household_ma_panel.csv, census_ld_ma.csv
"""
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd

LJ = Path(r"D:\Investigacion\LavaJato\data\processed\lavajato")
ST = Path(r"D:\Investigacion\LavaJato\data\processed\stata")
DIST = Path(r"D:\Investigacion\LavaJato\data\raw\gis\distritos_inei.shp")
XL = Path(r"C:\Users\User\Downloads\BOX\BOX\Inutu and Ryan Projects\Ether\lavajato_tramo_onset_crosswalk.xlsx")
UTM = 32718
BRIBED = {"IIRSA_NORTE", "IIRSA_SUR_T2", "IIRSA_SUR_T3"}

# corridor onset (same source as build_triplediff_dist)
cw = pd.read_excel(XL, sheet_name="tramo_crosswalk")
cw["bribed_campos"] = cw["bribed_campos"].replace({"verify vs Campos CSV": 1})
meta = cw.set_index("tramo_id")[["build_yr", "open_yr_prov", "bribed_4official"]].astype(int)
tr = gpd.read_file(LJ / "cartel_tramos.gpkg").to_crs(UTM)
dp = gpd.read_file(DIST).to_crs(UTM)
cols = {c.lower(): c for c in dp.columns}
ubi = next(cols[k] for k in cols if "ubigeo" in k)
dp["ubigeo"] = dp[ubi].astype(str).str.zfill(6)
rows = []
for _, t in tr.iterrows():
    for _, d in dp[dp.intersects(t.geometry)].iterrows():
        km = t.geometry.intersection(d.geometry).length / 1000.0
        if km > 0.05:
            rows.append({"ubigeo": d["ubigeo"], "tramo": t["tramo"], "km": km})
pk = pd.DataFrame(rows).merge(meta, left_on="tramo", right_index=True, how="left")
clock = pk.loc[pk.groupby("ubigeo")["km"].idxmax()].set_index("ubigeo")
km_tot = pk.groupby("ubigeo")["km"].sum()
bribed = pk.assign(b=pk["tramo"].isin(BRIBED)).groupby("ubigeo")["b"].max()
on = pd.DataFrame({"gvar_build": clock["build_yr"], "gvar_open": clock["open_yr_prov"],
                   "corridor": clock["tramo"], "bribed": bribed.astype(int), "km_total": km_tot})

# ENAHO welfare panel
pan = pd.read_csv(LJ / "enaho_welfare_district_year.csv", dtype={"ubigeo": str})
pan["ubigeo"] = pan["ubigeo"].str.zfill(6)
pan = pan[pan["n_hog"] >= 5].copy()
pan["l_ing"] = np.log(pan["ing_pc_real"].clip(lower=1))
pan["l_gas"] = np.log(pan["gas_pc_real"].clip(lower=1))
pan = pan.merge(on, left_on="ubigeo", right_index=True, how="left")
for c in ["gvar_build", "gvar_open"]:
    pan[c] = pan[c].fillna(0).astype(int)
pan["bribed"] = pan["bribed"].fillna(0).astype(int)
pan["corridor"] = pan["corridor"].fillna("none")
pan["km_total"] = pan["km_total"].fillna(0.0)
pan["lkm"] = np.log1p(pan["km_total"])

# treatment measures + geometry rings
meas = pd.read_csv(LJ / "ma_measures.csv", dtype={"ubigeo": str}); meas["ubigeo"] = meas.ubigeo.str.zfill(6)
geo = pd.read_csv(LJ / "market_access_districts.csv", dtype={"ubigeo": str}); geo["ubigeo"] = geo.ubigeo.str.zfill(6)
pan = pan.merge(meas, on="ubigeo", how="left").merge(geo[["ubigeo", "dist_corr_km", "ring"]], on="ubigeo", how="left")
for c in ["dlnMA_cons", "dlnMA_mid", "dlnMA_exp", "dT_provcap", "dT_lima"]:
    pan[c] = pan[c].fillna(0.0)
pan["dThr_provcap"] = pan["dT_provcap"] / 60.0          # hours saved
pan["ring"] = pan["ring"].fillna("far")

# flags + ids
pan["reg"] = pan["ubigeo"].str[:2]
pan["mdd"] = (pan["reg"] == "17").astype(int)
pan["lima_metro"] = (pan["ubigeo"].str[:4].isin(["1501"]) | (pan["reg"] == "07")).astype(int)  # Lima prov + Callao
pan["exposed"] = (pan["km_total"] > 0).astype(int)
pan["crossed"] = (pan["ring"] == "crossed").astype(int)
pan["adjacent"] = (pan["ring"] == "adjacent").astype(int)
pan["ubi_id"] = pan["ubigeo"].astype("category").cat.codes
pan["reg_id"] = pan["reg"].astype("category").cat.codes
pan["corr_id"] = pan["corridor"].astype("category").cat.codes
pan["prov_id"] = pan["ubigeo"].str[:4].astype("category").cat.codes
keep = ["ubigeo", "ubi_id", "reg_id", "corr_id", "prov_id", "corridor", "year", "l_ing", "l_gas", "pov_rate",
        "n_hog", "gvar_open", "gvar_build", "bribed", "km_total", "lkm", "dlnMA_cons", "dlnMA_mid", "dlnMA_exp",
        "dThr_provcap", "dT_provcap", "dT_lima", "dist_corr_km", "ring", "mdd", "lima_metro", "exposed",
        "crossed", "adjacent"]
pan[keep].to_csv(ST / "household_ma_panel.csv", index=False)
print("household_ma_panel.csv:", pan.shape, "| exposed districts:", pan[pan.exposed == 1].ubigeo.nunique(),
      "| corridors:", pan[pan.exposed == 1].corridor.nunique())
print("treatment means (exposed):")
print(pan[pan.exposed == 1].drop_duplicates("ubigeo")[["lkm", "dlnMA_cons", "dlnMA_mid", "dThr_provcap"]].mean().round(3).to_string())

# census long-difference (2007->2017) construction employment with dlnMA
ld = pd.read_csv(ST / "census_longdiff.csv", dtype={"ubigeo": str})
ld["ubigeo"] = ld["ubigeo"].str.zfill(6)
ld = ld.merge(meas, on="ubigeo", how="left").merge(on[["corridor", "km_total"]], left_on="ubigeo", right_index=True, how="left")
for c in ["dlnMA_cons", "dlnMA_mid"]:
    ld[c] = ld[c].fillna(0.0)
ld["km_total"] = ld["km_total"].fillna(0.0)
ld["lcartelkm"] = np.log1p(ld["km_total"])      # cartel-corridor km (for the construction decomposition)
ld["corridor"] = ld["corridor"].fillna("none")
ld["corr_id"] = ld["corridor"].astype("category").cat.codes
ld.to_csv(ST / "census_ld_ma.csv", index=False)
print("census_ld_ma.csv:", ld.shape, "cols:", [c for c in ld.columns if "constr" in c or "dlnMA" in c])
