* household_anexo2_within2.do -- the TIGHTEST valid version of Carlos's within-geography idea: restrict to the
* 8 PROVINCES that contain BOTH colluded and competitive exposure, then absorb PROVINCE#YEAR so identification
* is colluded-vs-competitive WITHIN the same province-year (geography + regional trend fully held fixed) + the
* VR road-size control + col=cmp test + wild bootstrap. If coludido stays adverse and differs from competitivo
* HERE, it is corruption not geography. If it dies, the dept#year result was road placement.
adopath ++ "c:/ado/plus"
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel_v2.csv", clear varnames(1) bindquote(strict)
gen prov4 = floor(ubigeo/100)
gen dept2 = floor(ubigeo/10000)
keep if (col_n10>0 | cmp_n10>0)
gen byte hcol = col_n10>0
gen byte hcmp = cmp_n10>0
bysort prov4: egen pcol = max(hcol)
bysort prov4: egen pcmp = max(hcmp)
keep if pcol==1 & pcmp==1
egen prov_year = group(prov4 year)
qui levelsof prov4, local(pp)
di "  both-arm PROVINCES: `pp'   | district-rows: " _N
qui tab prov4
di "  n provinces: " r(r)

foreach y in l_ing l_gas pov_rate {
  di _n "==================== `y' : within-province-year contrast (both-arm provinces) ===================="
  qui reghdfe `y' col_o cmp_o, absorb(ubi_id prov_year) cluster(prov4)
  di "  coludido " %7.4f _b[col_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[col_o]/_se[col_o])) ")  competitivo " %7.4f _b[cmp_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[cmp_o]/_se[cmp_o])) ")"
  qui test col_o = cmp_o
  di "    col=cmp analytic p=" %5.3f r(p)
  capture noisily boottest col_o=cmp_o, reps(2999) nograph
  if _rc==0 di "    col=cmp WILD p=" %5.3f r(p)
  qui reghdfe `y' col_o cmp_o vr_o, absorb(ubi_id prov_year) cluster(prov4)
  di "  +VRsize: coludido " %7.4f _b[col_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[col_o]/_se[col_o])) ")  competitivo " %7.4f _b[cmp_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[cmp_o]/_se[cmp_o])) ")"
}
di _n "==== household_anexo2_within2 DONE ===="
