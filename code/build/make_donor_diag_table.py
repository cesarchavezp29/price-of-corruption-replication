# -*- coding: utf-8 -*-
r"""Appendix table: how much the matched estimate depends on any single comparison road."""
import os
import pandas as pd

DOC = r"D:\Investigacion\LavaJato\docs"
OUTS = [r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\tables\t_donor_diag.tex",
        r"D:\Investigacion\LavaJato\paper2\tables\t_donor_diag.tex"]

d = pd.read_csv(os.path.join(DOC, "appendix_donor_diagnostics.csv"))
L, N, E = d[d.block == "LOO"], d[d.block == "NOREP"], d[d.block == "LEADS"]
COLS = ["l_ing", "l_gas", "pov_rate"]
BS = chr(92) * 2

rows = []
A = rows.append
A(r"\begin{tabular}{lccc}")
A(r"\toprule")
A(r" & Log income & Log consumption & Poverty rate " + BS)
A(r"\midrule")

full = [L[(L.outcome == o) & (L.detail == "full")].b.iat[0] for o in COLS]
A("Reported matched estimate & " + " & ".join(f"${x:.4f}$" for x in full) + " " + BS)
A(r"\addlinespace")

lo = [L[(L.outcome == o) & (L.detail != "full")].b.min() for o in COLS]
hi = [L[(L.outcome == o) & (L.detail != "full")].b.max() for o in COLS]
A("Leave-one-comparison-road-out range & "
  + " & ".join(f"$[{a:.4f},\,{b:.4f}]$" for a, b in zip(lo, hi)) + " " + BS)
pmax = [L[(L.outcome == o) & (L.detail != "full")].p.max() for o in COLS]
A(r"\quad largest $p$-value across refits & " + " & ".join(f"{x:.3f}" for x in pmax) + " " + BS)
A(r"\addlinespace")

nb = [N[N.outcome == o].b.iat[0] for o in COLS]
ns = [N[N.outcome == o].se.iat[0] for o in COLS]
npv = [N[N.outcome == o].p.iat[0] for o in COLS]
A("Matching without replacement & " + " & ".join(f"${x:.4f}$" for x in nb) + " " + BS)
A(" & " + " & ".join(f"({x:.4f})" for x in ns) + " " + BS)
A(r"\quad $p$-value & " + " & ".join(f"{x:.3f}" for x in npv) + " " + BS)
A(r"\addlinespace")

for lab, key in (("Lead $k=-4$", "evm4"), ("Lead $k=-3$", "evm3"), ("Lead $k=-2$", "evm2")):
    b = [E[(E.outcome == o) & (E.detail == key)].b.iat[0] for o in COLS]
    p = [E[(E.outcome == o) & (E.detail == key)].p.iat[0] for o in COLS]
    A(lab + " & " + " & ".join(f"${x:.4f}$ [{y:.3f}]" for x, y in zip(b, p)) + " " + BS)
jp = [E[(E.outcome == o) & (E.detail == "joint")].p.iat[0] for o in COLS]
A(r"\quad joint $p$, pair-clustered & " + " & ".join(f"{x:.3f}" for x in jp) + " " + BS)

# joint pre-period test at the comparison-road level, wild cluster bootstrap
R = pd.read_csv(os.path.join(DOC, "reest_road_joint_pretrend.csv"))
for rule, lab in (("baseline", r"\quad joint $p$, road bootstrap & "),
                  ("tighter", r"\quad \quad tighter rule & ")):
    w = [R[(R.rule == rule) & (R.outcome == o) & (R.test == "joint_road_w")].p.iat[0] for o in COLS]
    A(lab + " & ".join(f"{x:.3f}" for x in w) + " " + BS)

A(r"\bottomrule")
A(r"\end{tabular}")

txt = "\n".join(rows) + "\n"
for p in OUTS:
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
print(txt)
