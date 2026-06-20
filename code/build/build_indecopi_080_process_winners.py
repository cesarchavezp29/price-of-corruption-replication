# -*- coding: utf-8 -*-
"""
Indecopi 080 Anexo 3-A -> process-winner panel (the cartel-numerator source).
Per Carlos 2026-06-18: the RESOLUTION is the authoritative winner source (SEACE lacks winners
for big road licitaciones; precision cross-check ExactRecordPrecision=0% on the winner layer).
Reading is VISUAL off rendered pages (_pages/a3a_p*.png) -- OCR only located/rendered the rows.
Batch 2 = items 5-28 (AÑO 2008-2014, pp.322-325), read at 3x. Batch 1 = the 25 hand-read
(indecopi112_cosapi_apoyo.csv). Stable key = item number. designated_winner kept distinct from any
observed winner (here the resolution reports the awarded consortium = designated/observed not split
in this table; flagged). Consortium value allocation: PRIMARY provisional = equal-split (not full).
Outputs: indecopi_080_process_winners.csv (process-level) + indecopi_080_firm_process.csv (firm x process).
"""
import sys, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"

CANON = ["Altesa","Andrade Gutierrez","Aramsa","Conalvias","CASA","Conciviles","Camargo Correa",
         "Constructora Malaga","Grupo Odebrecht","Grupo OHL","Constructora TP","Upaca","CyM","OAS",
         "Queiroz Galvao","Cosapi","E. Reyna","Eivisac","Energoprojekt","GyM","Grupo Plaza","Iccgsa",
         "Jaccsa","JCCG","JJC","Johesa","Montes Hnos.","Obrainsa","San Martin","Superconcreto","TyT","Aterpa"]
ALIAS = {  # raw consortium-member token -> canonical (sanctioned firms only; non-cartel partners dropped)
 "energoprojekt":"Energoprojekt","johesa":"Johesa","johe":"Johesa","iccgsa":"Iccgsa",
 "ingenieros civiles":"Iccgsa","gym":"GyM","g y m":"GyM","obrascon":"Grupo OHL","ohl":"Grupo OHL",
 "huarte lain":"Grupo OHL","grupo plaza":"Grupo Plaza","plaza":"Grupo Plaza","cosapi":"Cosapi",
 "superconcreto":"Superconcreto","conalvias":"Conalvias","queiroz":"Queiroz Galvao",
 "andrade gutierrez":"Andrade Gutierrez","constructora tp":"Constructora TP","tizon":"Constructora TP",
 "malaga":"Constructora Malaga","e.reyna":"E. Reyna","e. reyna":"E. Reyna","reyna":"E. Reyna",
 "construccion y administracion":"CASA","casa":"CASA","aramsa":"Aramsa","mineros":"CyM",
 "constructores y mineros":"CyM","cym":"CyM",
 "jjc":"JJC","jc contratistas":"JCCG","j.c. contratistas":"JCCG","upaca":"Upaca","eivisac":"Eivisac",
 "eivi":"Eivisac","obrainsa":"Obrainsa","san martin":"San Martin","altesa":"Altesa","aterpa":"Aterpa",
 "camargo":"Camargo Correa","oas":"OAS","montes":"Montes Hnos.","tyt":"TyT","conciviles":"Conciviles",
 "construcciones civiles":"Conciviles","jaccsa":"Jaccsa","alva centurion":"Jaccsa"}

def canon_members(raw_members):
    found = []
    low = raw_members.lower()
    for tok, c in ALIAS.items():
        if tok in low and c not in found:
            found.append(c)
    return found

# item, year, code_raw, project, ref_value, off_value, winner_consorcio, members_raw, conf, page
# SOURCE: OBN10 = "Licitaciones de obras en las que participo OBRAINSA (2004-2015)" (pp321-327).
# => OBRAINSA is a PARTICIPANT (winner or cover bidder) in ALL these rows; 'winner_consorcio' = Buena Pro.
ROWS = [
 (1,2004,"LP 000-2004/MTC/20","Casma-Yautan-Irama (Casma-Pariacoto)",23376200.16,24466216.59,"Consorcio Miraflores","Upaca; Altesa","H",321),
 (2,2005,"LP 008-2005/MTC/20","Abra Malaga-Alfamayo (T1 ICCGSA + T2 JCCG, two tramos)",49476897.57,53567209.32,"Consorcio (T1 ICCGSA / T2 JC Contratistas)","ICCGSA; JC Contratistas","M",321),
 (3,2006,"LP 005-2006/MTC/20","Ingenio-Chachapoyas (0+000-17+000)",34951005.02,36001065.81,"Iccgsa","ICCGSA","H",321),
 (4,2006,"LP PSA 024-2006/MTC/20","Tingo Maria-Aguaytia (Pte Pumahuasi-Pte Chino)",148945966.19,157995448.96,"Consorcio Puente Chino","Queiroz Galvao; Camargo Correa","H",321),
 (5,2008,"LP 008-2008","Dv Yanacocha-Bambamarca (Dv Yanacocha-Hualgayoc)",74613672.80,81371090.85,"Consorcio Energoprojekt-Johesa","Energoprojekt; Johesa","H",322),
 (6,2009,"LP CLASICO 9-2009","Ayacucho-Abancay (0+000-50+000)",128168376.36,135352919.69,"Consorcio Vial Ayacucho","ICCGSA; GyM","H",322),
 (7,2009,"LF CLASICO 24-2009","Ayacucho-Abancay (154+000-210+000)",110074595.25,119984688.59,"Obrascon Huarte Lain","OHL","H",322),
 (8,2010,"LP 002-2010","Trujillo-Shiran-Huamachuco (Dv Otuzco-Dv Callacuyan)",162917292.43,174435042.97,"Consorcio Vial Trujillo","Grupo Plaza; Hidalgo; CASA","H",322),
 (9,2011,"LP CLASICO 1-2011","Chongoyape-Cochabamba-Cajamarca (Cochabamba-Chota)",328700814.33,340239640.33,"Consorcio Chota Cochabamba","Superconcreto; Energoprojekt; Conalvias","H",323),
 (10,2011,"LP CLASICO 2-2011","Ayacucho-Abancay (50+000-88+000)",205996906.45,224395460.65,"Cosapi","Cosapi","H",323),
 (11,2011,"LP CLASICO 6-2011","Quinua-San Francisco T2 (78+500-172+420)",442379316.27,476751460.41,"Consorcio Vial Quinua","ICCGSA; Eivisac; GyM","H",323),  # 6-2011 3rd member re-read p323: GyM (was OHL transcription error), both exhibits agree
 (12,2011,"LP CLASICO 7-2011","Chongoyape-Cochabamba-Cajamarca (Chota-Bambamarca-Hualgayoc)",224980760.32,245049741.73,"Consorcio Cajamarca 2","Queiroz Galvao; Camargo Correa; E. Reyna","H",323),  # winner corrected per Res.080 p1834/1883/1933: OBN10 cuadro labels 'Tunel Callao' ERRONEOUSLY (distinct project); true adjudicatario = Consorcio Cajamarca 2
 (13,2011,"LP CLASICO 8-2011","Juanjui-Tocache (Tocache-Pizana)",140118227.92,152769770.40,"Consorcio Juanjui","Johe; Malaga","H",323),
 (14,2011,"LP CLASICO 14-2011","Ayacucho-Abancay T1 (88+000-154+020)",181605656.45,181960990.35,"JC Contratistas Generales","JC Contratistas","M",323),
 (15,2011,"LP CLASICO 19-2011","Mala-Calango-La Capilla",55283508.61,47914257.75,"Consorcio Mala II","Malaga","H",323),
 (16,2012,"LP 003-2012","Chamaya-Jaen-San Ignacio-Rio Canchis (Perico-San Ignacio)",167490635.79,183275973.05,"Consorcio Pericos San Ignacio","Energoprojekt; Conalvias","H",324),
 (17,2012,"LP 007-2012","Abancay (Dv Kishuara-Pte Sahuinto)",381447502.63,414707786.51,"Consorcio Kishuara III","OHL; Constructora TP; Malaga","H",324),
 (18,2012,"LP 008-2012","Ilave-Mazocruz (Ilave-Checca)",21714094.30,22706475.69,"Consorcio Vial Ilave I","E. Reyna","H",324),
 (19,2012,"LP 013-2012","Ruta 10 Huamachuco-Pte Pallar-Juanjui (Huamachuco-Sacsacocha-Pte Pallar)",75353932.84,80994105.18,"Consorcio Huamachuco I","Superconcreto","M",324),
 (20,2012,"LP 016-2012","Tingo Maria-Aguaytia-Pucallpa (Dv Aeropuerto Pucallpa-Cementerio)",116798840.27,127124373.10,"Consorcio Pucallpa","CASA; Aramsa","H",324),
 (21,2012,"LP 0018-2012","Yauri-Negromayo-Maya (Dv Maya-Osccollo-Negromayo)",184694556.10,232328975.37,"Constructora Queiroz Galvao","Queiroz Galvao","H",324),
 (22,2012,"LP 0027-2012","Huaura-Sayan-Churin (Huaura-Sayan-Pte Tingo)",468697190.44,531425832.09,"Consorcio Vial Huaura","Andrade Gutierrez; JJC","H",325),
 (23,2012,"LP 0029-2012","Imperial-Mayocc-Ayacucho",109757067.97,120647074.84,"Consorcio Vial Mayocc","CyM; Johe","H",325),
 (24,2013,"LP CLASICO 8-2013","Puente Chino-Aguaytia (secciones)",135126819.00,198095118.35,"Iccgsa","ICCGSA","M",325),
 (25,2013,"CONV 3-2013","Corredor Vial Lima-Canta-Huayllay-Dv Oxchamarca-Emp PE3N",None,503000000.00,"Consorcio Vial Huayllay","Conalvias; Aterpa","M",325),
 (26,2013,"AMC CLASICO 112-2013","Autopista Pimentel-Chiclayo (culminacion)",16448787.59,17199696.25,"E. Reyna C.S.A.C","E. Reyna","H",325),
 (27,2014,"LP 001-2014","Imperial-Pampas (culminacion-mejoramiento)",202889909.90,216783416.34,"Cosapi","Cosapi","H",325),
 (28,2014,"LP 005-2014","Huancavelica-Lircay (km14+000-Lircay)",360720613.56,392860355.99,"Consorcio Vial Lircay","JJC; Upaca","H",325),
 (29,2014,"LP 006-2014","Rodriguez de Mendoza-Emp Ruta PE-5N (Selva Alegre)",70639831.44,99619289.57,"Aterpa","Aterpa","H",326),
 (30,2014,"LP 003-2014","Andahuaylas-Pampachiri-Negromayo (Andahuaylas-Huancabamba)",108907504.10,118153148.29,"Consorcio Huancabamba","OHL; Constructora TP","H",326),
 (31,2014,"LP 016-2014","Pte Bermudez-San Alejandro (Ciudad Constitucion-Pte Sungaro)",289447744.94,317914824.91,"Consorcio Vial San Alejandro","CASA; Aramsa; E. Reyna","H",326),
 (32,2014,"LP 017-2014","Pte Bermudez-San Alejandro (Dv Pte Bermudez-Ciudad Constitucion)",244770000.33,266269547.43,"Consorcio Vial San Alejandro","Energoprojekt","M",326),
 (33,2015,"LP CLASICO 2-2015","Puerto Bermudez-San Alejandro",356609653.59,386704036.57,"Consorcio Vial Von Humboldt","Johesa; San Martin; Malaga","H",326),
 (34,2015,"LP CLASICO 9-2015 (a)","Huaura-Sayan-Churin (Pte Tingo-Churin)",32008727.79,33991144.88,"Johesa","Johesa","M",326),
 (35,2015,"LP CLASICO 9-2015 (b)","Tacna-La Paz, Tacna-Collpa (Km146+180-187+404)",130117694.77,141413510.46,"Iccgsa","ICCGSA","M",327),
 (36,2015,"LP CLASICO 18-2015","Tacna-La Paz, Tacna-Collpa (subtramo)",139715742.75,132686270.13,"Aldesa Construcciones (NON-CARTEL winner)","","H",327),
 (37,2015,"LP CLASICO 17-2015","Tacna-La Paz, Tacna-Collpa (Km45+630-146+000)",231117525.65,250756705.14,"Iccgsa","ICCGSA","H",327),
 (38,2015,"LP CLASICO 20-2015","Mazamari-Pangoa-Cubantia",188025778.39,188025778.39,"Consorcio CASA","CASA","H",327),
]

LISTOWNER = "Obrainsa"   # OBN10 is Obrainsa's participation list -> participant in every row
pw = []
for it, yr, code, proj, rv, ov, win, mem, conf, pg in ROWS:
    cm = canon_members(mem)
    obs_eq_des = "apelacion" not in win.lower() and "en apel" not in proj.lower()
    pw.append({"item_id":it,"process_id_full":code,"process_year":yr,"project_name":proj,
               "reference_value":rv,"offered_value":ov,
               "bid_ratio":(round(ov/rv,4) if (rv and rv>0 and ov) else None),
               "designated_winner_consorcio":win,"observed_winner_consorcio":win,
               "winner_match":("designated_eq_observed" if obs_eq_des else "appeal_or_diff_flag"),
               "winner_status":("non_cartel_winner" if not cm else "cartel_member_winner"),
               "member_firms_raw":mem,"member_firms_canonical":"; ".join(cm),"n_members":len(cm),
               "source_page":pg,"reading_confidence":conf,"source_exhibit":"OBN10_Obrainsa"})
pwd = pd.DataFrame(pw)
pwd.to_csv(f"{B}\\indecopi_080_process_winners.csv", index=False, encoding="utf-8")

# explode to firm x process. Buena-Pro members = designated_winner_member (won=True).
# OBRAINSA = participant in every OBN10 row (cover bidder where not in Buena Pro).
fp = []
for _, r in pwd.iterrows():
    cm = [m for m in r["member_firms_canonical"].split("; ") if m]
    n = max(len(cm),1)
    seen_firms = set()
    for m in cm:
        seen_firms.add(m)
        fp.append({"process_id_full":r["process_id_full"],"item_id":r["item_id"],"process_year":r["process_year"],
                   "firm_canonical":m,"consortium_name":r["designated_winner_consorcio"],
                   "role_in_process":"designated_winner_member","won":True,
                   "designated_winner_member":True,"observed_winner_member":True,
                   "winner_match":r["winner_match"],
                   "reference_value_full":r["reference_value"],
                   "reference_value_equal":(r["reference_value"]/n if pd.notna(r["reference_value"]) else None),
                   "offered_value_full":r["offered_value"],
                   "offered_value_equal":(r["offered_value"]/n if pd.notna(r["offered_value"]) else None),
                   "source_page":r["source_page"],"reading_confidence":r["reading_confidence"]})
    if LISTOWNER not in seen_firms:   # Obrainsa participated but did NOT win -> cover bidder
        fp.append({"process_id_full":r["process_id_full"],"item_id":r["item_id"],"process_year":r["process_year"],
                   "firm_canonical":LISTOWNER,"consortium_name":"","role_in_process":"cover_bidder_listowner",
                   "won":False,"designated_winner_member":False,"observed_winner_member":False,
                   "winner_match":r["winner_match"],"reference_value_full":r["reference_value"],
                   "reference_value_equal":None,"offered_value_full":r["offered_value"],
                   "offered_value_equal":None,"source_page":r["source_page"],
                   "reading_confidence":r["reading_confidence"]})
fpd = pd.DataFrame(fp)
fpd.to_csv(f"{B}\\indecopi_080_firm_process.csv", index=False, encoding="utf-8")

# ---------------- AUDITS ----------------
print("===== AUDIT — OBN10 (Obrainsa) winner table =====")
print(f"1) COUNT: {len(pwd)} process rows (target 38).  dup (item_id,process_id_full): "
      f"{pwd.duplicated(['item_id','process_id_full']).sum()}  dup process_id_full: {pwd.duplicated(['process_id_full']).sum()}")
bad = pwd[(pwd.reference_value.fillna(0)<0) | (pwd.offered_value.fillna(0)<0)]
extreme = pwd[(pwd.bid_ratio.notna()) & ((pwd.bid_ratio<0.5)|(pwd.bid_ratio>1.6))]
print(f"4) VALUES: negatives={len(bad)} | extreme bid_ratio (<0.5 or >1.6)={len(extreme)}: "
      f"{extreme[['item_id','process_id_full','bid_ratio']].values.tolist()}")
print(f"3) NON-CARTEL winners: {pwd[pwd.winner_status=='non_cartel_winner'][['item_id','process_id_full','designated_winner_consorcio']].values.tolist()}")
print(f"   winner_match != designated_eq_observed: {pwd[pwd.winner_match!='designated_eq_observed'][['item_id','process_id_full']].values.tolist()}")
print("\nAUDIT QUEUE (re-verify): M-confidence:", pwd[pwd.reading_confidence=='M']['item_id'].tolist())
print("  consortia with >=3 cartel members:", pwd[pwd.n_members>=3]['item_id'].tolist())

print(f"\nprocess rows: {len(pwd)} | firm x process rows: {len(fpd)} | distinct firms: {fpd.firm_canonical.nunique()}")
wm = (pwd.winner_match=='designated_eq_observed').mean()
print(f"WinnerMismatchRate = {1-wm:.0%} (1 - designated==observed)")
print("\nNCartelProcesses_f (Buena-Pro membership; equal-split ref value):")
won = fpd[fpd.won]
agg = won.groupby("firm_canonical").agg(n_proc=("item_id","nunique"),
        cartel_ref_equal=("reference_value_equal","sum"),
        years=("process_year", lambda s: f"{int(s.min())}-{int(s.max())}")).sort_values("n_proc",ascending=False)
print(agg.to_string())
print(f"\nObrainsa as cover_bidder_listowner (did not win): "
      f"{len(fpd[(fpd.firm_canonical=='Obrainsa') & (~fpd.won)])} rows; as winner-member: "
      f"{len(fpd[(fpd.firm_canonical=='Obrainsa') & (fpd.won)])}")
