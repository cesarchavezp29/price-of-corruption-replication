# -*- coding: utf-8 -*-
"""
Indecopi Resolucion 080-2021/CLC (Expediente 001-2020/CLC) — per-firm sanctions.
ESTIMAND WARNING (Carlos 2026-06-18): this is a cartel/antitrust sanction for bid-rigging
in MTC road public works (Nov-2002..Dec-2016), NOT the effect of paying Lava Jato bribes.
The fine is POST-treatment (severity/size-determined) and must NOT be used as causal exposure.

EXPOSURE LABEL (corrected): cartel duration (conduct_start -> Dec-2016) is a PRE-SANCTION
EXPOSURE INTENSITY -- predetermined w.r.t. the 2021 resolution but NOT exogenous w.r.t. later
outcomes. ConductStart correlates with firm size, age, execution capacity, political
connections, road specialization, historical MTC participation and market power. It can feed
a differential-exposure design Y_ft = b(Duration_f x Post2021_t) + a_f + l_t + e, but b needs
CONDITIONAL parallel trends across firms of differing duration -- to be demonstrated, not
asserted. A better exposure is pre-2016 cartelized-process value over total public-contract
value (ClubShare), built from firm_projects, not simple duration.

Data transcribed from the resolutive section read directly off the PDF:
- SEGUNDO/CUARTO firm roster + conduct periods: pages 2543-2544 (rendered to _pages/tbl_p2543-4.png,
  read visually to avoid OCR column misalignment).
- TERCERO fine table (UIT): pages 2545-2546 (visually confirmed, numbered 1-32).
- SEPTIMO remedial: 5-year competition-compliance program, all firms.
- OCTAVO partial lack-of-responsibility (period reduction): Construcciones Civiles, Montes Hnos,
  San Martin (for periods narrower than the ST imputed).
conduct_start_conf: H = clearly legible/distinctive; M = modal Nov-2002 read, verify against crop.
Output: data/processed/lavajato/indecopi_080_firm_sanctions.csv + indecopi_080_name_crosswalk.csv
"""
import sys, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"

# group, legal_entities (matrix + branch), fine_UIT, conduct_start, conf, economic_group_guess
ROWS = [
 ("Altesa","Altesa Contratistas Generales S.A.",11359.03,"2002-11","H",""),
 ("Andrade Gutierrez","Andrade Gutierrez Engenharia S/A. (+ Sucursal Peru)",22466.91,"2007-12","H","Andrade Gutierrez (BR)"),
 ("Aramsa","Aramayo S.A.C. Contratistas Generales",321.32,"2002-11","H",""),
 ("Conalvias","Conalvias Construcciones S.A.C. (antes S.A.S. Sucursal Peru)",20591.32,"2008-04","H","Conalvias (CO)"),
 ("CASA","Construccion y Administracion S.A.",54500.45,"2008-04","M",""),
 ("Conciviles","Construcciones Civiles S.A. (+ Sucursal Peru)",11495.13,"2006-10","H",""),
 ("Camargo Correa","Construcoes e Comercio Camargo Correa S.A. (+ Sucursal Peru)",16223.86,"2002-11","M","Camargo Correa (BR)"),
 ("Constructora Malaga","Constructora Malaga Hnos. S.A.",31081.31,"2002-11","M",""),
 ("Grupo Odebrecht","CNO S.A. (antes Constructora Norberto Odebrecht S.A.) (+ Sucursal); Odebrecht Peru Ingenieria y Construccion S.A.C.",25350.63,"2004-01","H","Odebrecht (BR)"),
 ("Grupo OHL","Obrascon Huarte Lain S.A. (+ Sucursal Peru)",24881.26,"2009-11","H","OHL (ES)"),
 ("Constructora TP","Constructora TP S.A.C. (antes C. Tizon P. S.A.C.)",3387.62,"2006-11","H","Tizon"),
 ("Upaca","Constructora Upaca S.A.",37.93,"2010-06","H",""),
 ("CyM","Constructores y Mineros Contratistas Generales S.A.C.",19223.52,"2006-10","H",""),
 ("OAS","Construtora OAS S.A. (+ Sucursal Peru)",17717.05,"2002-11","M","OAS (BR)"),
 ("Queiroz Galvao","Construtora Queiroz Galvao S.A. (+ Sucursal Peru)",34640.67,"2010-10","H","Queiroz Galvao (BR)"),
 ("Cosapi","Cosapi S.A.",37107.85,"2008-12","H","Cosapi"),
 ("E. Reyna","Conviales Peru S.A.C. (antes E. Reyna C. S.A.C. Contratistas Generales)",11883.04,"2002-11","M",""),
 ("Eivisac","EIVI S.A.C.",40.26,"2009-12","H",""),
 ("Energoprojekt","Energoprojekt Niskogradnja S.A. (+ Sucursal Peru)",17938.66,"2002-11","M","Energoprojekt (RS)"),
 ("GyM","Cumbra Peru S.A. (antes G y M S.A.)",15203.55,"2002-11","H","Grana y Montero / Aenza"),
 ("Grupo Plaza","Grupo Plaza S.A.",616.24,"2002-11","M",""),
 ("Iccgsa","Ingenieros Civiles y Contratistas Generales S.A.",77265.14,"2002-11","H",""),
 ("Jaccsa","J. Alva Centurion Contratistas Generales S.A.C.",9970.28,"2002-11","M",""),
 ("JCCG","J.C. Contratistas Generales E.I.R.L.",484.18,"2006-11","H",""),
 ("JJC","JJC Contratistas Generales S.A.",9600.83,"2002-11","H","JJC"),
 ("Johesa","Johe S.A.",33465.78,"2002-11","M",""),
 ("Montes Hnos.","Montes Hnos. S.R.L.",3906.24,"2007-01","H",""),
 ("Obrainsa","Obras de Ingenieria S.A.C.",72795.76,"2002-11","H","Obrainsa"),
 ("San Martin","San Martin Contratistas Generales S.A.",9729.37,"2008-04","H","San Martin"),
 ("Superconcreto","Superconcreto del Peru S.A.C. (antes S.A.)",19098.86,"2002-11","H",""),
 ("TyT","T y T S.A.C. Contratistas Generales",8277.84,"2002-11","H",""),
 ("Aterpa","Construtora Aterpa S/A (+ Sucursal Peru)",4229.61,"2014-11","H","Aterpa (BR)"),
]
PARTIAL_ABS = {"Conciviles","Montes Hnos.","San Martin"}  # OCTAVO: period reduction vs ST imputation

recs = []
for g, ents, fine, start, conf, grp in ROWS:
    recs.append({
        "firm_canonical": g,
        "legal_name_in_resolution": ents,
        "economic_group": grp or g,
        "ruc": "PENDING_crosswalk",                  # join to firm_crosswalk SUNAT RUCs next
        "role_in_cartel": "member (bid-rigging / posturas-abstenciones)",
        "conduct_start": start,
        "conduct_end": "2016-12",
        "market_or_project_scope": "MTC national road public works (rehab/mejoramiento/construccion/reconstruccion/mantenimiento)",
        "sanctioned": True,
        "status": ("sancionada + partial_absolution_periods(OCTAVO)" if g in PARTIAL_ABS else "sancionada"),
        "fine_uit": fine,
        "fine_note": "POST-treatment; do NOT use as causal exposure",
        "remedial_obligations": "5-year competition-compliance program (SEPTIMO)",
        "leniency_or_cooperation": "CHECK_clemencia_section",   # scan exonera/clemencia pages next
        "resolution_first_instance": "Res. 80-2021/CLC (CLC, first instance)",
        "resolution_date_first_instance": "2021 (exact day: VERIFY p1)",
        "appeal_status": "likely appealed to Sala (Tribunal) — finality date NOT in this PDF",
        "conduct_start_conf": conf,
        "source_page": "Res.080-2021/CLC p2543-2546 (SEGUNDO/TERCERO/OCTAVO)",
    })

df = pd.DataFrame(recs)
df.to_csv(f"{B}\\indecopi_080_firm_sanctions.csv", index=False, encoding="utf-8")

# name crosswalk (canonical group -> legal entities / known LJ-cartel link)
xw = df[["firm_canonical","legal_name_in_resolution","economic_group"]].copy()
xw["ruc"] = "PENDING_crosswalk"
xw.to_csv(f"{B}\\indecopi_080_name_crosswalk.csv", index=False, encoding="utf-8")

print("firms:", len(df))
print("sancionada:", int(df["sanctioned"].sum()), "| partial-absolution:", len(PARTIAL_ABS))
print("conduct_start distribution:", df["conduct_start"].value_counts().to_dict())
print("conf M (verify):", df[df.conduct_start_conf=='M']['firm_canonical'].tolist())
print("\ntop fines (UIT):")
print(df.sort_values("fine_uit", ascending=False)[["firm_canonical","fine_uit","conduct_start"]].head(8).to_string(index=False))
print("\nlater entrants (predetermined-intensity variation):")
print(df[df.conduct_start>"2006-01"][["firm_canonical","conduct_start","fine_uit"]].sort_values("conduct_start").to_string(index=False))
