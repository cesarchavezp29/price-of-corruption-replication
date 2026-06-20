* household_anexo2_within.do -- Carlos: "why not compare districts WITHIN province or department?"
* (1) OVERLAP: do provinces/departments contain BOTH colluded- and competitive-exposed districts (the only
*     place a true within-geography corruption contrast can exist)? (2) finer-FE contrast: department#year
*     (what reghdfe already did) vs PROVINCE#year (finer) -- does coludido survive absorbing province trends?
*     (3) the true contrast restricted to geographies that actually contain both arms.
adopath ++ "c:/ado/plus"
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel_v2.csv", clear varnames(1) bindquote(strict)
gen prov4 = floor(ubigeo/100)
gen dept2 = floor(ubigeo/10000)
egen dept_year = group(dept2 year)
egen prov_year = group(prov4 year)
keep if (col_n10>0 | cmp_n10>0)

di _n "==== (1) OVERLAP: geographies containing BOTH colluded and competitive exposure ===="
gen byte hcol = col_n10>0
gen byte hcmp = cmp_n10>0
preserve
  collapse (max) hcol hcmp, by(prov4)
  di "  PROVINCES:"
  tab hcol hcmp
restore
preserve
  collapse (max) hcol hcmp, by(dept2)
  di "  DEPARTMENTS:"
  tab hcol hcmp
  qui count if hcol==1 & hcmp==1
  di "  departments with BOTH arms: " r(N)
  list dept2 if hcol==1 & hcmp==1, noobs
restore

di _n "==== (2) finer-FE contrast: does coludido survive within-department then within-PROVINCE? ===="
foreach y in l_ing l_gas pov_rate {
  qui reghdfe `y' col_o cmp_o, absorb(ubi_id dept_year) cluster(prov4)
  di "  `y' [dept#yr] coludido " %7.4f _b[col_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[col_o]/_se[col_o])) ")  competitivo " %7.4f _b[cmp_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[cmp_o]/_se[cmp_o])) ")"
  qui reghdfe `y' col_o cmp_o, absorb(ubi_id prov_year) cluster(prov4)
  di "  `y' [prov#yr] coludido " %7.4f _b[col_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[col_o]/_se[col_o])) ")  competitivo " %7.4f _b[cmp_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[cmp_o]/_se[cmp_o])) ")  N=" e(N)
}

di _n "==== (3) TRUE within-geography corruption contrast: restrict to depts containing BOTH arms ===="
bysort dept2: egen dboth = max(hcol)
bysort dept2: egen dboth2 = max(hcmp)
keep if dboth==1 & dboth2==1
qui levelsof dept2, local(db)
di "  depts kept (both arms): `db'   | district-rows: " _N
foreach y in l_ing l_gas {
  qui reghdfe `y' col_o cmp_o, absorb(ubi_id dept_year) cluster(prov4)
  di "  `y' [both-arm depts, dept#yr] coludido " %7.4f _b[col_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[col_o]/_se[col_o])) ")  competitivo " %7.4f _b[cmp_o] " (p " %5.3f 2*ttail(e(df_r),abs(_b[cmp_o]/_se[cmp_o])) ")"
}
di _n "==== household_anexo2_within DONE ===="
