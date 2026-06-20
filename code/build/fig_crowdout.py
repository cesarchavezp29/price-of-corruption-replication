# -*- coding: utf-8 -*-
r"""Crowd-out coefficient plot for the incidence paragraph: effect of colluded-cartel exposure on public
investment, by function (road vs non-road) and margin (district, region). Non-road effects straddle zero (no
crowd-out); road effects are positive (validation that exposure captures road activity). Paper style.
"""
import pandas as pd, numpy as np, statsmodels.formula.api as smf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
DET = r"D:\Investigacion\LavaJato\DETALLE_INVERSIONES.csv"
PANEL = r"D:\Investigacion\LavaJato\data\processed\stata\household_ma_panel_cartel.csv"
OUT = r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures\fig_crowdout.png"
NAVY, CRAN, GREY = "#1f3b63", "#a01441", "#888888"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

d = pd.read_csv(DET, sep=None, engine="python", encoding="latin-1")
d.columns = [c.strip().strip("﻿").strip('"') for c in d.columns]
d["ubigeo"] = pd.to_numeric(d.UBIGEO, errors="coerce"); d["cost"] = pd.to_numeric(d.COSTO_ACTUALIZADO, errors="coerce")
d["yr"] = pd.to_datetime(d.FEC_INI_EJECUCION, errors="coerce", dayfirst=True).dt.year
d["is_road"] = d.FUNCION.astype(str).str.upper().str.startswith("TRANSP")
d = d[(d.yr >= 2004) & (d.yr <= 2019) & d.ubigeo.notna() & (d.cost > 0)].copy()
d["reg"] = (d.ubigeo // 10000).astype(int)

def coef(level):
    key = ["ubigeo", "yr"] if level == "district" else ["reg", "yr"]
    g = d.groupby(key).apply(lambda x: pd.Series(dict(nr=x.loc[~x.is_road, "cost"].sum(), rd=x.loc[x.is_road, "cost"].sum())), include_groups=False).reset_index()
    g["ln_nonroad"] = np.log(g.nr.clip(lower=1)); g["ln_road"] = np.log(g.rd.clip(lower=1))
    if level == "district":
        p = pd.read_csv(PANEL)[["ubigeo", "year", "reg_id", "cz_decay", "cartel_treat_year"]].drop_duplicates(["ubigeo", "year"])
        m = g.rename(columns={"yr": "year"}).merge(p, on=["ubigeo", "year"], how="left").dropna(subset=["reg_id"])
        m["post"] = ((m.cartel_treat_year > 0) & (m.year >= m.cartel_treat_year + 2)).astype(int)
        m["cz"] = m.cz_decay / m.loc[m.cz_decay > 0, "cz_decay"].std(); m["czp"] = m.cz * m.post
        m["fe2"] = m.reg_id.astype(str) + "_" + m.year.astype(str); fe, clu = "C(ubigeo) + C(fe2)", "reg_id"
    else:
        p = pd.read_csv(PANEL)[["ubigeo", "cz_decay", "cartel_treat_year"]].drop_duplicates("ubigeo"); p["reg"] = (p.ubigeo // 10000).astype(int)
        rc = p.groupby("reg").agg(cz=("cz_decay", "sum"), tr=("cartel_treat_year", lambda s: s[s > 0].min() if (s > 0).any() else 0)).reset_index()
        rc["cz"] = rc.cz / rc.cz.std(); m = g.merge(rc, on="reg", how="left")
        m["post"] = ((m.tr > 0) & (m.yr >= m.tr + 2)).astype(int); m["czp"] = m.cz * m.post
        fe, clu = "C(reg) + C(yr)", "reg"
    out = {}
    for y in ["ln_nonroad", "ln_road"]:
        s = m.dropna(subset=[y, "czp"]).copy()
        r = smf.ols(f"{y} ~ czp + {fe}", data=s).fit(cov_type="cluster", cov_kwds={"groups": s[clu]})
        ci = r.conf_int().loc["czp"]; out[y] = (r.params["czp"], ci[0], ci[1])
    return out

rows = []
for lvl in ["district", "region"]:
    c = coef(lvl)
    rows.append((f"Non-road, {lvl}", *c["ln_nonroad"], CRAN))
    rows.append((f"Road, {lvl}", *c["ln_road"], NAVY))

fig, ax = plt.subplots(figsize=(7.4, 4.2))
ax.axvline(0, color=GREY, lw=0.9, ls="--")
for i, (lab, b, lo, hi, col) in enumerate(rows):
    ax.errorbar(b, i, xerr=[[b - lo], [hi - b]], fmt="o", color=col, ms=7, capsize=4, lw=1.6)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows]); ax.set_ylim(-0.5, len(rows) - 0.5)
ax.set_xlabel("effect of colluded exposure on log public investment")
fig.tight_layout(); fig.savefig(OUT, dpi=300); plt.close(fig)
for lab, b, lo, hi, _ in rows: print(f"  {lab:22s} {b:+.3f} [{lo:+.3f},{hi:+.3f}]")
print("wrote", OUT)
