# DEPRECATED, do not run.
# Superseded by code/stata/gen_stacked_event_study.do and code/stata/fig_event_studies.do, which are
# the authoritative sources for docs/stacked_event_study.csv and figures/fig_stacked_eventstudy.
# This script emitted only income and consumption, so rerunning it dropped the poverty series from
# Figure 9 while leaving "Poverty rate" in the legend. The event studies are estimated in Stata, where
# the rest of the matched design lives.

# -*- coding: utf-8 -*-
r"""Main matched road-package stacked DiD outputs for the manuscript:
  - aggregate DiD (consumption, income, poverty), two-way FE, district-clustered
  - within-pair event study with a ROBUST reference (average of -4,-3,-2), the defensible normalization
  - the event-study figure (house style)
Numbers printed here feed the main table; figure goes to the Overleaf clone.
"""
import os, warnings
import pandas as pd, numpy as np, pyfixest as pf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fig_style_lj as fs
warnings.filterwarnings("ignore"); fs.apply(12)
STA = r"D:\Investigacion\LavaJato\data\processed\stata"
st = pd.read_csv(os.path.join(STA, "stacked_matched_pairs.csv"))

# ---- aggregate DiD ----
print("=== AGGREGATE (post = event year >= 2) ===")
agg = {}
for y in ["l_gas", "l_ing", "pov_rate"]:
    m = pf.feols(f"{y} ~ treat_post | dp + py", data=st, vcov={"CRV1": "ubigeo"})
    b, se = m.coef()["treat_post"], m.se()["treat_post"]
    agg[y] = (b, se, b / se)
    print(f"  {y:9s} {b:+.4f} ({se:.4f})  t={b/se:+.2f}  N={int(m._N)}")
print("  districts:", st.ubigeo.nunique(), "pairs:", st.pair.nunique(), "anchors:", st.cmp_proc.nunique() if 'cmp_proc' in st else 'NA')

# ---- event study, reference = average of -4,-3,-2 ----
def es(y, omit):
    s = st.copy(); evs = sorted(e for e in s.evt.unique() if e not in omit); names = []
    for k in evs:
        nm = f"e_{'m' if k<0 else 'p'}{abs(int(k))}"; s[nm] = (s.evt == k) * s.near_colluded; names.append((k, nm))
    m = pf.feols(f"{y} ~ " + " + ".join(n for _, n in names) + " | dp + py", data=s, vcov={"CRV1": "ubigeo"})
    co, se = m.coef(), m.se()
    return pd.DataFrame([(k, co.get(n, np.nan), se.get(n, np.nan)) for k, n in names], columns=["evt", "coef", "se"])

REF = (-4, -3, -2)
rows = []
for y in ["l_gas", "l_ing"]:
    d = es(y, REF); d["outcome"] = y; rows.append(d)
    for k in REF:
        rows.append(pd.DataFrame([dict(evt=k, coef=0.0, se=0.0, outcome=y)]))
ES = pd.concat(rows, ignore_index=True).sort_values(["outcome", "evt"])
ES.to_csv(r"D:\Investigacion\LavaJato\docs\stacked_event_study.csv", index=False, encoding="utf-8")

# ---- figure ----
fig, ax = plt.subplots(figsize=(8.4, 4.8))
for y, c, lab, off in [("l_gas", fs.WIN, "consumption", -0.08), ("l_ing", fs.ACCENT, "income", 0.08)]:
    s = ES[(ES.outcome == y) & (~ES.evt.isin(REF))].sort_values("evt")
    ax.errorbar(s.evt.values + off, s.coef, yerr=1.96 * s.se, fmt="o", color=c, ecolor=c,
                elinewidth=1.2, capsize=2, markersize=4, label=lab)
ax.axvspan(-4.5, -1.5, color=fs.NEUTRAL, alpha=0.12)                  # reference periods -4,-3,-2
ax.axvspan(1.5, 8.5, color=fs.NEUTRAL, alpha=0.06)                    # post window (>=2)
ax.text(-3, ax.get_ylim()[1] * 0.86, "reference", ha="center", fontsize=9, color=fs.NEUTRAL, fontstyle="italic")
ax.axhline(0, color=fs.NEUTRAL, lw=0.9)
ax.set_xlabel("years since the road tender was let")
ax.set_ylabel("colluded minus matched competitive, log points")
ax.set_xticks(range(-6, 9, 2)); ax.legend(frameon=False, loc="lower left")
fig.tight_layout()
for o in [r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures\fig_stacked_eventstudy.png",
          r"D:\Investigacion\LavaJato\paper\figures\fig_stacked_eventstudy.png"]:
    fig.savefig(o, dpi=300, bbox_inches="tight")
plt.close(fig)
print("\nevent study (robust reference avg -4,-3,-2):")
for y in ["l_gas", "l_ing"]:
    s = ES[(ES.outcome == y) & (~ES.evt.isin(REF))]
    print(f"  {y}:", {int(r.evt): f"{r.coef:+.3f}(t{r.coef/r.se:+.1f})" for _, r in s.iterrows() if r.se > 0})
print("wrote fig_stacked_eventstudy.png + stacked_event_study.csv")
