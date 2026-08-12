# -*- coding: utf-8 -*-
r"""Rebuild Table 9 from the current estimation, with three levels of inference.

The published baseline column had drifted from the code that generates it: only weekly hours still matched.
This regenerates every cell from reest_labor_wild.do, and adds the wild cluster bootstrap over the competitive
comparison roads, which is the inference the household estimates already use at this cluster count.
"""
import os, sys
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DOC = r"D:\Investigacion\LavaJato\docs"
OUTS = [r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\tables\t_labor_incidence.tex",
        r"D:\Investigacion\LavaJato\paper2\tables\t_labor_incidence.tex"]

d = pd.read_csv(os.path.join(DOC, "reest_labor_wild.csv"))
BS = chr(92) * 2

BLOCKS = [
    ("Household aggregates", [("l_ing", r"Log household income", 3),
                              ("l_gas", r"Log household consumption", 3)]),
    ("Employment margin", [("emp_rate", r"Employed share, working age", 3),
                           ("hours", r"Weekly hours, employed", 2),
                           ("selfemp_sh", r"Self-employed share", 3)]),
    ("Earnings margin", [("l_labinc_pc", r"Log labour income per adult", 3),
                         ("l_labinc_emp", r"Log labour income, employed", 3),
                         ("l_depinc", r"\quad dependent earnings", 3),
                         ("l_indinc", r"\quad independent earnings", 3)]),
]


def cell(rule, y, dec):
    r = d[(d.rule == rule) & (d.outcome == y)]
    if r.empty:
        return "", ""
    b, pp, pr, pw = r.b.iat[0], r.p_pair.iat[0], r.p_road.iat[0], r.p_wild.iat[0]
    sign = "+" if b > 0 else "$-$"
    est = f"{sign}{abs(b):.{dec}f}"
    return est, f"{pp:.3f}\\,[{pr:.3f}]\\,\\{{{pw:.3f}\\}}"


L = []
A = L.append
A(r"\begin{tabular}{lcccc}")
A(r"\toprule")
A(r" & \multicolumn{2}{c}{Tighter match} & \multicolumn{2}{c}{Baseline match} " + BS)
A(r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}")
A(r"Outcome & Estimate & $p$ & Estimate & $p$ " + BS)
A(r"\midrule")
for head, rows in BLOCKS:
    A(r"\multicolumn{5}{l}{\textit{" + head + r"}}" + BS + "[2pt]")
    for y, lab, dec in rows:
        et, pt = cell("tighter", y, dec)
        eb, pb = cell("baseline", y, dec)
        pre = "" if lab.startswith(r"\quad") else r"\quad "
        A(f"{pre}{lab} & {et} & {pt} & {eb} & {pb} " + BS)
    if head != "Earnings margin":
        A(r"\addlinespace")
A(r"\midrule")
A(r"Matched pairs & \multicolumn{2}{c}{18} & \multicolumn{2}{c}{43} " + BS)
A(r"Competitive comparison roads & \multicolumn{2}{c}{6} & \multicolumn{2}{c}{8} " + BS)
A(r"\bottomrule")
A(r"\end{tabular}")

txt = "\n".join(L) + "\n"
for p in OUTS:
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)

print(txt)
print("survives the wild bootstrap at 10 percent under BOTH rules:")
for y in d.outcome.unique():
    s = d[d.outcome == y]
    if len(s) == 2 and (s.p_wild < 0.10).all():
        print("  ", y, list(s.p_wild.round(3)))
