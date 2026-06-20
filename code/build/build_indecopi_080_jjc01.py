# -*- coding: utf-8 -*-
"""
JJC01 (Tipo A) full transcription (52 rows, p312-313) + candidate gate vs the 55-process union.
Read visually at high zoom (8 band crops). LEGEND (authoritative, p313):
  SI = se apoyo ; NO = no se apoyo ; SI(*) = se apoyo pero NO se recuerda si fue para la adjudicataria.
ROLE rule (Carlos): role from Apoyo + (JJC in winner consortium), NOT the header.
  - JJC in 'ganador' consortium  -> winner_member (won=True)        [overrides apoyo for the won flag]
  - apoyo SI  & JJC not winner   -> cover_bidder
  - apoyo SI* & JJC not winner   -> cover_bidder_uncertain_target
  - apoyo NO                     -> participant_no_support  (EXCLUDED from cover-bidder count)
Confidence: code H for most; ganador/apoyo H for rows 1-11 & 38-52, M/L for 12-37 (band alignment looser).
This step GENERATES CANDIDATES ONLY (no merge), per Carlos. Output: indecopi_080_jjc01_rows.csv +
indecopi_080_jjc01_match_review.csv + console gate.
"""
import sys, re, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"

# item, code_raw, apoyo(si|si_star|no), ganador_short, jjc_in_winner(bool), conf
R = [
 (1,"LPN-1-2002","si_star","?? (Olmos-Corral Quemado)",False,"H"),
 (2,"LPN-2-2002","si","?? (Panamericana N)",False,"H"),
 (3,"LPN-4-2003","si","JJC",True,"H"),
 (4,"LPN-1-2004","si_star","Iccgsa (JJC consortium JJC-Tizza)",True,"H"),
 (5,"LPN-2-2004","si_star","??",False,"H"),
 (6,"LPN-6-2004","si_star","Consorcio La Merced",False,"H"),
 (7,"LPN-8-2004","si_star","Upaca-Altesa",False,"H"),
 (8,"LPN-1-2005","si_star","Johesa-Upaca",False,"H"),
 (9,"LPN-4-2005","si","JJC",True,"H"),
 (10,"LPN-6-2005","si_star","Energoprojekt (JJC consortium Huamachuco)",True,"H"),
 (11,"LP-PSA-1-2007","no","Aramsa-CASA-HH",False,"H"),
 (12,"LP-PSA-2-2007","no","SVD-Obrainsa-HV",False,"M"),
 (13,"LP-3-2009","si","Cosapi-CyM (JJC consortium)",True,"M"),
 (14,"LP-4-2009","no","??",False,"M"),
 (15,"LP-8-2009","no","Conalvias",False,"M"),
 (16,"LP-16-2009","si_star","??",False,"M"),
 (17,"LP-3-2009b","si","JJC",True,"L"),
 (18,"LP-5-2009","si","OHL",False,"M"),
 (19,"LP-2-2009","si_star","Obrainsa-SVC (Consorcio Vial Lambayeque)",False,"M"),
 (20,"LP-17-2009","si_star","Queiroz-Camargo",False,"M"),
 (21,"LP-12-2010","si_star","Conalvias-HH-GrupoPlaza (JJC-Conalvias)",True,"M"),
 (22,"LP-1-2010","si_star","Obrainsa-CVC",False,"M"),
 (23,"LP-2-2010","si_star","Cosapi-Johesa-Malaga",False,"M"),
 (24,"LP-9-2010","si_star","Iccgsa",False,"M"),
 (25,"LP-8-2010","si_star","Conalvias-Energoprojekt-Superconcreto",False,"M"),
 (26,"LP-11-2010","si_star","Casa-HH-Janes-Obrainsa",False,"M"),
 (27,"LP-11-2010b","si_star","Iccgsa-GyM-Eivisac",False,"L"),
 (28,"LP-CLASICO-1-2011","si","Queiroz-Camargo-Reyna",False,"M"),
 (29,"LP-CLASICO-2-2011","si","??",False,"M"),
 (30,"LP-CLASICO-6-2011","si","Iccgsa-GyM-Eivisac",False,"M"),
 (31,"LP-CLASICO-7-2011","si","Queiroz-Camargo-Reyna",False,"M"),
 (32,"LP-CLASICO-8-2011","si","Johesa-Malaga",False,"M"),
 (33,"LP-CLASICO-1b-2011","si","??",False,"L"),
 (34,"LP-CLASICO-14-2011","si","JC Contratistas (JJC)",True,"M"),
 (35,"LP-CLASICO-19-2011","si","Malaga",False,"M"),
 (36,"LP-CLASICO-3-2012","si","??",False,"M"),
 (37,"LP-CLASICO-3b-2012","si","??",False,"L"),
 (38,"LP-CLASICO-16-2012","si","Casa-HH",False,"H"),
 (39,"LP-CLASICO-18-2012","si_star","Queiroz Galvao",False,"H"),
 (40,"LP-CLASICO-23-2012","si","Iccgsa-JJC-Eivisac-Jacosa",True,"H"),
 (41,"LP-CLASICO-27-2012","si","Andrade Gutierrez-JJC",True,"H"),
 (42,"LP-CLASICO-7b-2012","si_star","OAS-Cosapi-Obrainsa",False,"L"),
 (43,"LP-CLASICO-33-2013","si_star","Obrainsa-Altesa",False,"L"),
 (44,"LP-CLASICO-8-2013","si_star","Cosapi (Consorcio Pampas III)",False,"M"),
 (45,"LP-CLASICO-2-2013","si","Mota Engil-JJC-Upaca (Consorcio Vial Jaylli)",True,"M"),
 (46,"LP-CLASICO-5-2014","si_star","Obrainsa-Odebrecht (Consorcio Vial Pta Bombon)",False,"M"),
 (47,"LP-CLASICO-17-2014","si","Conalvias-Energoprojekt (JJC-Cosapi)",True,"M"),
 (48,"LP-CLASICO-9-2015","si_star","?? (Tacna-La Paz)",False,"M"),
 (49,"LP-CLASICO-20-2015","no","?? (Mazamari-Pangoa) Consorcio Vial Junin",False,"H"),
 (50,"LP-SM-4-2016","no","Malaga-SanMartin-Johesa",False,"H"),
 (51,"LP-SM-13-2016","no","?? (Sorteo 90%)",False,"H"),
 (52,"LP-SM-12-2016","no","?? (Sorteo)",False,"H"),
]
def norm(c):
    s=c.upper().replace("CLASICO","").replace("LP-PSA","LP").replace("LP-SM","LP").replace("PROC","")
    m=re.search(r"(\d{1,3})[A-Z]?-(\d{4})",s)
    return (int(m.group(1)),m.group(2)) if m else (None,None)

rows=[]
for it,code,apoyo,gan,jw,conf in R:
    num,yr=norm(code)
    role=("winner_member" if jw else ("participant_no_support" if apoyo=="no"
          else ("cover_bidder" if apoyo=="si" else "cover_bidder_uncertain_target")))
    rows.append(dict(exhibit_id="JJC01",exhibit_owner="JJC",item_id=it,process_id_raw=code,
        norm_num=num,norm_year=yr,apoyo=apoyo,ganador_short=gan,jjc_in_winner=jw,
        support_role=role,won=jw,reading_confidence=conf,source_page=(312 if it<=37 else 313)))
J=pd.DataFrame(rows); J.to_csv(f"{B}\\indecopi_080_jjc01_rows.csv",index=False,encoding="utf-8")

# candidate match vs the 55 union (code num+year level -> CANDIDATE only, per Carlos)
U=pd.read_csv(f"{B}\\indecopi_080_process_union_merged.csv")
def unum(pid):
    m=re.search(r"(\d{1,3})-(\d{4})",str(pid)); return (int(m.group(1)),m.group(2)) if m else (None,None)
uni={unum(p) for p in U.process_id_master}
mr=[]
for r in rows:
    key=(r["norm_num"],r["norm_year"]); status="candidate_exact_code" if key in uni else "new_code_candidate"
    mr.append(dict(jjc01_item=r["item_id"],jjc01_process_id=r["process_id_raw"],norm=f"{key[0]}-{key[1]}",
        candidate_status=status,apoyo=r["apoyo"],support_role=r["support_role"],
        ganador_short=r["ganador_short"],reading_confidence=r["reading_confidence"]))
M=pd.DataFrame(mr); M.to_csv(f"{B}\\indecopi_080_jjc01_match_review.csv",index=False,encoding="utf-8")

print("===== JJC01 GATE (candidates only, NO merge) =====")
print("N_JJC01 rows:", len(J))
print("apoyo:", J.apoyo.value_counts().to_dict())
print("support_role:", J.support_role.value_counts().to_dict())
print("JJC won (winner_member):", int(J.won.sum()), "| cover_bidder:", int((J.support_role=='cover_bidder').sum()),
      "| cover_uncertain:", int((J.support_role=='cover_bidder_uncertain_target').sum()),
      "| no_support:", int((J.support_role=='participant_no_support').sum()))
print("candidate_status:", M.candidate_status.value_counts().to_dict())
print("reading_confidence:", J.reading_confidence.value_counts().to_dict())
print("\nNEW-code candidates (mostly pre-2010, not in the 55 union):")
print(M[M.candidate_status=='new_code_candidate'][['jjc01_item','jjc01_process_id','apoyo','support_role']].to_string(index=False))
print("\nNote: candidates are CODE-level; confirm obra+winner before any merge. Rows 12-37 ganador/apoyo are M/L conf.")
