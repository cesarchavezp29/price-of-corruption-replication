* mechanism_two_blocks.do -- the one formal timing contrast.
* Split the post period into the window while the works would still have been under way (k=0,1) and the
* window by which they should have been delivered (k=2,3,4), with the pre-period as the omitted baseline.
*   constr = near_colluded x 1{evt in 0,1}
*   mature = near_colluded x 1{evt in 2,3,4}
* If both are adverse and of similar size, the loss emerges during implementation and fails to reverse.
* If only mature is adverse, the loss appears only once the road should have been delivered.
* Reported for household income, consumption, poverty, labour income and independent earnings, on the
* reported tighter match (g4) and the baseline (g0), with pair and comparison-road clustering, plus a
* Wald test of equality between the two blocks.

adopath ++ "c:/ado/plus"
clear all
set more off

tempfile lab
import delimited "D:/Investigacion/LavaJato/data/processed/stata/labor_mechanism_district_year.csv", ///
    clear case(preserve) varnames(1)
keep ubigeo year l_labinc_pc l_labinc_emp l_indinc
save "`lab'", replace

tempname pf
tempfile res
postfile `pf' str4 tag str14 outcome double(b_con se_con p_con pr_con b_mat se_mat p_mat pr_mat p_equal nobs) ///
    using "`res'", replace

foreach tag in g4 g0 {
  di _n "################ TWO-BLOCK TIMING, MATCH `tag' ################"
  import delimited "D:/Investigacion/LavaJato/data/processed/stata/stacked_matched_`tag'.csv", clear case(preserve)
  merge m:1 ubigeo year using "`lab'", keep(master match) nogen

  egen dpid   = group(dp)
  egen pyid   = group(py)
  egen pairid = group(pair)
  egen roadid = group(cmp_proc)

  gen byte constr = near_colluded * inrange(evt, 0, 1)
  gen byte mature = near_colluded * inrange(evt, 2, 4)

  foreach y in l_ing l_gas pov_rate l_labinc_pc l_labinc_emp l_indinc {
     capture qui reghdfe `y' constr mature, absorb(dpid pyid) cluster(pairid)
     if _rc!=0 {
        di "  `y': FAILED rc=" _rc
        continue
     }
     local bc = _b[constr]
     local sc = _se[constr]
     local pc = 2*ttail(e(df_r), abs(`bc'/`sc'))
     local bm = _b[mature]
     local sm = _se[mature]
     local pm = 2*ttail(e(df_r), abs(`bm'/`sm'))
     local N  = e(N)
     qui test constr = mature
     local pe = r(p)

     capture qui reghdfe `y' constr mature, absorb(dpid pyid) cluster(roadid)
     local prc = 2*ttail(e(df_r), abs(_b[constr]/_se[constr]))
     local prm = 2*ttail(e(df_r), abs(_b[mature]/_se[mature]))

     di "  " %-13s "`y'" ///
        "  k01=" %8.4f `bc' " (" %5.3f `pc' "/" %5.3f `prc' ")" ///
        "   k24=" %8.4f `bm' " (" %5.3f `pm' "/" %5.3f `prm' ")" ///
        "   p_equal=" %5.3f `pe' "  N=" `N'

     post `pf' ("`tag'") ("`y'") (`bc') (`sc') (`pc') (`prc') (`bm') (`sm') (`pm') (`prm') (`pe') (`N')
  }
}

postclose `pf'
use "`res'", clear
format b_* se_* p_* pr_* %9.4f
list tag outcome b_con p_con pr_con b_mat p_mat pr_mat p_equal, noobs sepby(tag)
export delimited using "D:/Investigacion/LavaJato/docs/two_block_timing.csv", replace
di _n "==== mechanism_two_blocks DONE ===="
