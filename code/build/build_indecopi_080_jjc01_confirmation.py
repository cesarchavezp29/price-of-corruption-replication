# -*- coding: utf-8 -*-
"""
Confirm obra+ganador of the 26 JJC01 new-code candidates BEFORE merge (Carlos 2026-06-18).
Verdict basis = obra + winner identity (decisive even where the code OCR is ambiguous), cross-checked
vs the 55-union and CSP18/OBN10. Output: indecopi_080_jjc01_newcode_confirmation.csv.
NO merge here -> this only assigns each candidate a verdict + (if existing) the target master.
"""
import sys, csv
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OUT = r"D:\Investigacion\LavaJato\data\processed\lavajato\indecopi_080_jjc01_newcode_confirmation.csv"

# item, code_raw, obra, ganador, verdict, target_master, note
ROWS = [
 (1,"LPN-1-2002","Olmos-Corral Quemado Tr III","??","genuinely_new","","early 2002, no union overlap"),
 (2,"LPN-2-2002","Panamericana Norte Chiclayo-Bayovar","??","genuinely_new","","early 2002"),
 (3,"LPN-4-2003","Panamericana Norte Morrope-Chiclayo","JJC","genuinely_new","","JJC won; 2003"),
 (4,"LPN-1-2004","Jaja-Tarma","Iccgsa (JJC consortium)","genuinely_new","","2004, JJC winner-member"),
 (5,"LPN-2-2004","Cadiz-Huari-Pomacocho (San Marcos-Huari)","??","genuinely_new","","2004"),
 (6,"LPN-6-2004","Puerto Pizana","Consorcio La Merced","genuinely_new","","2004"),
 (7,"LPN-8-2004","Casma-Huaraz (Casta-Pariacoto)","Upaca-Altesa","distinct_tramo_same_corridor","0-2004-MTC","Casma corridor; different tramo (Huaraz vs Yautan-Irama) + different code -> distinct"),
 (8,"LPN-1-2005","Izcuchaca-Huancavelica","Johesa-Upaca","genuinely_new","","2005"),
 (9,"LPN-4-2005","Abra Malaga-Alfamayo T2","JJC","UNRESOLVED_winner_conflict","8-2005-MTC?","Abra Malaga-Alfamayo T2: OBN10 008-2005 T2=JCCG vs JJC01=JJC. WINNER conflict (JCCG!=JJC) + code 4-2005 vs 08-2005. Needs resolution narrative; DO NOT merge"),
 (11,"LP-PSA-1-2007","Tarapoto-Juanjui","Aramsa-CASA-HH","genuinely_new","","2007 PSA; apoyo NO (sorteo)"),
 (12,"LP-PSA-2-2007","El Reposo-Saramiriza (El Reposo-Duran)","SVD-Obrainsa-HV","genuinely_new","","2007 PSA; apoyo NO"),
 (13,"LP-3-2009","Tocache-Pte Porongo (Pucayacu)","Cosapi-CyM (JJC consortium)","genuinely_new","","2009; JJC winner-member"),
 (14,"LP-4-2009","Ayacucho-Abancay 50-88","?? (sorteo 90%)","possibly_non_cartel","2-2011-MTC(diff yr)","same tramo as 2-2011(Cosapi) but 2009 + apoyo NO + sorteo -> likely a DISTINCT earlier non-cartel process; keep separate, flag non-cartel"),
 (15,"LP-8-2009","Sullana-El Alamor","Conalvias","genuinely_new","","2009; apoyo NO"),
 (16,"LP-16-2009","Paso a desnivel Autopista","??","genuinely_new","","2009"),
 (17,"LP-3-2009b","Puentes Picos-Ayacucho","JJC","genuinely_new_lowconf","","2009; JJC won; code 'b' uncertain -> verify before final"),
 (18,"LP-5-2009","Cusco-Quillabamba (Alfamayo-Chaullay)","OHL","genuinely_new","","2009"),
 (19,"LP-2-2009","Ayacucho-Abancay 210-256","JJC","existing_misread_code","20-2009-MTC","obra(210-256)+winner(JJC) EXACTLY = CSP18 20-2009; '2-2009' is a misread of '20-2009' -> EXISTING; add JJC as winner_member to 20-2009"),
 (20,"LP-17-2009","Aplao-Abancay 154-210","Queiroz-Camargo","genuinely_new","","2009; vs 24-2008(Ayacucho-Abancay 154-210 OHL) different yr/winner -> distinct? flag corridor"),
 (24,"LP-9-2010","Chongoyape-Cochabamba-Cajamarca (Chongoyape-Llama)","Iccgsa","distinct_tramo_same_corridor","1-2010-MTC","Cochabamba-Cajamarca corridor; tramo Chongoyape-Llama vs Llama-Cochabamba(1-2010) -> distinct tramo"),
 (25,"LP-8-2010","Quinua-San Francisco T1 25-78","Conalvias-Energoprojekt-Superconcreto","distinct_tramo_same_corridor","6-2011-MTC","Quinua-SF corridor; T1(25-78) vs T2 78-172(6-2011) -> distinct tramo"),
 (43,"LP-CLASICO-33-2013","San Marcos-Cajabamba","Obrainsa-Altesa","existing_misread_code","33-2012-MTC","obra(San Marcos-Cajabamba)+winner(Obrainsa-Altesa)=CSP18 33-2012; '2013' is a year misread -> EXISTING"),
 (45,"LP-CLASICO-2-2013","Huancavelica-Lircay (Consorcio Vial Jaylli Mota-JJC-Upaca)","Mota-JJC-Upaca","existing_misread_code","CSP18 002-2014 / 5-2014","obra(Huancavelica-Lircay)+consortium(Vial Jaylli Mota-JJC-Upaca)=CSP18 002-2014; '2-2013' misread -> EXISTING; JJC winner-member"),
 (50,"LP-SM-4-2016","Tocache-Juanjui (Pizana-La Polvora-Campanilla)","Malaga-SanMartin-Johesa","distinct_tramo_same_corridor","8-2011-MTC","Tocache-Juanjui corridor; 2016 SM, tramo Pizana-La Polvora-Campanilla vs Tocache-Pizana(8-2011) -> distinct; apoyo NO (sorteo)"),
 (51,"LP-SM-13-2016","Patahuasi-Yauri (Negromayo-San Genaro)","?? (sorteo 90%)","distinct_tramo_same_corridor","18-2012-MTC","Yauri-Negromayo corridor; 2016 SM tramo Negromayo-San Genaro vs Yauri-Negromayo-Maya(18-2012) -> distinct; apoyo NO"),
 (52,"LP-SM-12-2016","Moquegua-Omate-Arequipa km35-153","?? (sorteo)","genuinely_new","","2016 SM; apoyo NO (sorteo); no union overlap"),
]
with open(OUT,"w",newline="",encoding="utf-8") as fh:
    w=csv.writer(fh); w.writerow(["item","code_raw","obra","ganador","verdict","target_master","note"]); w.writerows(ROWS)

from collections import Counter
print("wrote", OUT)
c=Counter(r[4] for r in ROWS)
print("\nVERDICT counts:", dict(c))
print("\n-- EXISTING (misread; add JJC as participant to target, NOT new master):")
for r in ROWS:
    if r[4]=="existing_misread_code": print(f"   item{r[1]} -> {r[5]} | {r[2]} ({r[3]})")
print("\n-- UNRESOLVED / flagged (DO NOT merge yet):")
for r in ROWS:
    if r[4] in ("UNRESOLVED_winner_conflict","possibly_non_cartel","genuinely_new_lowconf"):
        print(f"   item{r[1]} [{r[4]}] {r[2]} ({r[3]})")
gen=[r for r in ROWS if r[4] in ("genuinely_new","distinct_tramo_same_corridor")]
print(f"\n-- GENUINELY NEW (incl distinct tramos): {len(gen)} processes to add to the universe")
print("   ", [r[1] for r in gen])
print(f"\nSUMMARY: of 26 new-code candidates -> {c['genuinely_new']+c['distinct_tramo_same_corridor']} genuinely new, "
      f"{c['existing_misread_code']} EXISTING(misread), "
      f"{c['UNRESOLVED_winner_conflict']+c['possibly_non_cartel']+c['genuinely_new_lowconf']} flagged/unresolved")
