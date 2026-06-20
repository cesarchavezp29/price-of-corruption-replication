# -*- coding: utf-8 -*-
r"""ROC validation of collusion screens against Indecopi's adjudicated label (Section 7).
Continuous screens scored per tender on the FULL set of 145 classified tenders: winner bid level, bid dispersion
(low CV, with single-bid tenders carrying their literal zero dispersion), thin competition (fewer bidders).
Reports AUC, a bootstrap CI on the AUC gap, and a DeLong test, all on the full set. Saves fig_screens_roc.png.
Paper style: navy/cranberry, no in-figure title.
"""
import pandas as pd, numpy as np
from math import erf, sqrt
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
XL = r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021\indecopi_resolution_080_2021_verified_database.xlsx"
OUT = r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures\fig_screens_roc.png"
NAVY, CRAN, GREY = "#1f3b63", "#a01441", "#888888"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

a = pd.read_excel(XL, sheet_name="Anexo2_571")
a["bp"] = pd.to_numeric(a.bid_calc_pct, errors="coerce")
a["won"] = a.ganador.astype(str).str.contains("anad", case=False, na=False)
a = a[(a.bp > 40) & (a.bp < 160)]
def agg(d):
    bids = d.bp.dropna().values; win = d[d.won].bp.dropna()
    return pd.Series(dict(tipo=d.tipo_proceso.dropna().mode().iloc[0] if not d.tipo_proceso.dropna().mode().empty else None,
        nbids=len(bids), winpct=win.min() if len(win) else np.nan,
        cv=np.std(bids) / np.mean(bids) if len(bids) > 1 and np.mean(bids) > 0 else np.nan))
t = a.groupby("procedimiento").apply(agg, include_groups=False).reset_index()
t = t[t.tipo.isin(["Coludido", "Competitivo"])].dropna(subset=["winpct"])
y = (t.tipo == "Coludido").astype(int).values

# full-set scores: single-bid tenders carry their literal zero dispersion (CV=0), so all 145 enter every screen
lvl = t.winpct.values.astype(float)
disp = -np.nan_to_num(t.cv.values.astype(float), nan=0.0)
comp = -t.nbids.values.astype(float)

def roc_auc(score):
    # standard cumulative ROC with correct tie handling (one point per unique score -> diagonal across ties),
    # so the trapezoidal area equals the Mann-Whitney rank AUC
    s = np.asarray(score, float); m = ~np.isnan(s); s = s[m]; yy = y[m]
    P, N = yy.sum(), (1 - yy).sum()
    order = np.argsort(-s); s = s[order]; z = yy[order]
    tp = np.cumsum(z); fp = np.cumsum(1 - z)
    keep = np.r_[np.diff(s) != 0, True]   # last index within each tied block
    tpr = np.r_[0.0, tp[keep] / P]; fpr = np.r_[0.0, fp[keep] / N]
    return fpr, tpr, float(np.trapezoid(tpr, fpr))

fig, ax = plt.subplots(figsize=(6.4, 6.0))
out = {}
for sc, c, lab in [(lvl, CRAN, "Winner bid level"), (disp, NAVY, "Bid dispersion"), (comp, GREY, "Thin competition")]:
    fpr, tpr, auc = roc_auc(sc); out[lab] = auc
    ax.plot(fpr, tpr, color=c, lw=2, label=f"{lab} (AUC {auc:.2f})")
ax.plot([0, 1], [0, 1], ls="--", color=GREY, lw=0.9)
ax.set_xlabel("false positive rate"); ax.set_ylabel("true positive rate")
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.legend(frameon=False, fontsize=10, loc="lower right")
fig.tight_layout(); fig.savefig(OUT, dpi=300); plt.close(fig)
print("N", len(t), "| full-set AUC:", {k: round(v, 3) for k, v in out.items()})

# rank-AUC + dispersion on the multi-bid subset (where the screen is naturally computable) for transparency
def rauc(score, yy):
    s = np.asarray(score, float); m = ~np.isnan(s); s = s[m]; z = yy[m]
    pos, neg = s[z == 1], s[z == 0]
    if not len(pos) or not len(neg): return np.nan
    r = pd.Series(np.concatenate([pos, neg])).rank().values
    return (r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))
disp_sub = -t.cv.values.astype(float)  # NaN on single-bid -> rauc drops them (multi-bid subset)
print(f"dispersion AUC: full-set {rauc(disp, y):.3f} | multi-bid subset {rauc(disp_sub, y):.3f}  "
      f"(single-bid tenders: {int(np.isnan(t.cv.values.astype(float)).sum())} of {len(t)})")

# bootstrap the AUC gap over tenders (full set, 5000 reps)
rng = np.random.default_rng(20260619); n = len(t); gld, glc = [], []
for _ in range(5000):
    idx = rng.integers(0, n, n); yy = y[idx]
    if yy.sum() in (0, len(yy)): continue
    gld.append(rauc(lvl[idx], yy) - rauc(disp[idx], yy)); glc.append(rauc(lvl[idx], yy) - rauc(comp[idx], yy))
gld, glc = np.array(gld), np.array(glc)
print(f"AUC gap level-dispersion: mean {gld.mean():+.3f}  95% CI [{np.percentile(gld,2.5):+.3f},{np.percentile(gld,97.5):+.3f}]  p(gap<=0)={(gld<=0).mean():.4f}")
print(f"AUC gap level-thin:       mean {glc.mean():+.3f}  95% CI [{np.percentile(glc,2.5):+.3f},{np.percentile(glc,97.5):+.3f}]  p(gap<=0)={(glc<=0).mean():.4f}")

# DeLong test for correlated AUCs (full set)
def delong(scores, yy):
    yy = np.asarray(yy); pos = yy == 1; neg = yy == 0; m, n = pos.sum(), neg.sum()
    V10 = np.zeros((len(scores), m)); V01 = np.zeros((len(scores), n))
    for k, s in enumerate(scores):
        s = np.asarray(s, float); X = s[pos][:, None]; Y = s[neg][None, :]
        H = (X > Y).astype(float) + 0.5 * (X == Y)
        V10[k] = H.mean(axis=1); V01[k] = H.mean(axis=0)
    S = np.atleast_2d(np.cov(V10, bias=False)) / m + np.atleast_2d(np.cov(V01, bias=False)) / n
    return V10.mean(axis=1), S
def delong_pair(s1, s2, yy):
    auc, S = delong([s1, s2], yy); L = np.array([1.0, -1.0]); var = L @ S @ L
    z = (auc[0] - auc[1]) / sqrt(var); return auc, z, 2 * (1 - 0.5 * (1 + erf(abs(z) / sqrt(2))))
for nm, s2 in [("dispersion", disp), ("thin", comp)]:
    auc_, z_, p_ = delong_pair(lvl, s2, y)
    print(f"DeLong level vs {nm:10s}: AUC {auc_[0]:.3f} vs {auc_[1]:.3f}  z={z_:.2f}  p={p_:.4f}")
