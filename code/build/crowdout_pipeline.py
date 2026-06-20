# -*- coding: utf-8 -*-
r"""Fiscal crowd-out test (#2) on MEF Invierte.pe project data (DETALLE_INVERSIONES.csv): did exposure to
colluded road tenders displace OTHER local public investment? The overcharge comes from the public budget, so
the proximate margin is whether cartelized districts executed less NON-transport investment (water, education,
health) after exposure. District x year panel of investment-initiation by function, merged to cartel exposure.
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
d = d[(d.yr >= 2004) & (d.yr <= 2019) & d.ubigeo.notna() & (d.cost > 0)]

g = d.groupby(["ubigeo", "yr"]).apply(lambda x: pd.Series(dict(
        inv_total=x.cost.sum(), inv_nonroad=x.loc[~x.is_road, "cost"].sum(),
        inv_road=x.loc[x.is_road, "cost"].sum())), include_groups=False).reset_index()
g["ln_nonroad"] = np.log(g.inv_nonroad.clip(lower=1))
g["nonroad_share"] = g.inv_nonroad / g.inv_total.clip(lower=1)

p = pd.read_csv(PANEL)[["ubigeo", "year", "reg_id", "cz_decay", "cartel_treat_year"]].drop_duplicates(["ubigeo", "year"])
m = g.rename(columns={"yr": "year"}).merge(p, on=["ubigeo", "year"], how="left")
m = m.dropna(subset=["reg_id"])
m["post"] = ((m.cartel_treat_year > 0) & (m.year >= m.cartel_treat_year + 2)).astype(int)
sd = m.loc[m.cz_decay > 0, "cz_decay"].std()
m["cz"] = m.cz_decay / sd if sd and sd > 0 else 0.0
m["cz_post"] = m.cz * m.post
m["regyr"] = m.reg_id.astype(str) + "_" + m.year.astype(str)
m.to_csv(r"D:\Investigacion\LavaJato\data\processed\stata\crowdout_panel.csv", index=False)
print("district-year cells", len(m), "| districts", m.ubigeo.nunique(), "| years", int(m.year.min()), "-", int(m.year.max()))

m["ln_road"] = np.log(m.inv_road.clip(lower=1)); m["ln_total"] = np.log(m.inv_total.clip(lower=1))
for y in ["ln_nonroad", "nonroad_share", "ln_road", "ln_total"]:
    s = m.dropna(subset=[y, "cz_post"]).copy()
    mod = smf.ols(f"{y} ~ cz_post + C(ubigeo) + C(regyr)", data=s).fit(cov_type="cluster", cov_kwds={"groups": s["reg_id"]})
    b, pv = mod.params.get("cz_post", np.nan), mod.pvalues.get("cz_post", np.nan)
    tag = "[negative = crowd-out]" if y in ("ln_nonroad", "nonroad_share") else "[validation: exposure->road]"
    print(f"  {y:15s}: colluded-exposure x post = {b:+.4f} (p={pv:.3f}, N={len(s)})  {tag}")
