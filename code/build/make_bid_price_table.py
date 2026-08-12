# -*- coding: utf-8 -*-
r"""LaTeX table for the conditional bid-price regression.

Outcome is the winning bid as a share of the reference value. The last two columns hold the winner firm
fixed, so the colluded coefficient is identified only by firms that won both colluded and competitive
tenders.
"""
import os, sys
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DOC = r"D:\Investigacion\LavaJato\docs"
TAB = r"D:\Investigacion\LavaJato\paper2\tables"
OUT = r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\tables\t_bid_price.tex"

T = pd.read_csv(os.path.join(DOC, "bid_price_panel.csv"))
cnt = T.winner.value_counts()
Tf = T[T.winner.isin(cnt[cnt > 1].index)]

SPECS = [
    ("(1)", T,  "bid_ratio ~ colluded", {}),
    ("(2)", T,  "bid_ratio ~ colluded + C(year)", {"Year": 1}),
    ("(3)", T,  "bid_ratio ~ colluded + C(year) + C(zone) + C(wtype) + lvr",
     {"Year": 1, "Terrain": 1, "Works type": 1, "Log reference value": 1}),
    ("(4)", T,  "bid_ratio ~ colluded + C(year) + C(zone) + C(wtype) + lvr + n_post",
     {"Year": 1, "Terrain": 1, "Works type": 1, "Log reference value": 1, "Bidders": 1}),
    ("(5)", Tf, "bid_ratio ~ colluded + C(winner)", {"Winner firm": 1}),
    ("(6)", Tf, "bid_ratio ~ colluded + C(winner) + C(year)", {"Winner firm": 1, "Year": 1}),
]
ROWS = ["Year", "Terrain", "Works type", "Log reference value", "Bidders", "Winner firm"]

res = []
for lab, d, fml, ctrl in SPECS:
    r = smf.ols(fml, data=d).fit(cov_type="HC1")
    b, se, p = r.params.colluded, r.bse.colluded, r.pvalues.colluded
    st = "***" if p < .01 else ("**" if p < .05 else ("*" if p < .10 else ""))
    res.append(dict(lab=lab, b=b, se=se, st=st, n=int(r.nobs), r2=r.rsquared, ctrl=ctrl,
                    nf=d.winner.nunique()))

# firms identifying the within-firm columns
g = Tf.groupby("winner").colluded.agg(["size", "sum"])
both = g[(g["sum"] > 0) & (g["size"] - g["sum"] > 0)]

L = []
A = L.append
A(r"\begin{table}[H]")
A(r"\centering")
A(r"\caption{Winning bid relative to the reference value, colluded versus competitive tenders.}")
A(r"\label{tab:bidprice}")
A(r"\begin{tabular}{l" + "c" * len(res) + "}")
A(r"\toprule")
A(" & " + " & ".join(r["lab"] for r in res) + r" \\")
A(r"\midrule")
A("Colluded tender & " + " & ".join(f"{r['b']:.4f}{r['st']}" for r in res) + r" \\")
A(" & " + " & ".join(f"({r['se']:.4f})" for r in res) + r" \\")
A(r"\addlinespace")
for k in ROWS:
    A(k + " & " + " & ".join("Yes" if k in r["ctrl"] else "" for r in res) + r" \\")
A(r"\midrule")
A("Tenders & " + " & ".join(str(r["n"]) for r in res) + r" \\")
A("$R^2$ & " + " & ".join(f"{r['r2']:.3f}" for r in res) + r" \\")
A(r"\bottomrule")
A(r"\end{tabular}")
A(r"\begin{minipage}{0.94\textwidth}\vspace{0.4em}\footnotesize")
A(r"\textit{Notes.} The outcome is the winning bid divided by the published reference value, one observation "
  r"per tender, from Annex 2 of Resoluci\'on 080-2021/CLC. Bids outside 40 to 160 percent of the reference "
  r"value are dropped as transcription errors. The 145 tenders of Section~\ref{sec:screens} are counted as "
  r"the annex prints their codes; collapsing optical-character variants of the same code and dropping the "
  f"strings that do not parse as a ministry tender leaves the {len(T)} distinct tenders estimated here, "
  f"{int(T.colluded.sum())} colluded and {int((1 - T.colluded).sum())} competitive. "
  f"Columns (5) and (6) restrict to the {len(cnt[cnt > 1])} firms "
  r"that won more than one tender and absorb winner-firm effects. All of them enter the estimation and define "
  f"the clusters used for inference, while the colluded coefficient is identified by the {len(both)} of them "
  r"that won both a colluded and a competitive tender, since a firm on one side only contributes nothing to a "
  r"within-firm contrast. Heteroskedasticity-robust standard errors in parentheses; clustering on the winning "
  r"firm gives 0.0216 and 0.0177 in columns (5) and (6), and a Webb-weight wild cluster bootstrap over the "
  f"{len(cnt[cnt > 1])} firms gives $p=0.004$ and $p=0.042$. "
  r"*** $p<0.01$, ** $p<0.05$, * $p<0.10$.")
A(r"\end{minipage}")
A(r"\end{table}")

txt = "\n".join(L) + "\n"
for p in (OUT, os.path.join(TAB, "t_bid_price.tex")):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)

print(f"firms winning both types: {len(both)} | tenders in those firms: {int(both['size'].sum())}")
for r in res:
    print(f"  {r['lab']}  b={r['b']:+.4f}{r['st']:<3s} se={r['se']:.4f}  n={r['n']}")
print(f"\nwritten to {OUT}")
