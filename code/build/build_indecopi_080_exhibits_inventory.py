# -*- coding: utf-8 -*-
"""
Inventory of ALL firm-specific apoyo exhibits in Res. 080-2021 (Carlos 2026-06-18), so we read whole
tables, not fragments. Built from systematic search (_inventory_exhibits / _find_apoyo_titles) + visual
checks. KEY FINDING: only THREE structured apoyo TABLES (Tipo A) exist: CSP18 (Cosapi), OBN10 (Obrainsa),
JJC01 (JJC). 'JHS/Johesa', GYM01/34, SMC08, OHL03, CSP03, CQG13/14, CYM01 are individual evidence items
(emails / Excel / witness statements) cited across the section-7 narrative = Tipo C, NOT process tables.
Output: data/processed/lavajato/indecopi_080_exhibits_inventory.csv
"""
import sys, csv
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OUT = r"D:\Investigacion\LavaJato\data\processed\lavajato\indecopi_080_exhibits_inventory.csv"

ROWS = [
 # exhibit_id, owner, description, p_start, p_end, n_rows_visible, table_or_narrative,
 # winner_col, process_code, value_cols, evidence_type, usable, status
 ("CSP18","Cosapi","Anexo 3-A: procesos adjudicados a otras empresas en los que COSAPI presto su apoyo",
  315,316,25,"table",True,True,False,"support_table","yes","DONE_merged"),
 ("OBN10","Obrainsa","Licitaciones de obras en las que participo OBRAINSA (2004-2015)",
  321,327,38,"table",True,True,True,"support_table","yes","DONE_merged"),
 ("JJC01","JJC","Listado de procesos en los que JJC actuo como acompanante (Item/Proceso/Obra/Consorcio/Ganador/Apoyo/Observacion)",
  312,313,51,"table",True,True,False,"support_table","yes","TODO_read_then_merge"),
 ("JHS05","Johesa","Correo electronico (4-ago-2016, Jose Heighes) + listado en Excel; NO es tabla-anexo dedicada",
  344,344,0,"email_or_note",False,False,False,"email_or_note","participant_enrichment_only","narrative"),
 ("GYM01","GyM/Cumbra","Evidencia GyM (correo/Excel) citada en seccion 7 narrativa",None,None,0,"narrative",False,False,False,"narrative_statement","participant_enrichment_only","narrative"),
 ("GYM34","GyM/Cumbra","Evidencia GyM citada en narrativa",None,None,0,"narrative",False,False,False,"narrative_statement","participant_enrichment_only","narrative"),
 ("SMC08","San Martin","Evidencia San Martin (correo Romero->Garcia Polo) citada en narrativa",None,None,0,"email_or_note",False,False,False,"email_or_note","participant_enrichment_only","narrative"),
 ("OHL03","OHL","Evidencia OHL (valores referenciales de procesos asignados) citada en narrativa",None,None,0,"narrative",False,False,False,"narrative_statement","corroboration_only","narrative"),
 ("CSP03","Cosapi","Evidencia Cosapi puntual citada en narrativa",None,None,0,"narrative",False,False,False,"narrative_statement","corroboration_only","narrative"),
 ("CQG13","Queiroz Galvao","Evidencia Queiroz (correos/seccion actualizada) citada en narrativa",None,None,0,"email_or_note",False,False,False,"email_or_note","corroboration_only","narrative"),
 ("CQG14","Queiroz Galvao","Evidencia Queiroz citada en narrativa",None,None,0,"email_or_note",False,False,False,"email_or_note","corroboration_only","narrative"),
 ("CYM01","CyM (Constructores y Mineros)","Evidencia CyM citada en narrativa",None,None,0,"narrative",False,False,False,"narrative_statement","corroboration_only","narrative"),
 ("CCC03","Camargo Correa","Seccion (actualizada semanalmente) de coordinaciones de Camargo Correa, citada en narrativa",None,None,0,"narrative",False,False,False,"narrative_statement","corroboration_only","narrative"),
]
with open(OUT,"w",newline="",encoding="utf-8") as fh:
    w=csv.writer(fh)
    w.writerow(["exhibit_id","exhibit_owner","description","page_start","page_end","n_rows_visible",
                "table_or_narrative","winner_column_present","process_code_present","value_columns_present",
                "evidence_type","usable","status"])
    w.writerows(ROWS)
print("wrote", OUT, "rows:", len(ROWS))
tA=[r for r in ROWS if r[6]=="table"]
print("STRUCTURED TABLES (Tipo A):", [(r[0],r[1],f"p{r[3]}-{r[4]}",f"{r[5]}rows",r[11]) for r in tA])
print("NARRATIVE/EMAIL (Tipo C):", [r[0] for r in ROWS if r[6]!="table"])
print("\nGATE for JJC01 (next to read+merge): table p312-313, ~51 rows, cols Item/Proceso(LP CLASICO codes)/Obra/")
print("Consorcio/Ganador/Apoyo(si-no)/Observacion. winner=YES, process_code=YES, values=NO. owner role: JJC=")
print("cover_bidder/acompanante (header 'actuo como acompanante'; legend si=apoyo, no=no apoyo, si*=ejecuto pero")
print("requerido por la adjudicataria). Expect HIGH overlap with the 55-process union (Ayacucho-Abancay, Cajamarca,")
print("Huaura corridors) -> mostly adds JJC as participant + corroborates winners; few genuinely new processes.")
