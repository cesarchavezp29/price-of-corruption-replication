# -*- coding: utf-8 -*-
r"""Map of the national road network by recorded condition, with the adjudicated tender works located on it.

Network  : MTC Via Nacional layer, 31 December 2014, 3,467 segments, condition field CESTADOD_3, recoded
           exactly as in Appendix F.5.
Tenders  : the 63 Anexo 2 road works with an audited endpoint geocode (class A and B), 53 adjudicated
           colluded and 10 adjudicated competitive by Resolucion 080-2021/CLC.

Two honesty constraints drive the design.

  1. The tender geocode is a pair of endpoint towns, not a traced route. Drawing a straight line between the
     endpoints would put a road where none runs, so each work is plotted as a marker at the midpoint of its
     endpoints instead.
  2. The condition is read at the end of 2014, so it absorbs maintenance, traffic and rehabilitation after
     handover and is not quality as delivered.

Output: paper2/figures/fig_road_condition_map.png
"""
import os, sys
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

GIS = r"D:\Investigacion\LavaJato\data\raw\gis"
B   = r"D:\Investigacion\LavaJato\data\processed\lavajato"
FIG = r"D:\Investigacion\LavaJato\paper2\figures"
M = 32718

mpl.rcParams.update({"font.family": "DejaVu Sans", "axes.linewidth": 0})

# condition ramp, deliberately kept to reds, ambers and greens so the tender markers can sit outside it
COND = [("Mala", "#c1272d", 1.7),
        ("Regular", "#f0932b", 1.2),
        ("Buena", "#5aa02c", 0.8),
        ("Muy Buena", "#1d6b1d", 1.0),
        ("Sin Informacion", "#c9c9c9", 0.8)]

roads = gpd.read_file(os.path.join(GIS, "via_nacional_mtc_2014.geojson")).to_crs(epsg=M)
roads["cond"] = roads.CESTADOD_3.astype(str).str.strip()
roads["km"] = roads.geometry.length / 1000.0
print("segments:", len(roads), roads.cond.value_counts().to_dict())

ab = pd.read_csv(os.path.join(B, "anexo2_geocoded_ab.csv"))
ab["mx"] = np.where(ab.x2.notna(), (ab.x1 + ab.x2.fillna(ab.x1)) / 2, ab.x1)
ab["my"] = np.where(ab.y2.notna(), (ab.y1 + ab.y2.fillna(ab.y1)) / 2, ab.y1)
COL = ab[ab.tipo == "Coludido"]
CMP = ab[ab.tipo == "Competitivo"]
print("tenders:", len(COL), "colluded |", len(CMP), "competitive")

try:
    outline = gpd.read_file(os.path.join(GIS, "distritos_inei.shp")).to_crs(epsg=M).dissolve()
except Exception:
    outline = None

fig, ax = plt.subplots(figsize=(7.8, 9.2))
if outline is not None:
    outline.plot(ax=ax, facecolor="#f6f6f4", edgecolor="#dcdcdc", linewidth=0.5, zorder=0)

for name, colr, lw in COND:
    sub = roads[roads.cond.str.lower() == name.lower()]
    if len(sub):
        z = 3 if name == "Mala" else (2 if name == "Regular" else 1)
        sub.plot(ax=ax, color=colr, linewidth=lw, zorder=z)

ax.scatter(CMP.mx, CMP.my, s=74, marker="o", facecolor="white",
           edgecolor="#111111", linewidth=1.7, zorder=6)
ax.scatter(COL.mx, COL.my, s=62, marker="o", facecolor="#111111",
           edgecolor="white", linewidth=1.1, zorder=7)

ax.set_axis_off()
ax.set_aspect("equal")

cond_h = [Line2D([], [], color=c, lw=3.0, label=n) for n, c, _ in COND]
tend_h = [Line2D([], [], marker="o", color="none", markerfacecolor="#111111",
                 markeredgecolor="white", markersize=11, label="colluded tender ({})".format(len(COL))),
          Line2D([], [], marker="o", color="none", markerfacecolor="white",
                 markeredgecolor="#111111", markeredgewidth=1.7, markersize=11,
                 label="competitive tender ({})".format(len(CMP)))]

fig.subplots_adjust(bottom=0.17)
l1 = fig.legend(handles=cond_h, loc="lower left", bbox_to_anchor=(0.03, 0.005),
                ncol=1, frameon=False, fontsize=12.5, handlelength=2.2, labelspacing=0.6,
                title="Network condition recorded by MTC, 2014")
l1._legend_box.align = "left"
l1.get_title().set_fontsize(13)
l2 = fig.legend(handles=tend_h, loc="lower right", bbox_to_anchor=(0.97, 0.055),
                ncol=1, frameon=False, fontsize=12.5, labelspacing=0.6,
                title="Adjudicated road works, Anexo 2")
l2._legend_box.align = "left"
l2.get_title().set_fontsize(13)

os.makedirs(FIG, exist_ok=True)
out = os.path.join(FIG, "fig_road_condition_map.png")
fig.savefig(out, dpi=190, bbox_inches="tight", facecolor="white")
print("wrote", out, f"{os.path.getsize(out)/1e6:.2f} MB")

# length-weighted condition shares, for the caption
tot = roads.km.sum()
for n, _, _ in COND:
    s = roads.loc[roads.cond.str.lower() == n.lower(), "km"].sum()
    print(f"  {n:<16s} {s:8.0f} km  {s/tot:5.1%}")
