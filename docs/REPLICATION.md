# The Price of Corruption — Replication Package

Reproduces every result in the manuscript from the raw judicial, procurement, survey, and investment data.
Real interpreter: `C:\Users\User\AppData\Local\Python\pythoncore-3.14-64\python.exe`. Stata 17.

## 1. Raw inputs (`data/raw/`)
| dataset | file | use |
|---|---|---|
| Indecopi Res. 080-2021/CLC | `lavajato/indecopi_080_2021/indecopi_resolution_080_2021_verified_database.xlsx` | cartel universe, Anexo 2 bids, Anexo 3 illicit benefit |
| Odebrecht overruns (Campos et al. 2021) | `lavajato/campos_*` | N=25 concession overruns |
| MTC Red Vial Nacional 2017 | `gis/` | market-access network |
| WorldPop 2017 | `pop/per_ppp_2017_1km.tif` | MA origins |
| ENAHO sumaria 2004-2023 | INEI | household income/consumption/poverty |
| OSITRAN reports | `ositran/` | opening dates, addenda |
| MEF Invierte.pe | `DETALLE_INVERSIONES.csv`, `CIERRE_INVERSIONES.csv` | crowd-out (district x function x year investment) |

## 2. Build the datasets (in order)
```
python code/build/build_indecopi_080_merge_all_exhibits.py   # 78-tender cartel universe (CSP18+OBN10+JJC01)
python code/build/build_anexo2_road_match.py                 # MTC/20 road processes from verified Anexo2
python code/build/build_anexo2_contrast_v2.py                # geocode + district contrast panel -> household_anexo2_panel_v2.csv
python code/build/build_household_ma_panel.py                # base ENAHO x corridor x cartel panel -> household_ma_panel_cartel.csv
```
Key merges (all verified clean, see `verify_merges`): joins are on integer ubigeo (5-6 digits, leading zeros
stripped, INEI coding throughout), no duplicate (ubigeo,year) keys, match rates 99.8%. Multi-district MEF rows
(1-2 digit ubigeo) do not map to a district and are dropped from district analysis.

## 3. Headline results
| result | script | expected |
|---|---|---|
| Screen validation (ROC/AUC, bootstrap, DeLong) | `python code/build/fig_screens_roc.py` | level 0.87, dispersion 0.50, thin 0.55; gap CI [0.23,0.51]; DeLong z=5.3 |
| Bid-distribution + FE-ladder figures | `python code/build/fig_bid_and_ladder.py` | colluded winner 108% vs competitive 90% of reference value |
| Crowd-out (district) | `python code/build/crowdout_pipeline.py` | non-road +0.11 (p=.83) -> no crowd-out |
| Crowd-out (region + national) | `python code/build/crowdout_region.py` | region non-road -0.41 (ns), national corr +0.86 |
| Crowd-out figure | `python code/build/fig_crowdout.py` | non-road CIs straddle zero |
| Faber decomposition | `python code/build/faber_decomp.py` | capital interaction +0.003 (p=.84) |
| Colluded-vs-competitive contrast | `stata -b do code/stata/household_anexo2_final.do` | colluded income -0.027 (wild p=.036), survives VR control |
| Reconciliation table | `stata -b do code/stata/reconcile_robust_cartel.do` | cartel -0.016 income / -0.017 consumption |
| Honest bounds (Oster, RR, MDE) | `code/stata/household_oster.do`, `household_honestdid.do`, `household_beta3_bounds.do` | Oster delta 0.51/0.24/0.48; RR M~0.5 |
| Overrun gap | `code/stata/overrun_inference.do` | +36pp, RI p=.005 |

## 4. One-shot master
```
python code/run_replication.py     # runs the python builds + analyses, prints headline numbers
```
Stata regressions are run separately (Stata 17 required) per the table above.
