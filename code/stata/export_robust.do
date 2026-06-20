* export_robust.do -- for income, consumption, poverty (district panel, gvar_open onset), estimate the
* event study by FOUR methods and export (method, evt, b, se) to es_robust_<y>.csv for an overlay chart.
* Methods: TWFE | Callaway-Sant'Anna (csdid) | de Chaisemartin-D'Haultfoeuille (did_multiplegt_dyn) |
* Borusyak (did_imputation). Window e=-4..4, reference e=-1. Plus the census long-difference coef plot.
clear all
set more off
local GFX "D:\Investigacion\LavaJato\overleaf_paper\figures"
tempname pf

foreach y in l_ing l_gas pov_rate {
  postfile `pf' str8 method evt double b se using "_rb_`y'.dta", replace

  * ---------- TWFE event study (never-treated comparison, base e=-1) ----------
  import delimited "D:\Investigacion\LavaJato\data\processed\stata\enaho_welfare_dist_tramo.csv", clear varnames(1)
  drop if gvar_open>0 & gvar_open<=2004
  gen evt = year - gvar_open
  replace evt = -4 if gvar_open>0 & evt < -4
  replace evt =  4 if gvar_open>0 & evt >  4
  foreach k in -4 -3 -2 0 1 2 3 4 {
    local nm = cond(`k'<0,"m"+string(-(`k')),"p"+string(`k'))
    gen g_`nm' = (gvar_open>0 & evt==`k')
  }
  qui reghdfe `y' g_m4 g_m3 g_m2 g_p0 g_p1 g_p2 g_p3 g_p4, absorb(ubi_id year) vce(cluster prov_id)
  foreach k in -4 -3 -2 0 1 2 3 4 {
    local nm = cond(`k'<0,"m"+string(-(`k')),"p"+string(`k'))
    post `pf' ("TWFE") (`k') (_b[g_`nm']) (_se[g_`nm'])
  }
  post `pf' ("TWFE") (-1) (0) (0)

  * ---------- Callaway-Sant'Anna ----------
  qui csdid `y', ivar(ubi_id) time(year) gvar(gvar_open) cluster(prov_id) notyet
  qui estat event, window(-4 4)
  matrix R = r(table)
  local cn : colnames R
  forvalues j = 1/`=colsof(R)' {
    local nmj : word `j' of `cn'
    if substr("`nmj'",1,2)=="Tm" post `pf' ("CS") (-real(substr("`nmj'",3,.))) (R[1,`j']) (R[2,`j'])
    if substr("`nmj'",1,2)=="Tp" post `pf' ("CS") ( real(substr("`nmj'",3,.))) (R[1,`j']) (R[2,`j'])
  }

  * ---------- de Chaisemartin-D'Haultfoeuille ----------
  gen D = (gvar_open>0 & year>=gvar_open)
  qui did_multiplegt_dyn `y' ubi_id year D, effects(5) placebo(3) cluster(prov_id) graph_off
  forvalues l = 1/5 {
    post `pf' ("dCDH") (`l'-1) (e(Effect_`l')) (e(se_effect_`l'))
  }
  forvalues l = 1/3 {
    post `pf' ("dCDH") (-(`l'+1)) (e(Placebo_`l')) (e(se_placebo_`l'))
  }
  drop D

  * ---------- Borusyak (did_imputation) ----------
  qui did_imputation `y' ubi_id year gvar_open, horizons(0/4) pretrends(4) autosample
  forvalues h = 0/4 {
    capture post `pf' ("Borusyak") (`h') (_b[tau`h']) (_se[tau`h'])
  }
  forvalues k = 1/4 {
    capture post `pf' ("Borusyak") (-`k') (_b[pre`k']) (_se[pre`k'])
  }

  postclose `pf'
  preserve
  use "_rb_`y'.dta", clear
  export delimited using "`GFX'/es_robust_`y'.csv", replace
  restore
}

* ---------- Census long-difference coef plot data ----------
import delimited "D:\Investigacion\LavaJato\data\processed\stata\census_longdiff.csv", clear varnames(1)
postfile cpf str14 outcome double b se using "_census.dta", replace
foreach v in d_construccion d_educ_superior d_literate d_inmig {
  qui reghdfe `v' lkm, absorb(depto_id) vce(cluster depto_id)
  post cpf ("`v'") (_b[lkm]) (_se[lkm])
}
postclose cpf
use "_census.dta", clear
export delimited using "`GFX'/census_coefs.csv", replace
di "==== export_robust DONE ===="
