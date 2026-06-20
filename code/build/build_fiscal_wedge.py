r"""build_fiscal_wedge.py -- referee §3/§9 Part I: the FISCAL WEDGE.

The referee's core pivot: stop calling the overrun "the rent". Measure instead the excess fiscal
COST of the documented-bribe projects -- initial vs final recognized investment, the absolute excess
in dollars, renegotiations, and (for the road concessions) post-revelation addenda. This is the
"bribed projects cost more" half of the cost-effectiveness paper. Purely descriptive accounting.

Classification (referee §7): "no documented bribe" is NOT "clean". Three buckets:
  2 confirmed bribe (Campos soborno_legal=1)
  1 judicially implicated, no project-specific payment (soborno_legal_o_media=1 but legal=0)
  0 no documented evidence
Source: odebrecht_campos_peru.csv (Campos et al. 2021) + OSITRAN addenda timeline (front1_addenda.md).
Output: data/processed/lavajato/fiscal_wedge.csv, fiscal_wedge_bucket.csv
"""
from pathlib import Path
import pandas as pd

LJ = Path(r"D:\Investigacion\LavaJato\data\processed\lavajato")
df = pd.read_csv(LJ / "odebrecht_campos_peru.csv")

df["excess_usd_m"] = df["costo_fin_usd_m"] - df["inv_ini_usd_m"]
df["status3"] = 0
df.loc[df["soborno_legal_o_media"] == 1, "status3"] = 1
df.loc[df["soborno_legal"] == 1, "status3"] = 2
LAB = {0: "no documented evidence", 1: "implicated, no project payment", 2: "confirmed bribe"}
df["status_label"] = df["status3"].map(LAB)

# post-revelation addenda, from OSITRAN performance reports (front1_addenda.md). Keyed to the road SPVs.
addenda = {
    "IIRSA Norte": (7, 1),                # Adenda 7 = 3-jul-2016 (post)
    "IIRSA Sur Tramo 2": (8, 0),          # last 2010
    "IIRSA Sur Tramo 3": (7, 0),          # last 2015
    "Metro de Lima Linea 1 Tramo I": (0, 0),
    "Metro de Lima Linea 1 Tramo II": (0, 0),
}
df["n_addenda"] = df["proyecto"].map(lambda p: addenda.get(p, (None, None))[0])
df["addenda_post2016"] = df["proyecto"].map(lambda p: addenda.get(p, (None, None))[1])

cols = ["proyecto", "sector", "status3", "status_label", "inv_ini_usd_m", "costo_fin_usd_m",
        "excess_usd_m", "sobrecosto_pct", "n_reneg", "soborno_usd_m", "n_addenda", "addenda_post2016"]
df[cols].sort_values(["status3", "excess_usd_m"], ascending=[False, False]).to_csv(
    LJ / "fiscal_wedge.csv", index=False)

g = df.groupby("status_label", sort=False).agg(
    n=("proyecto", "size"),
    inv_ini_total=("inv_ini_usd_m", "sum"),
    costo_fin_total=("costo_fin_usd_m", "sum"),
    excess_total=("excess_usd_m", "sum"),
    overrun_mean=("sobrecosto_pct", "mean"),
    overrun_median=("sobrecosto_pct", "median"),
    reneg_mean=("n_reneg", "mean"),
).reindex([LAB[2], LAB[1], LAB[0]])
g["excess_per_project"] = g["excess_total"] / g["n"]
g.to_csv(LJ / "fiscal_wedge_bucket.csv")

print("=== FISCAL WEDGE by documented-bribe status ===")
pd.set_option("display.width", 160, "display.max_columns", 20)
print(g.round(1))
print("\nExcess fiscal cost (final - initial recognized investment), US$m:")
for lab in [LAB[2], LAB[1], LAB[0]]:
    print(f"  {lab:34s}: n={int(g.loc[lab,'n']):2d}  "
          f"I0={g.loc[lab,'inv_ini_total']:8.0f}  I1={g.loc[lab,'costo_fin_total']:8.0f}  "
          f"excess={g.loc[lab,'excess_total']:7.0f}  (mean overrun {g.loc[lab,'overrun_mean']:.0f}%)")
conf, none = g.loc[LAB[2]], g.loc[LAB[0]]
print(f"\nConfirmed-bribe projects ran ${conf['excess_total']:.0f}M over initial investment "
      f"({conf['overrun_mean']:.0f}% mean), vs ${none['excess_total']:.0f}M "
      f"({none['overrun_mean']:.0f}%) for projects with no documented evidence.")
