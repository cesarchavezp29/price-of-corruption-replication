# -*- coding: utf-8 -*-
r"""Procurement-side evidence: conditional bid-price regression and the winning-bid / illicit-benefit link.

Two objects, both at the tender level.

  (1) BID PRICE. bid_ratio_j = winning offer / reference value, from Anexo 2. Regressed on a colluded
      indicator with year, terrain, works-type and log-reference-value controls, and with winner-firm
      fixed effects where the firm is identified.

  (2) ILLICIT BENEFIT. Indecopi's Anexo 3 gives, per firm per process, the beneficio ilicito it used as the
      base for the fine. Scaled by the reference value it becomes comparable to the bid ratio.

      BEFORE plotting either against the other, the script tests whether Anexo 3's benefit is a mechanical
      function of the Anexo 2 bid. If it is, the scatter is tautological and must not be presented as
      corroboration. That test is the first thing reported.

Outputs: docs/bid_price_panel.csv, docs/bid_price_results.txt
"""
import os, re, sys
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

XL = (r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021"
      r"\indecopi_resolution_080_2021_verified_database.xlsx")
DOC = r"D:\Investigacion\LavaJato\docs"
BID_LO, BID_HI = 40.0, 160.0          # OCR plausibility window, as in the established pipeline


def norm(s):
    s = str(s).upper().replace(" ", "").replace("LPN", "LP").replace("LPI", "LP")
    m = re.match(r"^LP[\.\-]?(\d+)[\.\-](\d{4})", s)
    return f"LP-{int(m.group(1))}-{m.group(2)}" if m else None


a2 = pd.read_excel(XL, sheet_name="Anexo2_571")
a3 = pd.read_excel(XL, sheet_name="Anexo3_MultaBase")
a2["key"] = a2.procedimiento.map(norm)
a3["key"] = a3.procedimiento.map(norm)
a2 = a2[a2.key.notna() & a2.bid_calc_pct.between(BID_LO, BID_HI)]

# ---------- tender level ----------
def winrow(g):
    w = g[g.ganador.notna()]
    src = w if len(w) else g.nsmallest(1, "bid_calc_pct")
    r = src.iloc[0]
    return pd.Series(dict(
        bid_ratio=r.bid_calc_pct / 100.0,
        winner=str(r.empresa).strip().lower(),
        tipo=g.tipo_proceso.mode().iat[0] if g.tipo_proceso.notna().any() else np.nan,
        year=pd.to_datetime(g.fecha_iso, errors="coerce").dt.year.min(),
        vr=g.valor_referencial_num.median(),
        n_post=g.num_postores.median(),
        sierra=g.zona_sierra.max(), selva=g.zona_selva.max(),
        mej=g.tipo_obra_mejoramiento.max(), reh=g.tipo_obra_rehabilitacion.max(),
        con=g.tipo_obra_construccion.max(),
        n_offers=len(g)))


T = a2.groupby("key").apply(winrow, include_groups=False).reset_index()
T = T[T.tipo.isin(["Coludido", "Competitivo"]) & T.vr.gt(0) & T.bid_ratio.notna()]
T["colluded"] = (T.tipo == "Coludido").astype(int)
T["lvr"] = np.log(T.vr)
T["zone"] = T.sierra.fillna(0).astype(int) * 2 + T.selva.fillna(0).astype(int)
T["wtype"] = (T.mej.fillna(0).astype(int).astype(str) + T.reh.fillna(0).astype(int).astype(str)
              + T.con.fillna(0).astype(int).astype(str))

ben = (a3.groupby("key")
         .agg(ben=("beneficio_ilicito_pen", "sum"), vr3=("valor_referencial_pen", "first"),
              nfirm=("administrado", "nunique")).reset_index())
T = T.merge(ben, on="key", how="left")
T["ben_ratio"] = T.ben / T.vr
T.to_csv(os.path.join(DOC, "bid_price_panel.csv"), index=False, encoding="utf-8")

out = []
def P(s=""):
    print(s); out.append(str(s))

P("=" * 78)
P(f"tenders: {len(T)}  | colluded {int(T.colluded.sum())}  competitive {int((1-T.colluded).sum())}")
P(f"with Anexo 3 illicit benefit: {int(T.ben.notna().sum())}")
P("")

# ---------- (0) is the illicit benefit mechanical in the bid? ----------
P("---- (0) IS ANEXO 3's ILLICIT BENEFIT A MECHANICAL FUNCTION OF THE ANEXO 2 BID? ----")
m = T[T.ben_ratio.notna() & T.ben_ratio.gt(0) & T.colluded.eq(1)]
P(f"  colluded tenders with a strictly positive benefit: {len(m)}")
if len(m) > 5:
    r = smf.ols("ben_ratio ~ bid_ratio", data=m).fit()
    P(f"  ben_ratio on bid_ratio       : b={r.params.bid_ratio:+.4f} (se {r.bse.bid_ratio:.4f}) "
      f"R2={r.rsquared:.3f}  n={int(r.nobs)}")
    r2 = smf.ols("ben_ratio ~ bid_ratio + lvr", data=m).fit()
    P(f"  adding log reference value   : b={r2.params.bid_ratio:+.4f} R2={r2.rsquared:.3f}")
    P(f"  corr(ben_ratio, bid_ratio)   = {m.ben_ratio.corr(m.bid_ratio):+.3f}")
    P(f"  benefit as share of VR: median {m.ben_ratio.median():.4f}  "
      f"iqr [{m.ben_ratio.quantile(.25):.4f}, {m.ben_ratio.quantile(.75):.4f}]")
    P("  VERDICT: " + ("MECHANICAL, the scatter would be tautological" if r.rsquared > 0.90
                       else "not mechanical, the two are separate measurements"))
P("")

# ---------- (1) conditional bid-price regression ----------
P("---- (1) CONDITIONAL BID-PRICE REGRESSION, outcome = winning bid / reference value ----")
specs = [
    ("raw difference", "bid_ratio ~ colluded"),
    ("+ year FE", "bid_ratio ~ colluded + C(year)"),
    ("+ year, terrain, works type", "bid_ratio ~ colluded + C(year) + C(zone) + C(wtype)"),
    ("+ log reference value", "bid_ratio ~ colluded + C(year) + C(zone) + C(wtype) + lvr"),
    ("+ number of bidders", "bid_ratio ~ colluded + C(year) + C(zone) + C(wtype) + lvr + n_post"),
]
for lab, fml in specs:
    try:
        r = smf.ols(fml, data=T).fit(cov_type="HC1")
        P(f"  {lab:<30s} b={r.params.colluded:+.4f}  se={r.bse.colluded:.4f}  "
          f"p={r.pvalues.colluded:.4f}  n={int(r.nobs)}  R2={r.rsquared:.3f}")
    except Exception as e:
        P(f"  {lab:<30s} FAILED: {e}")

# winner-firm fixed effects, only firms seen more than once
cnt = T.winner.value_counts()
Tf = T[T.winner.isin(cnt[cnt > 1].index)]
P(f"\n  winner-firm FE sample: {len(Tf)} tenders, {Tf.winner.nunique()} firms seen more than once, "
  f"colluded {int(Tf.colluded.sum())} / competitive {int((1-Tf.colluded).sum())}")
if Tf.colluded.nunique() > 1:
    for lab, fml in (("winner-firm FE", "bid_ratio ~ colluded + C(winner)"),
                     ("winner-firm + year FE", "bid_ratio ~ colluded + C(winner) + C(year)")):
        try:
            r = smf.ols(fml, data=Tf).fit(cov_type="HC1")
            P(f"  {lab:<30s} b={r.params.colluded:+.4f}  se={r.bse.colluded:.4f}  "
              f"p={r.pvalues.colluded:.4f}  n={int(r.nobs)}")
        except Exception as e:
            P(f"  {lab:<30s} FAILED: {e}")
else:
    P("  winner-firm FE not estimable: no within-firm variation in colluded status")

P("")
P("---- descriptives ----")
P(T.groupby("tipo").bid_ratio.describe()[["count", "mean", "50%", "std", "min", "max"]].round(4).to_string())

with open(os.path.join(DOC, "bid_price_results.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("\n==== build_bid_price DONE ====")
