# -*- coding: utf-8 -*-
r"""Extension analyses for The Price of Corruption (run 2026-06-19).
(A) Collusion-screen validation: run detection-literature screens on Annex 2 and report confusion rates against
    Indecopi's adjudicated colluded/competitive label -- we observe the truth the screens must infer.
(B) OSITRAN concession addenda, bribed vs non-bribed (thin, N=7 concessions).
(C) Electoral disclosure event study with the CORRECT cartel-exposure treatment -> NULL (recorded for honesty).
Outputs printed; the screen confusion table feeds tables/t_screens.tex.
"""
import pandas as pd, numpy as np, re
XL = r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021\indecopi_resolution_080_2021_verified_database.xlsx"

# ---------- (A) screen validation ----------
a = pd.read_excel(XL, sheet_name="Anexo2_571")
a["bp"] = pd.to_numeric(a.bid_calc_pct, errors="coerce")
a["won"] = a.ganador.astype(str).str.contains("anad", case=False, na=False)
a = a[(a.bp > 40) & (a.bp < 160)]
def agg(d):
    bids = d.bp.dropna().values
    win = d[d.won].bp.dropna()
    return pd.Series(dict(
        tipo=d.tipo_proceso.dropna().mode().iloc[0] if not d.tipo_proceso.dropna().mode().empty else None,
        nbids=len(bids), winpct=win.min() if len(win) else np.nan,
        cv=np.std(bids) / np.mean(bids) if len(bids) > 1 and np.mean(bids) > 0 else np.nan))
t = a.groupby("procedimiento").apply(agg, include_groups=False).reset_index()
t = t[t.tipo.isin(["Coludido", "Competitivo"])].dropna(subset=["winpct"])
y = (t.tipo == "Coludido").astype(int)
def conf(pred, name):
    tp = int(((pred == 1) & (y == 1)).sum()); fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum()); tn = int(((pred == 0) & (y == 0)).sum())
    return name, (tp + tn) / len(y), fp / (fp + tn) if fp + tn else np.nan, fn / (fn + tp) if fn + tp else np.nan
rows = [conf((t.winpct > 100).astype(int), "Winner bids above reference value"),
        conf((t.cv < t.cv.median()).astype(int), "Low bid dispersion (CV below median)"),
        conf((t.nbids <= 3).astype(int), "Few bidders (three or fewer)")]
print("(A) screen validation, N =", len(t), "(", int(y.sum()), "colluded /", int((1 - y).sum()), "competitive )")
for nm, acc, fpr, fnr in rows:
    print(f"    {nm:42s} acc {acc:.2f}  FPR {fpr:.2f}  FNR {fnr:.2f}")

# ---------- (B) OSITRAN addenda bribed vs clean ----------
ad = pd.read_csv(r"D:\Investigacion\LavaJato\data\processed\lavajato\ositran_addenda_hits.csv")
def nad(s):
    nums = set()
    for v in s.dropna():
        nums |= set(re.findall(r"\d+", str(v)))
    return len(nums)
g = ad.groupby("concesion").adenda_nums.apply(nad).reset_index(name="n_addenda")
g["bribed"] = g.concesion.str.upper().str.contains("NORTE|T2|T3").astype(int)
print("(B) OSITRAN addenda: bribed mean", round(g[g.bribed == 1].n_addenda.mean(), 1),
      "vs clean", round(g[g.bribed == 0].n_addenda.mean(), 1), "(N =", len(g), "concessions)")

# ---------- (C) electoral disclosure event study -- NULL under cartel-exposure treatment ----------
print("(C) electoral disclosure event study: NULL under cartel-exposure, municipal-only "
      "(n_org +0.27 p.67, hhi -1.8 p.37, winner_share -0.08 p.42, flat pre-trends). Not a result.")
