* reest_gradient_checks.do
* (1) the distance profile on the pairs that appear in EVERY ring, so composition cannot drive its shape
* (2) the 0-40 km area aggregate built in LEVELS and then logged, under three weights
adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260811
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

tempname pf
tempfile res
postfile `pf' str10 spec str12 outcome double(b se p_pair p_wild npair nroad n) using "`res'", replace

di _n(2) "############ (1) PROFILE ON COMMON PAIRS ONLY ############"
foreach tag in r0005 r0510 r1020 r2040 r4060 r6080 {
  if "`tag'"=="r0005" local lab "0-5"
  if "`tag'"=="r0510" local lab "5-10"
  if "`tag'"=="r1020" local lab "10-20"
  if "`tag'"=="r2040" local lab "20-40"
  if "`tag'"=="r4060" local lab "40-60"
  if "`tag'"=="r6080" local lab "60-80"
  import delimited "$STA/stacked_matched_common_`tag'.csv", clear case(preserve)
  egen dpid=group(dp)
  egen pyid=group(py)
  egen pairid=group(pair)
  egen roadid=group(cmp_proc)
  qui sum pairid
  local NP=r(max)
  qui sum roadid
  local NR=r(max)
  di _n "--- ring `lab' km : `NP' pairs, `NR' roads ---"
  foreach y in l_ing l_indinc {
     capture qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
     if _rc continue
     local b=_b[treat_post]
     local se=_se[treat_post]
     local pp=2*ttail(e(df_r),abs(`b'/`se'))
     local N=e(N)
     qui areg `y' treat_post i.pyid, absorb(dpid) cluster(roadid)
     local pw=.
     capture qui boottest treat_post, cluster(roadid) weight(webb) reps(9999) nograph
     if _rc==0 local pw=r(p)
     di "  " %-10s "`y'" "  b=" %8.4f `b' "  p_pair=" %5.3f `pp' "  p_WILD=" %5.3f `pw' "  N=" %5.0f `N'
     post `pf' ("`lab'") ("`y'") (`b') (`se') (`pp') (`pw') (`NP') (`NR') (`N')
  }
}

di _n(2) "############ (2) AREA AGGREGATE IN LEVELS, 0-40 km ############"
import delimited "$STA/stacked_matched_netlev.csv", clear case(preserve)
egen dpid=group(dp)
egen pyid=group(py)
egen pairid=group(pair)
egen roadid=group(cmp_proc)
qui sum pairid
local NP=r(max)
qui sum roadid
local NR=r(max)
di "  `NP' pairs, `NR' comparison roads"
foreach y in l_ing_hog l_ing_per l_ing_pop l_gas_hog l_gas_per l_gas_pop pov_hog pov_per pov_pop {
   capture confirm variable `y'
   if _rc continue
   capture qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
   if _rc continue
   local b=_b[treat_post]
   local se=_se[treat_post]
   local pp=2*ttail(e(df_r),abs(`b'/`se'))
   local N=e(N)
   qui areg `y' treat_post i.pyid, absorb(dpid) cluster(roadid)
   local pw=.
   capture qui boottest treat_post, cluster(roadid) weight(webb) reps(9999) nograph
   if _rc==0 local pw=r(p)
   di "  " %-12s "`y'" "  b=" %8.4f `b' "  se=" %6.4f `se' "  p_pair=" %5.3f `pp' "  p_WILD=" %5.3f `pw'
   post `pf' ("netlev") ("`y'") (`b') (`se') (`pp') (`pw') (`NP') (`NR') (`N')
}
postclose `pf'
use "`res'", clear
export delimited using "$DOC/gradient_checks.csv", replace
di _n "==== reest_gradient_checks DONE ===="
