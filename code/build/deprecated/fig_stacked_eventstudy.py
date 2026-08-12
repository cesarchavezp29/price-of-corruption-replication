# DEPRECATED, do not run.
# Superseded by code/stata/gen_stacked_event_study.do and code/stata/fig_event_studies.do, which are
# the authoritative sources for docs/stacked_event_study.csv and figures/fig_stacked_eventstudy.
# This script emitted only income and consumption, so rerunning it dropped the poverty series from
# Figure 9 while leaving "Poverty rate" in the legend. The event studies are estimated in Stata, where
# the rest of the matched design lives.

# -*- coding: utf-8 -*-
r"""Event study from the matched road-package stacked DiD (Stata/reghdfe output, single reference year -1,
window -4 to +4). One plot, house palette (fig_style_lj), 95% CI bands, reference year -1 pinned at zero.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import fig_style_lj as fs
fs.apply(12)
d = pd.read_csv(r"D:\Investigacion\LavaJato\docs\stacked_event_study.csv")
OUT = [r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures\fig_stacked_eventstudy.png",
       r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures\fig_stacked_eventstudy.pdf",
       r"D:\Investigacion\LavaJato\paper\figures\fig_stacked_eventstudy.png"]

fig, ax = plt.subplots(figsize=(8.0, 4.6))
ax.axvspan(0.5, 4.5, color=fs.NEUTRAL, alpha=0.06)               # post window
SERIES = [("l_gas", fs.WIN, "consumption", "o", -0.16),
          ("l_ing", fs.ACCENT, "income", "s", 0.0),
          ("pov_rate", fs.GREEN, "poverty", "^", 0.16)]
for y, c, lab, mk, off in SERIES:
    s = d[d.outcome == y].sort_values("evt")
    ax.errorbar(s.evt.values + off, s.coef, yerr=1.96 * s.se, fmt=mk, color=c, ecolor=c,
                elinewidth=1.2, capsize=2.5, markersize=8, markeredgecolor="white",
                markeredgewidth=0.8, label=lab)
ax.axhline(0, color=fs.NEUTRAL, lw=0.9)
ax.axvline(-1, color=fs.NEUTRAL, ls="--", lw=0.8)
ax.set_xlabel("years since the road tender was let")
ax.set_ylabel("effect (log points; poverty in rate points)")
ax.set_xticks(range(-4, 5))
ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.17),
          markerscale=1.0, handletextpad=0.5, columnspacing=2.2)
fig.tight_layout()
for o in OUT:
    fig.savefig(o, dpi=300, bbox_inches="tight")
plt.close(fig)
print("wrote fig_stacked_eventstudy.png/.pdf")
