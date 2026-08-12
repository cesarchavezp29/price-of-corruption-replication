* matched_caliper_grid.do -- estimate the matched design across the monotone caliper ladder.
* Guards against a specification-search reading of the single tighter rule: the figure shows sign and
* magnitude across the whole loose-to-tight ladder, not two hand-picked points. The match SCORE is held
* identical across rungs, so only the admissible comparison set changes.

adopath ++ "c:/ado/plus"
clear all
set more off

tempname pf
tempfile res
postfile `pf' str4 tag str10 outcome double(b se_pair lo_pair hi_pair p_pair se_road p_road npair nroad nobs) ///
    using "`res'", replace

foreach tag in g0 g1 g2 g3 g4 g5 {
  import delimited "D:/Investigacion/LavaJato/data/processed/stata/stacked_matched_`tag'.csv", clear case(preserve)
  egen dpid   = group(dp)
  egen pyid   = group(py)
  egen pairid = group(pair)
  egen roadid = group(cmp_proc)
  qui sum pairid
  local npair = r(max)
  qui sum roadid
  local nroad = r(max)

  foreach y in l_gas l_ing pov_rate {
     qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
     local b   = _b[treat_post]
     local sep = _se[treat_post]
     local dfp = e(df_r)
     local pp  = 2*ttail(`dfp', abs(`b'/`sep'))
     local tc  = invttail(`dfp', 0.025)
     local lo  = `b' - `tc'*`sep'
     local hi  = `b' + `tc'*`sep'
     local N   = e(N)

     qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(roadid)
     local ser = _se[treat_post]
     local pr  = 2*ttail(e(df_r), abs(_b[treat_post]/`ser'))

     di "`tag' `y': b=" %8.4f `b' "  se_pair=" %6.4f `sep' "  p_pair=" %5.3f `pp' ///
        "  se_road=" %6.4f `ser' "  p_road=" %5.3f `pr' "  pairs=" `npair' "  roads=" `nroad'
     post `pf' ("`tag'") ("`y'") (`b') (`sep') (`lo') (`hi') (`pp') (`ser') (`pr') ///
               (`npair') (`nroad') (`N')
  }
}
postclose `pf'
use "`res'", clear
list, noobs sepby(tag)
export delimited using "D:/Investigacion/LavaJato/docs/caliper_grid_results.csv", replace
di _n "==== matched_caliper_grid DONE ===="
