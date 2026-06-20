* export_robust_cartel.do -- cartel household event study by the SAME FOUR estimators as export_robust.do
* (TWFE | Callaway-Sant'Anna csdid | de Chaisemartin-D'Haultfoeuille did_multiplegt_dyn | Borusyak did_imputation),
* staggered-robust because the cartel onset (treat_year) is staggered 2002-2016 -- plain reghdfe TWFE is exactly
* the estimator the negative-weights critique targets. BINARY district treatment (exposed within 10km), onset =
* earliest nearby cartel process year. Window e=-4..4, ref e=-1, cluster province. Drop always-treated (<=2004).
* Output es_robust_cartel_<y>.csv for the same overlay-chart format as the paper.
clear all
set more off
tempname pf
foreach y in l_ing l_gas pov_rate {
  postfile `pf' str8 method evt double b se using "_rbc_`y'.dta", replace

  * ---------- TWFE (binary event-time dummies, never-treated comparison, base e=-1) ----------
  import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_ma_panel_cartel.csv", clear varnames(1) bindquote(strict)
  gen gvar = cartel_treat_year
  drop if gvar>0 & gvar<=2004
  gen evt = year - gvar
  replace evt = -4 if gvar>0 & evt < -4
  replace evt =  4 if gvar>0 & evt >  4
  foreach k in -4 -3 -2 0 1 2 3 4 {
    local nm = cond(`k'<0,"m"+string(-(`k')),"p"+string(`k'))
    gen g_`nm' = (gvar>0 & evt==`k')
  }
  qui reghdfe `y' g_m4 g_m3 g_m2 g_p0 g_p1 g_p2 g_p3 g_p4, absorb(ubi_id year) vce(cluster prov_id)
  foreach k in -4 -3 -2 0 1 2 3 4 {
    local nm = cond(`k'<0,"m"+string(-(`k')),"p"+string(`k'))
    post `pf' ("TWFE") (`k') (_b[g_`nm']) (_se[g_`nm'])
  }
  post `pf' ("TWFE") (-1) (0) (0)

  * ---------- Callaway-Sant'Anna (csdid), not-yet-treated controls ----------
  capture noisily csdid `y', ivar(ubi_id) time(year) gvar(gvar) cluster(prov_id) notyet
  if _rc==0 {
    qui estat event, window(-4 4)
    matrix R = r(table)
    local cn : colnames R
    forvalues j = 1/`=colsof(R)' {
      local nmj : word `j' of `cn'
      if substr("`nmj'",1,2)=="Tm" post `pf' ("CS") (-real(substr("`nmj'",3,.))) (R[1,`j']) (R[2,`j'])
      if substr("`nmj'",1,2)=="Tp" post `pf' ("CS") ( real(substr("`nmj'",3,.))) (R[1,`j']) (R[2,`j'])
    }
  }
  else di "  csdid FAILED rc=" _rc

  * ---------- de Chaisemartin-D'Haultfoeuille (binary switch-on) ----------
  gen D = (gvar>0 & year>=gvar)
  capture noisily did_multiplegt_dyn `y' ubi_id year D, effects(5) placebo(3) cluster(prov_id) graph_off
  if _rc==0 {
    forvalues l = 1/5 {
      post `pf' ("dCDH") (`l'-1) (e(Effect_`l')) (e(se_effect_`l'))
    }
    forvalues l = 1/3 {
      post `pf' ("dCDH") (-(`l'+1)) (e(Placebo_`l')) (e(se_placebo_`l'))
    }
  }
  else di "  did_multiplegt_dyn FAILED rc=" _rc
  drop D

  * ---------- Borusyak (did_imputation) ----------
  capture noisily did_imputation `y' ubi_id year gvar, horizons(0/4) pretrends(4) autosample
  if _rc==0 {
    forvalues h = 0/4 {
      capture post `pf' ("Borusyak") (`h') (_b[tau`h']) (_se[tau`h'])
    }
    forvalues k = 1/4 {
      capture post `pf' ("Borusyak") (-`k') (_b[pre`k']) (_se[pre`k'])
    }
  }
  else di "  did_imputation FAILED rc=" _rc

  postclose `pf'
  preserve
  use "_rbc_`y'.dta", clear
  export delimited using "es_robust_cartel_`y'.csv", replace
  list, clean noobs
  restore
}
di "==== export_robust_cartel DONE ===="
