* matched_tight_inference.do -- RE-EST 4: does the matched household result survive TIGHTER matching?
* Same design, same 10 km band, same -4..+4 window, same 2-year post lag, same estimator.
* Only the matching rule changes: geographic caliper 400km -> 200km, year caliper 5 -> 4,
* hard log-reference-value caliper |d| <= 0.80 (was unbounded), plus a pre-treatment log-income
* similarity term in the match score. Baseline: 47 pairs / 8 anchors. Tight: 20 pairs / 6 anchors.
* Reported at every level of inference, as in matched_package_inference.do.

adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260810

import delimited "D:/Investigacion/LavaJato/data/processed/lavajato/pair_balance_tight.csv", clear case(preserve)
keep pair col_proc cmp_proc
tempfile bal
save "`bal'", replace

import delimited "D:/Investigacion/LavaJato/data/processed/stata/stacked_matched_pairs_tight.csv", clear case(preserve)
merge m:1 pair using "`bal'", keep(master match) nogen

egen dpid   = group(dp)
egen pyid   = group(py)
egen distid = group(ubigeo)
egen pairid = group(pair)
egen cmpid  = group(cmp_proc)

qui sum pairid
di "TIGHT matched pairs       = " r(max)
qui sum cmpid
di "TIGHT competitive anchors = " r(max)

foreach y in l_gas l_ing pov_rate {
  di _n "==================== `y' : TIGHT MATCH, CLUSTERING LADDER ===================="
  foreach c in distid pairid cmpid {
     capture qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(`c')
     if _rc==0 {
        local b  = _b[treat_post]
        local se = _se[treat_post]
        local p  = 2*ttail(e(df_r), abs(`b'/`se'))
        di "  cluster=" %-8s "`c'" "  b=" %8.4f `b' "  se=" %7.4f `se' ///
           "  p=" %6.3f `p' "  Nclust=" %4.0f e(N_clust) "  N=" e(N)
     }
     else di "  cluster=`c'  FAILED rc=" _rc
  }
}

foreach y in l_gas l_ing pov_rate {
  di _n "==================== `y' : TIGHT, WILD BOOTSTRAP over anchors ===================="
  capture qui areg `y' treat_post i.pyid, absorb(dpid) cluster(cmpid)
  if _rc==0 {
     di "  areg b=" %8.4f _b[treat_post] "  se=" %7.4f _se[treat_post]
     capture noisily boottest treat_post, reps(9999) cluster(cmpid) nograph
     if _rc==0 di "  WILD p = " %6.4f r(p)
  }
  else di "  areg FAILED rc=" _rc
}

local REPS 1999
foreach y in l_gas l_ing pov_rate {
  qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(distid)
  local tobs = abs(_b[treat_post]/_se[treat_post])
  local bobs = _b[treat_post]
  local ge = 0
  forvalues r = 1/`REPS' {
     qui {
       capture drop flip_ nc_ tp_ u_
       bysort pairid: gen double u_ = runiform() if _n==1
       bysort pairid: egen double flip_ = max(u_)
       drop u_
       gen byte nc_ = cond(flip_ > 0.5, 1 - near_colluded, near_colluded)
       gen byte tp_ = nc_ * post
       capture reghdfe `y' tp_, absorb(dpid pyid) cluster(distid)
       if _rc == 0 {
          if abs(_b[tp_]/_se[tp_]) >= `tobs' local ge = `ge' + 1
       }
       capture drop flip_ nc_ tp_
     }
  }
  di _n "==================== `y' : TIGHT, RANDOMIZATION INFERENCE ===================="
  di "  observed b = " %8.4f `bobs' "   |t| = " %6.3f `tobs'
  di "  RI p (|t|) = " %6.4f (`ge' + 1)/(`REPS' + 1)
}

di _n "==== matched_tight_inference DONE ===="
