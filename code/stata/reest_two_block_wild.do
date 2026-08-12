* reest_two_block_wild.do
* Wild cluster bootstrap over the competitive comparison roads for the two post-treatment blocks, so the
* timing paragraph reports the same inference as the rest of the matched design.

adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260811
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

tempfile lab
import delimited "$STA/labor_mechanism_district_year.csv", clear case(preserve) varnames(1)
keep ubigeo year l_labinc_pc l_labinc_emp l_indinc
save "`lab'", replace

tempname pf
tempfile res
postfile `pf' str8 rule str14 outcome double(b_early p_early_w b_late p_late_w p_equal) using "`res'", replace

foreach tag in g4 g0 {
  if "`tag'"=="g4" local rule "tighter"
  else             local rule "baseline"

  import delimited "$STA/stacked_matched_`tag'.csv", clear case(preserve)
  merge m:1 ubigeo year using "`lab'", keep(master match) nogen
  egen dpid = group(dp)
  egen pyid = group(py)
  egen roadid = group(cmp_proc)
  qui gen byte early = inrange(evt,0,1) * near_colluded
  qui gen byte late  = inrange(evt,2,4) * near_colluded

  di _n(2) "=========== `rule' ==========="
  foreach y in l_ing l_gas pov_rate l_labinc_pc l_indinc {
     capture confirm variable `y'
     if _rc continue
     qui areg `y' early late i.pyid, absorb(dpid) cluster(roadid)
     local be = _b[early]
     local bl = _b[late]
     local pe = .
     local pl = .
     capture qui boottest early, cluster(roadid) weight(webb) reps(9999) nograph
     if _rc==0 local pe = r(p)
     capture qui boottest late, cluster(roadid) weight(webb) reps(9999) nograph
     if _rc==0 local pl = r(p)
     local peq = .
     capture qui boottest {(early=late)}, cluster(roadid) weight(webb) reps(9999) nograph
     if _rc==0 local peq = r(p)
     di "  " %-14s "`y'" "  early=" %8.4f `be' " (wild p " %5.3f `pe' ")   late=" %8.4f `bl' ///
        " (wild p " %5.3f `pl' ")   equality wild p=" %5.3f `peq'
     post `pf' ("`rule'") ("`y'") (`be') (`pe') (`bl') (`pl') (`peq')
  }
}
postclose `pf'
use "`res'", clear
export delimited using "$DOC/reest_two_block_wild.csv", replace
di _n "==== reest_two_block_wild DONE ===="
