# -*- coding: utf-8 -*-
r"""Merge-integrity audit for the replication package: checks ubigeo coding consistency, duplicate keys, and
match rates on the critical joins (base panel, contrast exposure, crowd-out investment). Prints OK/FAIL.
"""
import pandas as pd, numpy as np, os
R = r"D:\Investigacion\LavaJato"
def ck(name, cond): print(f"  [{'OK' if cond else 'FAIL'}] {name}")

P = pd.read_csv(os.path.join(R, "data/processed/stata/household_ma_panel_cartel.csv"))
print("base panel:", len(P), "rows,", P.ubigeo.nunique(), "districts,", P.year.min(), "-", P.year.max())
ck("no duplicate (ubigeo, year)", P.duplicated(["ubigeo", "year"]).sum() == 0)
ck("ubigeo is integer INEI coding", P.ubigeo.dtype.kind == "i")

E = pd.read_csv(os.path.join(R, "data/processed/lavajato/anexo2_district_exposure.csv"))
ck("contrast exposure: unique ubigeo", E.ubigeo.duplicated().sum() == 0)
mrate = len(set(P.ubigeo) & set(E.ubigeo.dropna().astype(int))) / P.ubigeo.nunique()
ck(f"contrast exposure match rate {mrate:.3f} >= 0.99", mrate >= 0.99)

det = pd.read_csv(os.path.join(R, "DETALLE_INVERSIONES.csv"), sep=None, engine="python",
                  encoding="latin-1", usecols=lambda c: "UBIGEO" in c.upper())
ub = pd.to_numeric(det.iloc[:, 0], errors="coerce").dropna().astype(int)
short = int((ub.astype(str).str.len() <= 2).sum())
drate = len(set(ub) & set(P.ubigeo)) / P.ubigeo.nunique()
ck(f"crowd-out match rate {drate:.3f} >= 0.99", drate >= 0.99)
print(f"  note: {short} DETALLE rows have <=2-digit ubigeo (regional aggregates), dropped from district join (no false merges)")
