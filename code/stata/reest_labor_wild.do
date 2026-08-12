* reest_labor_wild.do
* Table 9 currently reports analytic p-values, clustered by pair and by comparison road. The comparison-road
* column rests on eight clusters at baseline and six under the tighter rule, which is exactly the regime where
* the main household estimates already use a wild cluster bootstrap. This applies the same inference to every
* labour outcome, so the claim that independent earnings is the robust margin is tested at the level the design
* can support and not one level up.
*
* Webb weights, 9999 replications, clustering on the competitive comparison road.
* areg with pair-by-year dummies and district-within-pair absorbed, because boottest cannot follow reghdfe
* with two absorbed fixed-effect sets. The areg coefficient is printed so it can be checked against Table 9.

adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260811
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

capture which boottest
if _rc {
    di as error "boottest not installed"
    exit 111
}

tempname pf
tempfile res
postfile `pf' str8 rule str14 outcome double(b se p_pair p_road p_wild ncl n) using "`res'", replace

tempfile lab
import delimited "$STA/labor_mechanism_district_year.csv", clear case(preserve) varnames(1)
keep ubigeo year emp_rate hours l_labinc_pc l_labinc_emp l_depinc l_indinc selfemp_sh
save "`lab'", replace

foreach tag in g4 g0 {

  if "`tag'"=="g4" local rule "tighter"
  else             local rule "baseline"

  import delimited "$STA/stacked_matched_`tag'.csv", clear case(preserve)
  merge m:1 ubigeo year using "`lab'", keep(master match) nogen

  egen dpid   = group(dp)
  egen pyid   = group(py)
  egen pairid = group(pair)
  egen roadid = group(cmp_proc)
  qui sum roadid
  local NR = r(max)

  di _n(2) "=========== `rule' rule, `NR' comparison roads ==========="

  foreach y in l_ing l_gas emp_rate hours selfemp_sh l_labinc_pc l_labinc_emp l_depinc l_indinc {
     capture confirm variable `y'
     if _rc continue

     qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
     local b  = _b[treat_post]
     local se = _se[treat_post]
     local pp = 2*ttail(e(df_r), abs(_b[treat_post]/_se[treat_post]))
     local N  = e(N)

     qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(roadid)
     local pr = 2*ttail(e(df_r), abs(_b[treat_post]/_se[treat_post]))

     qui areg `y' treat_post i.pyid, absorb(dpid) cluster(roadid)
     local pw = .
     capture qui boottest treat_post, cluster(roadid) weight(webb) reps(9999) nograph
     if _rc==0 local pw = r(p)

     di "  " %-14s "`y'" "  b=" %8.4f `b' "   p_pair=" %5.3f `pp' "   p_road=" %5.3f `pr' ///
        "   p_WILD=" %5.3f `pw' "   N=" %6.0f `N'
     post `pf' ("`rule'") ("`y'") (`b') (`se') (`pp') (`pr') (`pw') (`NR') (`N')
  }
}

postclose `pf'
use "`res'", clear
export delimited using "$DOC/reest_labor_wild.csv", replace
di _n "==== reest_labor_wild DONE ===="
