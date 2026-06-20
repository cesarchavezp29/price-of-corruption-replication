# -*- coding: utf-8 -*-
r"""Crowd-out at coarser margins. (1) REGION-year: do regions more intensely exposed to the colluded road cartel
execute less NON-transport investment after exposure (regional governments allocate non-road investment and
receive transfers)? (2) NATIONAL sector: descriptive -- did non-transport investment dip when transport (the
cartelized sector) surged? DETALLE_INVERSIONES initiation-year investment by function.
"""
import pandas as pd, numpy as np, statsmodels.formula.api as smf
DET = r"D:\Investigacion\LavaJato\DETALLE_INVERSIONES.csv"
PANEL = r"D:\Investigacion\LavaJato\data\processed\stata\household_ma_panel_cartel.csv"

d = pd.read_csv(DET, sep=None, engine="python", encoding="latin-1")
d.columns = [c.strip().strip("﻿").strip('"') for c in d.columns]
d["ubigeo"] = pd.to_numeric(d.UBIGEO, errors="coerce")
d["cost"] = pd.to_numeric(d.COSTO_ACTUALIZADO, errors="coerce")
d["yr"] = pd.to_datetime(d.FEC_INI_EJECUCION, errors="coerce", dayfirst=True).dt.year
d["is_road"] = d.FUNCION.astype(str).str.upper().str.startswith("TRANSP")
d = d[(d.yr >= 2004) & (d.yr <= 2019) & d.ubigeo.notna() & (d.cost > 0)].copy()
d["reg"] = (d.ubigeo // 10000).astype(int)

# ---------- (1) REGION-YEAR ----------
g = d.groupby(["reg", "yr"]).apply(lambda x: pd.Series(dict(
        inv_total=x.cost.sum(), inv_nonroad=x.loc[~x.is_road, "cost"].sum(),
        inv_road=x.loc[x.is_road, "cost"].sum())), include_groups=False).reset_index()
g["ln_nonroad"] = np.log(g.inv_nonroad.clip(lower=1)); g["nonroad_share"] = g.inv_nonroad / g.inv_total.clip(lower=1)
g["ln_road"] = np.log(g.inv_road.clip(lower=1))
# region cartel intensity + onset, from district panel (cz_decay district-level, cartel_treat_year)
p = pd.read_csv(PANEL)[["ubigeo", "reg_id", "cz_decay", "cartel_treat_year"]].drop_duplicates("ubigeo")
p["reg"] = (p.ubigeo // 10000).astype(int)
rc = p.groupby("reg").agg(reg_cz=("cz_decay", "sum"),
                          reg_treat=("cartel_treat_year", lambda s: s[s > 0].min() if (s > 0).any() else 0)).reset_index()
rc["reg_cz_z"] = rc.reg_cz / rc.reg_cz.std()
m = g.merge(rc, on="reg", how="left")
m["post"] = ((m.reg_treat > 0) & (m.yr >= m.reg_treat + 2)).astype(int)
m["czp"] = m.reg_cz_z * m.post
print("REGION-YEAR: regions", m.reg.nunique(), "| obs", len(m))
for y in ["ln_nonroad", "nonroad_share", "ln_road"]:
    s = m.dropna(subset=[y, "czp"]).copy()
    mod = smf.ols(f"{y} ~ czp + C(reg) + C(yr)", data=s).fit(cov_type="cluster", cov_kwds={"groups": s["reg"]})
    print(f"  {y:15s}: reg-cartel x post = {mod.params.get('czp',np.nan):+.4f} (p={mod.pvalues.get('czp',np.nan):.3f}, N={len(s)})")

# ---------- (2) NATIONAL sector, descriptive ----------
nat = d.groupby(["yr", "is_road"]).cost.sum().unstack().rename(columns={True: "road", False: "nonroad"})
nat["road_share"] = nat.road / (nat.road + nat.nonroad)
print("\nNATIONAL by year (S/ bn): road | nonroad | road share")
for yr, r in nat.iterrows():
    print(f"  {int(yr)}: {r.road/1e9:5.1f} | {r.nonroad/1e9:5.1f} | {r.road_share:.2f}")
print(f"corr(road, nonroad) across years: {nat.road.corr(nat.nonroad):+.2f}  (negative would hint sector crowd-out)")
