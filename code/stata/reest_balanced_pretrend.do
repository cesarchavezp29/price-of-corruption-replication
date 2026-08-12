* reest_balanced_pretrend.do
* The wide-window pre-trend test is contaminated by composition: ENAHO starts in 2004 while tenders run
* 2002-2016, so only late tenders reach k = -8 and the far pre-period is populated by a handful of pairs.
* Here the test is rerun on panels that are balanced in event time, so the same pairs contribute at every k.
*
* Two definitions, both reported:
*   (A) calendar-feasible : pairs whose tender year admits the whole -8..+4 window inside 2004-2023
*   (B) strictly balanced : pairs with at least one observation on BOTH arms at every k in -8..+4

adopath ++ "c:/ado/plus"
clear all
set more off
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

foreach tag in g0 g4 {
foreach def in A B {

  import delimited "$STA/stacked_matched_wide_`tag'.csv", clear case(preserve)

  if "`def'" == "A" {
     qui keep if inrange(event_year, 2012, 2019)
     local lab "calendar-feasible"
  }
  else {
     * both arms present at every event time
     bysort pair evt near_colluded: gen byte _f = (_n==1)
     bysort pair evt: egen byte _arms = total(_f)
     bysort pair evt: gen byte _one = (_n==1)
     bysort pair: egen byte _minarms = min(cond(_one, _arms, .))
     bysort pair: egen _nk = nvals(evt) if _one
     bysort pair: egen _nkk = max(_nk)
     qui keep if _minarms == 2 & _nkk == 13
     drop _f _arms _one _minarms _nk _nkk
     local lab "strictly balanced"
  }

  qui count
  if r(N) == 0 {
     di _n "#### `tag' `lab' : EMPTY, no pair satisfies the definition ####"
     continue
  }
  egen dpid = group(dp)
  egen pyid = group(py)
  egen pairid = group(pair)
  egen roadid = group(cmp_proc)
  qui sum pairid
  local NP = r(max)
  qui sum roadid
  local NR = r(max)
  di _n "#### `tag' `lab' : `NP' pairs, `NR' roads, N=" _N " ####"
  if `NP' < 4 {
     di "  fewer than four pairs, not estimated"
     continue
  }

  levelsof evt, local(EV)
  foreach k of local EV {
     if `k' != -1 {
        if `k' < 0 local nm evm`=abs(`k')'
        else       local nm evp`k'
        capture drop `nm'
        qui gen `nm' = (evt==`k') * near_colluded
     }
  }
  ds evm* evp*
  local ES `r(varlist)'

  foreach y in l_ing l_gas pov_rate {
     capture qui reghdfe `y' `ES', absorb(dpid pyid) cluster(pairid)
     if _rc!=0 {
        di "  `y': not estimable"
        continue
     }
     capture qui testparm evm8 evm7 evm6 evm5
     local pfar = cond(_rc==0, r(p), .)
     capture qui testparm evm8 evm7 evm6 evm5 evm4 evm3 evm2
     local pall = cond(_rc==0, r(p), .)
     * post-period average over k=2..4
     capture qui lincom (evp2 + evp3 + evp4)/3
     local bpost = cond(_rc==0, r(estimate), .)
     local ppost = cond(_rc==0, r(p), .)
     di "  " %-9s "`y'" "  pre(-8..-5) p=" %5.3f `pfar' "   pre(-8..-2) p=" %5.3f `pall' ///
        "   post(2..4) b=" %8.4f `bpost' " p=" %5.3f `ppost'
  }
}
}
di _n "==== reest_balanced_pretrend DONE ===="
