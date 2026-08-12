* reest_net_area.do
* (1) NET spatial accounting over 0-40 km: is the loss next to the road paid for by the gain further out?
* (2) FAR rings 40-60, 60-80 and 40-80 km: does the positive outer effect return toward zero?
*
* NET: the unit is the whole local area around one road in one year, a household-weighted mean over every
* district within 40 km. Unit fixed effect is the pair-arm area, time effect is pair-by-year, which is the
* collapsed analogue of the district-level design. Clustering and the wild bootstrap stay on the comparison
* road, the level the paper reads.
*
* FAR: identical to the ring estimation, just further out.

adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260811
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

tempname pf
tempfile res
postfile `pf' str10 spec str12 outcome double(b se p_pair p_road p_wild npair nroad n) using "`res'", replace

* ============================ (1) NET 0-40 km ============================
import delimited "$STA/stacked_matched_net0040.csv", clear case(preserve)
egen dpid   = group(dp)
egen pyid   = group(py)
egen pairid = group(pair)
egen roadid = group(cmp_proc)
qui sum pairid
local NP = r(max)
qui sum roadid
local NR = r(max)
di _n(2) "=========== NET, household-weighted area within 0-40 km : `NP' pairs, `NR' roads ==========="

foreach y in l_ing l_gas pov_rate l_indinc {
   capture qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
   if _rc continue
   local b = _b[treat_post]
   local se = _se[treat_post]
   local pp = 2*ttail(e(df_r), abs(`b'/`se'))
   local N = e(N)
   qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(roadid)
   local pr = 2*ttail(e(df_r), abs(_b[treat_post]/_se[treat_post]))
   qui areg `y' treat_post i.pyid, absorb(dpid) cluster(roadid)
   local pw = .
   capture qui boottest treat_post, cluster(roadid) weight(webb) reps(9999) nograph
   if _rc==0 local pw = r(p)
   di "  " %-10s "`y'" "  b=" %8.4f `b' "  se=" %6.4f `se' ///
      "  p_pair=" %5.3f `pp' "  p_road=" %5.3f `pr' "  p_WILD=" %5.3f `pw' "  N=" %5.0f `N'
   post `pf' ("net0040") ("`y'") (`b') (`se') (`pp') (`pr') (`pw') (`NP') (`NR') (`N')
}

* ============================ (2) FAR rings ============================
foreach tag in r4060 r6080 r4080 {
   if "`tag'"=="r4060" local lab "40-60"
   if "`tag'"=="r6080" local lab "60-80"
   if "`tag'"=="r4080" local lab "40-80"

   import delimited "$STA/stacked_matched_`tag'.csv", clear case(preserve)
   egen dpid   = group(dp)
   egen pyid   = group(py)
   egen pairid = group(pair)
   egen roadid = group(cmp_proc)
   qui sum pairid
   local NP = r(max)
   qui sum roadid
   local NR = r(max)
   di _n(2) "=========== ring `lab' km : `NP' pairs, `NR' roads ==========="

   foreach y in l_ing l_gas pov_rate l_indinc {
      capture qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
      if _rc continue
      local b = _b[treat_post]
      local se = _se[treat_post]
      local pp = 2*ttail(e(df_r), abs(`b'/`se'))
      local N = e(N)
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
export delimited using "$DOC/matched_net_and_far.csv", replace
di _n "==== reest_net_area DONE ===="
