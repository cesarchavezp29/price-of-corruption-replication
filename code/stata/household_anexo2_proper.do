* household_anexo2_proper.do -- the PROPER staggered-robust estimators on the BINARY coludido treatment
* (onset of a nearby coludido road tender), road-exposed sample so competitivo + not-yet-treated coludido
* districts are the controls. Callaway-Sant'Anna and de Chaisemartin-D'Haultfoeuille, with the DYNAMIC event
* study (pre-trends + post path), which is what reghdfe cannot deliver credibly under staggered adoption.
adopath ++ "c:/ado/plus"
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel_v2.csv", clear varnames(1) bindquote(strict)
gen reg2 = floor(ubigeo/10000)
keep if (col_n10>0 | cmp_n10>0)
gen gvar = col_ty
replace gvar = 0 if gvar<=2004
gen D = (gvar>0 & year>=gvar)

foreach y in l_ing l_gas {
  di _n "==================== `y' : proper estimators, binary coludido vs competitive/not-yet ===================="
  * Callaway-Sant'Anna: simple ATT + dynamic event study
  capture noisily csdid `y', ivar(ubi_id) time(year) gvar(gvar) cluster(reg2) notyet
  if _rc==0 {
    qui estat simple
    di "  CS simple ATT      : " %7.4f r(b)[1,1] " [" %6.4f sqrt(r(V)[1,1]) "]"
    capture noisily estat event, window(-4 4)
    if _rc==0 {
      matrix CE = r(b)
      di "  CS event (pre tm3/tm2 ; post t0/t2/t4):"
      capture di "    tm3 " %7.4f CE[1,colnumb(CE,"Tm3")] "  tm2 " %7.4f CE[1,colnumb(CE,"Tm2")] "  t0 " %7.4f CE[1,colnumb(CE,"Tp0")] "  t2 " %7.4f CE[1,colnumb(CE,"Tp2")] "  t4 " %7.4f CE[1,colnumb(CE,"Tp4")]
    }
  }
  * dCDH dynamic: post effects + placebo (pre-trend) tests
  capture noisily did_multiplegt_dyn `y' ubi_id year D, effects(4) placebo(3) cluster(reg2) graph_off
  if _rc==0 {
    di "  dCDH avg post      : " %7.4f e(Av_tot_effect) " [" %6.4f e(se_avg_total_effect) "]  | joint placebo p=" %5.3f e(p_jointplacebo)
  }
}
di _n "==== household_anexo2_proper DONE ===="
