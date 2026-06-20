# -*- coding: utf-8 -*-
"""
Confirm + merge the 9 cross-notation candidates (Carlos 2026-06-18).
SameProcess = CodeNumberYearMatch x ProjectCompatible x WinnerCompatible. Per-pair classification
table; merge confirmed pairs into a MASTER process row (keep aliases + both exhibit observations, never
delete a row). Value-conflict rule: rel diff < 0.005 = rounding (ok), else keep both + flag. The
designated!=observed case (CSP18 11-2010) is NOT among these candidates and is left untouched.
Inputs: indecopi_080_process_union.csv + _crossnotation_candidates.csv.
Outputs: indecopi_080_process_union_merged.csv, indecopi_080_candidate_classification.csv,
         indecopi_080_process_participants_merged.csv.
"""
import sys, re, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"
U = pd.read_csv(f"{B}\\indecopi_080_process_union.csv")
C = pd.read_csv(f"{B}\\indecopi_080_union_crossnotation_candidates.csv")
Urow = {r["process_id_full"]: r for _, r in U.iterrows()}

STOP = set("carretera tramo obra de la el los las y del rehabilitacion mejoramiento construccion ejecucion "
           "contratista que ejecutara contratacion km dv puente pte saldo proyecto integracion vial sub "
           "secciones cerradas a al sector".split())
def toks(s): return {t for t in re.findall(r"[a-zñáéíóú]{4,}", str(s).lower()) if t not in STOP}
def memset(s): return {m.strip() for m in str(s).split(";") if m.strip() and m.strip()!="nan"}

def vmatch(a, b):
    if pd.isna(a) or pd.isna(b): return "unknown"
    if a == 0 or b == 0: return "unknown"
    return "match" if abs(a-b)/max(abs(a),abs(b)) < 0.005 else "conflict"
def wname(s):  # normalized winner-consortium name
    return re.sub(r"[^a-z]","", str(s).lower().replace("consorcio","").replace("vial",""))
KM = re.compile(r"\d+\s*\+\s*\d+")
def tramo_conflict(a, b):
    ka, kb = set(re.findall(r"\d+\+\d+", str(a).replace(" ",""))), set(re.findall(r"\d+\+\d+", str(b).replace(" ","")))
    if ka and kb and not (ka & kb): return True           # different km ranges = different tramo
    for w in ("culminacion","saldo","segunda calzada","2da calzada"):
        if (w in str(a).lower()) != (w in str(b).lower()): return True   # culminacion vs mejoramiento etc.
    return False

rows = []
for _, c in C.iterrows():
    a, b = c["pid_a"], c["pid_b"]
    ra, rb = Urow[a], Urow[b]
    pj = toks(ra["project_name"]) & toks(rb["project_name"])
    project_match = len(pj) >= 2
    ma, mb = memset(ra["winner_members_canonical"]), memset(rb["winner_members_canonical"])
    members_match = (ma == mb) if (ma or mb) else None
    name_match = wname(ra["observed_winner_consorcio"]) == wname(rb["observed_winner_consorcio"]) and wname(ra["observed_winner_consorcio"])!=""
    winner_match = bool(name_match or members_match)       # STRICT: same name OR identical member set
    tconf = tramo_conflict(ra["project_name"], rb["project_name"])
    vm = vmatch(ra.get("reference_value"), rb.get("reference_value"))
    same = project_match and winner_match and not tconf and vm != "conflict"
    if same: status = "confirmed_same_process"
    elif not project_match: status = "distinct_processes_same_number_year"
    elif tconf: status = "distinct_subtramos_or_items"
    elif vm == "conflict": status = "same_number_value_discrepancy"
    elif not winner_match: status = "same_process_winner_discrepancy"   # code+obra match, winners differ -> needs 3rd source, NOT merged
    else: status = "unresolved"
    rows.append(dict(pid_a=a, pid_b=b, same_process=same, merge_status=status,
        project_match=project_match, winner_match=winner_match, name_match=name_match,
        members_match=members_match, tramo_or_type_conflict=tconf, reference_value_match=vm,
        shared_place_tokens="; ".join(sorted(pj)),
        winner_a=ra["observed_winner_consorcio"], winner_b=rb["observed_winner_consorcio"],
        members_a=ra["winner_members_canonical"], members_b=rb["winner_members_canonical"],
        project_a=ra["project_name"], project_b=rb["project_name"],
        exhibits_a=ra["source_exhibits"], exhibits_b=rb["source_exhibits"],
        review_confidence=("H" if (project_match and name_match and members_match and not tconf) else "M")))
cls = pd.DataFrame(rows)
# ---- AUDIT overlay (visual re-reads 2026-06-18) ----
AUDIT = {  # key = frozenset(pid_a,pid_b)
 frozenset({"6-2011-|CLASICO","6-2011-MTC"}): ("closed","resolved_transcription_error",
    "OBN10 p323 / CSP18 p315",
    "3rd member = GyM (re-read OBN10 p323 item11: ICCGSA-EIVISAC-GyM; both exhibits agree). OBN10 source had OHL = transcription error, corrected. merge stands."),
 frozenset({"7-2011-|CLASICO","7-2011-MTC"}): ("closed","same_process_winner_conflict_RESOLVED_by_narrative",
    "Res.080 p1834/1883/1933 + CSP18 p315 + OBN10 p323",
    "LP 7-2011-MTC/20 = ONE process (placeholder 01-2011b true code 07-2011). Winner = Consorcio Cajamarca 2 (Queiroz Galvao-Camargo Correa-E.Reyna), confirmed by the resolution + CSP18 + JJC01 + evidences CYM01/OHL03/CSP03/JHS05/CQG13/CQG14. OBN10 cuadro label 'Consorcio Tunel Callao' is an ACKNOWLEDGED ERROR (distinct project) per Res.080. No appeal -> single winner, MERGED. Apoyo/cover bidders: Cosapi+Johesa, JJC, Obrainsa."),
}
cls["audit_status"] = cls.apply(lambda r: AUDIT.get(frozenset({r["pid_a"],r["pid_b"]}),("auto","",""," "))[0], axis=1)
cls["audit_resolution"] = cls.apply(lambda r: AUDIT.get(frozenset({r["pid_a"],r["pid_b"]}),("auto","auto_classified","",""))[1], axis=1)
cls["audit_source_page"] = cls.apply(lambda r: AUDIT.get(frozenset({r["pid_a"],r["pid_b"]}),("","","",""))[2], axis=1)
cls["audit_notes"] = cls.apply(lambda r: AUDIT.get(frozenset({r["pid_a"],r["pid_b"]}),("","","",""))[3], axis=1)
cls.to_csv(f"{B}\\indecopi_080_crossnotation_review.csv", index=False, encoding="utf-8")
cls.to_csv(f"{B}\\indecopi_080_candidate_classification.csv", index=False, encoding="utf-8")

# union-find over confirmed pairs
parent = {pid: pid for pid in U["process_id_full"]}
def find(x):
    while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
    return x
def unite(x, y): parent[find(x)] = find(y)
for _, r in cls[cls.same_process].iterrows():
    unite(r["pid_a"], r["pid_b"])

# build merged master rows
comp = {}
for pid in U["process_id_full"]:
    comp.setdefault(find(pid), []).append(pid)

def pick_master(ids):
    # prefer an MTC-suffixed alias as the canonical id
    mtc = [i for i in ids if "-MTC" in i]
    return sorted(mtc or ids)[0]

master_rows, part_rows = [], []
for root, ids in comp.items():
    members_rows = U[U.process_id_full.isin(ids)]
    mid = pick_master(ids)
    exhibits = sorted(set(",".join(members_rows["source_exhibits"]).split(",")))
    wmembers = sorted({m for s in members_rows["winner_members_canonical"] for m in memset(s)})
    refs = sorted({v for v in members_rows["reference_value"] if pd.notna(v)})
    offs = sorted({v for v in members_rows["offered_value"] if pd.notna(v)})
    vconf = 1 if (len(refs) > 1 and abs(refs[0]-refs[-1])/max(refs) >= 0.005) else 0
    master_rows.append(dict(process_id_master=mid, process_id_aliases="; ".join(sorted(ids)),
        n_aliases=len(ids), n_exhibits=len(exhibits), source_exhibits=",".join(exhibits),
        process_year=members_rows.iloc[0]["process_year"], project_name=members_rows.iloc[0]["project_name"],
        observed_winner=members_rows.iloc[0]["observed_winner_consorcio"],
        winner_members="; ".join(wmembers), reference_value=(refs[0] if refs else None),
        offered_value=(offs[0] if offs else None), value_conflict=vconf,
        merge_reason=("merged_cross_notation" if len(ids) > 1 else "single")))
    # participants: winner members once + each exhibit owner as cover bidder
    for m in wmembers:
        part_rows.append(dict(process_id_master=mid, firm_canonical=m, role="winner_member", won=True,
                              source_exhibits=",".join(exhibits)))
    OWNER = {"OBN10": "Obrainsa", "CSP18": "Cosapi"}
    for exh in exhibits:
        owner = OWNER.get(exh)
        if owner and owner not in wmembers:
            part_rows.append(dict(process_id_master=mid, firm_canonical=owner,
                                  role="cover_bidder_listowner", won=False, source_exhibits=exh))

M = pd.DataFrame(master_rows); P = pd.DataFrame(part_rows).drop_duplicates()
MAUDIT = {
 "6-2011-MTC": ("closed","member corrected OHL->GyM (p323 re-read); merge stands","OBN10 p323/CSP18 p315"),
 "7-2011-MTC": ("closed","RESOLVED: winner=Consorcio Cajamarca 2 (Queiroz-Camargo-E.Reyna); OBN10 'Tunel Callao' label = documented error (Res.080 p1834); merged 2 exhibits","Res.080 p1834/1883/1933"),
}
M["audit_status"] = M.process_id_master.map(lambda x: MAUDIT.get(x,("clean","",""))[0])
M["audit_resolution"] = M.process_id_master.map(lambda x: MAUDIT.get(x,("","",""))[1])
M["audit_source_page"] = M.process_id_master.map(lambda x: MAUDIT.get(x,("","",""))[2])
# winner CHRONOLOGY (distinguish designated / initial / final / contracted) for the resolved special cases
WCHRON = {
 "7-2011-MTC": ("Consorcio Cajamarca 2","Consorcio Cajamarca 2","Consorcio Cajamarca 2","Consorcio Cajamarca 2",
    False,True,"OBN10 'Tunel Callao' = documented labeling error (Res.080 p1834); no appeal"),
 "11-2010-MTC": ("Altesa-OAS (descalificado)","Altesa-OAS","Consorcio Cosapi-Johesa","Consorcio Cosapi-Johesa",
    True,True,"CSP18 legend*: Altesa-OAS descalificado -> via recurso de apelacion ante Tribunal OSCE adjudicado a Cosapi-Johesa"),
}
def wc(x,i,default=""):
    return WCHRON[x][i] if x in WCHRON else default
M["cartel_designated_winner"]   = M.process_id_master.map(lambda x: wc(x,0))
M["initial_observed_winner"]    = M.apply(lambda r: wc(r["process_id_master"],1,r["observed_winner"]),axis=1)
M["final_observed_winner"]      = M.apply(lambda r: wc(r["process_id_master"],2,r["observed_winner"]),axis=1)
M["contracted_winner"]          = M.process_id_master.map(lambda x: wc(x,3))
M["winner_changed_after_appeal"]= M.process_id_master.map(lambda x: WCHRON[x][4] if x in WCHRON else False)
M["winner_conflict_resolved"]   = M.process_id_master.map(lambda x: WCHRON[x][5] if x in WCHRON else "")
M["chronology_note"]            = M.process_id_master.map(lambda x: wc(x,6))
M.to_csv(f"{B}\\indecopi_080_process_union_merged.csv", index=False, encoding="utf-8")
P.to_csv(f"{B}\\indecopi_080_process_participants_merged.csv", index=False, encoding="utf-8")

# aliases table: one row per master x alias x source exhibit
ali = []
for _, m in M.iterrows():
    for al in m["process_id_aliases"].split("; "):
        r = Urow[al]
        ali.append(dict(process_id_master=m["process_id_master"], process_id_alias=al,
                        source_exhibit=r["source_exhibits"], source_page=r["source_pages"]))
pd.DataFrame(ali).to_csv(f"{B}\\indecopi_080_process_aliases.csv", index=False, encoding="utf-8")

print("===== CANDIDATE CLASSIFICATION (9 pairs) =====")
print(cls[["pid_a","pid_b","merge_status","project_match","winner_match","members_match","reference_value_match","shared_place_tokens"]].to_string(index=False))
print(f"\nverdict counts:", cls.merge_status.value_counts().to_dict())
n_conf_pairs = int(cls.same_process.sum())
n_merges = len(U) - len(M)   # union-find collapses (handles the 1-2011 3-way)
print(f"\n===== POST-MERGE AUDIT =====")
print(f"N_confirmed_pairs={n_conf_pairs}/9 | N_unresolved={int((~cls.same_process).sum())} | "
      f"merges applied (rows removed)={n_merges}")
print(f"N_union BEFORE={len(U)}  ->  N_union_final={len(M)}  (= 63 - {n_merges})")
print(f"masters with >1 alias: {(M.n_aliases>1).sum()} | multi-exhibit processes: {int((M.n_exhibits>1).sum())} | value_conflict: {int(M.value_conflict.sum())}")
nb = P[P.role=='cover_bidder_listowner'].groupby('process_id_master').size()
print(f"processes with >1 cover bidder: {int((nb>1).sum())}")
print("\nNOT-merged candidate pairs (needs visual re-read):")
print(cls[~cls.same_process][["pid_a","pid_b","merge_status","winner_a","winner_b","project_a","project_b"]].to_string(index=False))
print("\nmerged (multi-alias) masters:")
print(M[M.n_aliases>1][["process_id_master","process_id_aliases","observed_winner","winner_members"]].to_string(index=False))
print("\nTRUE NCartelProcesses (winner-member, de-double-counted):")
print(P[P.won].groupby("firm_canonical").process_id_master.nunique().sort_values(ascending=False).to_string())
print("\ncover-bids per firm:", P[~P.won].groupby("firm_canonical").process_id_master.nunique().to_dict())
