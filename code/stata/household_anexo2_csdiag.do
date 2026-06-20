* household_anexo2_csdiag.do -- WHY does CS give +0.158? Pull the disaggregated group-time ATT(g,t) and the
* cohort (group) aggregation with SEs. Diagnosis: if ATT(g,t) are incoherent / huge-SE / a couple of cohorts
* drive the aggregate -> the thin competitive control arm is broken (CS uninformative). If they are coherent
* but weighted differently than the dose -> a legitimate estimand difference (concentrated dose effect).
adopath ++ "c:/ado/plus"
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel_v2.csv", clear varnames(1) bindquote(strict)
gen reg2 = floor(ubigeo/10000)
keep if (col_n10>0 | cmp_n10>0)
gen gvar = col_ty
replace gvar = 0 if gvar<=2004

di _n "==== treated-cohort structure (distinct coludido onset years among road-exposed) ===="
tab gvar if gvar>0
di "n never-coludido (control) districts:"
qui levelsof ubigeo if gvar==0, local(ctrl)
di "  control district-years: " _N
qui count if gvar==0
di "  control rows: " r(N)

foreach y in l_ing l_gas {
  di _n "==================================================================="
  di "  `y' : CS group-time ATT(g,t) diagnosis"
  di "==================================================================="
  qui csdid `y', ivar(ubi_id) time(year) gvar(gvar) cluster(reg2) notyet
  di "  --- aggregate (simple) ---"
  estat simple
  di "  --- by COHORT (group) ATT + SE: are they coherent or all-over-the-place? ---"
  capture noisily estat group
  di "  --- raw ATT(g,t): coefficient table (look for huge SEs / a couple cells driving it) ---"
  matrix b = e(b)
  matrix V = e(V)
  local k = colsof(b)
  di "  n group-time cells: `k'"
  forvalues j = 1/`k' {
    local nm : word `j' of `: colnames b'
    local se = sqrt(V[`j',`j'])
    di "    " %-22s "`nm'" "  ATT " %8.4f b[1,`j'] "   SE " %8.4f `se'
  }
}
di _n "==== household_anexo2_csdiag DONE ===="
