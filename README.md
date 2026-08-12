# The Price of Corruption — Replication

Code and analysis-ready data for *The Price of Corruption: Evidence from Lava Jato and the Construction Club
in Peru* (Chávez Padilla, 2026). Paper and dataset: https://cesarchavezp29.github.io/

Two judicial records identify the corrupt projects. The Odebrecht (Lava Jato) case names the bribed road
concessions. Indecopi's Resolución 080-2021/CLC sanctions thirty-two construction groups for fourteen years
of bid rigging in national road procurement, and, decisively for this paper, adjudicates each tender as
colluded or competitive.

## What the paper finds

**1. Procurement.** Colluded winners bid at the ceiling of the admissible band while competitive winners
discounted about ten percent to the State, a gap of 10.8 points raw. It survives year, terrain, works-type
and size controls at 7.5 points, and 4.1 points holding the winning firm and the year fixed — identified by
the fourteen firms that won tenders of both kinds, so it is a property of the tender and not of which firms
competed. Bribed Odebrecht projects overran budgets by more than half against under a fifth for the rest.

**2. Detection.** Because the resolution supplies the ground truth, the collusion screens can be scored
against it. A level screen on the winning bid reaches an AUC of 0.87 while the dispersion screen the
literature relies on sits at 0.50, no better than chance. Across 34 leave-one-year-out and
leave-one-winning-firm-out refits the level screen ranges 0.854 to 0.901 and beats dispersion in all 34, with
the two ranges never overlapping.

**3. Household incidence.** A matched road-package design pairs each colluded tender with a comparable
competitively procured one and compares the districts around each. Districts immediately around a colluded
work have lower income and consumption and higher poverty. **This is a change in local incidence, not a net
regional loss:** collapsing every district within forty kilometres into one population-weighted area
observation, the same design returns −0.008 on income and −0.004 on consumption, indistinguishable from zero
under every weight tried, including fixed 2007 census population. Within the immediate radius the shortfall
sits in labour earnings, most robustly independent earnings, and opens within two years of the tender.

The design rests on eight independent competitive comparison roads, which is its binding constraint. The
package includes the diagnostics that establish this: leave-one-comparison-road-out, matching without
replacement, a caliper ladder, comparison-road wild bootstrap pre-trend tests, pre-treatment slope balance,
and a distance-ring profile reported only alongside its fixed-pair companion, because a material part of the
apparent spatial gradient is pair composition rather than distance.

## Layout
```
code/build/               Python: cartel reconstruction, geocoding, matched panels, rings, tables, figures
code/build/deprecated/    superseded generators, kept for provenance, DO NOT RUN
code/stata/               Stata 17: matched DiD, inference ladders, wild bootstrap, event studies
code/run_replication.py   master: rebuilds panels, re-runs the python analyses, prints headline numbers
data/                     analysis-ready derived data (district-year and tender level)
data/results/             the estimate tables the manuscript reports
docs/REPLICATION.md       pipeline, build order, expected headline numbers
docs/MEMO_*.md            analysis memos: spatial gradient, donor search, execution-data recon, Beyond-PT
requirements.txt          pinned Python environment
```

## Environment

`requirements.txt` pins the versions the frozen manuscript was produced with, verified by a clean-room
reproduction in which every table regenerates bit-identically. `pyfixest==0.60.0` is pinned because one
generator could not run at all without it. Stata 17 is also required, with `reghdfe`, `ftools`, `boottest`,
`honestdid`, `csdid`, `did_imputation` and `event_plot`.

## Data included (redistributable)

- The reconstructed **Construction Club cartel**: 78 tenders, firm roles, sanctions, bids carrying the
  adjudicated colluded/competitive label, and the QA'd transcription of the resolution
  (`indecopi_resolution_080_2021_verified_database.xlsx`), built from the public Indecopi ruling.
- **Matched-design panels**: the baseline and tighter matched panels, the no-replacement panel, the six
  exclusive distance rings from 0–5 to 60–80 km, and the collapsed 0–40 km area panels in logs and in levels.
- **Analysis-ready district-year panels** aggregated from open inputs, including the labour module used for
  the earnings decomposition.
- **`data/results/`**: the estimate tables behind the manuscript's figures and tables.

## Raw inputs NOT included (download from the public source)

ENAHO *sumaria* and the employment and income module (INEI), MEF Invierte.pe
(`DETALLE_INVERSIONES.csv`, `CIERRE_INVERSIONES.csv`), MTC Red Vial Nacional GIS, WorldPop 2017, OSITRAN
reports, and the 2,630-page Indecopi PDF. Sources are listed in `docs/REPLICATION.md`. The included panels
let the headline analyses run without re-downloading these.

## Run
```
python code/run_replication.py                         # python builds, analyses, headline numbers
stata -b do code/stata/appendix_donor_diagnostics.do   # donor scarcity: LOO, no-replacement, leads
stata -b do code/stata/reest_matched_rings.do          # distance rings
stata -b do code/stata/reest_net_area.do               # 0-40 km area aggregate and far rings
python code/build/reest_screens_loo.py                 # screen robustness, 34 refits
```

## A note on reproducing figures

Three generators were retired after a clean-room run found two of them writing to the same filenames as the
live pipeline and leaving stale artefacts in the compiled paper. They are in `code/build/deprecated/` with
headers explaining what superseded them. If you rerun the pipeline, do not run anything in that folder.

The lesson generalises and is worth stating: for a final version the authoritative check is not "the PDF is
internally consistent" but **current code → current outputs → current PDF**, compared on rendered pixels
rather than bytes, since a matplotlib PDF embeds a creation timestamp.

## Paths

Scripts use absolute paths from the author's machine (`D:\Investigacion\LavaJato\...`). Set them to your
clone before running, or edit the path constants at the top of each script.

## License

Code under the **MIT License** (`LICENSE`). Data under **CC BY 4.0**. Cite: Chávez Padilla, Carlos César.
2026. "The Price of Corruption: Evidence from Lava Jato and the Construction Club in Peru."
