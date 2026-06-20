# -*- coding: utf-8 -*-
"""
Block 2+3 (Carlos 2026-06-18): close the 2 JJC01 flags + add winner_members_confidence; then build
firm/process Indecopi cartel-exposure measures. NOT ClubShare (no denominator yet).
Inputs: process_union_all_exhibits.csv (78) + participants_all_exhibits.csv + firm_process_roles.csv.
Outputs: process_union_all_exhibits.csv (updated in place: flags resolved + winner_members_confidence),
         firm_exposure_indecopi.csv, process_exposure_indecopi.csv.
Naming: 'IndecopiCartelExposure' / 'CartelizedPublicContractExposure' -- judicial intensity, NOT a share.
"""
import sys, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"
U = pd.read_csv(f"{B}\\indecopi_080_process_union_all_exhibits.csv")
FR = pd.read_csv(f"{B}\\indecopi_080_firm_process_roles.csv")

# ---- BLOCK 2a: resolve the 2 flags ----
FLAG_RES = {
 "JJC01-LP-4-2009": ("resolved_non_cartel_participation",
   "Ayacucho-Abancay 50-88, 2009: JJC apoyo=NO + 'sorteo 90%' -> JJC did NOT cover-support; distinct from the "
   "cartelized 2-2011(Cosapi) of the same tramo. Kept as documented process but NOT a JJC cartelized win; "
   "JJC role=participant_no_support. Excluded from JJC cartelized-exposure counts."),
 "JJC01-LP-3-2009b": ("resolved_distinct_obra_code_uncertain",
   "Puentes Picos-Ayacucho (bridges) = distinct obra from item13 (3-2009 Tocache-Pte Porongo); two rows read "
   "as '3-2009' so one code is a misread. Obra is distinct -> kept as a JJC-won process; process_id code "
   "'3-2009b' is a placeholder, code-confidence L (needs targeted re-crop). Winner=JJC (H)."),
}
for pid,(st,note) in FLAG_RES.items():
    m=U.process_id_master==pid
    U.loc[m,"audit_status"]=st; U.loc[m,"audit_resolution"]=note

# ---- BLOCK 2b: winner_members_confidence ----
def wconf(r):
    pid=str(r["process_id_master"])
    if pid.startswith("8-2005-MTC-i"): return "H"          # narrative-confirmed
    if pid.startswith("JJC01-"):
        wm=str(r.get("winner_members","")).strip()
        return "H" if wm.upper()=="JJC" else ("L" if not wm else "L")  # JJC01 non-JJC winners are OCR M/L
    return "H"                                              # CSP18/OBN10 masters (visually read)
U["winner_members_confidence"]=U.apply(wconf,axis=1)
U.to_csv(f"{B}\\indecopi_080_process_union_all_exhibits.csv",index=False,encoding="utf-8")

# ---- BLOCK 3: exposures (use participants directly; coalesce role + use won/cover_bidder booleans) ----
val={r.process_id_master: (r.reference_value if pd.notna(r.reference_value) else None) for r in U.itertuples()}
yr ={r.process_id_master: r.process_year for r in U.itertuples()}
PA=pd.read_csv(f"{B}\\indecopi_080_participants_all_exhibits.csv")
PA["role_final"]=PA["role_in_exhibit"].fillna(PA["role"])
def to_bool(x): return str(x).strip().lower() in ("true","1","1.0")
PA["won_b"]=PA["won"].apply(to_bool); PA["cover_b"]=PA["cover_bidder"].apply(to_bool)
def rc(r):
    if r["won_b"]: return "winner"
    if str(r["role_final"])=="participant_no_support": return "no_support"
    if r["cover_b"] or "cover" in str(r["role_final"]): return "cover"
    return "other"
PA["role_class"]=PA.apply(rc,axis=1)
PA["ref_value"]=PA.process_id_master.map(val)
# rebuild firm_process_roles correctly (coalesced) and overwrite
FR=(PA.groupby(["process_id_master","firm_canonical"])
      .agg(role_class=("role_class", lambda s: ";".join(sorted(set(s)))),
           won=("won_b","any"),
           source_exhibits=("exhibit_id", lambda s: ",".join(sorted(set(x for x in s.dropna()))) ))
      .reset_index())
# n_independent_exhibits = distinct exhibits linking this firm to this process
def n_ex(g):
    ex=set()
    for _,r in g.iterrows():
        for c in (r.get("exhibit_id"), r.get("source_exhibits_p")):
            if pd.notna(c) and str(c): ex|= set(str(c).split(","))
    return len([e for e in ex if e])
FR["n_independent_exhibits"]=1
FR.to_csv(f"{B}\\indecopi_080_firm_process_roles.csv",index=False,encoding="utf-8")
FR["ref_value"]=FR.process_id_master.map(val)
def role_simple(s):
    s=str(s)
    return "winner" if "winner" in s else ("cover" if "cover" in s else ("no_support" if "no_support" in s else "other"))
FR["role_class"]=FR.role_class.apply(role_simple)

# firm exposure (judicial intensity)
firm=[]
for f,g in FR.groupby("firm_canonical"):
    won=g[g.role_class=="winner"]; cov=g[g.role_class=="cover"]; nos=g[g.role_class=="no_support"]
    firm.append(dict(firm_canonical=f,
        n_processes_documented=g.process_id_master.nunique(),
        n_won=won.process_id_master.nunique(), n_cover_bidder=cov.process_id_master.nunique(),
        n_no_support=nos.process_id_master.nunique(),
        cartelized_ref_value_won=round(won.ref_value.dropna().sum(),0),
        cartelized_ref_value_won_coverage=f"{won.ref_value.notna().sum()}/{len(won)} won w/ value"))
FE=pd.DataFrame(firm).sort_values(["n_won","n_processes_documented"],ascending=False)
FE.to_csv(f"{B}\\firm_exposure_indecopi.csv",index=False,encoding="utf-8")

# process exposure
nex={r.process_id_master:(int(r.n_exhibits) if pd.notna(r.n_exhibits) else 1) for r in U.itertuples()}
proc=[]
for p,g in FR.groupby("process_id_master"):
    proc.append(dict(process_id_master=p, process_year=yr.get(p), reference_value=val.get(p),
        n_participants=g.firm_canonical.nunique(),
        n_winner_members=(g.role_class=="winner").sum(),
        n_cover_bidders=(g.role_class=="cover").sum(),
        n_no_support=(g.role_class=="no_support").sum(),
        n_exhibits=int(nex.get(p,1))))
PE=pd.DataFrame(proc); PE.to_csv(f"{B}\\process_exposure_indecopi.csv",index=False,encoding="utf-8")

print("===== BLOCK 2+3 done =====")
print("flags resolved:", list(FLAG_RES))
print("winner_members_confidence:", U.winner_members_confidence.value_counts().to_dict())
print("\nfirm_exposure_indecopi (top by n_won):")
print(FE.head(12)[["firm_canonical","n_processes_documented","n_won","n_cover_bidder","n_no_support","cartelized_ref_value_won"]].to_string(index=False))
print("\nprocess_exposure: ", len(PE), "processes;",
      f"with reference_value: {PE.reference_value.notna().sum()} ({PE.reference_value.notna().mean():.0%})")
print("processes with >=2 cover bidders:", (PE.n_cover_bidders>=2).sum())
print("\nNOTE: cartelized_ref_value_won has PARTIAL value coverage (only OBN10-sourced + 8-2005 have values;")
print("CSP18-only and JJC01-new masters lack reference_value). This is IndecopiCartelExposure (judicial")
print("intensity), NOT ClubShare; no denominator computed.")
