# -*- coding: utf-8 -*-
r"""Faber (2014) decomposition of the Lava Jato corridor null: is the average null hiding redistribution toward
better-connected nodes? (1) node interaction -- do provincial-capital districts gain relative to the periphery?
(2) crossed (corridor passes through) vs adjacent catchment. District + region-by-year FE, corridor-clustered
(only 10 corridors -> inference weak, point estimates are the content). Outcomes printed for results_lavajato.
"""
import pandas as pd, numpy as np, statsmodels.formula.api as smf
d = pd.read_csv(r"D:\Investigacion\LavaJato\data\processed\stata\household_ma_panel_cartel.csv")
d["post"] = ((d.gvar_open > 0) & (d.year >= d.gvar_open)).astype(int)
sd = d.loc[d.dlnMA_cons > 0, "dlnMA_cons"].std(); d["zc"] = d.dlnMA_cons / sd; d["zc_post"] = d.zc * d.post
d["capital"] = (d.ubigeo % 100 == 1).astype(int)           # provincial-capital district = connected node
e = d[d.exposed == 1].copy()
e["zc_post_cap"] = e.zc_post * e.capital
e["zc_post_cross"] = e.zc_post * e.crossed
print("exposed districts", e.ubigeo.nunique(), "| provincial-capital nodes", int(e[e.capital == 1].ubigeo.nunique()), "| corridors", e.corr_id.nunique())
for y in ["l_ing", "l_gas"]:
    s = e.dropna(subset=[y]).copy()
    m = smf.ols(f"{y} ~ zc_post + zc_post_cap + C(ubi_id) + C(reg_id):C(year)", data=s).fit(cov_type="cluster", cov_kwds={"groups": s["corr_id"]})
    print(f"  {y} NODE : periphery {m.params['zc_post']:+.3f}(p{m.pvalues['zc_post']:.2f}) | capital-extra {m.params['zc_post_cap']:+.3f}(p{m.pvalues['zc_post_cap']:.2f})")
    m2 = smf.ols(f"{y} ~ zc_post + zc_post_cross + C(ubi_id) + C(reg_id):C(year)", data=s).fit(cov_type="cluster", cov_kwds={"groups": s["corr_id"]})
    print(f"  {y} CROSS: adjacent {m2.params['zc_post']:+.3f}(p{m2.pvalues['zc_post']:.2f}) | crossed-extra {m2.params['zc_post_cross']:+.3f}(p{m2.pvalues['zc_post_cross']:.2f})")
