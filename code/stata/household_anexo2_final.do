* household_anexo2_final.do -- coludido-vs-competitivo contrast, decisive inference + size control.
* boottest cannot follow reghdfe with two absorbed FE sets, so we absorb district only and enter region#year
* as dummy regressors (one absorbed set). (1) province-clustered analytic + WILD-CLUSTER BOOTSTRAP at province
* and region for coludido and the col=cmp difference; (2) ROAD-SIZE control (VR-weighted total-road exposure):
* does coludido survive once the AMOUNT of nearby road money is held fixed -- the check that killed the dose.
adopath ++ "c:/ado/plus"
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel_v2.csv", clear varnames(1) bindquote(strict)
gen prov4 = floor(ubigeo/100)
gen reg2  = floor(ubigeo/10000)
egen reg_year = group(reg2 year)
keep if (col_n10>0 | cmp_n10>0)

foreach y in l_ing l_gas pov_rate {
  di _n "==================== `y' ===================="
  qui reghdfe `y' col_o cmp_o i.reg_year, absorb(ubi_id) cluster(prov4)
  di "  [prov]  coludido " %7.4f _b[col_o] " (an.p " %5.3f 2*ttail(e(df_r),abs(_b[col_o]/_se[col_o])) ")  competitivo " %7.4f _b[cmp_o] " (an.p " %5.3f 2*ttail(e(df_r),abs(_b[cmp_o]/_se[cmp_o])) ")"
  qui test col_o = cmp_o
  di "          analytic col=cmp p=" %5.3f r(p)
  qui boottest col_o, reps(2999) nograph
  di "          WILD(prov) coludido=0   p=" %5.3f r(p)
  qui boottest col_o=cmp_o, reps(2999) nograph
  di "          WILD(prov) col=cmp      p=" %5.3f r(p)
  qui reghdfe `y' col_o cmp_o i.reg_year, absorb(ubi_id) cluster(reg2)
  qui boottest col_o, reps(2999) nograph
  di "          WILD(reg)  coludido=0   p=" %5.3f r(p)
  qui boottest col_o=cmp_o, reps(2999) nograph
  di "          WILD(reg)  col=cmp      p=" %5.3f r(p)
  qui reghdfe `y' col_o cmp_o vr_o i.reg_year, absorb(ubi_id) cluster(prov4)
  di "  [+VRsize] coludido " %7.4f _b[col_o] " (an.p " %5.3f 2*ttail(e(df_r),abs(_b[col_o]/_se[col_o])) ")  competitivo " %7.4f _b[cmp_o] " (an.p " %5.3f 2*ttail(e(df_r),abs(_b[cmp_o]/_se[cmp_o])) ")  vr_size " %7.4f _b[vr_o]
  qui boottest col_o, reps(2999) nograph
  di "          WILD(prov) coludido=0 | size held  p=" %5.3f r(p)
}
di _n "==== household_anexo2_final DONE ===="
