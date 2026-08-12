# -*- coding: utf-8 -*-
r"""Mechanism panel: decompose the household income effect into its labour-market components.

The matched design shows districts near colluded roads with lower income and consumption. It does not say
through what. This builds the district-year outcomes needed to ask where the shortfall first appears, from
ENAHO module 500 (empleo e ingresos), 2004-2023:

    emp_rate     employed share of the working-age population (extensive margin)
    hours        mean weekly hours among the employed (intensive margin)
    l_labinc_pc  log labour income per working-age adult, zeros included (extensive + intensive)
    l_labinc_emp log labour income among the employed only (pure intensive/price margin)
    selfemp_sh   self-employed share of the employed (composition)
    l_depinc     log dependent-employment labour income per working-age adult
    l_indinc     log independent labour income per working-age adult

Income variables are annual and monetary. We do not deflate, because the matched design absorbs a
pair-by-year fixed effect and therefore any common annual price movement.

Source: D:\ENAHO_ANALYSIS\raw\empleo_ingreso\enaho-<year>-05.dta
Output: data\processed\stata\labor_mechanism_district_year.csv
"""
import sys, os, glob
import pandas as pd, numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SRC = r"D:\ENAHO_ANALYSIS\raw\empleo_ingreso"
OUT = r"D:\Investigacion\LavaJato\data\processed\stata\labor_mechanism_district_year.csv"
YEARS = range(2004, 2024)

WANT = ["ubigeo", "p208a", "ocu500", "p507", "p513t", "fac500a", "factor07",
        "i524a1", "i530a", "i538a1", "i541a"]

rows = []
for yr in YEARS:
    f = os.path.join(SRC, f"enaho-{yr}-05.dta")
    if not os.path.exists(f):
        print(f"{yr}: MISSING"); continue
    try:
        head = pd.read_stata(f, convert_categoricals=False, chunksize=1)
        cols = [c.lower() for c in next(head).columns]
    except Exception as e:
        print(f"{yr}: header read failed {e}"); continue
    use = [c for c in WANT if c in cols]
    try:
        d = pd.read_stata(f, convert_categoricals=False, columns=use)
    except Exception:
        d = pd.read_stata(f, convert_categoricals=False)
        d.columns = [c.lower() for c in d.columns]
        d = d[[c for c in use if c in d.columns]]
    d.columns = [c.lower() for c in d.columns]

    w = "fac500a" if "fac500a" in d.columns else ("factor07" if "factor07" in d.columns else None)
    if w is None:
        print(f"{yr}: no weight, skipped"); continue
    d["w"] = pd.to_numeric(d[w], errors="coerce")

    d["ubigeo"] = pd.to_numeric(d.ubigeo, errors="coerce")
    d["age"] = pd.to_numeric(d.p208a, errors="coerce")
    d = d[(d.age >= 14) & d.ubigeo.notna() & d.w.notna() & (d.w > 0)]

    ocu = pd.to_numeric(d.get("ocu500"), errors="coerce")
    d["employed"] = (ocu == 1).astype(float)

    dep = pd.to_numeric(d.get("i524a1"), errors="coerce").fillna(0) + \
          pd.to_numeric(d.get("i538a1"), errors="coerce").fillna(0)
    ind = pd.to_numeric(d.get("i530a"), errors="coerce").fillna(0) + \
          pd.to_numeric(d.get("i541a"), errors="coerce").fillna(0)
    d["dep"] = dep.clip(lower=0)
    d["ind"] = ind.clip(lower=0)
    d["lab"] = d.dep + d.ind

    hrs = pd.to_numeric(d.get("p513t"), errors="coerce")
    d["hours"] = hrs.where(d.employed == 1)

    cat = pd.to_numeric(d.get("p507"), errors="coerce")
    # p507: 1 empleador, 2 trabajador independiente, 3 empleado, 4 obrero, 5 trab fam no remunerado...
    d["selfemp"] = ((cat.isin([1, 2])) & (d.employed == 1)).astype(float)

    def wmean(g, col, mask=None):
        s = g[col]; ww = g.w
        if mask is not None:
            s = s[mask]; ww = ww[mask]
        s = s.astype(float)
        ok = s.notna() & ww.notna()
        if ok.sum() == 0 or ww[ok].sum() == 0:
            return np.nan
        return float(np.average(s[ok], weights=ww[ok]))

    for ub, g in d.groupby("ubigeo"):
        emp_mask = g.employed == 1
        rows.append(dict(
            ubigeo=int(ub), year=yr,
            n_pers=len(g),
            emp_rate=wmean(g, "employed"),
            hours=wmean(g, "hours", emp_mask),
            labinc_pc=wmean(g, "lab"),
            depinc_pc=wmean(g, "dep"),
            indinc_pc=wmean(g, "ind"),
            labinc_emp=wmean(g, "lab", emp_mask),
            selfemp_sh=wmean(g, "selfemp", emp_mask),
        ))
    print(f"{yr}: districts {d.ubigeo.nunique():5d}  persons {len(d):7d}")

p = pd.DataFrame(rows)
for a, b in [("labinc_pc", "l_labinc_pc"), ("labinc_emp", "l_labinc_emp"),
             ("depinc_pc", "l_depinc"), ("indinc_pc", "l_indinc")]:
    p[b] = np.log(p[a].clip(lower=1))
p.to_csv(OUT, index=False, encoding="utf-8")
print("\nwrote", OUT, "| rows", len(p), "| districts", p.ubigeo.nunique(),
      "| years", p.year.min(), "-", p.year.max())
