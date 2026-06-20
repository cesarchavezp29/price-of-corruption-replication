* household_ma.do -- DIAGNOSTIC re-estimation of the household result with the accessibility measure.
* NOT a first stage: dlnMA / dT are network-based accessibility-improvement measures, treated as alternative
* continuous exposure. KEY TEST: does "temporary construction jobs, no income/consumption dividend" survive
* when exposure = accessibility improvement rather than corridor kilometers? Corridor-specific timing,
* construction vs post-opening separated, corridor-level clustering, MdD/Lima exclusions, donut, LOO.
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_ma_panel.csv", clear varnames(1) bindquote(strict)
gen post_open = (gvar_open>0 & year>=gvar_open)
gen constr    = (gvar_build>0 & year>=gvar_build & year<gvar_open)
egen reg_year = group(reg_id year)
* standardize treatments to SD=1 among exposed-positive so coefficients are comparable in magnitude
foreach T in lkm dlnma_cons dlnma_mid dthr_provcap {
  qui summ `T' if `T'>0
  gen z_`T' = `T'/r(sd)
  gen `T'_o = z_`T'*post_open
  gen `T'_c = z_`T'*constr
}

di _n "==================== TABLE 1: POST-OPENING effect, 3 outcomes x 4 treatments ===================="
di "  (coef per 1 SD of treatment, corridor-clustered SE in [], p) ; FE district + region#year"
foreach y in l_ing l_gas pov_rate {
  di _n "---- outcome: `y' ----"
  foreach T in lkm dlnma_cons dlnma_mid dthr_provcap {
    qui reghdfe `y' `T'_o `T'_c, absorb(ubi_id reg_year) cluster(corr_id)
    di "  `T' : post-open " %7.4f _b[`T'_o] "  [" %6.4f _se[`T'_o] "]  p=" %5.3f ///
       2*ttail(e(df_r),abs(_b[`T'_o]/_se[`T'_o])) "   constr " %7.4f _b[`T'_c]
  }
}

di _n "==================== ROBUSTNESS: income & consumption, conservative dlnMA, post-opening ===================="
foreach y in l_ing l_gas {
  di _n "---- `y' (z_dlnma_cons, post-opening) ----"
  qui reghdfe `y' dlnma_cons_o dlnma_cons_c, absorb(ubi_id reg_year) cluster(corr_id)
  di "  baseline        : " %7.4f _b[dlnma_cons_o] "  [" %6.4f _se[dlnma_cons_o] "]"
  qui reghdfe `y' dlnma_cons_o dlnma_cons_c if mdd==0, absorb(ubi_id reg_year) cluster(corr_id)
  di "  excl Madre Dios : " %7.4f _b[dlnma_cons_o] "  [" %6.4f _se[dlnma_cons_o] "]"
  qui reghdfe `y' dlnma_cons_o dlnma_cons_c if lima_metro==0, absorb(ubi_id reg_year) cluster(corr_id)
  di "  excl Lima/metro : " %7.4f _b[dlnma_cons_o] "  [" %6.4f _se[dlnma_cons_o] "]"
  qui reghdfe `y' dlnma_cons_o dlnma_cons_c if adjacent==0, absorb(ubi_id reg_year) cluster(corr_id)
  di "  donut (drop adj): " %7.4f _b[dlnma_cons_o] "  [" %6.4f _se[dlnma_cons_o] "]"
  * leave-one-corridor-out range
  levelsof corr_id if exposed==1, local(cids)
  local lo = 99
  local hi = -99
  foreach c of local cids {
    qui reghdfe `y' dlnma_cons_o dlnma_cons_c if corr_id!=`c', absorb(ubi_id reg_year) cluster(corr_id)
    local b = _b[dlnma_cons_o]
    local lo = min(`lo',`b')
    local hi = max(`hi',`b')
  }
  di "  LOO-corridor range: [" %7.4f `lo' " , " %7.4f `hi' "]"
}

di _n "==================== EVENT STUDY: income on conservative dlnMA, rel. opening ===================="
gen k = year - gvar_open if gvar_open>0
gen byte exp_es = (gvar_open>0)
forvalues j=5(-1)2 {
  gen km`j' = (k==-`j')*z_dlnma_cons
}
forvalues j=0/5 {
  gen kp`j' = (k==`j')*z_dlnma_cons
}
gen kp6 = (k>=6)*z_dlnma_cons
gen kmf = (k<=-6)*z_dlnma_cons
reghdfe l_ing kmf km5 km4 km3 km2 kp0 kp1 kp2 kp3 kp4 kp5 kp6, absorb(ubi_id reg_year) cluster(corr_id)
* coefficients echoed above; pre-period (km*) flat, kp0 transient blip, kp1-6 ~0 = no durable income dividend

di _n "==================== CONSTRUCTION EMPLOYMENT: census long-difference w/ dlnMA ===================="
preserve
import delimited "D:\Investigacion\LavaJato\data\processed\stata\census_ld_ma.csv", clear varnames(1) bindquote(strict)
qui summ dlnma_cons if dlnma_cons>0
gen zdln = dlnma_cons/r(sd)
encode corridor, gen(cid)
reghdfe d_construccion zdln, absorb(depto_id) cluster(cid)
di "  d_construccion ~ z(dlnMA_cons): " %7.4f _b[zdln] "  [" %6.4f _se[zdln] "]  p=" %5.3f 2*ttail(e(df_r),abs(_b[zdln]/_se[zdln]))
restore

di _n "==== household_ma DONE ===="
