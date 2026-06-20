# -*- coding: utf-8 -*-
r"""One-shot replication of The Price of Corruption (python side: dataset builds + analyses + headline numbers).
Regenerates the contrast and crowd-out panels and re-runs every python analysis, printing the headline figures
for verification against the manuscript. Stata regressions (contrast, reconciliation, bounds, overrun) are run
separately per docs/REPLICATION.md. Continues on error and reports a summary.
"""
import subprocess, sys, os
PY = r"C:\Users\User\AppData\Local\Python\pythoncore-3.14-64\python.exe"
ROOT = r"D:\Investigacion\LavaJato"
STEPS = [
    ("Rebuild contrast panel (geocode + merge)", "code/build/build_anexo2_contrast_v2.py"),
    ("Screen validation (ROC, bootstrap, DeLong)", "code/build/fig_screens_roc.py"),
    ("Bid-distribution + FE-ladder figures", "code/build/fig_bid_and_ladder.py"),
    ("Crowd-out, district", "code/build/crowdout_pipeline.py"),
    ("Crowd-out, region + national", "code/build/crowdout_region.py"),
    ("Crowd-out figure", "code/build/fig_crowdout.py"),
    ("Faber decomposition of the LJ null", "code/build/faber_decomp.py"),
]
# lines worth surfacing as headline numbers
KEY = ("AUC", "gap level", "DeLong", "colluded-exposure", "reg-cartel", "NODE", "CROSS",
       "geocoded", "districts:", "median 108", "winner bid")

def merge_check():
    import pandas as pd
    P = pd.read_csv(os.path.join(ROOT, "data/processed/stata/household_ma_panel_cartel.csv"))
    dup = int(P.duplicated(["ubigeo", "year"]).sum())
    print(f"  base panel: {len(P)} rows, {P.ubigeo.nunique()} districts, dup(ubigeo,year)={dup}",
          "OK" if dup == 0 else "FAIL")

print("=" * 70, "\nMERGE INTEGRITY\n", "=" * 70)
merge_check()
results = []
for name, rel in STEPS:
    print("\n" + "=" * 70, f"\n{name}\n", "-" * 70)
    r = subprocess.run([PY, os.path.join(ROOT, rel)], capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    for ln in out.splitlines():
        if any(k in ln for k in KEY) and "Warning" not in ln:
            print("  ", ln.strip())
    results.append((name, "ok" if r.returncode == 0 else f"ERR rc={r.returncode}"))
print("\n" + "=" * 70, "\nSUMMARY\n", "=" * 70)
for n, s in results:
    print(f"  [{s}] {n}")
