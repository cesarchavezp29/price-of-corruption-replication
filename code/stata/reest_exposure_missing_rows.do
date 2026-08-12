* reest_exposure_missing_rows.do
* Table 3's note promises decay, band, count and value variants in the household robustness appendix, but
* the appendix table displays neither the count within ten kilometres nor the value-weighted measure.
* This runs exactly those two rows on the same specification, and reproduces the baseline as a check.
adopath ++ "c:/ado/plus"
clear all
set more off
global STA "D:/Investigacion/LavaJato/data/processed/stata"
import delimited "$STA/household_anexo2_panel.csv", clear case(preserve)
egen ubi = group(ubigeo)
egen ry  = group(reg_id year)
di _n "==== check: baseline decay 10km should reproduce -0.016 income, -0.017 consumption ===="
foreach y in l_ing l_gas {
  foreach T in cz_decay10 cz_n10 cz_val {
     capture qui reghdfe `y' `T'_o `T'_c, absorb(ubi ry) cluster(reg_id)
     if _rc==0 {
        di "  " %-9s "`y'" "  " %-11s "`T'" " : b=" %8.4f _b[`T'_o] "  se=" %6.4f _se[`T'_o] ///
           "  p=" %5.3f 2*ttail(e(df_r),abs(_b[`T'_o]/_se[`T'_o])) "  N=" e(N)
     }
     else di "  " %-9s "`y'" "  " %-11s "`T'" " : not estimable, rc=" _rc
  }
}
di _n "==== reest_exposure_missing_rows DONE ===="
