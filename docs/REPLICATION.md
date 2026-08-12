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

---

## 5. The matched road-package design (added 2026-08)

The household evidence in the current manuscript rests on this design, which postdates the first release of
this package. Each colluded road tender is paired with the competitive tender closest on a standardized index
of geographic distance, award year, log reference value and terrain, within a caliper. Districts within ten
kilometres of the colluded road are treated, districts within ten kilometres of its matched competitive road
are controls, and districts within ten kilometres of both are dropped. Stacking the pairs lets a pair-by-year
fixed effect compare the two arms inside the same package and calendar year.

### Build order
```
python code/build/build_matched_caliper_grid.py   # baseline (g0) and tighter (g4) panels, plus the ladder
python code/build/build_matched_noreplace.py      # one pair per road, 9 pairs on 9 roads
python code/build/build_matched_rings.py          # exclusive rings 0-5, 5-10, 10-20, 20-40 km
python code/build/build_matched_net_area.py       # collapsed 0-40 km area panel, and rings out to 80 km
python code/build/build_gradient_checks.py        # common-pair rings, and the area panel built in levels
python code/build/build_labor_mechanism_panel.py  # ENAHO module 500 district-year labour outcomes
```

### Estimation and expected numbers
| result | script | expected |
|---|---|---|
| baseline matched effect | `appendix_donor_diagnostics.do` | income $-0.1443$, consumption $-0.1140$, poverty $+0.0684$; 43 pairs, 8 roads, N=4,257 |
| leave-one-comparison-road-out | `appendix_donor_diagnostics.do` | income in $[-0.167,-0.103]$, all 24 refits signed and significant at 5% |
| matching without replacement | `reest_noreplace.do` | $-0.078$, $-0.087$, $+0.064$; 9 pairs on 9 roads, none significant |
| joint pre-trend, comparison-road bootstrap | `reest_road_joint_pretrend.do` | baseline $p=0.35$, $0.48$, $0.22$; tighter consumption rejects at $0.031$ |
| pre-treatment slope balance | `reest_pretrend_slopes.do` | nothing rejects on either rule, any outcome |
| labour margins, wild bootstrap | `reest_labor_wild.do` | independent earnings $p=0.058$ tighter, $0.041$ baseline |
| early vs expected-delivery blocks | `reest_two_block_wild.do` | independent earnings early $p=0.008$ and $0.024$ |
| distance rings | `reest_matched_rings.do` | income $-0.111$, $-0.093$, $+0.024$, $+0.128$ across 0-5 to 20-40 km |
| **0-40 km area aggregate** | `reest_net_area.do`, `reest_gradient_checks.do` | income $-0.008$, consumption $-0.004$, zero under all three weights |
| common-pair rings | `reest_gradient_checks.do` | near-road income falls to $-0.029$ on the 20 pairs present in every ring |
| bid price, within firm | `reest_bidprice_firmcluster.do` | $+0.0810$ and $+0.0411$; firm-clustered SE 0.0216 and 0.0177; bootstrap $p=0.004$, $0.042$ |
| screens, 34 leave-one-out refits | `reest_screens_loo.py` | level 0.854-0.901, dispersion 0.463-0.516, level wins 34/34 |

### Two things this design cannot do

The **execution mechanism** is not testable. Project-level construction start, progress, delay and
valorisation records could not be recovered for 2006-2011 from any public or archived source tested, and
what does survive covers colluded roads and none of the eight competitive comparison roads, so the coverage
is selective by treatment. See `docs/MEMO_execution_data_recon.md`.

The **spatial displacement reading** is not established. The ring profile looks like a clean gradient on all
available pairs but flattens at the near end once the sample is fixed to the twenty pairs present in every
ring. Only the local contrast and the absence of a regional one are claimed. See
`docs/MEMO_spatial_gradient.md`.
