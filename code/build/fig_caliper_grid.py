# -*- coding: utf-8 -*-
r"""Caliper-ladder figure: sign and magnitude of the matched estimate across a monotone loose-to-tight grid.
One plot per file (house rule), no in-figure titles, captions live in the .tex."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import fig_style_lj as fs

RES = r"D:\Investigacion\LavaJato\docs\caliper_grid_results.csv"
OUTDIR = r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures"
fs.apply(11)

d = pd.read_csv(RES)
LAB = {"g0": "400 km\nno value cap", "g1": "300 km\n1.20", "g2": "250 km\n1.00",
       "g3": "250 km\n0.80", "g4": "200 km\n0.80", "g5": "150 km\n0.80"}
ORDER = ["g0", "g1", "g2", "g3", "g4", "g5"]
PANEL = {"l_ing": ("income", fs.WIN, "fig_caliper_income"),
         "l_gas": ("consumption", fs.ACCENT, "fig_caliper_cons"),
         "pov_rate": ("poverty rate", fs.GREEN, "fig_caliper_pov")}

for outcome, (nice, col, fname) in PANEL.items():
    s = d[d.outcome == outcome].set_index("tag").loc[ORDER]
    x = np.arange(len(ORDER))
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    ax.axhline(0, color=fs.NEUTRAL, lw=1, zorder=1)
    ax.vlines(x, s.lo_pair, s.hi_pair, color=col, lw=1.6, zorder=2)
    # the reported rule (g4) drawn filled, the rest hollow
    rep = np.array([t == "g4" for t in ORDER])
    ax.scatter(x[~rep], s.b.values[~rep], s=42, facecolors="white", edgecolors=col, lw=1.6, zorder=3)
    ax.scatter(x[rep], s.b.values[rep], s=52, color=col, zorder=4)
    for xi, (bi, npair) in enumerate(zip(s.b.values, s.npair.values)):
        ax.annotate(f"{int(npair)}", (xi, bi), textcoords="offset points", xytext=(0, -14),
                    ha="center", fontsize=8, color=fs.NEUTRAL)
    ax.set_xticks(x)
    ax.set_xticklabels([LAB[t] for t in ORDER], fontsize=8)
    ax.set_xlabel("matching caliper: geographic bound and log reference-value bound")
    ax.set_ylabel(f"effect on {nice}")
    ax.set_xlim(-0.5, len(ORDER) - 0.5)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUTDIR, f"{fname}.{ext}"), bbox_inches="tight")
    plt.close(fig)
    print("wrote", fname)
print("done")
