* household_anexo2_contrast.do -- THE identification: collusive vs competitive road tenders run by the same
* cartel firms (Anexo 2 tipo_oferta). Among road-exposed districts, compare coludido exposure to competitivo
* exposure. If coludido is adverse and competitivo is not, a corruption-specific effect is identified; if they
* are the same, it is a road effect. Plus the col=cmp test and a coludido event study for pre-trends.
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel.csv", clear varnames(1) bindquote(strict)
egen reg_year = group(reg_id year)
gen byte road_exposed = (col_n10>0 | cmp_n10>0)
qui count if road_exposed
di "road-exposed district-rows: " r(N)

foreach y in l_ing l_gas pov_rate {
  di _n "==================== `y' (road-exposed sample) ===================="
  qui reghdfe `y' col_o if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  coludido only        : " %7.4f _b[col_o] " [" %6.4f _se[col_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[col_o]/_se[col_o]))
  qui reghdfe `y' cmp_o if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  competitivo only     : " %7.4f _b[cmp_o] " [" %6.4f _se[cmp_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cmp_o]/_se[cmp_o]))
  qui reghdfe `y' col_o cmp_o if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  BOTH: coludido       : " %7.4f _b[col_o] " [" %6.4f _se[col_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[col_o]/_se[col_o]))
  di "        competitivo    : " %7.4f _b[cmp_o] " [" %6.4f _se[cmp_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cmp_o]/_se[cmp_o]))
  qui test col_o = cmp_o
  di "  test coludido = competitivo: p=" %5.3f r(p)
}

* coludido event study (pre-trends), among road-exposed
di _n "==================== coludido event study (income, road-exposed) ===================="
gen k = year - col_ty if col_ty>0
forvalues j=4(-1)2 {
  gen km`j' = (k==-`j')*col_z
}
forvalues j=0/4 {
  gen kp`j' = (k==`j')*col_z
}
gen kmf=(k<=-5)*col_z
gen kpf=(k>=5)*col_z
qui reghdfe l_ing kmf km4 km3 km2 kp0 kp1 kp2 kp3 kp4 kpf if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
di "  PRE  m4 " %7.4f _b[km4] " m3 " %7.4f _b[km3] " m2 " %7.4f _b[km2] "  POST p0 " %7.4f _b[kp0] " p2 " %7.4f _b[kp2] " p4 " %7.4f _b[kp4]
test kmf km4 km3 km2
di _n "==== household_anexo2_contrast DONE ===="
