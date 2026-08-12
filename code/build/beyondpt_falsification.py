# -*- coding: utf-8 -*-
r"""Two falsification tests for the Beyond-PT design, both taken from the paper itself.

(1) HELD-OUT PRE-PERIOD. Close comparison groups are selected on t*-1 and t*-2 (S=2). The same ATT
    formula is then applied at t*-3, a pre-treatment period that played no part in the selection. Under
    the paper's Assumption 6 the population distance is exactly zero for a close group, so the level gap
    at t*-3 should also be about zero. A large gap at t*-3 means the selection is fitting sampling noise
    in the two selection periods, i.e. Ghat* is not consistent for G* at these group sizes.

(2) REMARK 3.2 PLACEBO. When more than one close comparison group is found, every close comparison
    group must have the same mean outcome in post-treatment periods. Reported as the spread across close
    groups and a one-way F test.

Nothing here is invented: both are implications the paper states.
"""
import os, sys
import pandas as pd, numpy as np, geopandas as gpd
from shapely.geometry import LineString, Point
from scipy import stats
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_beyondpt import build_groups, panel_block, dist_mean, OUTCOMES, STA, DOC

HGRID = [0.25, 0.50, 0.75, 1.00, 1.50, 2.00, 3.00]
S = 2

mem, ab, contested, n_any = build_groups(False)
pan = pd.read_csv(os.path.join(STA, "household_anexo2_panel.csv"),
                  usecols=["ubigeo", "year"] + OUTCOMES)
pan = pan.merge(mem[["ubigeo", "grp", "tipo", "t_star"]], on="ubigeo", how="inner")
yr_min = int(pan.year.min())
COL = mem[mem.tipo == "Coludido"].groupby("grp").t_star.first()
CMP = mem[mem.tipo == "Competitivo"].groupby("grp").t_star.first()
gsize = mem.groupby("grp").ubigeo.nunique()
umean = pan.groupby(["grp", "year"])[OUTCOMES].mean()
un = pan.groupby(["grp", "year"]).ubigeo.nunique()

rows, plac = [], []
for g, ts in COL.items():
    pre = [ts - 1, ts - 2]
    if min(pre) < yr_min or (ts - 3) < yr_min:
        continue
    ub_t = mem.loc[mem.grp == g, "ubigeo"].unique()
    for y in OUTCOMES:
        Bt = panel_block(pan, ub_t, pre, y)
        if Bt.shape[0] <= S:
            continue
        mu1, S1 = Bt.mean(axis=0), np.atleast_2d(np.cov(Bt, rowvar=False))
        dv = {}
        for c in CMP.index:
            Bc = panel_block(pan, mem.loc[mem.grp == c, "ubigeo"].unique(), pre, y)
            if Bc.shape[0] <= S:
                continue
            dv[c] = dist_mean(mu1, S1, Bc.mean(axis=0), np.atleast_2d(np.cov(Bc, rowvar=False)))
        dv = {k: v for k, v in dv.items() if pd.notna(v)}
        if not dv:
            continue
        for h in HGRID:
            close = [c for c, v in dv.items() if v <= h]
            if not close:
                continue
            wt = np.array([gsize[c] for c in close], float)
            wt = wt / wt.sum()
            # gap at the two SELECTION periods and at the HELD-OUT period t*-3
            out = {}
            for lab, t in (("sel_m1", ts - 1), ("sel_m2", ts - 2), ("held_m3", ts - 3)):
                if (g, t) not in umean.index or any((c, t) not in umean.index for c in close):
                    out[lab] = np.nan
                    continue
                out[lab] = umean.loc[(g, t), y] - sum(w * umean.loc[(c, t), y]
                                                      for c, w in zip(close, wt))
            rows.append(dict(treated=g, outcome=y, h=h, n_close=len(close), **out))

            # Remark 3.2: close comparison groups must agree in post periods
            if len(close) > 1:
                for k in (2, 3, 4):
                    t = ts + k
                    vals = [pan[(pan.grp == c) & (pan.year == t)][y].dropna().values
                            for c in close]
                    vals = [v for v in vals if len(v) > 1]
                    if len(vals) > 1:
                        F, p = stats.f_oneway(*vals)
                        plac.append(dict(treated=g, outcome=y, h=h, k=k,
                                         n_close=len(close), F=F, p=p))

R = pd.DataFrame(rows)
R.to_csv(os.path.join(DOC, "beyondpt_heldout.csv"), index=False)
P = pd.DataFrame(plac)
P.to_csv(os.path.join(DOC, "beyondpt_placebo_rmk32.csv"), index=False)

pd.set_option("display.width", 200)
print("=========== (1) HELD-OUT PRE-PERIOD TEST, S=2 selection on t*-1 and t*-2 ===========")
print("    mean level gap (treated minus weighted close comparisons), by bandwidth\n")
for y in OUTCOMES:
    b = R[R.outcome == y]
    s = b.groupby("h").agg(n=("treated", "nunique"), sel_m1=("sel_m1", "mean"),
                           sel_m2=("sel_m2", "mean"), held_m3=("held_m3", "mean"))
    print(f"--- {y} ---")
    print(s.round(4).to_string())
    print()

print("\n=========== (2) REMARK 3.2 PLACEBO: do close comparison groups agree post-treatment? ===========")
if P.empty:
    print("  no treated road ever had two or more close comparison groups with usable within-group variation")
else:
    for y in OUTCOMES:
        b = P[P.outcome == y]
        if b.empty:
            continue
        s = b.groupby("h").agg(tests=("p", "size"), rej10=("p", lambda v: (v < .10).mean()),
                               rej05=("p", lambda v: (v < .05).mean()), medp=("p", "median"))
        print(f"--- {y} ---")
        print(s.round(3).to_string())
        print()
print("==== beyondpt_falsification DONE ====")
