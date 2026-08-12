* gen_stacked_event_study.do
* Event-study coefficients for the matched road-package design, all three household outcomes, written in the
* schema fig_event_studies.do consumes: evt, coef, se, outcome.
*
* This replaces gen_matched_main.py as the source of docs/stacked_event_study.csv. That script emitted only
* income and consumption, so rerunning it silently dropped the poverty series from Figure 9 while leaving
* "Poverty rate" in the legend. The estimation belongs in Stata anyway, where the rest of the matched design
* lives, and where reghdfe absorbs the same two fixed-effect sets the reported estimates use.
*
* Window -4..+4, k = -1 omitted and pinned at zero, district-within-pair and pair-by-year fixed effects,
* standard errors clustered on the matched pair, which is the clustering the figure's interval reflects.

adopath ++ "c:/ado/plus"
clear all
set more off
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

tempname pf
tempfile res
postfile `pf' int evt double(coef se) str10 outcome using "`res'", replace

import delimited "$STA/stacked_matched_g0.csv", clear case(preserve)
egen dpid   = group(dp)
egen pyid   = group(py)
egen pairid = group(pair)

foreach k in -4 -3 -2 0 1 2 3 4 {
   if `k' < 0 local nm evm`=abs(`k')'
   else       local nm evp`k'
   qui gen `nm' = (evt==`k') * near_colluded
}
local ES evm4 evm3 evm2 evp0 evp1 evp2 evp3 evp4

foreach y in l_gas l_ing pov_rate {
   qui reghdfe `y' `ES', absorb(dpid pyid) cluster(pairid)
   di _n "-- `y' --"
   foreach k in -4 -3 -2 -1 0 1 2 3 4 {
      if `k' == -1 {
         post `pf' (-1) (0) (0) ("`y'")            // omitted reference, pinned at zero
         di "   k=-1   0.0000 (reference)"
      }
      else {
         if `k' < 0 local nm evm`=abs(`k')'
         else       local nm evp`k'
         post `pf' (`k') (_b[`nm']) (_se[`nm']) ("`y'")
         di "   k=" %2.0f `k' "  " %8.4f _b[`nm'] "  (se " %6.4f _se[`nm'] ")"
      }
   }
}

postclose `pf'
use "`res'", clear
order evt coef se outcome
sort outcome evt
export delimited using "$DOC/stacked_event_study.csv", replace
qui levelsof outcome, local(O)
di _n "outcomes written: `O'"
di "==== gen_stacked_event_study DONE ===="
