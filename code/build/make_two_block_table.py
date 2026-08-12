# -*- coding: utf-8 -*-
r"""Rebuild Table 10 from the current estimation, with the comparison-road bootstrap alongside.

The baseline column had drifted from the code that generates it, in the same way Table 9's had.
"""
import os, sys
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DOC = r"D:\Investigacion\LavaJato\docs"
OUTS = [r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\tables\t_two_block.tex",
        r"D:\Investigacion\LavaJato\paper2\tables\t_two_block.tex"]

T = pd.read_csv(os.path.join(DOC, "two_block_timing.csv"))
W = pd.read_csv(os.path.join(DOC, "reest_two_block_wild.csv"))
BS = chr(92) * 2

LAB = [("l_ing", "Log household income"), ("l_gas", "Log household consumption"),
       ("pov_rate", "Poverty rate"), ("l_labinc_pc", "Log labour income per adult"),
       ("l_indinc", "Log independent earnings")]
RULES = [("g4", "tighter", "Tighter match"), ("g0", "baseline", "Baseline match")]

L = []
A = L.append
A(r"\begin{tabular}{lccc}")
A(r"\toprule")
A(r" & Early post-tender & Expected-delivery & Equality " + BS)
A(r" & $k=0,1$ & $k=2,3,4$ & $p$ " + BS)
A(r"\midrule")
for tag, rule, head in RULES:
    A(r"\multicolumn{4}{l}{\textit{" + head + r"}}" + BS + "[2pt]")
    for y, lab in LAB:
        t = T[(T.tag == tag) & (T.outcome == y)]
        w = W[(W.rule == rule) & (W.outcome == y)]
        if t.empty:
            continue
        be, bl = t.b_con.iat[0], t.b_mat.iat[0]
        se, sl = f"{abs(be):.3f}", f"{abs(bl):.3f}"
        ge = "+" if be > 0 else "$-$"
        gl = "+" if bl > 0 else "$-$"
        pe = f"({t.p_con.iat[0]:.3f}) [{t.pr_con.iat[0]:.3f}]"
        pl = f"({t.p_mat.iat[0]:.3f}) [{t.pr_mat.iat[0]:.3f}]"
        we = f"\\{{{w.p_early_w.iat[0]:.3f}\\}}" if not w.empty else ""
        wl = f"\\{{{w.p_late_w.iat[0]:.3f}\\}}" if not w.empty else ""
        eq = f"{t.p_equal.iat[0]:.3f}"
        eqw = f" \\{{{w.p_equal.iat[0]:.3f}\\}}" if not w.empty else ""
        A(rf"\quad {lab} & {ge}{se} & {gl}{sl} & {eq}{eqw} " + BS)
        A(rf" & {pe} {we} & {pl} {wl} & " + BS)
    if tag != "g0":
        A(r"\addlinespace")
A(r"\bottomrule")
A(r"\end{tabular}")

txt = "\n".join(L) + "\n"
for p in OUTS:
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
print(txt)
