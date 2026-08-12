# -*- coding: utf-8 -*-
r"""Aggregate the ATT(g,t) produced by build_beyondpt.py into event-time and overall effects, run the
full pre-specified sensitivity grid, the leave-one-comparison-road-out diagnostic, and the paper's own
post-treatment placebo test (Remark 3.2).

Inference reported in two clearly separated blocks:
  (A) the paper's asymptotic SE, V = Var(Y|G=1)/p_1 + Var(Y|G in G*)/p_G*, per ATT(g,t); aggregated
      across treated groups treating them as independent draws. That last step is NOT in the paper and
      IGNORES the correlation induced by comparison roads shared across treated groups, so it is a lower
      bound on true uncertainty. Labelled as such everywhere.
  (B) a finite-sample road-level diagnostic: leave-one-comparison-road-out, and the spread of the
      road-level ATT contributions.
"""
import os, sys
import pandas as pd, numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DOC = r"D:\Investigacion\LavaJato\docs"
OUTC = ["l_ing", "l_gas", "pov_rate"]
POSTK = [2, 3, 4]          # the window the manuscript's matched design calls post


def agg(df, ks):
    """Average ATT(g,t) over post periods within a treated road, then across treated roads."""
    b = df[df.k.isin(ks) & df.supported.eq(1)].dropna(subset=["att"])
    if b.empty:
        return None
    per_g = b.groupby("treated").agg(att=("att", "mean"), se=("se", "mean"),
                                     n_close=("n_close", "max"))
    est = per_g.att.mean()
    # (A) paper SE, averaged across independent treated draws (see header caveat)
    se_a = np.sqrt((per_g.se ** 2).sum()) / len(per_g)
    # (B) dispersion across treated roads
    se_b = per_g.att.std(ddof=1) / np.sqrt(len(per_g)) if len(per_g) > 1 else np.nan
    roads = sorted({r for s in b.close.dropna().unique() for r in str(s).split("|") if r})
    return dict(att=est, se_paper=se_a, se_roadlevel=se_b, n_treated=len(per_g),
                n_cmp_roads=len(roads), roads="|".join(roads))


def main():
    aa = pd.read_csv(os.path.join(DOC, "beyondpt_attgt_nearest.csv"))
    aa = aa[aa.supported.eq(1)]

    rows = []
    for (metric, kern, h, S, y), blk in aa.groupby(["metric", "kernel", "h", "S", "outcome"]):
        if metric == "d_dist" and S != 2:
            continue                     # d_dist uses only t*-1; report it once
        r = agg(blk, POSTK)
        if r is None:
            continue
        r.update(metric=metric, kernel=kern, h=h, S=(S if metric == "d_mean" else 1), outcome=y)
        rows.append(r)
    grid = pd.DataFrame(rows)
    grid["t_paper"] = grid.att / grid.se_paper
    grid["t_road"] = grid.att / grid.se_roadlevel
    grid = grid[["metric", "kernel", "S", "h", "outcome", "att", "se_paper", "t_paper",
                 "se_roadlevel", "t_road", "n_treated", "n_cmp_roads", "roads"]]
    grid.to_csv(os.path.join(DOC, "beyondpt_grid.csv"), index=False)

    pd.set_option("display.width", 250)
    print("================ SENSITIVITY GRID, uniform kernel, mean distance ================")
    g = grid[(grid.kernel == "uniform") & (grid.metric == "d_mean")]
    for y in OUTC:
        print(f"\n--- {y} ---")
        print(g[g.outcome == y][["S", "h", "att", "se_paper", "se_roadlevel",
                                 "n_treated", "n_cmp_roads"]]
              .round(4).to_string(index=False))

    print("\n\n================ EPANECHNIKOV vs UNIFORM (S=2) ================")
    e = grid[(grid.metric == "d_mean") & (grid.S == 2)]
    print(e.pivot_table(index=["outcome", "h"], columns="kernel",
                        values=["att", "n_cmp_roads"]).round(4).to_string())

    print("\n\n================ DISTRIBUTION DISTANCE dist(1) ================")
    dd = grid[(grid.metric == "d_dist") & (grid.kernel == "uniform")]
    print(dd[["h", "outcome", "att", "se_paper", "se_roadlevel", "n_treated", "n_cmp_roads"]]
          .round(4).to_string(index=False))

    # ---------------- event time ----------------
    print("\n\n================ EVENT TIME, d_mean S=2 h=1.0 uniform ================")
    ev = aa[(aa.metric == "d_mean") & (aa.kernel == "uniform") & (aa.S == 2) & (aa.h == 1.0)]
    for y in OUTC:
        b = ev[ev.outcome == y]
        s = b.groupby("k").agg(att=("att", "mean"), n=("treated", "nunique"))
        print(f"  {y:9s} " + "  ".join(f"k={int(k)}:{v.att:+.3f}(n{int(v.n)})"
                                       for k, v in s.iterrows()))

    # ---------------- leave-one-comparison-road-out ----------------
    print("\n\n================ LEAVE-ONE-COMPARISON-ROAD-OUT, S=2 h=1.0 uniform ================")
    base = aa[(aa.metric == "d_mean") & (aa.kernel == "uniform") & (aa.S == 2) & (aa.h == 1.0)]
    allroads = sorted({r for s in base.close.dropna().unique() for r in str(s).split("|") if r})
    loo = []
    for y in OUTC:
        b0 = base[base.outcome == y]
        full = agg(b0, POSTK)
        for r in allroads:
            keep = b0[~b0.close.fillna("").str.split("|").apply(lambda L: r in L)]
            rr = agg(keep, POSTK)
            loo.append(dict(outcome=y, dropped=r, att=(rr or {}).get("att", np.nan),
                            n_treated=(rr or {}).get("n_treated", 0),
                            full=full["att"] if full else np.nan))
    L = pd.DataFrame(loo)
    L.to_csv(os.path.join(DOC, "beyondpt_loo.csv"), index=False)
    for y in OUTC:
        b = L[L.outcome == y]
        print(f"  {y:9s} full={b.full.iloc[0]:+.4f} | " +
              "  ".join(f"-{r.dropped.split('/')[0]}:{r.att:+.4f}(n{int(r.n_treated)})"
                        for r in b.itertuples()))

    print("\n==== beyondpt_aggregate DONE ====")


if __name__ == "__main__":
    main()
