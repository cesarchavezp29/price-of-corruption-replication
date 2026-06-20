* household_anexo2_whycs.do -- WHY do the CS cohort ATTs diverge so wildly (G2005 +0.41 vs G2011 -0.18)?
* Three tests: (1) cohort SIZE (how many districts anchor each estimate), (2) cohort GEOGRAPHY (are cohorts
* regional clusters), (3) DECISIVE: pre-treatment income SLOPE per cohort vs control -- if the big-positive
* cohorts were already diverging UP before treatment, the ATT is a parallel-trends violation (regional secular
* divergence over the 2004-19 commodity boom), not an effect.
adopath ++ "c:/ado/plus"
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel_v2.csv", clear varnames(1) bindquote(strict)
gen reg2 = floor(ubigeo/10000)
keep if (col_n10>0 | cmp_n10>0)
gen gvar = col_ty
replace gvar = 0 if gvar<=2004

di _n "==== (1) cohort SIZE: distinct districts per cohort ===="
preserve
  bysort ubigeo: keep if _n==1
  tab gvar
restore

di _n "==== (2) cohort GEOGRAPHY: distinct regions per cohort + modal region ===="
levelsof gvar if gvar>0, local(gs)
foreach g of local gs {
  qui levelsof reg2 if gvar==`g', local(rs)
  qui tab reg2 if gvar==`g'
  local nr : word count `rs'
  di "  G`g': regions = `rs'   (n regions=`nr')"
}
qui levelsof reg2 if gvar==0, local(cr)
di "  CONTROL (gvar=0) regions = `cr'"

di _n "==== (3) DECISIVE: PRE-treatment income slope per cohort (year<gvar) vs control ===="
* control pre-slope (use full window for controls)
qui reg l_ing year if gvar==0
di "  CONTROL pre-slope (b[year]) = " %7.4f _b[year] "   baseline mean l_ing = " %6.3f
qui summ l_ing if gvar==0
di "    control mean l_ing = " %6.3f r(mean)
foreach g of local gs {
  qui count if gvar==`g' & year<`g'
  if r(N) > 20 {
    qui reg l_ing year if gvar==`g' & year<`g'
    local sl = _b[year]
    qui summ l_ing if gvar==`g' & year<`g'
    di "  G`g' (pre n=" r(N) "): PRE income slope = " %7.4f `sl' "   pre mean l_ing = " %6.3f r(mean)
  }
  else di "  G`g': pre n<=20 (too few pre obs to slope) -- estimate rests on almost no pre-period"
}
di _n "==== household_anexo2_whycs DONE ===="
