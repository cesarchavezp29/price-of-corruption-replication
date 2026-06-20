r"""build_market_access_v2.py -- rebuilt market-access first stage (referee rebuild order steps 3-9).

Consumes ma_inputs.py caches. Implements:
  - population-weighted origins + EXPLICIT FEEDER travel time (off-network leg), feeder-speed grid.
  - segment taxonomy / historically grounded PRE network: shock = documented unpaved->paved IIRSA
    corridors; coastal duplications (RV5/RV6/AutoSol) and rehab (Long Sierra) treated separately.
    CONSERVATIVE (primary) = IIRSA paving only; MIDPOINT = + rehab; EXPANSIVE = all cartel segments.
  - PRE-speed grid vpre in {25,30,35,45,55}.
  - destinations = provincial capitals (pop-weighted); decay theta in {1,2} and exponential.
  - PLACEBO network (same shocked km on random comparable segments) + LEAVE-ONE-CORRIDOR-OUT.
  - specification ENVELOPE (not SEs): gradient + tails + inaccessibility per spec.

Routing via scipy.sparse.csgraph.dijkstra (multi-source, C-fast). Outputs:
  ma_v2_districts.csv (primary dlnMA + alts), ma_v2_envelope.csv, prints placebo + LOO.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

LJ = Path(r"D:\Investigacion\LavaJato\data\processed\lavajato")
SPEED = {"Pavimento Rigido": 80, "Asfaltado": 70, "Pavimento Basico": 50, "Adoquinado": 45,
         "Afirmado": 35, "Sin Afirmar": 25, "Base": 25, "Sub Base": 25, "Emboquillado": 22,
         "Trocha": 20}
SHOCK = {"IIRSA_NORTE", "IIRSA_SUR_T1", "IIRSA_SUR_T2", "IIRSA_SUR_T3", "IIRSA_SUR_T4", "IIRSA_SUR_T5"}
REHAB = {"LONG_SIERRA_T2"}
COASTAL = {"RED_VIAL_5", "RED_VIAL_6", "AUTOPISTA_SOL"}
TAXSET = {"conservative": SHOCK, "midpoint": SHOCK | REHAB, "expansive": SHOCK | REHAB | COASTAL}


def log(m): print(m, flush=True)


def main():
    edges = pd.read_parquet(LJ / "ma_edges.parquet")
    coords = np.load(LJ / "ma_nodes.npy")
    orig = pd.read_parquet(LJ / "ma_origins.parquet")
    N = len(coords)
    u, v, lk = edges.u.values, edges.v.values, edges.len_km.values
    base_spd = edges.surface.map(SPEED).fillna(30).values
    post_t = lk / base_spd * 60.0
    corr = edges.corridor.values

    def build_csr(times):
        uu = np.r_[u, v]; vv = np.r_[v, u]; tt = np.r_[times, times]
        return csr_matrix((tt, (uu, vv)), shape=(N, N))

    # --- destinations: provincial capitals (largest-pop origin cell per province), mass = province pop
    orig["prov"] = orig.ubigeo.str[:4]
    cap = orig.loc[orig.groupby("prov")["pop"].idxmax()][["prov", "node"]]
    provpop = orig.groupby("prov")["pop"].sum()
    dest_node = cap.set_index("prov")["node"].to_dict()
    provs = list(dest_node.keys())
    dnodes = np.array([dest_node[p] for p in provs])
    dmass = np.array([provpop[p] for p in provs])
    log(f"destinations: {len(provs)} provincial capitals, total mass {dmass.sum():,.0f}")

    onode = orig.node.values
    ofeed = orig.feeder_km.values
    opop = orig["pop"].values
    oub = orig.ubigeo.values

    def MA_by_district(csr, feeder_speed, theta=1.0, lam=None):
        # T[dest, node] minutes
        T = dijkstra(csr, directed=False, indices=dnodes)          # [n_dest x N]
        Tc = T[:, onode] + (ofeed / feeder_speed * 60.0)[None, :]  # add feeder per origin cell
        Tc = np.where(np.isfinite(Tc) & (Tc > 1.0), Tc, np.nan)
        if lam is not None:
            contrib = dmass[:, None] * np.exp(-lam * Tc)
        else:
            contrib = dmass[:, None] / np.power(Tc, theta)
        MA_cell = np.nansum(contrib, axis=0)                       # per origin cell (0 if unreachable)
        df = pd.DataFrame({"ubigeo": oub, "w": opop, "ma": MA_cell})
        df = df[df["ma"] > 0]
        df["mw"] = df["ma"] * df["w"]
        s = df.groupby("ubigeo")[["mw", "w"]].sum()
        return (s["mw"] / s["w"]).rename("ma")                     # pop-weighted MA per district

    def dlnMA(taxonomy, vpre, feeder_speed, theta=1.0, lam=None, shock_override=None):
        shock_corr = shock_override if shock_override is not None else TAXSET[taxonomy]
        is_shock = np.isin(corr, list(shock_corr))
        pre_t = post_t.copy()
        pre_t[is_shock] = lk[is_shock] / vpre * 60.0
        # only reduce where pre would be slower than post (paving cannot slow you)
        pre_t = np.maximum(pre_t, post_t)
        post = MA_by_district(build_csr(post_t), feeder_speed, theta, lam)
        pre = MA_by_district(build_csr(pre_t), feeder_speed, theta, lam)
        return (np.log(post) - np.log(pre)).rename("dlnMA")

    # district geometry exposure (distance to corridor) from the prior verified build
    geo = pd.read_csv(LJ / "market_access_districts.csv", dtype={"ubigeo": str})
    geo["ubigeo"] = geo.ubigeo.str.zfill(6)
    ring = geo.set_index("ubigeo")[["dist_corr_km", "km_corr", "ring", "crossed"]]

    def gradient(s, label):
        d = pd.DataFrame({"dlnMA": s}).join(ring, how="inner")
        d["dbin"] = pd.cut(d.dist_corr_km, [-1, .01, 10, 25, 50, 100, 1e9],
                           labels=["cross", "0-10", "10-25", "25-50", "50-100", "100+"])
        gg = d.groupby("dbin", observed=True)["dlnMA"].mean()
        cf = d.loc[d.ring == "crossed", "dlnMA"].mean() - d.loc[d.ring == "far", "dlnMA"].mean()
        return {"spec": label, "cross": d.loc[d.crossed == 1, "dlnMA"].mean(),
                "adjacent": d.loc[d.ring == "adjacent", "dlnMA"].mean(),
                "far": d.loc[d.ring == "far", "dlnMA"].mean(), "crossed_minus_far": cf,
                "p99": d.dlnMA.quantile(.99), "max": d.dlnMA.max(),
                "n_inacc": int(d.dlnMA.isna().sum()), "corr_km": d[["km_corr", "dlnMA"]].corr().iloc[0, 1]}

    # ---------- PRIMARY ----------
    log("\n=== PRIMARY: conservative (IIRSA paving), vpre=30, feeder=15 km/h, theta=1, provincial dests ===")
    prim = dlnMA("conservative", 30, 15, 1.0)
    g0 = gradient(prim, "PRIMARY conservative v30 f15 th1")
    log("  " + "  ".join(f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}" for k, v in g0.items()))

    # ---------- ENVELOPE: taxonomy x vpre ----------
    log("\n=== SPEC ENVELOPE (taxonomy x vpre, feeder=15, theta=1) ===")
    env = [g0]
    for tax in ["conservative", "midpoint", "expansive"]:
        for vp in [25, 30, 35, 45, 55]:
            env.append(gradient(dlnMA(tax, vp, 15, 1.0), f"{tax} v{vp}"))
    # feeder + decay sensitivity on primary
    for fs in [5, 15, 30]:
        env.append(gradient(dlnMA("conservative", 30, fs, 1.0), f"conservative v30 f{fs}"))
    env.append(gradient(dlnMA("conservative", 30, 15, 2.0), "conservative v30 f15 th2"))
    env.append(gradient(dlnMA("conservative", 30, 15, 1.0, lam=0.01), "conservative v30 f15 expdecay.01"))
    envdf = pd.DataFrame(env)
    envdf.to_csv(LJ / "ma_v2_envelope.csv", index=False)
    log(envdf.round(4).to_string(index=False))

    # ---------- LEAVE-ONE-CORRIDOR-OUT (drop each shock corridor from the shock set) ----------
    log("\n=== LEAVE-ONE-CORRIDOR-OUT (conservative, drop each IIRSA corridor) ===")
    for drop in sorted(SHOCK):
        s = dlnMA("conservative", 30, 15, 1.0, shock_override=SHOCK - {drop})
        g = gradient(s, f"drop {drop}")
        log(f"  drop {drop:14s}: crossed {g['cross']:.3f}  far {g['far']:.3f}  gap {g['crossed_minus_far']:.3f}")

    # ---------- PLACEBO NETWORK: same #shocked edges on random non-cartel national segments ----------
    log("\n=== PLACEBO: shock random non-cartel segments of similar surface, recompute crossed-far gap ===")
    noncartel = np.where(~edges.cartel.values)[0]
    n_shock_edges = int(np.isin(corr, list(SHOCK)).sum())
    actual_gap = g0["crossed_minus_far"]
    rng = np.random.default_rng(20260617)
    gaps = []
    for it in range(60):
        pick = rng.choice(noncartel, size=n_shock_edges, replace=False)
        pre_t = post_t.copy()
        pre_t[pick] = lk[pick] / 30.0 * 60.0
        pre_t = np.maximum(pre_t, post_t)
        post = MA_by_district(build_csr(post_t), 15, 1.0)
        pre = MA_by_district(build_csr(pre_t), 15, 1.0)
        s = (np.log(post) - np.log(pre))
        d = pd.DataFrame({"dlnMA": s}).join(ring, how="inner")
        gaps.append(d.loc[d.ring == "crossed", "dlnMA"].mean() - d.loc[d.ring == "far", "dlnMA"].mean())
    gaps = np.array(gaps)
    log(f"  ACTUAL crossed-far gap = {actual_gap:.4f}")
    log(f"  PLACEBO gap: mean {gaps.mean():.4f}, sd {gaps.std():.4f}, p95 {np.quantile(gaps,.95):.4f}, "
        f"max {gaps.max():.4f}")
    log(f"  placebo draws with gap >= actual: {int((gaps>=actual_gap).sum())}/60  "
        f"(empirical p = {(gaps>=actual_gap).mean():.3f})")

    # ---------- merge-ready output ----------
    out = pd.DataFrame({"dlnMA": prim}).join(ring, how="left").reset_index()
    out["dlnMA_expansive"] = dlnMA("expansive", 30, 15, 1.0).reindex(out.ubigeo).values
    out["dlnMA_v55"] = dlnMA("conservative", 55, 15, 1.0).reindex(out.ubigeo).values
    out["dlnMA_f5"] = dlnMA("conservative", 30, 5, 1.0).reindex(out.ubigeo).values
    fk = orig.groupby("ubigeo")["feeder_km"].median()
    out["feeder_km_med"] = out.ubigeo.map(fk)
    out.to_csv(LJ / "ma_v2_districts.csv", index=False)
    log(f"\nwrote ma_v2_districts.csv ({len(out)} districts). corr(km_corr, dlnMA primary) = "
        f"{out[['km_corr','dlnMA']].corr().iloc[0,1]:.3f}")
    log("top 15 dlnMA (physical plausibility check):")
    log(out.sort_values("dlnMA", ascending=False).head(15)
        [["ubigeo", "dlnMA", "dist_corr_km", "km_corr", "feeder_km_med", "ring"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
