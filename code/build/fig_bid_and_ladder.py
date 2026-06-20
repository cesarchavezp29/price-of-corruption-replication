# -*- coding: utf-8 -*-
r"""Two manuscript figures: (1) bid-distribution overcharge signature (winning bid as % of reference value,
colluded vs competitive -- the Porter-Zona signature), (2) FE-ladder coefficient plot for the colluded-vs-
competitive household contrast (stable point estimate, widening CI). Paper style: navy/cranberry, no in-figure
title, spines off, PNG 300dpi into the Overleaf clone figures dir.
"""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
XL = r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021\indecopi_resolution_080_2021_verified_database.xlsx"
OUT = r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures"
NAVY, CRAN, GREY = "#1f3b63", "#a01441", "#888888"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

# ---------- (1) bid distribution ----------
a2 = pd.read_excel(XL, sheet_name="Anexo2_571")
a2["bp"] = pd.to_numeric(a2.bid_calc_pct, errors="coerce")
a2["won"] = a2.ganador.astype(str).str.contains("anad", case=False, na=False)
b = a2[(a2.bp > 40) & (a2.bp < 160) & a2.won]
col = b[b.tipo_proceso == "Coludido"].bp
cmp = b[b.tipo_proceso == "Competitivo"].bp
fig, ax = plt.subplots(figsize=(8.2, 4.6))
bins = np.arange(60, 145, 5)
ax.hist(col, bins=bins, density=True, color=CRAN, alpha=0.55, label=f"Colluded (median {col.median():.0f}%)")
ax.hist(cmp, bins=bins, density=True, color=NAVY, alpha=0.55, label=f"Competitive (median {cmp.median():.0f}%)")
ax.axvline(col.median(), color=CRAN, lw=1.6); ax.axvline(cmp.median(), color=NAVY, lw=1.6)
ax.axvline(100, color=GREY, ls="--", lw=0.9)
ax.text(99.0, ax.get_ylim()[1]*0.40, "reference value", color=GREY, fontsize=9, ha="right", va="center", rotation=90)
ax.set_xlabel("winning bid as percent of reference value")
ax.set_ylabel("density")
ax.set_xlim(60, 140)
ax.legend(frameon=False, fontsize=9.5, loc="upper left")
fig.tight_layout(); fig.savefig(OUT + r"\fig_bid_distribution.png", dpi=300); plt.close(fig)
print("wrote fig_bid_distribution.png | colluded n", len(col), "cmp n", len(cmp))

# ---------- (2) FE-ladder coefficient plot ----------
# consumption colluded vs competitive across the geographic FE ladder (coef x100, 95% CI from se=b/|t|, t from p)
def se_from(b, p):
    from scipy.stats import norm
    t = norm.ppf(1 - p/2.0)
    return abs(b)/t if t > 0 else np.nan
rows = [  # (label, col_b, col_p, cmp_b, cmp_p)
    ("Department\n$\\times$year", -0.024, 0.024, -0.004, 0.805),
    ("Province\n$\\times$year",   -0.018, 0.220,  0.002, 0.935),
    ("Within both-arm\nprovinces", -0.049, 0.153, 0.019, 0.021),
]
x = np.arange(len(rows))
cb = np.array([r[1] for r in rows])*100; cse = np.array([se_from(r[1], r[2]) for r in rows])*100
mb = np.array([r[3] for r in rows])*100; mse = np.array([se_from(r[3], r[4]) for r in rows])*100
fig, ax = plt.subplots(figsize=(8.2, 4.6))
ax.axhline(0, color=GREY, lw=0.8)
ax.errorbar(x-0.07, cb, yerr=1.96*cse, fmt="o", color=CRAN, ms=6, capsize=3, lw=1.5, label="Colluded exposure")
ax.errorbar(x+0.07, mb, yerr=1.96*mse, fmt="s", color=NAVY, ms=6, capsize=3, lw=1.5, label="Competitive exposure")
ax.set_xticks(x); ax.set_xticklabels([r[0] for r in rows])
ax.set_ylabel("effect on log consumption (percent)")
ax.legend(frameon=False, fontsize=9.5, loc="lower left")
fig.tight_layout(); fig.savefig(OUT + r"\fig_fe_ladder.png", dpi=300); plt.close(fig)
print("wrote fig_fe_ladder.png")
