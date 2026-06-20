r"""ma_v3.py -- market-access GATING FIXES (referee checklist). Consumes ma_inputs.py caches.

Gating items addressed:
 1. PLACEBO corrected: each draw grows a CONNECTED, similar-length, similar-surface non-cartel corridor;
    rings are defined RELATIVE TO THE PLACEBO geometry; S_b = dlnMA(crossed_b) - dlnMA(far_b); compared to
    S_actual computed with the SAME distance-based rings; 499 draws; plus-one finite-sample p.
 2. ROUTE VALIDATION: 20 known city OD pairs (coast/Andes/Amazon/junctions) -- POST travel time vs known.
 3. dT-TO-MARKETS: pop-weighted travel-time reduction (PRE->POST) to nearest provincial capital, nearest
    departmental capital, Lima, nearest port/border. Interpretable companion to dlnMA + consistency check.
Plus: destination mass = FULL province population; corridor-specific documented PRE speeds (primary);
cap/coverage sensitivity of origins; taxonomy x vpre envelope.

Outputs: ma_v3_districts.csv, ma_v3_envelope.csv, ma_v3_capsens.csv, ma_v3_routes.csv; prints placebo.
"""
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

LJ = Path(r"D:\Investigacion\LavaJato\data\processed\lavajato")
GIS = Path(r"D:\Investigacion\LavaJato\data\raw\gis")
SPEED = {"Pavimento Rigido": 80, "Asfaltado": 70, "Pavimento Basico": 50, "Adoquinado": 45,
         "Afirmado": 35, "Sin Afirmar": 25, "Base": 25, "Sub Base": 25, "Emboquillado": 22, "Trocha": 20}
# corridor-specific documented PRE condition (see docs/ma_corridor_taxonomy.md). Conservative shock set = IIRSA.
PRE_SPEED = {"IIRSA_NORTE": 30, "IIRSA_SUR_T1": 32, "IIRSA_SUR_T2": 22, "IIRSA_SUR_T3": 22,
             "IIRSA_SUR_T4": 22, "IIRSA_SUR_T5": 32, "LONG_SIERRA_T2": 45,
             "RED_VIAL_5": 60, "RED_VIAL_6": 60, "AUTOPISTA_SOL": 60}
SHOCK = {"IIRSA_NORTE", "IIRSA_SUR_T1", "IIRSA_SUR_T2", "IIRSA_SUR_T3", "IIRSA_SUR_T4", "IIRSA_SUR_T5"}
REHAB = {"LONG_SIERRA_T2"}; COASTAL = {"RED_VIAL_5", "RED_VIAL_6", "AUTOPISTA_SOL"}
TAXSET = {"conservative": SHOCK, "midpoint": SHOCK | REHAB, "expansive": SHOCK | REHAB | COASTAL}
# major-market nodes by known coords (lon,lat) -> snapped below
CITIES = {"Lima": (-77.04, -12.05), "Arequipa": (-71.54, -16.40), "Trujillo": (-79.03, -8.11),
          "Chiclayo": (-79.84, -6.77), "Piura": (-80.63, -5.19), "Cusco": (-71.97, -13.52),
          "Huancayo": (-75.20, -12.07), "Iquitos": (-73.25, -3.75), "Pucallpa": (-74.55, -8.38),
          "Tacna": (-70.25, -18.01), "Puno": (-70.02, -15.84), "Tarapoto": (-76.37, -6.49),
          "PtoMaldonado": (-69.19, -12.60), "Cajamarca": (-78.51, -7.16), "Ayacucho": (-74.22, -13.16),
          "Ica": (-75.73, -14.07), "Tumbes": (-80.45, -3.57), "Huanuco": (-76.24, -9.93),
          "Abancay": (-72.88, -13.63), "Juliaca": (-70.13, -15.50)}
PORTS = ["Lima", "Trujillo", "Chiclayo", "Piura", "Arequipa", "Ica", "Tumbes", "Tacna"]  # coastal ports/border
# 20 OD pairs with approx known road travel time (hours) for validation
OD_KNOWN = [("Lima","Trujillo",8,"coast"),("Lima","Chiclayo",10,"coast"),("Lima","Ica",4.5,"coast"),
            ("Trujillo","Chiclayo",3,"coast"),("Piura","Tumbes",4,"coast"),
            ("Lima","Huancayo",6.5,"andes"),("Cusco","Puno",6.5,"andes"),("Arequipa","Cusco",9.5,"andes"),
            ("Cusco","Abancay",5,"andes"),("Huancayo","Ayacucho",9,"andes"),
            ("Cusco","PtoMaldonado",10,"amazon"),("Tarapoto","Iquitos",999,"amazon"),
            ("Lima","Pucallpa",18,"amazon"),("Cajamarca","Tarapoto",13,"amazon"),
            ("PtoMaldonado","Juliaca",11,"amazon"),
            ("Lima","Cusco",20,"junction"),("Arequipa","Tacna",5,"junction"),("Piura","Cajamarca",8,"junction"),
            ("Lima","Arequipa",14,"junction"),("Huanuco","Lima",8,"junction")]


def log(m): print(m, flush=True)


def main():
    edges = pd.read_parquet(LJ / "ma_edges.parquet")
    coords = np.load(LJ / "ma_nodes.npy")
    orig = pd.read_parquet(LJ / "ma_origins.parquet")
    fullpop = pd.read_parquet(LJ / "ma_distpop_full.parquet").set_index("ubigeo")["pop_full"]
    N = len(coords)
    u, v, lk = edges.u.values, edges.v.values, edges.len_km.values
    base_spd = edges.surface.map(SPEED).fillna(30).values
    post_t = lk / base_spd * 60.0
    corr = edges.corridor.values
    onode = orig.node.values; ofeed = orig.feeder_km.values
    opop = orig["pop"].values; oub = orig.ubigeo.values

    def csr(times):
        return csr_matrix((np.r_[times, times].astype(np.float32), (np.r_[u, v], np.r_[v, u])), shape=(N, N))

    # destinations: provincial capitals (max-pop origin cell node), mass = FULL province population
    orig["prov"] = orig.ubigeo.str[:4]
    capnode = orig.loc[orig.groupby("prov")["pop"].idxmax()].set_index("prov")["node"]
    fp = fullpop.copy(); fp.index = fp.index.str[:4]
    provmass = fp.groupby(level=0).sum()
    provs = [p for p in capnode.index if p in provmass.index]
    dnodes = capnode.loc[provs].values.astype(int)
    dmass = provmass.loc[provs].values.astype(np.float64)
    log(f"destinations: {len(provs)} provincial capitals, FULL mass {dmass.sum():,.0f}")

    # geometry rings (actual corridor) + district centroids for placebo rings
    dp = gpd.read_file(GIS / "distritos_inei.shp").to_crs(32718)
    dp["ubigeo"] = dp["UBIGEO"].astype(str).str.zfill(6)
    cent = dp.geometry.centroid
    dcent = pd.DataFrame({"ubigeo": dp["ubigeo"].values, "cx": cent.x.values, "cy": cent.y.values})
    geo = pd.read_csv(LJ / "market_access_districts.csv", dtype={"ubigeo": str})
    geo["ubigeo"] = geo.ubigeo.str.zfill(6)
    dcent = dcent.merge(geo[["ubigeo", "dist_corr_km", "km_corr"]], on="ubigeo", how="left")

    def MA(times, fspeed, theta=1.0, oidx=None):
        T = dijkstra(csr(times), directed=False, indices=dnodes).astype(np.float32)  # [ndest x N]
        nd, ff, pp, ub = (onode, ofeed, opop, oub) if oidx is None else (onode[oidx], ofeed[oidx], opop[oidx], oub[oidx])
        Tc = T[:, nd] + (ff / fspeed * 60.0).astype(np.float32)[None, :]
        Tc = np.where(np.isfinite(Tc) & (Tc > 1.0), Tc, np.nan)
        ma = np.nansum(dmass[:, None] / np.power(Tc, theta), axis=0)
        d = pd.DataFrame({"ubigeo": ub, "w": pp, "ma": ma}); d = d[d.ma > 0]
        d["mw"] = d.ma * d.w
        s = d.groupby("ubigeo")[["mw", "w"]].sum()
        return (s.mw / s.w)

    def pre_times(shockset, vpre=None):
        pre = post_t.copy()
        for cname in shockset:
            m = corr == cname
            spd = vpre if vpre is not None else PRE_SPEED[cname]
            pre[m] = lk[m] / spd * 60.0
        return np.maximum(pre, post_t)

    def dlnMA(shockset, vpre=None, fspeed=15, theta=1.0, oidx=None):
        return (np.log(MA(post_t, fspeed, theta, oidx)) - np.log(MA(pre_times(shockset, vpre), fspeed, theta, oidx)))

    def grad(s, label, rings=None):
        d = pd.DataFrame({"dlnMA": s}).join(dcent.set_index("ubigeo"), how="inner")
        if rings is None:
            cr = d.km_corr > 0.05; fa = (~cr) & (d.dist_corr_km > 10)
        else:
            cr, fa = rings
            cr = d.index.map(lambda x: cr.get(x, False)); fa = d.index.map(lambda x: fa.get(x, False))
        return {"spec": label, "cross": d.dlnMA[cr].mean(), "far": d.dlnMA[fa].mean(),
                "gap": d.dlnMA[cr].mean() - d.dlnMA[fa].mean(), "p99": d.dlnMA.quantile(.99),
                "max": d.dlnMA.max(), "corr_km": d[["km_corr", "dlnMA"]].corr().iloc[0, 1]}

    # ---------- PRIMARY (corridor-specific documented PRE speeds) ----------
    prim = dlnMA(SHOCK)
    g0 = grad(prim, "PRIMARY conservative corridor-specific PRE, f15 th1")
    log("\n=== PRIMARY ===")
    log("  " + "  ".join(f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}" for k, v in g0.items()))

    # ---------- ENVELOPE: taxonomy x vpre ----------
    env = [g0]
    for tax in ["conservative", "midpoint", "expansive"]:
        for vp in [25, 30, 35, 45, 55]:
            env.append(grad(dlnMA(TAXSET[tax], vpre=vp), f"{tax} v{vp}"))
    for fs in [5, 15, 30]:
        env.append(grad(dlnMA(SHOCK, fspeed=fs), f"conservative docPRE f{fs}"))
    env.append(grad(dlnMA(SHOCK, theta=2.0), "conservative docPRE th2"))
    pd.DataFrame(env).to_csv(LJ / "ma_v3_envelope.csv", index=False)
    log("\n=== ENVELOPE (head) ==="); log(pd.DataFrame(env).round(4).head(12).to_string(index=False))

    # ---------- CAP / COVERAGE SENSITIVITY of origins ----------
    log("\n=== ORIGIN CAP/COVERAGE SENSITIVITY (primary spec) ===")
    o = orig.copy(); o["cum"] = o.groupby("ubigeo")["pop"].transform(lambda s: s.sort_values(ascending=False).cumsum()/s.sum())
    rank = o.groupby("ubigeo")["pop"].rank(ascending=False, method="first")
    sub = {}
    sub["85pct_cap25"] = ((o.cum <= 0.85) & (rank <= 25)).values
    sub["95pct_cap50"] = ((o.cum <= 0.95) & (rank <= 50)).values
    sub["99pct_cap200(full)"] = np.ones(len(o), bool)
    sub["capital_cell"] = (rank == 1).values
    caps = []
    for name, mask in sub.items():
        s = dlnMA(SHOCK, oidx=np.where(mask)[0])
        caps.append({"origins": name, "n_cells": int(mask.sum()), **{k: grad(s, name)[k] for k in ["cross", "far", "gap", "corr_km"]}})
    capdf = pd.DataFrame(caps); capdf.to_csv(LJ / "ma_v3_capsens.csv", index=False)
    log(capdf.round(4).to_string(index=False))

    # ---------- dT TO MARKETS ----------
    log("\n=== dT-TO-MARKETS (pop-weighted minutes saved PRE->POST) ===")
    tree = cKDTree(coords)
    citypts = gpd.GeoSeries(gpd.points_from_xy([c[0] for c in CITIES.values()], [c[1] for c in CITIES.values()]),
                            crs=4326).to_crs(32718)
    cnode = {name: int(tree.query([citypts.x.iloc[i], citypts.y.iloc[i]])[1]) for i, name in enumerate(CITIES)}
    deptcap = orig.assign(dep=orig.ubigeo.str[:2]).loc[orig.assign(dep=orig.ubigeo.str[:2]).groupby("dep")["pop"].idxmax()]
    dep_nodes = deptcap["node"].values.astype(int)
    market_sets = {"prov_cap": dnodes, "dept_cap": dep_nodes, "Lima": np.array([cnode["Lima"]]),
                   "port": np.array([cnode[c] for c in PORTS])}
    def nearest_time(times, targets):
        T = dijkstra(csr(times), directed=False, indices=targets)   # [ntarget x N]
        return np.nanmin(np.where(np.isfinite(T), T, np.nan), axis=0)  # per node, min over targets
    dtrows = {}
    for mname, targ in market_sets.items():
        tpost = nearest_time(post_t, targ); tpre = nearest_time(pre_times(SHOCK), targ)
        # pop-weighted per district over origin cells
        dT_cell = (tpre[onode] - tpost[onode])
        d = pd.DataFrame({"ubigeo": oub, "w": opop, "dT": dT_cell})
        d["dw"] = d.dT * d.w; s = d.groupby("ubigeo")[["dw", "w"]].sum()
        dtrows[f"dTmin_{mname}"] = (s.dw / s.w)
    dT = pd.DataFrame(dtrows)
    dd = dT.join(dcent.set_index("ubigeo")[["km_corr", "dist_corr_km"]])
    cr = dd.km_corr > 0.05; fa = (~cr) & (dd.dist_corr_km > 10)
    for c in dT.columns:
        log(f"  {c}: crossed {dd.loc[cr, c].mean():.1f} min  far {dd.loc[fa, c].mean():.1f} min")
    log(f"  consistency corr(dlnMA primary, dTmin_prov_cap) = {pd.concat([prim.rename('d'), dT['dTmin_prov_cap']],axis=1).corr().iloc[0,1]:.3f}")

    # ---------- ROUTE VALIDATION (POST travel time vs known) ----------
    log("\n=== ROUTE VALIDATION (POST predicted hours vs known) ===")
    rrows = []
    allnodes = list({cnode[a] for a,_,_,_ in OD_KNOWN} | {cnode[b] for _,b,_,_ in OD_KNOWN})
    Tpost_full = dijkstra(csr(post_t), directed=False, indices=allnodes)
    nidx = {n: i for i, n in enumerate(allnodes)}
    for a, b, kn, reg in OD_KNOWN:
        t = Tpost_full[nidx[cnode[a]], cnode[b]] / 60.0
        ok = "" if not np.isfinite(t) else ("OK" if (kn==999 or 0.5*kn <= t <= 2.2*kn) else "CHECK")
        rrows.append({"from": a, "to": b, "region": reg, "pred_h": round(t,1) if np.isfinite(t) else np.inf,
                      "known_h": kn, "flag": "UNREACHABLE" if not np.isfinite(t) else ok})
    rdf = pd.DataFrame(rrows); rdf.to_csv(LJ / "ma_v3_routes.csv", index=False)
    log(rdf.to_string(index=False))
    log(f"  routes OK: {(rdf.flag=='OK').sum()}/{len(rdf)}, CHECK: {(rdf.flag=='CHECK').sum()}, "
        f"unreachable: {(rdf.flag=='UNREACHABLE').sum()}")

    # ---------- CORRECTED PLACEBO (light, self-contained, fast) ----------
    log("\n=== CORRECTED PLACEBO (placebo-relative rings, connected comparable corridors, 499 draws) ===")
    # light MA: dept-center destinations (full dept mass) + capital-cell origins, MA_post computed ONCE
    pl_dnodes = dep_nodes
    fp2 = fullpop.copy(); fp2.index = fp2.index.str[:2]
    pl_dmass = fp2.groupby(level=0).sum().reindex(deptcap.ubigeo.str[:2].values).values.astype(np.float64)
    cap_mask = (rank == 1).values
    pl_onode = onode[cap_mask]; pl_oub = oub[cap_mask]; pl_opop = opop[cap_mask]; pl_ofeed = ofeed[cap_mask]

    def MA_light(times):
        T = dijkstra(csr(times), directed=False, indices=pl_dnodes).astype(np.float32)
        Tc = T[:, pl_onode] + (pl_ofeed / 15.0 * 60.0).astype(np.float32)[None, :]
        Tc = np.where(np.isfinite(Tc) & (Tc > 1.0), Tc, np.nan)
        ma = np.nansum(pl_dmass[:, None] / Tc, axis=0)
        ma = np.where(ma > 0, ma, np.nan)             # avoid log(0) spam; unreachable -> nan
        return pd.Series(ma, index=pl_oub)            # one origin per district -> indexed by ubigeo
    MA_post_light = MA_light(post_t)
    # seed placebo corridors from POPULATED non-cartel nodes (within 5km of a district centroid),
    # so random corridors actually cross districts -> enough valid draws.
    dctree = cKDTree(np.c_[dcent.cx.values, dcent.cy.values])

    nc = ~edges.cartel.values
    adj = {}
    for i in np.where(nc)[0]:
        adj.setdefault(u[i], []).append((v[i], i)); adj.setdefault(v[i], []).append((u[i], i))
    shock_idx = np.where(np.isin(corr, list(SHOCK)))[0]
    target_km = lk[shock_idx].sum()
    unpaved = {"Afirmado", "Sin Afirmar", "Trocha", "Base", "Sub Base"}
    surf = edges.surface.values
    nc_nodes_all = np.array(list(adj.keys()))
    # keep only seeds within 5 km of a populated district centroid
    seed_d = dctree.query(coords[nc_nodes_all])[0] / 1000.0
    nc_nodes = nc_nodes_all[seed_d <= 5.0]

    def grow_corridor(seed, rng):
        used, frontier, km, seen = set(), [seed], 0.0, {seed}
        while frontier and km < target_km:
            nd = frontier.pop(rng.integers(len(frontier)))
            cand = adj.get(nd, [])[:]; rng.shuffle(cand)
            for nb, ei in cand:
                if ei in used: continue
                if surf[ei] in unpaved or rng.random() < 0.3:
                    used.add(ei); km += lk[ei]
                    if nb not in seen: seen.add(nb); frontier.append(nb)
                    if km >= target_km: break
        return np.array(list(used), int)

    def rings_for_edges(eidx):
        en = np.unique(np.r_[u[eidx], v[eidx]])
        if len(en) == 0: return None
        dkm = cKDTree(coords[en]).query(np.c_[dcent.cx, dcent.cy])[0] / 1000.0
        return (pd.Series(dkm <= 3.0, index=dcent.ubigeo.values),
                pd.Series(dkm > 20.0, index=dcent.ubigeo.values))

    def gap_for_shock(eidx, rings):
        pre = post_t.copy(); pre[eidx] = lk[eidx] / 30.0 * 60.0; pre = np.maximum(pre, post_t)
        s = np.log(MA_post_light) - np.log(MA_light(pre))
        cr, fa = rings
        crm = s.index.map(lambda x: bool(cr.get(x, False))); fam = s.index.map(lambda x: bool(fa.get(x, False)))
        return s[crm].mean() - s[fam].mean()

    act_rings = rings_for_edges(shock_idx)
    S_actual = gap_for_shock(shock_idx, act_rings)
    rng = np.random.default_rng(20260617)
    NEED, MAXIT = 499, 4000; Sb = []; it = 0
    with np.errstate(divide="ignore", invalid="ignore"):
        while len(Sb) < NEED and it < MAXIT:
            it += 1
            seed = int(nc_nodes[rng.integers(len(nc_nodes))])
            eidx = grow_corridor(seed, rng)
            if len(eidx) < 5: continue
            r = rings_for_edges(eidx)
            if r is None or (r[0].sum() < 3) or (r[1].sum() < 3): continue
            Sb.append(gap_for_shock(eidx, r))
    Sb = np.array(Sb)
    log(f"  placebo valid draws {len(Sb)} from {it} attempts")
    p = (1 + np.sum(np.abs(Sb) >= abs(S_actual))) / (len(Sb) + 1)
    log(f"  S_actual (placebo-relative-style rings) = {S_actual:.4f}")
    log(f"  placebo S_b: n={len(Sb)}, mean {Sb.mean():.4f}, sd {Sb.std():.4f}, "
        f"p95 {np.quantile(Sb,.95):.4f}, max {Sb.max():.4f}")
    log(f"  exceedances |S_b|>=|S_actual|: {int(np.sum(np.abs(Sb)>=abs(S_actual)))}/{len(Sb)}  "
        f"plus-one p = {p:.4f}")

    # ---------- merge-ready output ----------
    out = pd.DataFrame({"dlnMA": prim}).join(dT).join(dcent.set_index("ubigeo")[["dist_corr_km", "km_corr"]])
    out["dlnMA_expansive"] = dlnMA(TAXSET["expansive"]).reindex(out.index)
    out.reset_index().rename(columns={"index": "ubigeo"}).to_csv(LJ / "ma_v3_districts.csv", index=False)
    log(f"\nwrote ma_v3_districts.csv ({len(out)} districts)")
    log("TOP 15 dlnMA:");
    log(out.sort_values("dlnMA", ascending=False).head(15)[["dlnMA","dTmin_prov_cap","dist_corr_km","km_corr"]].round(2).to_string())
    log("BOTTOM 15 dlnMA among exposed (km_corr>0.05):")
    ex = out[out.km_corr > 0.05]
    log(ex.sort_values("dlnMA").head(15)[["dlnMA","dTmin_prov_cap","dist_corr_km","km_corr"]].round(2).to_string())


if __name__ == "__main__":
    main()
