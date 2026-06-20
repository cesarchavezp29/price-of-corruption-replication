# -*- coding: utf-8 -*-
"""
GATE (Carlos 2026-06-18): does the Indecopi cartelized-process universe join cleanly to SEACE?
B-route test. Extract cartelized process codes from Anexo 2 (pp2578-2625), match to the SEACE
tender index by EXACT code signature (num-year + MTC entity) -- NOT obra-name fuzzy -- and report
MatchRate + main no-match causes. Decision: >=80% exact -> B as backbone; 50-79% -> B+fuzzy+manual;
<50% -> systematic visual Anexo 2.
Output: data/processed/lavajato/indecopi_seace_gate.csv + console summary.
"""
import sys, re, glob
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import fitz, pandas as pd

PDF = r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021\Resolucion_080_2021_CLC_INDECOPI.pdf"
SEACE = r"D:\Investigacion\LavaJato\data\processed\seace"
OUT = r"D:\Investigacion\LavaJato\data\processed\lavajato\indecopi_seace_gate.csv"

# --- 1. cartelized codes from Anexo 2 (process_id column) — keep the TYPE prefix ---
def norm_pref(p):
    p = p.upper().replace(".","")
    return "LP" if p in ("LP","LPN") else p     # collapse LP/LPN (licitacion publica = the cartel type)
CODE = re.compile(r"\b(LPN?|LP|AMC|CP|ADP|ADS)\s*[-\s]?\s*(\d{1,3})\s*[-\s]?\s*(\d{4})\s*[/\-]\s*(MTC|GRC?A?J?)", re.I)
doc = fitz.open(PDF)
codes = {}
for p in range(2578, 2626):
    t = doc.load_page(p-1).get_text()
    for m in CODE.finditer(t.replace("\n", " ")):
        pref, num, yr = norm_pref(m.group(1)), int(m.group(2)), m.group(3)
        if 2001 <= int(yr) <= 2017 and num <= 60:
            codes.setdefault((pref, num, yr), m.group(0))
doc.close()
lp = {k:v for k,v in codes.items() if k[0]=="LP"}
print(f"Anexo-2 code signatures: {len(codes)} total | LP/LPN (cartel type): {len(lp)}")

# --- 2. SEACE tender index: FULL prefix+num+year from title, MTC/PROVIAS entity ---
TCODE = re.compile(r"\b(LPN?|LP|AMC|CP|ADP|ADS|INTER|PFN)\s*-\s*(\d{1,3})\s*-\s*(\d{4})\s*-?\s*MTC", re.I)
rows = []
for f in sorted(glob.glob(f"{SEACE}\\tenders\\year=*\\*.parquet")):
    if not (2001 <= int(f.split('year=')[1][:4]) <= 2018):
        continue
    d = pd.read_parquet(f, columns=["ocid","title","procuringEntity_name","value_amount","numberOfTenderers"])
    d = d[d["title"].notna()]
    for _, r in d.iterrows():
        mm = TCODE.search(str(r["title"]))
        if not mm: continue
        ent = str(r["procuringEntity_name"]).upper()
        if "TRANSPORTE" in ent or "PROVIAS" in ent or "MTC" in ent or "MTC" in str(r["title"]).upper():
            rows.append({"ocid": r["ocid"], "pref": norm_pref(mm.group(1)), "num": int(mm.group(2)),
                         "yr": mm.group(3), "entity": r["procuringEntity_name"],
                         "title": str(r["title"])[:80], "value": r["value_amount"],
                         "n_tenderers": r["numberOfTenderers"]})
seace = pd.DataFrame(rows)
# index: prefer the highest-value tender per (pref,num,yr) (the real LP work, not a tiny re-use)
seace = seace.sort_values("value", ascending=False).drop_duplicates(subset=["pref","num","yr"])
idx = {(r["pref"], r["num"], r["yr"]): r for _, r in seace.iterrows()}
print(f"SEACE MTC tenders indexed (full code): {len(seace)} | LP-type: {(seace.pref=='LP').sum()}")

# --- 3. match LP cartel codes on FULL signature; value sanity (cartel works > S/8M per p2551) ---
res = []
for (pref, num, yr), raw in sorted(lp.items()):
    hit = idx.get((pref, num, yr))
    val = hit["value"] if hit is not None else None
    res.append({"indecopi_code_raw": raw, "pref": pref, "num": num, "yr": yr,
                "matched": hit is not None,
                "value_ge_8M": (val is not None and val >= 8_000_000),
                "ocid": hit["ocid"] if hit is not None else "",
                "seace_value": val if hit is not None else "",
                "seace_entity": hit["entity"] if hit is not None else "",
                "seace_title": hit["title"] if hit is not None else ""})
g = pd.DataFrame(res)
g.to_csv(OUT, index=False, encoding="utf-8")

n = len(g); matched = int(g["matched"].sum()); precise = int((g["matched"] & g["value_ge_8M"]).sum())
print(f"\n=== GATE RESULT (LP/LPN cartel codes, full-signature match) ===")
print(f"LP codes searched: {n} | exact code+entity match: {matched} ({matched/n:.0%}) | "
      f"AND value>=S/8M (road-work plausible): {precise} ({precise/n:.0%})")
print("decision: >=80% -> B backbone | 50-79% -> B+fuzzy+manual | <50% -> visual Anexo 2")
pre2004 = g[(g.yr.astype(int)<=2003)];
print(f"\nno-match cause #1 = OCDS pre-2004 censoring: {(~g['matched'])[g.yr.astype(int)<=2003].sum()} of {len(pre2004)} pre-2004 LP codes unmatched")
print(f"match rate among 2004+ LP codes: {g[g.yr.astype(int)>=2004]['matched'].mean():.0%}")
print("\n--- matched road works (value>=S/8M) ---")
print(g[g.matched & g.value_ge_8M].head(12)[["pref","num","yr","seace_value","seace_title"]].to_string(index=False))
print("\n--- matched but SMALL value (likely wrong process / re-used number) ---")
print(g[g.matched & ~g.value_ge_8M].head(8)[["num","yr","seace_value","seace_title"]].to_string(index=False))
