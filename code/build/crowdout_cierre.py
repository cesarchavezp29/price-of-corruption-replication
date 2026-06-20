# -*- coding: utf-8 -*-
r"""Crowd-out robustness on COMPLETED investment (CIERRE_INVERSIONES.csv): same test as crowdout_pipeline.py but
the outcome is executed/closed investment (DEVEN_ACUMULADO) dated by physical completion, rather than initiated
project cost. Does colluded-cartel exposure displace completed NON-transport investment in the district?
"""
import pandas as pd, numpy as np, statsmodels.formula.api as smf
CIE = r"D:\Investigacion\LavaJato\CIERRE_INVERSIONES.csv"
PANEL = r"D:\Investigacion\LavaJato\data\processed\stata\household_ma_panel_cartel.csv"

d = pd.read_csv(CIE, sep=None, engine="python", encoding="latin-1")
d.columns = [c.strip().strip("﻿").strip('"') for c in d.columns]
d["ubigeo"] = pd.to_numeric(d.UBIGEO, errors="coerce")
d["amt"] = pd.to_numeric(d.DEVEN_ACUMULADO, errors="coerce")
yr = pd.to_datetime(d.CULMINA_EJEC_FISICA, errors="coerce", dayfirst=True).dt.year
yr2 = pd.to_datetime(d.FEC_CIERRE, errors="coerce", dayfirst=True).dt.year
d["yr"] = yr.fillna(yr2)
d["is_road"] = d.FUNCION.astype(str).str.upper().str.startswith("TRANSP")
d = d[(d.yr >= 2004) & (d.yr <= 2019) & d.ubigeo.notna() & (d.amt > 0)]
print("completed projects used", len(d), "| districts", d.ubigeo.nunique(), "| executed total", round(d.amt.sum()/1e9, 1), "B")

g = d.groupby(["ubigeo", "yr"]).apply(lambda x: pd.Series(dict(
        inv_total=x.amt.sum(), inv_nonroad=x.loc[~x.is_road, "amt"].sum(),
        inv_road=x.loc[x.is_road, "amt"].sum())), include_groups=False).reset_index()
g["ln_nonroad"] = np.log(g.inv_nonroad.clip(lower=1)); g["nonroad_share"] = g.inv_nonroad / g.inv_total.clip(lower=1)
g["ln_road"] = np.log(g.inv_road.clip(lower=1))

p = pd.read_csv(PANEL)[["ubigeo", "year", "reg_id", "cz_decay", "cartel_treat_year"]].drop_duplicates(["ubigeo", "year"])
m = g.rename(columns={"yr": "year"}).merge(p, on=["ubigeo", "year"], how="left").dropna(subset=["reg_id"])
m["post"] = ((m.cartel_treat_year > 0) & (m.year >= m.cartel_treat_year + 2)).astype(int)
sd = m.loc[m.cz_decay > 0, "cz_decay"].std(); m["cz"] = m.cz_decay / sd if sd and sd > 0 else 0.0
m["cz_post"] = m.cz * m.post; m["regyr"] = m.reg_id.astype(str) + "_" + m.year.astype(str)
print("district-year cells", len(m), "| years", int(m.year.min()), "-", int(m.year.max()))
for y in ["ln_nonroad", "nonroad_share", "ln_road"]:
    s = m.dropna(subset=[y, "cz_post"]).copy()
    mod = smf.ols(f"{y} ~ cz_post + C(ubigeo) + C(regyr)", data=s).fit(cov_type="cluster", cov_kwds={"groups": s["reg_id"]})
    print(f"  {y:15s}: colluded-exposure x post = {mod.params.get('cz_post',np.nan):+.4f} (p={mod.pvalues.get('cz_post',np.nan):.3f}, N={len(s)})")
