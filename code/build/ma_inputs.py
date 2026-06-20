r"""ma_inputs.py -- foundations for the rebuilt market-access measure (referee rebuild order steps 1-2).

(1) PROPERLY NODED road graph: unary_union splits lines at intersections so junctions exist (the old
    vertex-snap graph was nearly a tree, 390 cycles / 31k nodes). Each noded segment inherits surface
    (RST_LBL) and cartel-corridor identity by nearest-original-line join.
(2) POPULATION-WEIGHTED ORIGINS from the WorldPop 2017 1km raster: for each district, the inhabited
    grid cells (covering >=85% of district population, capped), each with population weight, snapped to
    the nearest network node and carrying an explicit off-network FEEDER distance (km). This fixes the
    Loreto problem: a remote cell pays feeder travel time rather than inheriting a corridor node's access.

Outputs (cached, consumed by build_market_access_v2.py):
  data/processed/lavajato/ma_edges.parquet   u,v,len_km,surface,cartel,corridor
  data/processed/lavajato/ma_nodes.npy        node coords (idx -> x,y)
  data/processed/lavajato/ma_origins.parquet  ubigeo,x,y,pop,node,feeder_km
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.ops import unary_union
from shapely.geometry import box
from scipy.spatial import cKDTree
import rasterio
from rasterio.mask import mask

LJ = Path(r"D:\Investigacion\LavaJato\data\processed\lavajato")
GIS = Path(r"D:\Investigacion\LavaJato\data\raw\gis")
POPR = Path(r"D:\Investigacion\LavaJato\data\raw\pop\per_ppp_2017_1km.tif")
UTM = 32718
SIMPLIFY = 120.0
RKEY = 2.0          # round node coords to 2 m (unary_union junction points coincide exactly)
COVER = 0.99        # keep top cells covering this share of district population (rich; subsets derived later)
MAXCELLS = 200      # cap origins per district (high, so dispersed rural is represented)


def rk(x, y):
    return (round(x / RKEY) * RKEY, round(y / RKEY) * RKEY)


def log(m):
    print(m, flush=True)


def main():
    # ---- corridor geometry, per tramo (for corridor identity on edges) ----
    tr = gpd.read_file(LJ / "cartel_tramos.gpkg").to_crs(UTM)
    tr["geometry"] = tr.geometry.simplify(120.0)
    corr_u = unary_union(tr.geometry.values)
    corr_buf = corr_u.buffer(200.0)

    # ---- node the road network ----
    log("loading + noding road network ...")
    rvn = gpd.read_file(GIS / "red_vial_mtc_2017" / "RVN_Eje.shp").to_crs(UTM)
    rvn = rvn[rvn["RST_LBL"] != "Proyectado"].copy()
    rvn["geometry"] = rvn.geometry.simplify(SIMPLIFY)
    noded = unary_union(rvn.geometry.values)          # splits at intersections -> real junctions
    segs = list(noded.geoms) if noded.geom_type == "MultiLineString" else [noded]
    log(f"noded into {len(segs)} segments (from {len(rvn)} features)")
    ng = gpd.GeoDataFrame(geometry=segs, crs=UTM)
    ng["rp"] = ng.geometry.representative_point()
    # inherit surface from nearest original feature
    src = rvn[["RST_LBL", "geometry"]].copy()
    j = gpd.sjoin_nearest(gpd.GeoDataFrame(geometry=ng["rp"], crs=UTM), src, how="left", max_distance=200)
    j = j[~j.index.duplicated(keep="first")]
    ng["surface"] = j["RST_LBL"].values
    # cartel + corridor identity by nearest tramo within the buffer band
    ng["cartel"] = ng.geometry.intersects(corr_buf)
    trj = gpd.sjoin_nearest(gpd.GeoDataFrame(geometry=ng["rp"], crs=UTM), tr[["tramo", "geometry"]],
                            how="left", max_distance=300)
    trj = trj[~trj.index.duplicated(keep="first")]
    ng["corridor"] = np.where(ng["cartel"].values, trj["tramo"].values, "none")

    # ---- build node index + edge table ----
    node_id, coords = {}, []
    def nid(pt):
        k = rk(pt[0], pt[1])
        if k not in node_id:
            node_id[k] = len(coords); coords.append(k)
        return node_id[k]
    erows = []
    for seg, surf, cart, corr in zip(ng.geometry, ng["surface"], ng["cartel"], ng["corridor"]):
        if seg is None or seg.is_empty:
            continue
        cs = list(seg.coords)
        for a, b in zip(cs[:-1], cs[1:]):
            ua, ub = nid(a), nid(b)
            if ua == ub:
                continue
            lk = ((a[0]-b[0])**2 + (a[1]-b[1])**2) ** 0.5 / 1000.0
            erows.append((ua, ub, lk, surf if isinstance(surf, str) else "Afirmado",
                          bool(cart), corr if isinstance(corr, str) else "none"))
    edges = pd.DataFrame(erows, columns=["u", "v", "len_km", "surface", "cartel", "corridor"])
    coords = np.array(coords)
    # ---- gap-closing: connect DANGLING endpoints (degree-1) within 300 m (digitizing/noding gaps) ----
    deg = np.zeros(len(coords), int)
    for a, b in zip(edges.u.values, edges.v.values):
        deg[a] += 1; deg[b] += 1
    dang = np.where(deg == 1)[0]
    existing = set(map(frozenset, zip(edges.u.values, edges.v.values)))
    dtree = cKDTree(coords[dang])
    pairs = dtree.query_pairs(r=300.0)
    add = []
    for i, j in pairs:
        a, b = int(dang[i]), int(dang[j])
        if frozenset((a, b)) in existing:
            continue
        dkm = ((coords[a][0]-coords[b][0])**2 + (coords[a][1]-coords[b][1])**2) ** 0.5 / 1000.0
        add.append((a, b, dkm, "Afirmado", False, "none")); existing.add(frozenset((a, b)))
    if add:
        edges = pd.concat([edges, pd.DataFrame(add, columns=edges.columns)], ignore_index=True)
    log(f"gap-closing: connected {len(add)} dangling-endpoint pairs within 300 m")
    # connectivity / cycles report
    import networkx as nx
    Gtmp = nx.from_pandas_edgelist(edges, "u", "v")
    comps = sorted((len(c) for c in nx.connected_components(Gtmp)), reverse=True)
    log(f"graph: {len(coords)} nodes, {len(edges)} edges, giant {comps[0]} ({comps[0]/len(coords)*100:.1f}%), "
        f"cycles={Gtmp.number_of_edges()-Gtmp.number_of_nodes()+len(comps)} (was 390 tree-like)")
    log(f"cartel edges: {int(edges.cartel.sum())}; corridor counts: "
        f"{edges[edges.cartel].corridor.value_counts().to_dict()}")

    # ---- population-weighted origins from WorldPop ----
    log("extracting population-weighted origins ...")
    dp = gpd.read_file(GIS / "distritos_inei.shp")
    dp["ubigeo"] = dp["UBIGEO"].astype(str).str.zfill(6)
    ras = rasterio.open(POPR)
    tree = cKDTree(coords)
    orows = []
    dp_ll = dp.to_crs(ras.crs)
    for ubigeo, geom_ll in zip(dp_ll["ubigeo"], dp_ll.geometry):
        try:
            arr, tform = mask(ras, [geom_ll], crop=True, nodata=0, filled=True)
        except Exception:
            continue
        a = arr[0]
        ys, xs = np.where(a > 0)
        if len(xs) == 0:
            # no inhabited cell -> fall back to polygon centroid
            c = gpd.GeoSeries([geom_ll], crs=ras.crs).to_crs(UTM).geometry.centroid.iloc[0]
            orows.append((ubigeo, c.x, c.y, 1.0)); continue
        pops = a[ys, xs]
        lon, lat = rasterio.transform.xy(tform, ys, xs)
        pts = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs=ras.crs).to_crs(UTM)
        df = pd.DataFrame({"x": pts.x.values, "y": pts.y.values, "pop": pops})
        df = df.sort_values("pop", ascending=False)
        df["cum"] = df["pop"].cumsum() / df["pop"].sum()
        keep = df[df["cum"] <= COVER]
        if len(keep) == 0:
            keep = df.head(1)
        keep = keep.head(MAXCELLS)
        for _, r in keep.iterrows():
            orows.append((ubigeo, r["x"], r["y"], r["pop"]))
    orig = pd.DataFrame(orows, columns=["ubigeo", "x", "y", "pop"])
    d_snap, idx = tree.query(np.c_[orig["x"], orig["y"]])
    orig["node"] = idx
    orig["feeder_km"] = d_snap / 1000.0
    log(f"origins: {len(orig)} cells over {orig.ubigeo.nunique()} districts "
        f"(mean {len(orig)/orig.ubigeo.nunique():.1f} cells/district)")
    log(f"feeder_km: median {orig.feeder_km.median():.2f}, p90 {orig.feeder_km.quantile(.9):.2f}, "
        f"max {orig.feeder_km.max():.1f}")

    edges.to_parquet(LJ / "ma_edges.parquet")
    np.save(LJ / "ma_nodes.npy", coords)
    orig.to_parquet(LJ / "ma_origins.parquet")
    log("cached ma_edges.parquet, ma_nodes.npy, ma_origins.parquet")


if __name__ == "__main__":
    main()
