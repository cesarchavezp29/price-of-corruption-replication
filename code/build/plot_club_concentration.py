# -*- coding: utf-8 -*-
r"""Cartel role concentration (replaces the network): diverging horizontal bars, top firms. Cover-bidder
processes to the left, won processes to the right. No in-figure title (caption in .tex). Shared style.
Output paper/figures/fig_club_concentration.pdf/png.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import fig_style_lj as fs
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
fs.apply(12)
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"
OUT = r"D:\Investigacion\LavaJato\paper\figures"
OVERLEAF = r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures"
NAVY, CRAN = fs.WIN, fs.ACCENT   # match the manuscript palette (won navy, cover cranberry)

exp = pd.read_csv(os.path.join(B, "firm_exposure_indecopi.csv"))
d = exp.copy()
d["total"] = d.n_won + d.n_cover_bidder
d = d.sort_values("total").tail(14)
y = range(len(d))
fig, ax = plt.subplots(figsize=(7.6, 5.6))
ax.barh(y, d.n_won, color=NAVY, label="processes won", zorder=3, height=0.7)
ax.barh(y, -d.n_cover_bidder, color=CRAN, label="cover-bidder processes", zorder=3, height=0.7)
ax.axvline(0, color=fs.AXIS, lw=0.9)
# value labels at bar ends
for i, (w, c) in enumerate(zip(d.n_won, d.n_cover_bidder)):
    if w > 0:
        ax.text(w + 0.4, i, str(int(w)), va="center", ha="left", fontsize=9.5, color=NAVY)
    if c > 0:
        ax.text(-c - 0.4, i, str(int(c)), va="center", ha="right", fontsize=9.5, color=CRAN)
ax.set_yticks(list(y)); ax.set_yticklabels(d.firm_canonical)
mx = int(max(d.n_won.max(), d.n_cover_bidder.max()))
ax.set_xlim(-mx - 4, mx + 4)
ax.set_xticks([t for t in range(-((mx // 5) * 5 + 5), (mx // 5) * 5 + 6, 5)])
ax.set_xticklabels([str(abs(t)) for t in range(-((mx // 5) * 5 + 5), (mx // 5) * 5 + 6, 5)])
ax.set_xlabel("cover-bidder processes            processes won")
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.10), ncol=2)
ax.grid(axis="x", color=fs.GRID, lw=0.7, zorder=0)
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_club_concentration.pdf"), bbox_inches="tight")
fig.savefig(os.path.join(OUT, "fig_club_concentration.png"), bbox_inches="tight")
fig.savefig(os.path.join(OVERLEAF, "fig_club_concentration.pdf"), bbox_inches="tight")
fig.savefig(os.path.join(OVERLEAF, "fig_club_concentration.png"), dpi=300, bbox_inches="tight")
plt.close(fig)
print("[concentration] top", len(d), "firms")
