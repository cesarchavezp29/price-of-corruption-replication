# -*- coding: utf-8 -*-
r"""Parse Anexo 2 of Resolucion 080-2021/CLC (pp 2578-2625): the offer-level bid database. The decisive column
is Tipo de oferta (Coludido vs Competitivo) -- the resolution's own determination of which tenders the cartel
rigged and which the same firms bid competitively. Coordinate-based parse (the text layer dumps columns as
blocks and cells wrap, so we cluster by row-band and bin by x). Output anexo2_bids.csv (firm-bid rows) and
anexo2_processes.csv (process-level: tipo, winner, n bidders).
"""
import sys, os, re
import fitz, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PDF = r"D:\Investigacion\LavaJato\data\raw\lavajato\indecopi_080_2021\Resolucion_080_2021_CLC_INDECOPI.pdf"
OUT = r"D:\Investigacion\LavaJato\data\processed\lavajato"
P0, P1 = 2578, 2625

# column x0 bins (PDF points), from header + content mapping on p2605
COLS = [("process", 0, 110), ("tipo", 110, 148), ("fecha", 148, 182), ("grupo", 182, 258),
        ("empresa", 258, 356), ("consorcio", 356, 378), ("ganador", 378, 412),
        ("vr", 412, 505), ("vo", 505, 605)]

def colof(x0):
    for name, lo, hi in COLS:
        if lo <= x0 < hi:
            return name
    return None

d = fitz.open(PDF)
rows = []
for pg in range(P0, P1 + 1):
    last_proc, last_tipo = "", "?"
    words = d[pg - 1].get_text("words")  # (x0,y0,x1,y1,text,...)
    # ROW ANCHORS = the GRUPO column words (one firm per bid-row, dense), clustered by y.
    gw = sorted([w for w in words if 182 <= w[0] < 258 and w[1] > 185], key=lambda z: z[1])
    anchors = []
    for w in gw:
        if not anchors or w[1] - anchors[-1] > 9:   # new row when y-gap > ~9px
            anchors.append(w[1])
    for i, ay in enumerate(anchors):
        lo_y = ay - 9
        hi_y = (anchors[i + 1] - 3) if i + 1 < len(anchors) else ay + 16
        band = [w for w in words if lo_y <= w[1] <= hi_y]
        cell = {name: [] for name, _, _ in COLS}
        for w in sorted(band, key=lambda z: (z[1], z[0])):
            c = colof(w[0])
            if c:
                cell[c].append(w[4])
        proc = re.sub(r"[^A-Za-z0-9/\-\.]", "", "".join(cell["process"]).replace(" ", ""))
        tipo_txt = "".join(cell["tipo"])
        tipo = "coludido" if re.search(r"Col|Cot", tipo_txt) else ("competitivo" if re.search(r"Com|Cu|Cm", tipo_txt) else "?")
        # fill-forward process code and tipo for continuation rows that did not repeat them
        if re.search(r"(LP|LPN)", proc):
            last_proc = proc
        else:
            proc = last_proc
        if tipo != "?":
            last_tipo = tipo
        else:
            tipo = last_tipo
        if not re.search(r"(LP|LPN)", proc):
            continue
        if not str(cell["grupo"]).strip():
            continue
        won = int(any("anad" in t for t in cell["ganador"]))
        rows.append(dict(page=pg, row=i, process_raw=proc, tipo=tipo,
                         fecha="".join(cell["fecha"]), grupo=" ".join(cell["grupo"]).strip(),
                         empresa=" ".join(cell["empresa"]).strip(), consorcio=" ".join(cell["consorcio"]),
                         won=won, vr=" ".join(cell["vr"]), vo=" ".join(cell["vo"])))

B = pd.DataFrame(rows)
# normalize process code: type-num-year-subunit
def norm_proc(s):
    m = re.search(r"(LPN|LP)\D*?(\d+)\D+(\d{4})", s)
    if not m:
        return s
    sub = re.search(r"(MTC|NITC)/?(\d+)", s)
    return f"{m.group(1)}-{int(m.group(2))}-{m.group(3)}" + (f"/MTC{sub.group(2)}" if sub else "")
B["process_id"] = B.process_raw.map(norm_proc)
B.to_csv(os.path.join(OUT, "anexo2_bids.csv"), index=False, encoding="utf-8")

# process-level: tipo (modal), winner grupo, n bidders
proc = []
for pid, g in B.groupby("process_id"):
    tip = g.tipo.mode().iloc[0] if not g.tipo.mode().empty else "?"
    winner = "; ".join(sorted(set(g.loc[g.won == 1, "grupo"]))) or "?"
    proc.append(dict(process_id=pid, tipo=tip, n_bids=len(g), n_groups=g.grupo.nunique(),
                     winner=winner, year=re.search(r"-(\d{4})", str(pid)).group(1) if re.search(r"-(\d{4})", str(pid)) else "",
                     page_first=g.page.min()))
PR = pd.DataFrame(proc)
PR.to_csv(os.path.join(OUT, "anexo2_processes.csv"), index=False, encoding="utf-8")

print(f"firm-bid rows: {len(B)} across pp {P0}-{P1}")
print(f"distinct processes: {len(PR)}")
print("tipo (process-level):", PR.tipo.value_counts().to_dict())
print("\n=== validation vs p2605 (should be: LP-11-2010 coludido, LP-16-2010 competitivo/Eivisac, LP-1-2011 coludido, LP-5-2011/MTC21 competitivo x5) ===")
print(B[B.page == 2605][["process_id", "tipo", "grupo", "won"]].to_string(index=False))
