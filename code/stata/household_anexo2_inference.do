* household_anexo2_inference.do -- the coludido-vs-competitivo contrast under PROPER inference:
* (a) cluster at PROVINCE (~195 clusters) not region (~25), (b) WILD-CLUSTER BOOTSTRAP (boottest) for the
* difference col_o = cmp_o at both province and region levels. Same continuous decay-exposure contrast as
* household_anexo2_contrast.do, just re-doing the standard errors the way few-cluster inference requires.
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel.csv", clear varnames(1) bindquote(strict)
gen prov4 = floor(ubigeo/100)
gen reg2  = floor(ubigeo/10000)
egen reg_year = group(reg2 year)
gen byte road_exposed = (col_n10>0 | cmp_n10>0)

foreach y in l_ing l_gas pov_rate {
  di _n "==================== `y' (road-exposed) ===================="
  * PROVINCE-clustered analytic
  qui reghdfe `y' col_o cmp_o if road_exposed, absorb(ubi_id reg_year) cluster(prov4)
  di "  PROVINCE-clustered: coludido " %7.4f _b[col_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[col_o]/_se[col_o])) ")  competitivo " %7.4f _b[cmp_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[cmp_o]/_se[cmp_o])) ")"
  qui test col_o = cmp_o
  di "     analytic test col=cmp p=" %5.3f r(p)
  capture noisily boottest col_o - cmp_o = 0, nograph reps(2999) cluster(prov4)
  if _rc==0 di "     WILD-BOOT (province) col=cmp p=" %5.3f r(p)
  capture noisily boottest col_o, nograph reps(2999) cluster(prov4)
  if _rc==0 di "     WILD-BOOT (province) coludido=0 p=" %5.3f r(p)
  * REGION-clustered with wild bootstrap (few clusters -> bootstrap essential)
  qui reghdfe `y' col_o cmp_o if road_exposed, absorb(ubi_id reg_year) cluster(reg2)
  capture noisily boottest col_o - cmp_o = 0, nograph reps(2999) cluster(reg2)
  if _rc==0 di "     WILD-BOOT (region)   col=cmp p=" %5.3f r(p)
  capture noisily boottest col_o, nograph reps(2999) cluster(reg2)
  if _rc==0 di "     WILD-BOOT (region)   coludido=0 p=" %5.3f r(p)
}
di _n "==== household_anexo2_inference DONE ===="
