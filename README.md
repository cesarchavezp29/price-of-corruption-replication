# The Price of Corruption — Replication

Code and analysis-ready data for *The Price of Corruption: Evidence from Lava Jato and the Construction Club in
Peru* (Chávez Padilla, 2026). Paper and dataset: https://cesarchavezp29.github.io/

## Layout
```
code/build/   Python: cartel reconstruction, exposure, screen validation, crowd-out, Faber, figures
code/stata/   Stata 17: contrast regressions, reconciliation, honest bounds, overrun inference
code/run_replication.py   master: rebuilds panels + re-runs the python analyses, prints headline numbers
docs/REPLICATION.md       full pipeline, build order, and expected headline numbers
data/         analysis-ready, redistributable derived data (see below)
```

## Data included (redistributable)
- The reconstructed **Construction Club cartel** (78 tenders, firm roles, sanctions, bids with the colluded/
  competitive label, exposure measures) and the QA'd resolution transcription
  (`indecopi_resolution_080_2021_verified_database.xlsx`). Built from the public Indecopi Res. 080-2021/CLC.
- Analysis-ready district-year panels (`household_ma_panel_cartel.csv`, `household_anexo2_panel_v2.csv`,
  `crowdout_panel.csv`), which are aggregates of open inputs.

## Raw inputs NOT included (download from the public source)
- ENAHO *sumaria* (INEI), MEF Invierte.pe (`DETALLE_INVERSIONES.csv`, `CIERRE_INVERSIONES.csv`), MTC Red Vial
  Nacional GIS, WorldPop 2017, OSITRAN reports, the 2,630-page Indecopi PDF. Sources listed in
  `docs/REPLICATION.md`. The included panels let the headline analyses run without re-downloading these.

## Run
```
python code/run_replication.py        # python builds + analyses + headline numbers
stata -b do code/stata/household_anexo2_final.do      # colluded-vs-competitive contrast
stata -b do code/stata/reconcile_robust_cartel.do     # reconciliation table
```
Real interpreter used by the author: a CPython 3.14 build; Stata 17. Expected numbers are in
`docs/REPLICATION.md`.

## Note on paths
Scripts use absolute paths from the author's machine (`D:\Investigacion\LavaJato\...`). Set them to your clone
before running, or edit the `ROOT` / path constants at the top of each script.

## License
Code under the **MIT License** (`LICENSE`). Data under **CC BY 4.0**. Cite: Chávez Padilla, Carlos César. 2026.
"The Price of Corruption: Evidence from Lava Jato and the Construction Club in Peru."
