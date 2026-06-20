# -*- coding: utf-8 -*-
"""
MERGE JJC01 into the universe (Carlos 2026-06-18: resolve item9 then fuse).
Inputs: process_union_merged.csv (55) + participants_merged.csv (CSP18+OBN10),
        jjc01_rows.csv (52) + jjc01_newcode_confirmation.csv (26 verdicts).
item9 RESOLVED via narrative (p486/487/1182/1340): LPN 8-2005/MTC/20 has TWO items ->
  item1 = Abra Malaga-Alfamayo TI (Abra Malaga-Carrizales) VR 49.48M winner ICCGSA;
  item2 = TII (Carrizales-Alfamayo) VR 36.48M winner JJC (OBN10 'JCCG' was an OCR misread of JJC).
  -> split the collapsed '8-2005-MTC' master into 8-2005-MTC-i1 / 8-2005-MTC-i2; JJC01 item9 = i2 (existing).
Merge rules: 26 exact-code + 3 misread(19->20-2009,43->33-2012,45->002-2014) + item9 -> add JJC as participant
to the existing master (role from support); 20 confirmed-new + item17(lowconf) + item14(non-cartel flag) ->
new masters. Products: process_union_all_exhibits / participants_all_exhibits / firm_process_roles + metrics.
"""
import sys, re, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"
U = pd.read_csv(f"{B}\\indecopi_080_process_union_merged.csv")
P = pd.read_csv(f"{B}\\indecopi_080_process_participants_merged.csv")
J = pd.read_csv(f"{B}\\indecopi_080_jjc01_rows.csv")
C = pd.read_csv(f"{B}\\indecopi_080_jjc01_newcode_confirmation.csv")
jrole = {r.item_id: r for r in J.itertuples()}
def num_year(s):
    m=re.search(r"(\d{1,3})-(\d{4})", str(s)); return (int(m.group(1)),m.group(2)) if m else (None,None)

# ---- 1) split the collapsed 8-2005 master into item1 (ICCGSA) / item2 (JJC) ----
U = U[U.process_id_master!="8-2005-MTC"].copy()
base = dict(process_year="2005", source_exhibits="OBN10,CSP18", n_exhibits=2,
            value_conflict=0, merge_reason="split_items_per_narrative", audit_status="closed",
            audit_resolution="LPN 8-2005 has 2 items (narrative p486/1182); OBN10 T2 'JCCG'=JJC OCR fix",
            audit_source_page="Res.080 p486/487/1182/1340")
U = pd.concat([U, pd.DataFrame([
 {**base, "process_id_master":"8-2005-MTC-i1","process_id_aliases":"8-2005-MTC-i1 (OBN10/CSP18)",
   "project_name":"Abra Malaga-Alfamayo TI (Abra Malaga-Carrizales)","observed_winner":"ICCGSA (turno GyM)",
   "winner_members":"Iccgsa","reference_value":49476897.57,"offered_value":53567209.32,"n_aliases":1},
 {**base, "process_id_master":"8-2005-MTC-i2","process_id_aliases":"8-2005-MTC-i2 (OBN10/JJC01)",
   "project_name":"Abra Malaga-Alfamayo TII (Carrizales-Alfamayo)","observed_winner":"JJC (2do turno)",
   "winner_members":"JJC","reference_value":36482693.92,"offered_value":39529460.94,"n_aliases":1},
])], ignore_index=True)

# ---- 2) classify each JJC01 item: target master (existing) or new ----
verdict = {r.item: r for r in C.itertuples()}
EXIST_TARGET = {19:"20-2009", 43:"33-2012", 45:"002-2014", 9:"8-2005-MTC-i2"}
unionkeys = {num_year(p): p for p in U.process_id_master}
def find_master(num, yr):
    return unionkeys.get((num, yr))

new_masters=[]; jjc_part=[]; resolved=[]
for r in J.itertuples():
    it=r.item_id; num,yr=r.norm_num, str(r.norm_year)
    role = r.support_role; won = bool(r.won)
    # decide target
    target=None; status=None
    if it in EXIST_TARGET:
        # misread/resolved -> map to known master (match by num-year of the target, or explicit i2)
        if it==9: target="8-2005-MTC-i2"
        else:
            tnum,tyr=num_year(EXIST_TARGET[it]); target=find_master(tnum,tyr) or (EXIST_TARGET[it]+"-MTC")
        status="existing_misread_or_resolved"
    else:
        m=find_master(num,yr)
        if m: target=m; status="exact_code_existing"
        else: status="new"
    if status=="new":
        new_masters.append(dict(process_id_master=f"JJC01-{r.process_id_raw}", process_year=yr,
            project_name=verdict[it].obra if it in verdict else "", observed_winner=r.ganador_short,
            winner_members="", reference_value=None, offered_value=None, n_aliases=1, n_exhibits=1,
            source_exhibits="JJC01", value_conflict=0,
            merge_reason=(verdict[it].verdict if it in verdict else "new"),
            audit_status=("flagged" if (verdict.get(it) and verdict[it].verdict in
                ("possibly_non_cartel","genuinely_new_lowconf")) else "clean"),
            audit_resolution=(verdict[it].note if it in verdict else ""), audit_source_page="JJC01 p312-313"))
        target=f"JJC01-{r.process_id_raw}"
    # JJC participant row (role from support; legend si/si*/no)
    jjc_part.append(dict(process_id_master=target, firm_canonical="JJC", exhibit_id="JJC01",
        exhibit_owner="JJC", role_in_exhibit=role, won=won,
        cover_bidder=(role in ("cover_bidder","cover_bidder_uncertain_target")),
        participant=True, support_status=r.apoyo, source_page=r.source_page,
        reading_confidence=r.reading_confidence))
    resolved.append((it, r.process_id_raw, status, target, role))

# append JJC01 to the source_exhibits / n_exhibits of every EXISTING master JJC01 matched
matched_existing = {t for _,_,s,t,_ in resolved if s!="new"}
def add_jjc(row):
    if row["process_id_master"] in matched_existing:
        se=str(row.get("source_exhibits",""));
        if "JJC01" not in se:
            row["source_exhibits"]=(se+",JJC01").strip(","); row["n_exhibits"]=(row.get("n_exhibits",1) or 1)+1
    return row
U = U.apply(add_jjc, axis=1)
Uall = pd.concat([U, pd.DataFrame(new_masters)], ignore_index=True)
# winner_member firms from JJC01 ganador for NEW masters (only JJC reliably; others low-conf -> leave to obra)
Pall = pd.concat([P, pd.DataFrame(jjc_part)], ignore_index=True)
Uall.to_csv(f"{B}\\indecopi_080_process_union_all_exhibits.csv", index=False, encoding="utf-8")
Pall.to_csv(f"{B}\\indecopi_080_participants_all_exhibits.csv", index=False, encoding="utf-8")

# ---- 3) firm_process_roles (firm x process dedup; roles + evidence intensity) ----
fr=[]
for (pid,firm),g in Pall.groupby(["process_id_master","firm_canonical"]):
    exhibits=sorted(set(g.get("exhibit_id", pd.Series(dtype=str)).dropna().tolist()) |
                    set(g.get("source_exhibits", pd.Series(dtype=str)).dropna().tolist()))
    roles=sorted(set(g.get("role_in_exhibit", g.get("role", pd.Series(dtype=str))).dropna().tolist()))
    fr.append(dict(process_id_master=pid, firm_canonical=firm,
        roles_observed="; ".join(roles), won=bool(g["won"].any()),
        n_independent_exhibits=len([e for e in exhibits if e]),
        source_exhibits=",".join([e for e in exhibits if e])))
FR=pd.DataFrame(fr); FR.to_csv(f"{B}\\indecopi_080_firm_process_roles.csv", index=False, encoding="utf-8")

# ---- metrics / gate ----
from collections import Counter
st=Counter(s for _,_,s,_,_ in resolved)
print("===== MERGE-ALL GATE =====")
print(f"universe BEFORE (with 8-2005 split): {len(U)}  ->  AFTER (all exhibits): {len(Uall)}  (+{len(new_masters)} new JJC01 masters)")
print("JJC01 item disposition:", dict(st))
ncb = Pall[Pall.get('cover_bidder')==True].groupby("process_id_master").size()
print(f"participants_all rows: {len(Pall)} | firm-process roles: {len(FR)}")
print(f"processes with >=1 cover bidder (N_cover_bidders_p basis): {Pall[Pall.get('cover_bidder')==True]['process_id_master'].nunique()}")
print(f"processes documented by >1 exhibit (N_independent_evidence, process-level): {(Uall['n_exhibits'].fillna(1)>1).sum()}")
print("\nJJC roles added:", Counter(p['role_in_exhibit'] for p in jjc_part))
print("new masters (sample):", [m['process_id_master'] for m in new_masters][:12], "...")
print("flagged new masters:", [m['process_id_master'] for m in new_masters if m['audit_status']=='flagged'])
print("\nNCartelProcesses TOP (winner-member, all exhibits):")
print(FR[FR.won].groupby("firm_canonical").process_id_master.nunique().sort_values(ascending=False).head(12).to_string())
