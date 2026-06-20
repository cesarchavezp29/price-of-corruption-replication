* household_honestdid.do -- Rambachan-Roth (2023) honest-DiD breakdown value on the broad road/cartel exposure
* event study. After the Callaway-Sant'Anna event study, relax exact parallel trends under the relative-
* magnitudes restriction and find the breakdown Mbar: the multiple of the largest pre-period violation at which
* the post-treatment robust confidence interval first includes zero.
adopath ++ "c:/ado/plus"
capture ssc install honestdid, replace
capture ssc install coefplot, replace
capture ssc install ftools, replace
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_ma_panel_cartel.csv", clear varnames(1) bindquote(strict)
gen gvar = cartel_treat_year
replace gvar = 0 if gvar<=2004
foreach y in l_gas l_ing {
  di _n "==================== `y' : CS event study + honest-DiD breakdown ===================="
  qui csdid `y', ivar(ubi_id) time(year) gvar(gvar) notyet agg(event)
  capture noisily estat event, window(-4 4)
  capture noisily honestdid, pre(1/3) post(4/8) mvec(0.5(0.5)2) delta(rm)
  if _rc!=0 di "  (honestdid call failed, rc=" _rc ")"
}
di _n "==== household_honestdid DONE ===="
