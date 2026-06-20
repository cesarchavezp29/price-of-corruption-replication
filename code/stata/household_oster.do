* household_oster.do -- Oster (2019) delta for the colluded coefficient, FE version: residualize outcome and
* regressors on district + department-by-year fixed effects, then apply Oster on the within-transformed data so
* the R-squared movement reflects the observed controls (competitive exposure + road size), not the mechanical
* FE variance. Reports the delta that selection on unobservables would need, relative to these observables, to
* drive the colluded coefficient to zero (Rmax = 1.3 x Rtilde, capped at 1).
adopath ++ "c:/ado/plus"
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel_v2.csv", clear varnames(1) bindquote(strict)
gen dept2 = floor(ubigeo/10000)
egen dept_year = group(dept2 year)
keep if (col_n10>0 | cmp_n10>0)
foreach v in col_o cmp_o vr_o l_ing l_gas pov_rate {
  qui reghdfe `v', absorb(ubi_id dept_year) resid
  qui predict r_`v', resid
}
foreach y in l_ing l_gas pov_rate {
  qui reg r_`y' r_col_o
  local bdot = _b[r_col_o]
  qui reg r_`y' r_col_o r_cmp_o r_vr_o
  local r2c = e(r2)
  local rmax = min(1, 1.3*`r2c')
  capture noisily psacalc delta r_col_o, rmax(`rmax')
  if _rc==0 di "  `y' : beta(uncontrolled within) " %7.4f `bdot' "  beta(controlled) " %7.4f _b[r_col_o] "  Rtilde " %5.3f `r2c' "  Oster delta(beta->0) " %6.2f r(delta)
}
di _n "==== household_oster DONE ===="
