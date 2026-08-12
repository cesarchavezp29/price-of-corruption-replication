* reest_matched_rings.do
* Spatial dose-response for the matched road-package design, plus the outer-ring placebo.
*
* Same 43 baseline pairs, same tender dates, same -4..+4 window, same two-year post lag, same
* district-within-pair and pair-by-year fixed effects, same inference ladder. Only the distance band that
* defines a road's catchment moves: 0-5, 5-10, 10-20 and 20-40 km, exclusive rings.
*
* The 20-40 km ring is the placebo. Districts that far from either route cannot plausibly receive
* construction disruption or road service, so the reported effect should not be there.
*
* Inference: pair-clustered analytic, comparison-road analytic, and a Webb-weight wild cluster bootstrap
* over the comparison roads, which is the level the paper reads.

adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260811
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

tempname pf
tempfile res
postfile `pf' str6 ring str12 outcome double(b se p_pair p_road p_wild npair nroad n) using "`res'", replace

foreach tag in r0005 r0510 r1020 r2040 {

  if "`tag'"=="r0005" local lab "0-5"
  if "`tag'"=="r0510" local lab "5-10"
  if "`tag'"=="r1020" local lab "10-20"
  if "`tag'"=="r2040" local lab "20-40"

  import delimited "$STA/stacked_matched_`tag'.csv", clear case(preserve)
  egen dpid   = group(dp)
  egen pyid   = group(py)
  egen pairid = group(pair)
  egen roadid = group(cmp_proc)
  qui sum pairid
  local NP = r(max)
  qui sum roadid
  local NR = r(max)

  di _n(2) "=============== ring `lab' km : `NP' pairs, `NR' comparison roads ==============="

  foreach y in l_ing l_gas pov_rate l_indinc {
     capture confirm variable `y'
     if _rc continue
     qui count if !missing(`y')
     if r(N) < 200 {
        di "  " %-10s "`y'" " : too few observations (" r(N) ")"
        continue
     }

     capture qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
     if _rc {
        di "  " %-10s "`y'" " : not estimable"
        continue
     }
     local b  = _b[treat_post]
     local se = _se[treat_post]
     local pp = 2*ttail(e(df_r), abs(`b'/`se'))
     local N  = e(N)

     qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(roadid)
     local pr = 2*ttail(e(df_r), abs(_b[treat_post]/_se[treat_post]))

     qui areg `y' treat_post i.pyid, absorb(dpid) cluster(roadid)
     local pw = .
     capture qui boottest treat_post, cluster(roadid) weight(webb) reps(9999) nograph
     if _rc==0 local pw = r(p)

     di "  " %-10s "`y'" "  b=" %8.4f `b' "  se=" %6.4f `se' ///
        "  p_pair=" %5.3f `pp' "  p_road=" %5.3f `pr' "  p_WILD=" %5.3f `pw' "  N=" %5.0f `N'
     post `pf' ("`lab'") ("`y'") (`b') (`se') (`pp') (`pr') (`pw') (`NP') (`NR') (`N')
  }
}

postclose `pf'
use "`res'", clear
export delimited using "$DOC/matched_rings.csv", replace
di _n "==== reest_matched_rings DONE ===="
