# Road execution and disruption data — feasibility reconnaissance

No estimation, no manuscript change. Everything below was tested by opening or downloading records, not by
reading portal descriptions.

**Verdict: NO-GO on a project-level execution dataset. The traffic branch was opened under a bounded search
and is now also closed — see the addendum. Both mechanisms are shut.**

---

## 0. The roads we tested against

Baseline matched design: 43 pairs on **8 competitive comparison roads** — LP-1-2008 (Casma–Yaután–Huaraz,
12 pairs), LP-15-2007 (Dv. Las Vegas–Tarma–La Merced, 9), LP-8-2007 (Ciudad de Dios–Cajamarca, 7),
LP-31-2006 (Tocache–Juanjuí, 7), LP-12-2016 (Moquegua–Omate, 4), LP-11-2007 (Cajabamba–San Marcos, 2),
LP-3-2014 (1), LP-9-2008 (Lima–Canta–La Viuda, 1) — against 53 geocoded colluded roads, 2005–2015.

---

## 1. Source ledger

### PROVIAS Nacional / MTC live portals — **[DEAD END]**
- `pvn.gob.pe`, `portal.mtc.gob.pe`, `gis.proviasnac.gob.pe`, `gis.pvn.gob.pe`
- All time out at 20–25 s from here. Consistent with the earlier finding that MTC hosts are geo-blocked
  while geocatmin is not.
- Access working? **NO.**

### PROVIAS técnical dossiers via Wayback — **[PROMISING BUT INCOMPLETE, wrong variables]**
- `web.archive.org` CDX over `gis.proviasnac.gob.pe*`: **4,691 archived URLs**, organised as
  `/Expedientes/YYYY/LP00NN-YYYY/` and `/expedientes/LPNNN-YYYY/`, years 2008–2019.
- Recovered concretely: the directory tree of `LP012-2010`, 117 archived URLs, contents are
  `dvd1/`, `dvd2/TOMO I PLANOS`, `Vol 3 Tomo II Metrados`, `Vol VI Expediente Individual QSF ...`,
  `INFORME FINAL/VOL 1 MEMORIA DESCRIPTIVA`, plus scanned PDFs.
- **These are expedientes técnicos, the design dossier produced before the works.** Drawings, quantities,
  land-acquisition files, descriptive memoranda. No construction start, no progress, no delay, no
  valorizaciones, no reception date.
- Coverage of our roads: 25 distinct tender codes appear. Ours among them: LP-12-2010, LP-6-2013,
  LP-24-2009, LP-19-2009, LP-7-2010, LP-4-2010, LP-6-2010, LP-23-2009 — **8 colluded roads.**
  **Zero of the 8 competitive comparison roads.**

### PROVIAS contract listing via Wayback — **[MANUAL COLLECTION REQUIRED, partial years]**
- `gis.proviasnac.gob.pe/transparencia/contratos/lista_contratos.asp`, recovered and parsed.
- Fields verified in the rendered table: contract number (`0123-2025-MTC/20.2`), contractor with RUC,
  project description, **contract date**, contract type, amount, and a link to the contract PDF.
- Archived period parameters: **2012, 2015, 2017, 2018, 2019, 2020, 2022.** Not 2006–2011.
- This yields the contractual clock start, and the contract PDF would carry the *plazo de ejecución*.
  It does not yield actual completion, extensions or delay.

### INFOBRAS / Contraloría — **[DEAD END]**
- `infobras.contraloria.gob.pe` and `apps.contraloria.gob.pe/infobras` both time out, and the Wayback CDX
  returns **zero** captures for `infobras.contraloria.gob.pe`. Nothing to fall back on.

### MEF SNIP / Invierte.pe — **[DEAD END from here]**
- `ofi5.mef.gob.pe/inviertepe/` and `ofi5.mef.gob.pe/ssi/` time out. `apps5.mineco.gob.pe` responds (200)
  and is the Consulta Amigable host, which would give monthly *devengado* by investment code, but that is
  budget execution at the investment level, not physical progress at the contract level, and it still needs
  a SNIP/CUI crosswalk we do not have.

### OSCE / SEACE — **[CONFIRMED USABLE, but already exhausted]**
- OCDS bulk 2003–2026 held locally. For road works the records carry **no awards and no tenderers**: every
  candidate probed has `awards=0` and one party, the buyer. Only 14 of 82 candidates have any buena pro
  document. Live hosts `portal.osce.gob.pe` and `contratacionesabiertas.osce.gob.pe` time out;
  `prod2.seace.gob.pe` returns 403.

### Peru open data — **[DEAD END from here]**
- `datosabiertos.gob.pe` returns 418, a bot block.

### MTC statistical yearbooks — **[CONFIRMED USABLE, wrong content]**
- Downloaded via Wayback: `ANUARIO_ESTADISTICO_2010.pdf` (9.3 MB, 133 pp),
  `_2012.pdf` (14.0 MB, 302 pp), `_2015.pdf` (10.7 MB, 331 pp).
- Searched all pages: **none contains the IMD-by-tramo table.** Their traffic content is toll-station
  receipts and Lima Metropolitano station flows.

### MTC IMD by road segment — **[CONFIRMED USABLE for one year]**
- `www2.congreso.gob.pe/.../INDICE_MEDIO_DIARIO_DE_TRAFICO_TIPO_VEHICULO_2006.pdf`, 176 KB, downloaded and
  read. Title: *Índice Medio Diario Anual, por tipo de vehículo, según tramos viales, Año 2006*, OGPP-DINV,
  11 pages covering the national network.
- Unit of observation: **road tramo**, defined by an Inicio and Fin town pair, with the **ruta code**
  (R-002, R-008, R-01N, R-01S, R-020 …), the **IMD**, and a breakdown into 15 vehicle classes.
- **The crosswalk works.** Our competitive comparison road LP-8-2007 is "Carretera Ciudad de Dios
  Cajamarca"; the table carries exactly `CIUDAD DE DIOS → TEMBLADERA`, `TEMBLADERA → CHILETE`,
  `CHILETE → CAJAMARCA` on R-008. The tramo naming is the same endpoint-town convention our tender
  geocoding already uses, so a name-based match is feasible and checkable.
- Limitation: **this is the only year located.** Without other years there is no before/during/after.

---

## 2. Crosswalk identifiers

| link | identifier | status |
|---|---|---|
| Anexo 2 → SEACE/OCDS | tender code `LP-nn-yyyy/MTC/20` | works, 92% recall, already built |
| SEACE → contractor | award/supplier fields | **empty for road works** |
| Anexo 2 → PROVIAS expediente | tender code as `LP00nn-yyyy` folder | works for 8 colluded roads only |
| Anexo 2 → PROVIAS contract | project description text | only 2012, 2015, 2017+ |
| Anexo 2 → INFOBRAS/MEF | CUI/SNIP code | **no route, both hosts dead** |
| Anexo 2 → IMD tramo | endpoint town pair + ruta code | **works, verified on LP-8-2007** |

---

## 3. Answers to the questions asked

**A. Definitely obtainable.** Expedientes técnicos for 8 colluded roads (design, not execution). Contract
number, contractor, contract date and amount for tenders from 2012 and 2015 onward. IMD by tramo for 2006.

**B. Manual extraction or transparency request.** Contract dates for 2006–2011 would need a transparency
request to PROVIAS, or a physical visit. Actual completion, extensions, suspensions and monthly
valorizaciones are not published anywhere I could reach and would need a formal access request.

**C. Unavailable.** Physical progress, financial progress at contract level, additional works, liquidation
dates, road closures, detours, lane restrictions. No source located, dead or alive, publishes these for this
universe.

**D. Coverage among our matched roads.** Colluded 8 of 53 for design dossiers, roughly 4 of 53 for contract
dates. **Competitive comparison roads: 0 of 8 for everything.** This asymmetry is the decisive fact. Any
execution variable would be observed on the treated side and missing on the control side, which is worse
than having nothing, because it invites a comparison that cannot be made.

**E. Can a credible project-level execution dataset be built? Not from what is reachable.** The execution
records could not be recovered, for 2006–2011, from any of the public and archived sources tested here. That
is a statement about recoverability, not about existence: the records may well sit in PROVIAS administrative
files or be obtainable through a formal transparency request. Neither route was attempted, and neither is
worth attempting now, because the coverage asymmetry in D would remain even if the records were obtained
only for the roads that happen to be documented.

**F. Can traffic be built? Not yet, but this is the one live lead.** The unit is right, the crosswalk is
verified, and one year is in hand. Everything depends on whether the OGPP-DINV *IMD por tramos viales*
series exists for other years. It is not in the anuarios. It would have to be found as separate OGPP-DINV
publications, mirrored copies like the Congress one, or a Wayback capture of the MTC statistics file tree.

**G. GO / NO-GO.** **NO-GO on the execution mechanism.** **CONDITIONAL GO on traffic**, limited to one
bounded search: locate IMD-by-tramo tables for at least three years spanning a colluded road's construction
window. If three years cannot be found, close the branch.

---

## 4. If the traffic branch is opened, the minimum dataset

- IMD by tramo for at least 3 years per road, ideally `t*-2`, `t*+1`, `t*+4`
- Keys: ruta code, Inicio town, Fin town, IMD, and the heavy-vehicle classes separately
- Matched to the 63 geocoded tenders by endpoint-town pair, with a manual audit of every match
- Realistically recoverable: the 2006 table covers the whole national network, so if other years exist in the
  same format the coverage would be **all 8 competitive roads and most of the 53 colluded ones**, which is
  the opposite of the execution branch and the reason this one is worth a bounded search.

One caution to state now. IMD is an annual average. A construction disruption lasting months would be
attenuated in an annual figure, and the counts are collected at fixed stations that may sit outside the
worked tramo. Even a complete series would give a blunt instrument for the disruption hypothesis.

---

# Addendum: bounded traffic search, 2004–2014

Stop rule agreed in advance: recover IMD by tramo for at least three distinct years in 2004–2014 that permit
a pre / during / post reading for a reasonable share of both arms. **The rule fires against continuing. One
year was recovered, not three.**

## Per-year ledger

| year | source | location | segment identifiers | colluded covered | competitive covered | crosswalk |
|---|---|---|---|---|---|---|
| **2006** | MTC OGPP-DINV, *Índice Medio Diario Anual por tipo de vehículo según tramos viales* | mirrored at `www2.congreso.gob.pe/sicr/cendocbib/con2_uibd.nsf/4AB1D5E4A18F4F37052575A6005EC82D/$FILE/INDICE_MEDIO_DIARIO_DE_TRAFICO_TIPO_VEHICULO_2006.pdf`, 176 KB, 11 pp, downloaded | ruta code (R-002, R-008, R-01N …), Inicio town, Fin town, IMD, 15 vehicle classes | not enumerated | **6 of 8** | **exact on town pairs**, verified below |
| 2004, 2005, 2007–2014 | — | not located | — | — | — | — |

Crosswalk test on the eight competitive comparison roads, matching endpoint towns against the 2006 table:
LP-1-2008 (Casma, Yaután, Huaraz) covered; LP-11-2007 (Cajabamba, San Marcos) covered; LP-15-2007
(Las Vegas, Tarma, La Merced) covered; LP-31-2006 (Tocache, Juanjuí) covered; LP-8-2007 (Ciudad de Dios,
Tembladera, Chilete, Cajamarca) covered; LP-9-2008 (Lima, Canta) covered; LP-12-2016 partial, Moquegua only;
LP-3-2014 has no endpoint towns recorded. **Six of eight with two or more endpoint towns present.**

## Where the other years were looked for, and what was found

- **Wayback over `portal.mtc.gob.pe`**: 18,643 archived URLs retrieved and filtered. Seventy match traffic
  keywords and **none is a road IMD table** — they are telephone traffic, waterway feasibility studies and
  aviation manuals.
- **MTC statistical yearbooks 2010, 2012, 2015**: downloaded from the archive, 9.3 / 14.0 / 10.7 MB, 766
  pages searched. **None contains an IMD-by-tramo table or any route-coded traffic table.** Their traffic
  content is toll receipts and Lima Metropolitano station flows.
- **`www2.congreso.gob.pe` mirror**: the CDX index holds exactly one IMD document, the 2006 one.
- **`mtcgeo2.mtc.gob.pe/imdweb/`**, the MTC's dedicated IMDA application: host dead, but the interface is
  archived. It queries **counting stations**, by ruta using the modern PE-xx codes or by department, and its
  help pages describe station-level IMDA. The data sit behind a dynamic ASP.NET query. The only data-bearing
  endpoint captured, `reporteImd.aspx`, returns the landing page with zero table rows. Everything else
  captured is `WebResource.axd` script and style bundles.

## Verdict

**CLOSE the traffic branch.** Not because the crosswalk fails, and not because coverage is thin. The
crosswalk is exact on town pairs and covers six of the eight comparison roads. The branch closes because
only one year of the series could be recovered, and one year cannot separate before, during and after.

Two routes would reopen it, neither of which is a search from here. Someone with Peruvian network access
could query `mtcgeo2.mtc.gob.pe/imdweb/consulta.aspx` if the host is reachable domestically. Or OGPP-DINV
could be asked directly for the annual IMD-by-tramo series through a transparency request. If either
produced three years spanning a construction window, the exercise would become feasible immediately, because
the matching work is already done and verified.

Even then the earlier caution stands. IMD is an annual average, a months-long disruption is attenuated in
it, and stations need not sit on the worked tramo. It would be mechanism evidence, not a second spine for
the paper.
