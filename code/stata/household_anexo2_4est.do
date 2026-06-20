* household_anexo2_4est.do -- collusive-vs-competitive contrast with the PAPER's four estimators.
* Treatment = onset of a COLUDIDO road tender nearby (gvar=col_ty); CONTROL GROUP = competitive-road districts
* (road-exposed but never coludido). Restricting to road-exposed makes competitivo the comparison, so the ATT is
* coludido-vs-competitive-road -- the corruption-specific effect with road type and firm identity held fixed.
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel.csv", clear varnames(1) bindquote(strict)
egen reg_year = group(reg_id year)
keep if (col_n10>0 | cmp_n10>0)            // road-exposed only -> competitivo districts are the controls
gen gvar = col_ty
replace gvar = 0 if gvar<=2004             // drop pre-OCDS always-treated; 0 = never-coludido (competitivo) control
gen D = (gvar>0 & year>=gvar)

foreach y in l_ing l_gas {
  di _n "==================== `y' : coludido vs competitive-road, four estimators ===================="
  * TWFE static
  qui reghdfe `y' D i.reg_year, absorb(ubi_id) cluster(reg_id)
  di "  TWFE static          : " %7.4f _b[D] " [" %6.4f _se[D] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[D]/_se[D]))
  * Callaway-Sant'Anna (not-yet/never = competitive-road controls)
  capture noisily csdid `y', ivar(ubi_id) time(year) gvar(gvar) cluster(reg_id) notyet
  if _rc==0 {
    capture noisily estat simple
    if _rc==0 di "  Callaway-Sant'Anna   : " %7.4f r(b)[1,1] "  (ATT, simple aggregate)"
  }
  * de Chaisemartin-D'Haultfoeuille
  capture noisily did_multiplegt_dyn `y' ubi_id year D, effects(4) placebo(3) cluster(reg_id) graph_off
  if _rc==0 di "  dCDH avg effect      : " %7.4f e(Av_tot_effect) "  (se " %6.4f e(se_avg_total_effect) ")"
  * Borusyak
  capture noisily did_imputation `y' ubi_id year gvar, horizons(0/4) autosample
  if _rc==0 {
    capture di "  Borusyak (h0-4 avg)  : weighted tau reported in e(b)"
    matrix bb=e(b)
  }
}
di _n "==== household_anexo2_4est DONE ===="
