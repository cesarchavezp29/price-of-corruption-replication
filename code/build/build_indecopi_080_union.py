# -*- coding: utf-8 -*-
"""
Union of the firm-specific APOYO exhibits into a process-level winner universe (Carlos 2026-06-18).
Exhibits: OBN10 (Obrainsa) = indecopi_080_process_winners.csv (38); CSP18 (Cosapi) =
indecopi112_cosapi_apoyo.csv (25, cross-checked vs visual p315/p316). Each exhibit owner is a
COVER BIDDER (won=0) in its own rows; winner = Buena Pro column. NOT a simple append+drop_duplicates:
process_id_full key with CONSERVATIVE normalization; do NOT collapse CLASICO vs MTC/20, sub-tramos, or
same num+year w/ different obra. Two products:
  indecopi_080_process_union.csv        (one row per unique process)
  indecopi_080_process_participants.csv (one row per firm x process x exhibit)
observed_winner_from_exhibit only (designated only where the resolution states the internal assignment).
"""
import sys, re, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"

CANON = ["Altesa","Andrade Gutierrez","Aramsa","Conalvias","CASA","Conciviles","Camargo Correa",
 "Constructora Malaga","Grupo Odebrecht","Grupo OHL","Constructora TP","Upaca","CyM","OAS","Queiroz Galvao",
 "Cosapi","E. Reyna","Eivisac","Energoprojekt","GyM","Grupo Plaza","Iccgsa","Jaccsa","JCCG","JJC","Johesa",
 "Montes Hnos.","Obrainsa","San Martin","Superconcreto","TyT","Aterpa"]
ALIAS = {"energoprojekt":"Energoprojekt","johesa":"Johesa","johe":"Johesa","iccgsa":"Iccgsa","gym":"GyM",
 "g y m":"GyM","obrascon":"Grupo OHL"," ohl":"Grupo OHL","huarte":"Grupo OHL","grupo plaza":"Grupo Plaza",
 "cosapi":"Cosapi","superconcreto":"Superconcreto","conalvias":"Conalvias","queiroz":"Queiroz Galvao",
 "andrade":"Andrade Gutierrez","constructora tp":"Constructora TP","tizon":"Constructora TP",
 "malaga":"Constructora Malaga","reyna":"E. Reyna","administracion":"CASA"," casa":"CASA","aramsa":"Aramsa",
 "mineros":"CyM","cym":"CyM","jjc":"JJC","jc contratistas":"JCCG","upaca":"Upaca","eivisac":"Eivisac",
 "eivi":"Eivisac","obrainsa":"Obrainsa","san martin":"San Martin","altesa":"Altesa","aterpa":"Aterpa",
 "camargo":"Camargo Correa","odebrecht":"Grupo Odebrecht"," oas":"OAS","montes":"Montes Hnos.",
 "conciviles":"Conciviles","construcciones civiles":"Conciviles","alva centurion":"Jaccsa","jaccsa":"Jaccsa"}
def canon_members(raw):
    low = " "+str(raw).lower().replace(";"," ; ")+" "; out=[]
    for tok,c in ALIAS.items():
        if tok in low and c not in out: out.append(c)
    return out

STOP = set("carretera tramo obra de la el los las y del rehabilitacion mejoramiento construccion ejecucion "
           "contratista que ejecutara contratacion km dv puente pte saldo proyecto integracion vial sub "
           "secciones cerradas a al sector".split())
def obra_tokens(s):
    toks = re.findall(r"[a-zñáéíóú]{4,}", str(s).lower())
    return {t for t in toks if t not in STOP}

# type prefix OPTIONAL (CSP18 hand-read codes like '09-2009-MTC/20' carry no prefix)
PT = re.compile(r"(LP\s*PSA|LP\s*CLASICO|LF\s*CLASICO|AMC\s*CLASICO|CONV|LPN|LP|AMC|CP|ADP)?\.?\s*N?[°º]?\s*0*(\d{1,3})\s*-\s*0*(\d{4})\s*([/\-][A-Za-z0-9./.]+)?", re.I)
def normalize(raw):
    s = str(raw).replace("N°","").strip()
    m = PT.search(s)
    if not m or m.group(2) is None:
        return dict(ptype="?",num=None,year=None,suffix="",classic="CLASICO" in s.upper(),norm=s)
    ptype=re.sub(r"\s+"," ",(m.group(1) or "").upper()); num=int(m.group(2)); yr=m.group(3)
    suf=(m.group(4) or "").upper().strip("/-").replace(" ","")
    ent = "MTC" if "MTC" in suf else ("GRCAJ" if "GRC" in suf else (suf[:6] if suf else ""))
    classic = ("CLASICO" in (ptype or "")) or ("CLASICO" in s.upper())
    return dict(ptype=ptype or "LP?",num=num,year=yr,suffix=ent,classic=classic,
                norm=f"{num}-{yr}-{ent}" + ("|CLASICO" if classic else ""))

# ---- load OBN10 ----
obn = pd.read_csv(f"{B}\\indecopi_080_process_winners.csv")
ex_rows = []  # normalized per-exhibit process records
for _, r in obn.iterrows():
    nz = normalize(r["process_id_full"])
    ex_rows.append(dict(exhibit="OBN10",owner="Obrainsa",raw=r["process_id_full"],obra=r["project_name"],
        year=str(int(r["process_year"])),ref=r["reference_value"],off=r["offered_value"],
        winner=r["observed_winner_consorcio"],members=r["member_firms_canonical"],
        page=r["source_page"],conf=r["reading_confidence"],**{k:v for k,v in nz.items() if k!="year"}))
# ---- load CSP18 (= the 25 hand-read; Cosapi exhibit) ----
# VERIFIED-CODE overlay (raw preserved): visual re-read 2026-06-18 of p315 item 15 ->
# the '01-2011b' placeholder is really process 07-2011-MTC/20 (Cochabamba-Cajamarca, Chota-Bambamarca-Hualgayoc).
VERIFIED_CODE = {"01-2011b-MTC/20": "07-2011-MTC/20"}
csp = pd.read_csv(f"{B}\\indecopi112_cosapi_apoyo.csv")
for _, r in csp.iterrows():
    code_v = VERIFIED_CODE.get(str(r["codigo"]).strip(), r["codigo"])
    nz = normalize(code_v)
    mem = "; ".join(canon_members(r.get("firmas_miembro","")))
    ex_rows.append(dict(exhibit="CSP18",owner="Cosapi",raw=r["codigo"],obra=r.get("obra",""),
        year=nz["year"],ref=None,off=None,winner=r.get("ganador_consorcio",""),members=mem,
        page=315,conf=r.get("confianza_lectura","M"),**{k:v for k,v in nz.items() if k!="year"}))
ex = pd.DataFrame(ex_rows)

# ---- union: group by (num,year,suffix); within group merge only if obra-compatible ----
def compatible(a,b):
    ta,tb = obra_tokens(a),obra_tokens(b)
    if not ta or not tb: return False
    return len(ta & tb) >= 2   # >=2 shared place tokens

# first pass: AUTO-MERGE only on identical strict key (num,year,suffix,classic) + obra-compatible
clusters = []
seen = set()
for i,r in ex.iterrows():
    if i in seen: continue
    cl=[i]; seen.add(i)
    for j,r2 in ex.iterrows():
        if j in seen: continue
        if r["num"]==r2["num"] and r["year"]==r2["year"] and r["suffix"]==r2["suffix"] \
           and r["classic"]==r2["classic"] and compatible(r["obra"],r2["obra"]):
            cl.append(j); seen.add(j)
    clusters.append(cl)

# unique process_id_full: when several clusters share the same base key, disambiguate + flag collision
base_count = {}
def base_key(cl):
    r = ex.loc[cl[0]]
    return f"{r['num']}-{r['year']}-{r['suffix']}" + ("|CLASICO" if r['classic'] else "")
for cl in clusters:
    base_count[base_key(cl)] = base_count.get(base_key(cl),0)+1

part_rows=[]; assigned={}; union=[]
for cl in clusters:
    rows = ex.loc[cl]
    base = base_key(cl)
    collision = base_count[base] > 1   # same num-year-suffix-classic but distinct (incompatible obra)
    if collision:
        assigned[base] = assigned.get(base,0)+1
        pid = f"{base}#c{assigned[base]}"
    else:
        pid = base
    exhibits = sorted(set(rows["exhibit"]))
    winners = sorted(set(str(w) for w in rows["winner"] if str(w)!="nan"))
    refs = sorted(set(v for v in rows["ref"] if pd.notna(v)))
    obras = sorted(set(str(o) for o in rows["obra"]))
    wconf = "winner_conflict" if len(winners)>1 else ""
    vconf = "value_conflict" if len(refs)>1 else ""
    pconf = "name_conflict" if (len(obras)>1 and len(rows)>1) else ""
    union.append(dict(process_id_full=pid,process_year=rows.iloc[0]["year"],
        project_name=obras[0],reference_value=(refs[0] if refs else None),
        offered_value=next((v for v in rows["off"] if pd.notna(v)),None),
        observed_winner_consorcio="; ".join(winners),
        winner_members_canonical="; ".join(sorted(set(m for ms in rows["members"] for m in str(ms).split("; ") if m))),
        n_exhibits=len(exhibits),source_exhibits=",".join(exhibits),
        source_pages=",".join(sorted(set(str(p) for p in rows["page"]))),
        value_conflict=vconf,winner_conflict=wconf,project_name_conflict=pconf,
        probable_code_collision=("probable_code_collision" if collision else ""),
        norm_num=rows.iloc[0]["num"],norm_suffix=rows.iloc[0]["suffix"],norm_classic=rows.iloc[0]["classic"],
        union_confidence=("M" if (wconf or collision or "M" in set(rows["conf"])) else "H")))
    # participants: winner members (won) + each exhibit owner (cover bidder)
    wmem = set(m for ms in rows["members"] for m in str(ms).split("; ") if m)
    for m in wmem:
        part_rows.append(dict(process_id_full=pid,firm_canonical=m,exhibit_id=",".join(exhibits),
            exhibit_owner="(winner)",role_in_exhibit="winner_member",won=True,cover_bidder=False,
            participant=True,source_page=rows.iloc[0]["page"],reading_confidence=rows.iloc[0]["conf"]))
    for _,rr in rows.iterrows():
        if rr["owner"] not in wmem:
            part_rows.append(dict(process_id_full=pid,firm_canonical=rr["owner"],exhibit_id=rr["exhibit"],
                exhibit_owner=rr["owner"],role_in_exhibit="cover_bidder_listowner",won=False,
                cover_bidder=True,participant=True,source_page=rr["page"],reading_confidence=rr["conf"]))

U = pd.DataFrame(union); P = pd.DataFrame(part_rows).drop_duplicates()
P = P[P.firm_canonical.notna() & (P.firm_canonical!="nan") & (P.firm_canonical!="")]

# cross-notation candidates: SAME num+year+obra-compatible but DIFFERENT suffix/classic notation
# (e.g. CSP18 '9-2009-MTC/20' vs OBN10 'LP CLASICO 9-2009') -> NOT auto-merged (conservative), flag for manual review
cands = []
for a in range(len(U)):
    for b in range(a+1, len(U)):
        ra, rb = U.iloc[a], U.iloc[b]
        if ra["norm_num"]==rb["norm_num"] and ra["process_year"]==rb["process_year"] \
           and (ra["norm_suffix"]!=rb["norm_suffix"] or ra["norm_classic"]!=rb["norm_classic"]) \
           and compatible(ra["project_name"], rb["project_name"]):
            cands.append((ra["process_id_full"], rb["process_id_full"], ra["source_exhibits"], rb["source_exhibits"]))
pd.DataFrame(cands, columns=["pid_a","pid_b","exhibits_a","exhibits_b"]).to_csv(
    f"{B}\\indecopi_080_union_crossnotation_candidates.csv", index=False, encoding="utf-8")

U.to_csv(f"{B}\\indecopi_080_process_union.csv",index=False,encoding="utf-8")
P.to_csv(f"{B}\\indecopi_080_process_participants.csv",index=False,encoding="utf-8")

# ---- audit ----
n_obn=(ex.exhibit=="OBN10").sum(); n_csp=(ex.exhibit=="CSP18").sum()
overlap=U[U.n_exhibits>1]
print("===== UNION AUDIT =====")
print(f"N_OBN10={n_obn} | N_CSP18={n_csp} | N_union={len(U)} | overlap (>=2 exhibits)={len(overlap)}")
print(f"identity check: OBN10+CSP18-overlap = {n_obn+n_csp-len(overlap)} vs N_union {len(U)}")
print(f"conflicts: winner={int((U.winner_conflict!='').sum())} value={int((U.value_conflict!='').sum())} name={int((U.project_name_conflict!='').sum())}")
print(f"probable_code_collision (same num-year-notation, diff obra): {int((U.probable_code_collision!='').sum())}")
print(f"true dup process_id_full (must be 0): {U.process_id_full.duplicated().sum()}")
print(f"CROSS-NOTATION candidates (same num+year+obra, diff CLASICO/MTC notation -> manual-review, NOT auto-merged): {len(cands)}")
for c in cands[:15]: print("   ", c[0], "<~>", c[1], "|", c[2], c[3])
print("\noverlap processes (same process in both exhibits):")
print(overlap[["process_id_full","project_name","observed_winner_consorcio","source_exhibits","winner_conflict"]].head(20).to_string(index=False))
print("\nparticipants:", len(P), "| distinct firms:", P.firm_canonical.nunique())
print("cover_bidder rows by owner:", P[P.cover_bidder].exhibit_owner.value_counts().to_dict())
print("\nNCartelProcesses by firm (winner-member):")
print(P[P.won].groupby("firm_canonical").process_id_full.nunique().sort_values(ascending=False).to_string())
