# DEPRECATED, do not run.
# This script wrote figures/fig_club_network with a winner-dominant versus cover-bidder-dominant
# encoding, colliding on filename with fig_network_rich.py, which is the generator the manuscript
# describes and which colours nodes by a modularity partition and rings the firms that also appear
# in the Lava Jato concession consortia. The collision left a stale figure in the compiled paper
# and caused an audit to "correct" prose that had been right all along. fig_network_rich.py is the
# single authoritative generator for that figure.

# -*- coding: utf-8 -*-
r"""Professional cartel collusion network: FIRM-FIRM co-participation (not a firm-process hairball). An edge
joins two firms that participated together in the same cartelized process (winner + cover bidders); edge
weight = number of shared processes. Circular layout = a readable cartel "ring". Node size = processes won,
node colour = winner-share. Edges thresholded to >=2 shared processes. No in-figure title. House style.
Output paper/figures/fig_club_network.pdf/png.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np, networkx as nx
from itertools import combinations
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import fig_style_lj as fs
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
fs.apply(11)
B = r"D:\Investigacion\LavaJato\data\processed\lavajato"
OUT = r"D:\Investigacion\LavaJato\paper\figures"

roles = pd.read_csv(os.path.join(B, "indecopi_080_firm_process_roles.csv"))
exp = pd.read_csv(os.path.join(B, "firm_exposure_indecopi.csv"))
won = dict(zip(exp.firm_canonical, exp.n_won))

# co-participation weights
w = {}
for _, grp in roles.groupby("process_id_master"):
    firms = sorted(grp.firm_canonical.unique())
    for a, b in combinations(firms, 2):
        w[(a, b)] = w.get((a, b), 0) + 1
G = nx.Graph()
for f in exp.firm_canonical:
    G.add_node(f)
THRESH = 2
for (a, b), c in w.items():
    if c >= THRESH:
        G.add_edge(a, b, weight=c)
# keep only connected firms (drop isolates for readability), but keep all with >=1 win or any edge
deg = dict(G.degree())
keep = [n for n in G.nodes if deg.get(n, 0) > 0 or won.get(n, 0) >= 3]
G = G.subgraph(keep).copy()
pos = nx.circular_layout(G)

fig, ax = plt.subplots(figsize=(8.4, 8.4))
# edges: width + alpha by weight
ws = [G[u][v]["weight"] for u, v in G.edges()]
wmax = max(ws) if ws else 1
for (u, v), cw in zip(G.edges(), ws):
    ax.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]],
            color=fs.NEUTRAL, lw=0.5 + 2.2 * cw / wmax, alpha=0.18 + 0.55 * cw / wmax, zorder=1)
# nodes
sizes = [120 + 130 * won.get(n, 0) for n in G.nodes]
cover = {r.firm_canonical: r.n_cover_bidder for _, r in exp.iterrows()}
colors = [fs.WIN if won.get(n, 0) >= cover.get(n, 0) else fs.ORANGE for n in G.nodes]
xs = [pos[n][0] for n in G.nodes]; ys = [pos[n][1] for n in G.nodes]
ax.scatter(xs, ys, s=sizes, c=colors, edgecolors="white", linewidths=1.0, zorder=3)

def wrap(name):
    # break long multi-word names into two balanced lines to avoid overlap
    if len(name) <= 9 or " " not in name:
        return name
    words = name.split()
    best, bestdiff = None, 1e9
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        diff = abs(len(a) - len(b))
        if diff < bestdiff:
            bestdiff, best = diff, (a + "\n" + b)
    return best

# labels fanned radially outward: right half anchored left, left half anchored right
for n in G.nodes:
    x, y = pos[n]
    ha = "left" if x > 0.08 else ("right" if x < -0.08 else "center")
    ax.text(x * 1.10, y * 1.10, wrap(n), fontsize=7.8, ha=ha, va="center", linespacing=0.95, zorder=4)
ax.set_xlim(-1.55, 1.55); ax.set_ylim(-1.40, 1.40)
ax.axis("off"); ax.set_aspect("equal")
ax.legend(handles=[Line2D([0], [0], marker="o", color="w", markerfacecolor=fs.WIN, markersize=11, label="winner-dominant firm"),
                   Line2D([0], [0], marker="o", color="w", markerfacecolor=fs.ORANGE, markersize=11, label="cover-bidder-dominant firm"),
                   Line2D([0], [0], color=fs.NEUTRAL, lw=2.5, label="shared cartelized processes")],
          frameon=False, fontsize=9, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.04))
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_club_network.pdf"), bbox_inches="tight")
fig.savefig(os.path.join(OUT, "fig_club_network.png"), bbox_inches="tight")
plt.close(fig)
print(f"[network] {G.number_of_nodes()} firms, {G.number_of_edges()} co-participation edges (>= {THRESH} shared)")
