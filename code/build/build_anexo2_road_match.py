# -*- coding: utf-8 -*-
r"""Build the coludido-vs-competitivo ROAD process set from the CLEAN Anexo 2 database
(indecopi_anexo2_pages_2578_2625_database.xlsx, manually verified). Process-level, restrict to MTC/20 Provias
road works, match to SEACE for the obra (road name) to geocode. Output anexo2_road_processes.csv.
"""
import sys, os, re
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"
SE = r"D:\Investigacion\LavaJato\data\processed\seace"
XL = r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021\indecopi_anexo2_pages_2578_2625_database.xlsx"

d = pd.read_excel(XL, sheet_name="Extracted_Data")
d["proc"] = d.procedimiento.astype(str).str.strip()
d["sub"] = d.proc.str.extract(r"MTC/?(\d+)")[0]
d["num"] = pd.to_numeric(d.proc.str.extract(r"(?:LPN|LP)\D*?(\d+)")[0], errors="coerce")
d["yr"] = pd.to_numeric(d.proc.str.extract(r"-(\d{4})")[0], errors="coerce")

# process level: tipo (modal tipo_proceso), winner, VR, sierra/selva, obra-type, n bidders
def winner(g):
    return "; ".join(sorted(set(g.loc[g.ganador.astype(str).str.contains("anad", na=False), "grupo"].astype(str))))[:60]
pl = d.groupby("proc").agg(
    tipo=("tipo_proceso", lambda s: s.mode().iloc[0] if not s.mode().empty else "?"),
    tipo_oferta=("tipo_oferta", lambda s: s.dropna().mode().iloc[0] if not s.dropna().empty else None),
    sub=("sub", "first"), num=("num", "first"), yr=("yr", "first"), n_bids=("grupo", "size"),
    n_postores=("num_postores", "max"), vr=("valor_referencial", "max"),
    sierra=("zona_sierra", "max"), selva=("zona_selva", "max")).reset_index()
for p, g in d.groupby("proc"):
    pl.loc[pl.proc == p, "winner"] = winner(g)
print("processes:", len(pl), "| tipo:", pl.tipo.value_counts().to_dict())

road = pl[pl["sub"] == "20"].dropna(subset=["num", "yr"]).copy()
road["num"] = road.num.astype(int); road["yr"] = road.yr.astype(int)
print("MTC/20 road processes:", len(road), "| tipo:", road.tipo.value_counts().to_dict())

# SEACE obra for geocoding
t = pd.read_csv(os.path.join(SE, "mtc_tenders_rich.csv"), dtype=str)
t["num"] = pd.to_numeric(t["num"], errors="coerce"); t["yr"] = pd.to_numeric(t["yr"], errors="coerce")
t20 = t[(t.subunit.astype(str).str[:2] == "20") & (t.prefix.astype(str).str.upper().str.startswith("LP"))]
t20 = t20.dropna(subset=["num", "yr"]).drop_duplicates(["num", "yr"])
t20["num"] = t20.num.astype(int); t20["yr"] = t20.yr.astype(int)
m = road.merge(t20[["num", "yr", "obra", "ocid"]], on=["num", "yr"], how="left")
m["process_id"] = m.apply(lambda r: f"LP-{r.num}-{r.yr}/MTC20", axis=1)
m.to_csv(os.path.join(B, "anexo2_road_processes.csv"), index=False, encoding="utf-8")
print("matched to SEACE obra:", int(m.obra.notna().sum()), "/", len(m),
      "| by tipo:", m.groupby("tipo").obra.apply(lambda s: f"{s.notna().sum()}/{len(s)}").to_dict())
print("\nCOMPETITIVO road tenders (control arm) with obra:")
print(m[(m.tipo == "Competitivo") & m.obra.notna()][["process_id", "obra"]].head(30).to_string(index=False))
