# -*- coding: utf-8 -*-
r"""Is the detection result one peculiar procurement episode?

The paper scores three collusion screens against Indecopi's adjudication and finds the winning-bid level
screen far superior to the dispersion screen the literature relies on, AUC 0.87 against 0.50. If that came
from one year or one dominant contractor it would not be a general methodological claim.

Recomputes every screen dropping one award year at a time, then one winning firm at a time. The full-sample
construction reproduces the manuscript's numbers exactly (level 0.877, dispersion 0.500, bidders 0.55),
which is what licenses reading the leave-one-out spread.

Output: docs/screens_loo.csv
"""
import os, re, sys
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

XL = (r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021"
      r"\indecopi_resolution_080_2021_verified_database.xlsx")
DOC = r"D:\Investigacion\LavaJato\docs"
LO, HI = 40.0, 160.0


def auc(y, s):
    y = np.asarray(y, float); s = np.asarray(s, float)
    m = ~np.isnan(s)
    y, s = y[m], s[m]
    if len(set(y)) < 2:
        return np.nan
    r = pd.Series(s).rank().values
    n1, n0 = (y == 1).sum(), (y == 0).sum()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


a = pd.read_excel(XL, sheet_name="Anexo2_571")
a = a[a.bid_calc_pct.between(LO, HI) & a.tipo_proceso.isin(["Coludido", "Competitivo"])]

rows = []
for k, g in a.groupby("procedimiento"):
    w = g[g.ganador.notna()]
    if not len(w):
        continue
    mu = g.bid_calc_pct.mean()
    rows.append(dict(
        tender=k,
        colluded=int(g.tipo_proceso.iat[0] == "Coludido"),
        level=w.bid_calc_pct.iat[0],
        cv=(g.bid_calc_pct.std(ddof=0) / mu) if (mu and len(g) > 1) else 0.0,
        nbid=len(g),
        year=pd.to_datetime(g.fecha_iso, errors="coerce").dt.year.min(),
        winner=str(w.empresa.iat[0]).strip().lower()))
T = pd.DataFrame(rows)
print(f"tenders scored: {len(T)}  ({int(T.colluded.sum())} colluded / {int((1-T.colluded).sum())} competitive)")

SCREENS = [("winning-bid level", lambda d: d.level),
           ("bid dispersion", lambda d: -d.cv),
           ("thin competition", lambda d: -d.nbid)]

print("\nfull sample, reproducing the manuscript:")
base = {}
for name, f in SCREENS:
    base[name] = auc(T.colluded, f(T))
    print(f"  {name:<20s} AUC {base[name]:.3f}")

out = []
for name, f in SCREENS:
    out.append(dict(screen=name, drop_kind="none", dropped="", n=len(T), auc=base[name]))

print("\nleave-one-award-year-out:")
for yr in sorted(T.year.dropna().unique()):
    d = T[T.year != yr]
    if d.colluded.nunique() < 2:
        continue
    vals = {name: auc(d.colluded, f(d)) for name, f in SCREENS}
    print(f"  drop {int(yr)}  n={len(d):3d}  level {vals['winning-bid level']:.3f}  "
          f"dispersion {vals['bid dispersion']:.3f}  bidders {vals['thin competition']:.3f}")
    for name, v in vals.items():
        out.append(dict(screen=name, drop_kind="year", dropped=int(yr), n=len(d), auc=v))

print("\nleave-one-winning-firm-out (firms winning 3 or more tenders):")
cnt = T.winner.value_counts()
for fm in cnt[cnt >= 3].index:
    d = T[T.winner != fm]
    if d.colluded.nunique() < 2:
        continue
    vals = {name: auc(d.colluded, f(d)) for name, f in SCREENS}
    print(f"  drop {fm[:26]:<26s} n={len(d):3d}  level {vals['winning-bid level']:.3f}  "
          f"dispersion {vals['bid dispersion']:.3f}  bidders {vals['thin competition']:.3f}")
    for name, v in vals.items():
        out.append(dict(screen=name, drop_kind="firm", dropped=fm, n=len(d), auc=v))

O = pd.DataFrame(out)
O.to_csv(os.path.join(DOC, "screens_loo.csv"), index=False, encoding="utf-8")

print("\nrange across all leave-one-out refits:")
for name, _ in SCREENS:
    s = O[(O.screen == name) & (O.drop_kind != "none")].auc
    print(f"  {name:<20s} min {s.min():.3f}  max {s.max():.3f}  "
          f"(full sample {base[name]:.3f})")
lvl = O[(O.screen == 'winning-bid level') & (O.drop_kind != 'none')].auc
dis = O[(O.screen == 'bid dispersion') & (O.drop_kind != 'none')].auc
print(f"\nrefits where the level screen still beats dispersion: "
      f"{int((lvl.values > dis.values).sum())} of {len(lvl)}")
