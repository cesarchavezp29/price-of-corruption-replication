# -*- coding: utf-8 -*-
r"""Does the tender-level adjudication ever disagree with an offer-derived label?

The manuscript's household treatment is the tender-level label (tipo_proceso), which is what
build_anexo2_road_match.py carries into anexo2_road_processes.csv and from there into the matched design.
Anexo 2 also carries an offer-level flag, tipo_oferta. If a tender-level and an offer-derived label ever
disagreed, treatment assignment would depend on which was used and the household results would need rerunning.

Offer-derived label, defined the only two defensible ways:
  ANY  a tender is colluded if any of its offers is flagged collusive
  MODE a tender is colluded if the modal offer flag is collusive

Reports the cross-tab and counts the disagreements that reach the 63 geocoded tenders, the 43 baseline
matched pairs and the 18 tighter pairs.
"""
import os, re, sys
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

XL = (r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021"
      r"\indecopi_resolution_080_2021_verified_database.xlsx")
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"
STA = r"D:\Investigacion\LavaJato\data\processed\stata"
DOC = r"D:\Investigacion\LavaJato\docs"

a = pd.read_excel(XL, sheet_name="Anexo2_571")
a = a[a.tipo_proceso.isin(["Coludido", "Competitivo"])]

g = a.groupby("procedimiento").agg(
    tender_label=("tipo_proceso", lambda s: s.mode().iat[0]),
    n_tender_labels=("tipo_proceso", "nunique"),
    n_offers=("tipo_oferta", "size"),
    n_flagged=("tipo_oferta", lambda s: int((s == 1).sum())),
    n_unflagged=("tipo_oferta", lambda s: int((s == 0).sum())),
).reset_index()

g["offer_any"] = g.n_flagged.gt(0).map({True: "Coludido", False: "Competitivo"})
g["offer_mode"] = (g.n_flagged > g.n_unflagged).map({True: "Coludido", False: "Competitivo"})
g["dis_any"] = g.tender_label != g.offer_any
g["dis_mode"] = g.tender_label != g.offer_mode

print(f"tenders in Anexo 2 with an adjudicated tender label: {len(g)}")
print(f"tenders whose tender label is not constant across offers: {int(g.n_tender_labels.gt(1).sum())}")
print()
print("cross-tab, tender-level label against the ANY-offer rule")
print(pd.crosstab(g.tender_label, g.offer_any).to_string())
print()
print("cross-tab, tender-level label against the MODAL-offer rule")
print(pd.crosstab(g.tender_label, g.offer_mode).to_string())
print()
print(f"disagreements, ANY rule  : {int(g.dis_any.sum())}")
print(f"disagreements, MODAL rule: {int(g.dis_mode.sum())}")

g.to_csv(os.path.join(DOC, "label_agreement_crosstab.csv"), index=False, encoding="utf-8")

# ---- how far does any disagreement travel into the estimation samples? ----
def norm(s):
    s = str(s).upper().replace(" ", "").replace("LPN", "LP").replace("LPI", "LP")
    m = re.match(r"^(LP|AMC|ADS|ADP)[\.\-]?(\d+)[\.\-](\d{4})", s)
    return f"{m.group(1)}-{int(m.group(2))}-{m.group(3)}" if m else None

g["key"] = g.procedimiento.map(norm)
bad = set(g.loc[g.dis_any | g.dis_mode, "key"].dropna())
print()
gc = pd.read_csv(os.path.join(B, "anexo2_geocoded_ab.csv"))
gc["key"] = gc.proc.map(norm)
print(f"geocoded tenders (A and B): {len(gc)} | with a label disagreement: "
      f"{int(gc.key.isin(bad).sum())}")

for tag, lab in (("g0", "baseline, 43 pairs"), ("g4", "tighter, 18 pairs")):
    st = pd.read_csv(os.path.join(STA, f"stacked_matched_{tag}.csv"), usecols=["pair", "cmp_proc"])
    pairs = st.drop_duplicates("pair")
    pairs = pairs.assign(key=pairs.cmp_proc.map(norm))
    print(f"{lab}: {pairs.pair.nunique()} pairs | comparison roads with a disagreement: "
          f"{int(pairs.key.isin(bad).sum())}")

print()
if not (g.dis_any.any() or g.dis_mode.any()):
    print("VERDICT: the two labels never disagree. Treatment assignment is identical either way, so no "
          "estimate changes and the fix is textual only.")
else:
    print("VERDICT: disagreements exist. Check whether any reach the estimation samples above before "
          "deciding on re-estimation.")
