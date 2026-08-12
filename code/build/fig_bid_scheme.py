# -*- coding: utf-8 -*-
r"""The cover-bid scheme, from the actual bids Indecopi records in Anexo 2. Example tenders shown as rows; each
dot is a bid as a percent of the reference value, the winner marked. In colluded tenders the winner sits at or
above the reference value with cover bids stacked above it; in competitive tenders the winner gives a discount
and the bids spread below. No in-figure title. Output: fig_bid_scheme.png in the Overleaf clone.
"""
import pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fig_style_lj as fs
fs.apply(10)
XL = r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021\indecopi_resolution_080_2021_verified_database.xlsx"
OUT = r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures\fig_bid_scheme.png"
OUT_PDF = r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures\fig_bid_scheme.pdf"
NAVY, CRAN, GREY = fs.WIN, fs.ACCENT, fs.NEUTRAL

a = pd.read_excel(XL, sheet_name="Anexo2_571")
a["bp"] = pd.to_numeric(a.bid_calc_pct, errors="coerce")
a["won"] = a.ganador.astype(str).str.contains("anad", case=False, na=False)
a = a[(a.bp > 40) & (a.bp < 160)]
g = a.groupby("procedimiento")
cand = []
for pid, d in g:
    n = d.bp.notna().sum(); tipo = d.tipo_proceso.dropna().mode()
    win = d[d.won].bp.dropna()
    if 3 <= n <= 8 and len(tipo) and len(win):
        cand.append((pid, tipo.iloc[0], n, d, win.min()))
# colluded examples where the winner sits at/above the reference value (the cover-bid pattern);
# competitive examples where the winner gives a discount
col = [c[:4] for c in cand if c[1] == "Coludido" and c[4] >= 100][:4]
cmp = [c[:4] for c in cand if c[1] == "Competitivo" and c[4] <= 98][:4]
rows = cmp[::-1] + col[::-1]   # competitive at bottom, colluded at top

fig, ax = plt.subplots(figsize=(9, 5.4))
ax.axvline(100, color=GREY, ls="--", lw=1.0)
ax.text(100.3, -0.45, "reference value", color=GREY, fontsize=8.5, rotation=90, va="bottom")
for i, (pid, tipo, n, d) in enumerate(rows):
    c = CRAN if tipo == "Coludido" else NAVY
    bids = d.dropna(subset=["bp"])
    for _, r in bids.iterrows():
        if r.won:
            ax.scatter(r.bp, i, s=150, marker="*", color=c, zorder=3, edgecolors="white", linewidths=0.6)
        else:
            ax.scatter(r.bp, i, s=55, marker="o", facecolors="none", edgecolors=c, linewidths=1.6, zorder=2)
    lo, hi = bids.bp.min(), bids.bp.max()
    ax.plot([lo, hi], [i, i], color=c, alpha=0.25, lw=1.2, zorder=1)
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([("colluded" if t == "Coludido" else "competitive") + f"  ({n} bids)" for _, t, n, _ in rows])
ax.set_xlabel("bid as percent of reference value")
ax.set_ylim(-0.6, len(rows) - 0.4)
# legend
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([0],[0],marker="*",color="w",markerfacecolor=GREY,markersize=13,label="winning bid"),
                   Line2D([0],[0],marker="o",color="w",markerfacecolor="none",markeredgecolor=GREY,markersize=9,label="cover / losing bid")],
          frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.10), ncol=2)
fig.tight_layout(); fig.savefig(OUT, dpi=300, bbox_inches="tight")
fig.savefig(OUT_PDF, bbox_inches="tight"); plt.close(fig)
print("wrote fig_bid_scheme.png |", len(col), "colluded +", len(cmp), "competitive example tenders")
