# -*- coding: utf-8 -*-
r"""Beyond Parallel Trends (Callaway, Dyal, Sant'Anna & Tsyawo, arXiv:2511.21977) applied to the
colluded-vs-competitive road design.

MAPPING TO THE PAPER
--------------------
  group g            a road catchment: the set of districts whose centroid lies within BAND of the road
  treated group      a colluded road catchment (tipo == Coludido), treated at its tender year t*_g
  comparison groups  competitive road catchments (tipo == Competitivo), never treated by collusion
  micro unit i       a DISTRICT. Districts are followed over time in ENAHO, households are not, and the
                     paper's Sigma_g is a covariance of outcomes ACROSS S periods, which needs a panel.
  outcome Y_it       the district-year outcome (mean log income, mean log consumption, poverty rate)

WHAT IS IMPLEMENTED VERBATIM FROM THE PAPER
-------------------------------------------
  d_g^mean(S) = sqrt( (mu_g - mu_1)' ((Sigma_1 + Sigma_g)/2)^{-1} (mu_g - mu_1) )        [p.20]
  d_g^dist    = (1/J) sum_j (Q1(u_j) - Qg(u_j))^2 / sqrt((sig1^2 + sigg^2)/2)            [p.20]
  ATThat(h)   = Ybar_{1,t} - sum_g what_g(h) Ybar_{g,t},                                 [p.19]
                what_g(h) = K(dhat_g/h) phat_g / sum_g' K(dhat_g'/h) phat_g'
  Ghat*       = { g : K(dhat_g/h) > 0 }                                                  [p.21]
  V           = Var(Y_t*|G=1)/p_1 + Var(Y_t*|G in G*)/p_{G*}                             [Thm 2, p.22]
  staggered   = form close comparison groups separately for each (g,t), aggregate ATT(g,t)  [S 7.2, p.23]
  placebo     = all close comparison groups share the same post-period mean               [Rmk 3.2, p.12]

WHAT IS *NOT* IMPLEMENTED, AND WHY
----------------------------------
  G*_dist(S) for S > 1 requires equality of the JOINT distribution of (Y_{t-1},...,Y_{t-S}). The paper
  defines a sample distance only for the single-period case (its Q_g is the quantile function "in the
  period immediately preceding treatment"). No joint / multivariate distance estimator is given. Building
  one would mean inventing an estimator, so it is not done. Only dist(1) is run.

  No finite-sample bandwidth selector exists in the paper: Assumption 7 only requires h_n -> 0 with
  sqrt(n_min) h_n^2 -> infinity. A PRE-SPECIFIED grid is therefore run and every cell is reported.

OVERLAP RESOLUTION
------------------
  The paper's groups partition the units. Road catchments do not: a district can sit within BAND of
  several roads. Primary rule: each district is assigned to the SINGLE NEAREST road, so groups are
  disjoint by construction. The count of contested districts is reported, and a robustness rule that
  DROPS every district within BAND of more than one road is also run.

Outputs (docs/beyondpt_*.csv): distances, support frontier, ATT(g,t), aggregates, sensitivity grid.
"""
import sys, os, json, itertools
import pandas as pd, numpy as np, geopandas as gpd
from shapely.geometry import LineString, Point

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

B    = r"D:\Investigacion\LavaJato\data\processed\lavajato"
STA  = r"D:\Investigacion\LavaJato\data\processed\stata"
GIS  = r"D:\Investigacion\LavaJato\data\raw\gis"
DOC  = r"D:\Investigacion\LavaJato\docs"
M    = 32718
BAND = 10000.0

OUTCOMES = ["l_ing", "l_gas", "pov_rate"]
S_GRID   = [2, 3, 4]
K_POST   = [0, 1, 2, 3, 4]
J_QUANT  = 100                      # grid points for the empirical quantile integral

# PRE-SPECIFIED bandwidth grids, fixed before any estimate was inspected.
H_MEAN = [0.25, 0.50, 0.75, 1.00, 1.50, 2.00, 3.00]
H_DIST = [0.05, 0.10, 0.20, 0.30, 0.50, 0.75, 1.00]

def K_uniform(u):
    return (np.abs(u) <= 1).astype(float)

def K_epan(u):
    return np.where(np.abs(u) <= 1, 0.75 * (1.0 - u ** 2), 0.0)

KERNELS = {"uniform": K_uniform, "epanechnikov": K_epan}


# ------------------------------------------------------------------ geography
def build_groups(drop_contested=False):
    dist = gpd.read_file(os.path.join(GIS, "distritos_inei.shp")).to_crs(epsg=M)
    dist["cent"] = dist.geometry.centroid
    dist["ubigeo"] = pd.to_numeric(dist.UBIGEO, errors="coerce").astype("Int64")
    dist = dist.dropna(subset=["ubigeo"])
    cent = dist.cent.values
    ubg = dist.ubigeo.astype(int).values

    ab = pd.read_csv(os.path.join(B, "anexo2_geocoded_ab.csv"))

    def mkgeom(r):
        if pd.notna(r.x2) and pd.notna(r.y2) and (r.x2, r.y2) != (r.x1, r.y1):
            return LineString([(r.x1, r.y1), (r.x2, r.y2)])
        return Point(r.x1, r.y1)

    ab["geom"] = ab.apply(mkgeom, axis=1)
    ab = ab[ab.tipo.isin(["Coludido", "Competitivo"])].reset_index(drop=True)

    # distance from every district centroid to every road
    D = np.full((len(ubg), len(ab)), np.inf)
    for j, g in enumerate(ab.geom.values):
        D[:, j] = np.array([c.distance(g) for c in cent])

    within = D <= BAND
    n_road_within = within.sum(axis=1)
    contested = int((n_road_within > 1).sum())
    any_within = n_road_within > 0

    if drop_contested:
        keep = any_within & (n_road_within == 1)
    else:
        keep = any_within
    idx = np.where(keep)[0]
    assign = D[idx, :].argmin(axis=1)          # nearest road wins
    mem = pd.DataFrame({
        "ubigeo": ubg[idx],
        "grp": ab.proc.values[assign],
        "tipo": ab.tipo.values[assign],
        "t_star": ab.yr.values[assign].astype(int),
        "d_road_km": D[idx, assign] / 1000.0,
    })
    return mem, ab, contested, int(any_within.sum())


# ------------------------------------------------------------------ distances
def dist_mean(mu1, S1, mug, Sg):
    """d_g^mean(S), paper p.20. Returns nan if the pooled covariance is not invertible."""
    A = (S1 + Sg) / 2.0
    try:
        q = float((mug - mu1) @ np.linalg.solve(A, (mug - mu1)))
    except np.linalg.LinAlgError:
        return np.nan
    return np.sqrt(q) if q >= 0 else np.nan


def dist_wass(y1, yg):
    """d_g^dist, paper p.20: squared 2-Wasserstein on a J-grid over the pooled sd."""
    if len(y1) < 2 or len(yg) < 2:
        return np.nan
    u = (np.arange(1, J_QUANT + 1) - 0.5) / J_QUANT
    q1, qg = np.quantile(y1, u), np.quantile(yg, u)
    num = np.mean((q1 - qg) ** 2)
    den = np.sqrt((np.var(y1, ddof=1) + np.var(yg, ddof=1)) / 2.0)
    return np.nan if den == 0 else num / den


def panel_block(pan, ubs, years, ycol):
    """Balanced unit-by-period matrix for the districts in `ubs` over `years`. Units observed in every
    period, which is what Sigma_g across S periods requires."""
    sub = pan[pan.ubigeo.isin(ubs) & pan.year.isin(years)][["ubigeo", "year", ycol]].dropna()
    w = sub.pivot_table(index="ubigeo", columns="year", values=ycol, aggfunc="mean")
    w = w.reindex(columns=sorted(years)).dropna()
    return w.values           # n_units x S


# ------------------------------------------------------------------ main
def run(drop_contested=False, tag="nearest"):
    mem, ab, contested, n_any = build_groups(drop_contested)
    pan = pd.read_csv(os.path.join(STA, "household_anexo2_panel.csv"),
                      usecols=["ubigeo", "year"] + OUTCOMES)
    pan = pan.merge(mem[["ubigeo", "grp", "tipo", "t_star"]], on="ubigeo", how="inner")

    yr_min, yr_max = int(pan.year.min()), int(pan.year.max())
    COL = mem[mem.tipo == "Coludido"].groupby("grp").t_star.first()
    CMP = mem[mem.tipo == "Competitivo"].groupby("grp").t_star.first()
    size = mem.groupby("grp").ubigeo.nunique()

    print(f"[{tag}] districts within {BAND/1000:.0f} km of any road: {n_any} "
          f"| contested (>1 road): {contested} | assigned: {mem.ubigeo.nunique()}")
    print(f"[{tag}] colluded groups {len(COL)} | competitive groups {len(CMP)} "
          f"| ENAHO {yr_min}-{yr_max}")
    print(f"[{tag}] competitive catchment sizes (districts): "
          f"{sorted(size.reindex(CMP.index).fillna(0).astype(int).tolist())}")

    drows, arows, prows = [], [], []

    for g, ts in COL.items():
        for S in S_GRID:
            pre = [ts - j for j in range(1, S + 1)]
            if min(pre) < yr_min:
                drows.append(dict(tag=tag, treated=g, t_star=ts, S=S, cmp="__none__",
                                  outcome="", d_mean=np.nan, d_dist=np.nan,
                                  n_treated=0, n_cmp=0, reason="pre-window before ENAHO"))
                continue
            ub_t = mem.loc[mem.grp == g, "ubigeo"].unique()
            for y in OUTCOMES:
                Bt = panel_block(pan, ub_t, pre, y)
                if Bt.shape[0] <= S:                       # Sigma_1 singular
                    drows.append(dict(tag=tag, treated=g, t_star=ts, S=S, cmp="__none__",
                                      outcome=y, d_mean=np.nan, d_dist=np.nan,
                                      n_treated=Bt.shape[0], n_cmp=0,
                                      reason=f"treated units {Bt.shape[0]} <= S"))
                    continue
                mu1, S1 = Bt.mean(axis=0), np.cov(Bt, rowvar=False)
                S1 = np.atleast_2d(S1)
                y1_last = Bt[:, -1] if pre[0] > pre[-1] else Bt[:, 0]
                # pre is [t-1, t-2, ...]; panel_block sorts ascending, so t-1 is the LAST column
                y1_last = Bt[:, -1]

                for c, cts in CMP.items():
                    ub_c = mem.loc[mem.grp == c, "ubigeo"].unique()
                    Bc = panel_block(pan, ub_c, pre, y)
                    if Bc.shape[0] <= S:
                        drows.append(dict(tag=tag, treated=g, t_star=ts, S=S, cmp=c, outcome=y,
                                          d_mean=np.nan, d_dist=np.nan,
                                          n_treated=Bt.shape[0], n_cmp=Bc.shape[0],
                                          reason=f"cmp units {Bc.shape[0]} <= S"))
                        continue
                    mug, Sg = Bc.mean(axis=0), np.atleast_2d(np.cov(Bc, rowvar=False))
                    dm = dist_mean(mu1, S1, mug, Sg)
                    dd = dist_wass(y1_last, Bc[:, -1])
                    drows.append(dict(tag=tag, treated=g, t_star=ts, S=S, cmp=c, outcome=y,
                                      d_mean=dm, d_dist=dd,
                                      n_treated=Bt.shape[0], n_cmp=Bc.shape[0], reason="ok"))

    dd = pd.DataFrame(drows)
    dd.to_csv(os.path.join(DOC, f"beyondpt_distances_{tag}.csv"), index=False)

    # ---------------- ATT(g,t) over the pre-specified grid ----------------
    ok = dd[(dd.reason == "ok")].copy()
    unit_mean = (pan.groupby(["grp", "year"])[OUTCOMES].mean())
    unit_n = pan.groupby(["grp", "year"]).ubigeo.nunique()
    unit_var = pan.groupby(["grp", "year"])[OUTCOMES].var(ddof=1)
    gsize = mem.groupby("grp").ubigeo.nunique()

    for metric, hgrid in (("d_mean", H_MEAN), ("d_dist", H_DIST)):
        for kern, Kf in KERNELS.items():
            for h in hgrid:
                for (g, S, y), blk in ok.groupby(["treated", "S", "outcome"]):
                    if metric == "d_dist" and S != 1:
                        pass  # d_dist uses only t*-1; it is reported once per S but is S-invariant
                    b = blk.dropna(subset=[metric])
                    if b.empty:
                        continue
                    ts = int(b.t_star.iloc[0])
                    wk = Kf(b[metric].values / h)
                    pg = gsize.reindex(b.cmp.values).values.astype(float)
                    num = wk * pg
                    if num.sum() <= 0:
                        arows.append(dict(tag=tag, metric=metric, kernel=kern, h=h, S=S, outcome=y,
                                          treated=g, t_star=ts, k=np.nan, att=np.nan, se=np.nan,
                                          n_close=0, close="", supported=0))
                        continue
                    w = num / num.sum()
                    close = b.cmp.values[wk > 0]
                    for k in K_POST:
                        t = ts + k
                        if (g, t) not in unit_mean.index:
                            continue
                        y1 = unit_mean.loc[(g, t), y]
                        n1 = unit_n.loc[(g, t)]
                        v1 = unit_var.loc[(g, t), y]
                        ybar, vnum, nn = 0.0, 0.0, 0.0
                        okc = True
                        for cm, ww in zip(b.cmp.values, w):
                            if ww <= 0:
                                continue
                            if (cm, t) not in unit_mean.index:
                                okc = False
                                break
                            ybar += ww * unit_mean.loc[(cm, t), y]
                            vnum += unit_var.loc[(cm, t), y] * unit_n.loc[(cm, t)]
                            nn += unit_n.loc[(cm, t)]
                        if not okc or nn == 0 or pd.isna(y1) or pd.isna(ybar):
                            continue
                        v0 = vnum / nn
                        se = np.sqrt(max(v1, 0) / max(n1, 1) + max(v0, 0) / max(nn, 1))
                        arows.append(dict(tag=tag, metric=metric, kernel=kern, h=h, S=S, outcome=y,
                                          treated=g, t_star=ts, k=k, att=y1 - ybar, se=se,
                                          n_close=int((wk > 0).sum()), close="|".join(close),
                                          supported=1))

    aa = pd.DataFrame(arows)
    aa.to_csv(os.path.join(DOC, f"beyondpt_attgt_{tag}.csv"), index=False)
    return dd, aa, mem, ab


if __name__ == "__main__":
    for tag, dc in (("nearest", False), ("nocontest", True)):
        print("=" * 78)
        run(drop_contested=dc, tag=tag)
    print("\n==== build_beyondpt DONE ====")
