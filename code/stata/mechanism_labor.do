* mechanism_labor.do -- Where does the matched household income shortfall first appear?
* Same matched road-package design, same FE, same clustering ladder. Only the outcome changes, from the
* household aggregates to the labour-market components built from ENAHO module 500:
*   emp_rate      employed share of working-age population        (extensive margin)
*   hours         mean weekly hours among the employed            (intensive margin)
*   l_labinc_pc   log labour income per working-age adult          (extensive + intensive)
*   l_labinc_emp  log labour income among the employed             (price/productivity margin)
*   l_depinc      log dependent-employment labour income pc
*   l_indinc      log independent labour income pc
*   selfemp_sh    self-employed share of the employed             (composition)
* Run on the reported tighter match (g4) and on the baseline match (g0).

adopath ++ "c:/ado/plus"
clear all
set more off

tempfile lab
import delimited "D:/Investigacion/LavaJato/data/processed/stata/labor_mechanism_district_year.csv", ///
    clear case(preserve) varnames(1)
keep ubigeo year emp_rate hours l_labinc_pc l_labinc_emp l_depinc l_indinc selfemp_sh n_pers
save "`lab'", replace

foreach tag in g4 g0 {
  di _n "################ MATCH RULE `tag' ################"
  import delimited "D:/Investigacion/LavaJato/data/processed/stata/stacked_matched_`tag'.csv", clear case(preserve)
  merge m:1 ubigeo year using "`lab'", keep(master match) gen(_mlab)
  qui count if _mlab==3
  di "  merged district-year cells: " r(N) " of " _N

  egen dpid   = group(dp)
  egen pyid   = group(py)
  egen pairid = group(pair)
  egen roadid = group(cmp_proc)

  foreach y in emp_rate hours l_labinc_pc l_labinc_emp l_depinc l_indinc selfemp_sh {
     capture qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
     if _rc!=0 {
        di "  `y': FAILED rc=" _rc
        continue
     }
     local b   = _b[treat_post]
     local se  = _se[treat_post]
     local p   = 2*ttail(e(df_r), abs(`b'/`se'))
     local N   = e(N)
     qui sum `y' if e(sample)
     local m   = r(mean)
     capture qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(roadid)
     local pr = 2*ttail(e(df_r), abs(_b[treat_post]/_se[treat_post]))
     di "  " %-13s "`y'" " b=" %9.4f `b' "  se=" %7.4f `se' "  p_pair=" %5.3f `p' ///
        "  p_road=" %5.3f `pr' "  mean=" %8.3f `m' "  N=" `N'
  }
}

di _n "==== mechanism_labor DONE ===="
