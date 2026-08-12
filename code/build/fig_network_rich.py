# -*- coding: utf-8 -*-
r"""Richer cartel co-participation network (replaces the plain node-circle Figure). Firms are nodes (sized by
how many tenders they appear in, colored by detected sub-community), edges are co-participation in the same
tender (curved, translucent, width and darkness by how often two firms bid together). A soft halo gives the
dense core an organic, woven look. No in-figure title. Output: fig_network.png in the Overleaf clone.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np, itertools
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import networkx as nx
import fig_style_lj as fs
P = r"D:\Investigacion\LavaJato\data\processed\lavajato\indecopi_080_participants_all_exhibits.csv"
OUT = r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures\fig_club_network.png"
OUT_PDF = r"C:\Users\User\Desktop\Overleaf_PriceOfCorruption\figures\fig_club_network.pdf"
fs.apply(10)

p = pd.read_csv(P)
p = p[p.firm_canonical.notna() & (p.firm_canonical.astype(str).str.len() > 1)]
# co-participation edges (firms in the same tender), weighted by shared tenders
G = nx.Graph()
involve = p.groupby("firm_canonical").process_id_master.nunique()
wins = p[p.won == True].groupby("firm_canonical").process_id_master.nunique()
for f, n in involve.items():
    G.add_node(f, involve=int(n), wins=int(wins.get(f, 0)))
for _, grp in p.groupby("process_id_master"):
    firms = sorted(set(grp.firm_canonical))
    for a, b in itertools.combinations(firms, 2):
        if G.has_edge(a, b): G[a][b]["w"] += 1
        else: G.add_edge(a, b, w=1)
G.remove_nodes_from([n for n in list(G) if G.degree(n) == 0])
print("nodes", G.number_of_nodes(), "edges", G.number_of_edges())

# sub-communities (turf/turn groups) -> color
comm = list(nx.community.greedy_modularity_communities(G, weight="w"))
cmap = [fs.WIN, fs.ACCENT, fs.GREEN, fs.ORANGE, fs.NEUTRAL]
node_col = {}
for i, c in enumerate(comm):
    for n in c: node_col[n] = cmap[i % len(cmap)]
print("communities", len(comm))

# dual-branch firms: cartel groups that also appear in the Lava Jato concession consortia (from brazos mining)
import re
bz = pd.read_csv(r"D:\Investigacion\LavaJato\data\processed\lavajato\brazos_member_candidates.csv")
def _n(s): return re.sub(r"[^a-z]", "", str(s).lower())
ljnames = set()
for v in bz.co_cartel_firms.dropna().astype(str):
    for nm, _ in re.findall(r"([A-Za-z][A-Za-z .&/'-]+?)\((\d+)\)", v):
        ljnames.add(_n(nm.split("/")[0]))
dual = {node for node in G if any(k and len(k) > 3 and (k in _n(node) or _n(node) in k) for k in ljnames)}
print("dual-branch firms (also in Lava Jato consortia):", len(dual))

rng = np.random.default_rng(7)
pos = nx.spring_layout(G, weight="w", k=0.9 / np.sqrt(G.number_of_nodes()), iterations=300, seed=7)

fig, ax = plt.subplots(figsize=(11, 9)); ax.axis("off")
wmax = max(d["w"] for *_, d in G.edges(data=True))
for a, b, d in G.edges(data=True):
    x1, y1 = pos[a]; x2, y2 = pos[b]; r = d["w"] / wmax
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-", color="#4a4a4a", alpha=0.10 + 0.45 * r,
                                lw=0.4 + 3.2 * r, connectionstyle="arc3,rad=0.18"))
inv = np.array([G.nodes[n]["involve"] for n in G])
sz = 120 + 900 * (inv / inv.max())
xs = [pos[n][0] for n in G]; ys = [pos[n][1] for n in G]; cols = [node_col[n] for n in G]
ax.scatter(xs, ys, s=sz * 2.4, c=cols, alpha=0.12, linewidths=0)        # halo
# gold ring on firms that also operate in the Lava Jato concession consortia
dxs = [pos[n][0] for n in G if n in dual]; dys = [pos[n][1] for n in G if n in dual]
dsz = [sz[i] for i, n in enumerate(G) if n in dual]
ax.scatter(dxs, dys, s=[s * 1.7 for s in dsz], facecolors="none", edgecolors=fs.ORANGE, linewidths=2.2, zorder=4)
ax.scatter(xs, ys, s=sz, c=cols, alpha=0.92, edgecolors="white", linewidths=0.8)  # core
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([0], [0], marker="o", color="w", markerfacecolor="none", markeredgecolor=fs.ORANGE,
          markeredgewidth=2.2, markersize=13, label="also in Lava Jato concession consortia")],
          frameon=False, fontsize=10, loc="lower left")
# label the most involved firms only
top = involve.reindex([n for n in G]).sort_values(ascending=False).head(14).index
for n in top:
    ax.text(pos[n][0], pos[n][1] + 0.035, str(n)[:22], ha="center", va="bottom",
            fontsize=8.5, color=fs.INK, fontweight="medium")
fig.tight_layout()
fig.savefig(OUT_PDF, bbox_inches="tight")
fig.savefig(OUT, dpi=300, bbox_inches="tight"); plt.close(fig)
print("wrote", OUT_PDF)
print("wrote", OUT)
