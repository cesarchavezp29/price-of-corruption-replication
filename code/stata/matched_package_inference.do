* matched_package_inference.do -- Referee: Table 10 clusters on 301 districts, but the identifying
* comparison comes from 43 matched pairs built on only EIGHT distinct competitive comparison roads,
* reused across pairs (one anchors 14 pairs). District clustering therefore treats reused comparison
* roads as independent information. We report inference that respects the package-level assignment:
*   (a) district clustering        -- the current Table 10
*   (b) matched-pair clustering
*   (c) colluded-road clustering
*   (d) competitive-anchor clustering (EIGHT clusters, the binding level)
*   (e) wild-cluster bootstrap on the competitive anchors (small-cluster correct)
*   (f) randomization inference that flips the colluded/competitive label WITHIN each matched pair,
*       which is the assignment actually being randomized under the null.

adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260810

* ---- pair -> road package identities ----
import delimited "D:/Investigacion/LavaJato/data/processed/lavajato/pair_balance.csv", clear case(preserve)
keep pair col_proc cmp_proc
tempfile bal
save "`bal'", replace

* ---- stacked matched panel ----
import delimited "D:/Investigacion/LavaJato/data/processed/stata/stacked_matched_pairs.csv", clear case(preserve)
merge m:1 pair using "`bal'", keep(master match) nogen

egen dpid   = group(dp)
egen pyid   = group(py)
egen distid = group(ubigeo)
egen pairid = group(pair)
egen colid  = group(col_proc)
egen cmpid  = group(cmp_proc)

qui sum pairid
di "matched pairs        = " r(max)
qui sum colid
di "colluded roads       = " r(max)
qui sum cmpid
di "competitive anchors  = " r(max)

di _n "---- reuse of each competitive anchor (pairs per anchor) ----"
preserve
  bysort cmpid pairid: keep if _n==1
  bysort cmpid: gen npairs = _N
  bysort cmpid: keep if _n==1
  list cmpid npairs, noobs
restore

* =====================================================================
* (a)-(d) clustering ladder
* =====================================================================
foreach y in l_gas l_ing pov_rate {
  di _n "==================== `y' : CLUSTERING LADDER ===================="
  foreach c in distid pairid colid cmpid {
     qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(`c')
     local b  = _b[treat_post]
     local se = _se[treat_post]
     local p  = 2*ttail(e(df_r), abs(`b'/`se'))
     qui levelsof `c', local(L)
     local nc : word count `L'
     di "  cluster=" %-8s "`c'" "  b=" %8.4f `b' "  se=" %7.4f `se' ///
        "  p=" %6.3f `p' "  clusters=" %4.0f `nc' "  N=" e(N)
  }
}

* =====================================================================
* (e) wild-cluster bootstrap on competitive anchors (8 clusters)
*     boottest cannot follow reghdfe with two absorbed FE sets, so we fit the
*     identical model with areg (district-within-pair absorbed, pair-year dummies).
* =====================================================================
foreach y in l_gas l_ing pov_rate {
  di _n "==================== `y' : WILD BOOTSTRAP (competitive anchors) ===================="
  qui areg `y' treat_post i.pyid, absorb(dpid) cluster(cmpid)
  di "  areg b=" %8.4f _b[treat_post] "  se=" %7.4f _se[treat_post]
  capture noisily boottest treat_post, reps(9999) cluster(cmpid) nograph
  if _rc==0 di "  WILD p = " %6.4f r(p)
}

* =====================================================================
* (f) randomization inference: flip the colluded label within each pair
* =====================================================================
local REPS 1999

foreach y in l_gas l_ing pov_rate {
  qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(distid)
  local tobs = abs(_b[treat_post]/_se[treat_post])
  local bobs = _b[treat_post]

  local ge = 0
  local gb = 0
  forvalues r = 1/`REPS' {
     qui {
       capture drop flip_ nc_ tp_
       bysort pairid: gen double u_ = runiform() if _n==1
       bysort pairid: egen double flip_ = max(u_)
       drop u_
       gen byte nc_ = cond(flip_ > 0.5, 1 - near_colluded, near_colluded)
       gen byte tp_ = nc_ * post
       capture reghdfe `y' tp_, absorb(dpid pyid) cluster(distid)
       if _rc == 0 {
          local tr = abs(_b[tp_]/_se[tp_])
          local br = _b[tp_]
          if `tr' >= `tobs' local ge = `ge' + 1
          if abs(`br') >= abs(`bobs') local gb = `gb' + 1
       }
       capture drop flip_ nc_ tp_
     }
  }
  local pri = (`ge' + 1) / (`REPS' + 1)
  local prb = (`gb' + 1) / (`REPS' + 1)
  di _n "==================== `y' : RANDOMIZATION INFERENCE ===================="
  di "  observed b = " %8.4f `bobs' "   |t| = " %6.3f `tobs'
  di "  RI p (|t| criterion)    = " %6.4f `pri'
  di "  RI p (|coef| criterion) = " %6.4f `prb'
}

di _n "==== matched_package_inference DONE ===="
