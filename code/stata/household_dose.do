* household_dose.do -- referee concern 1, fix #2: among ROAD-EXPOSED districts only, is more-cartelized
* intensity associated with worse outcomes than less-cartelized? Restricting to districts near any MTC road
* tender differences out the generic road effect. Three doses: (A) cartel intensity controlling for non-cartel
* road exposure, (B) cartel SHARE of road exposure, (C) cover-bid (conduct) density.
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_placebo_panel.csv", clear varnames(1) bindquote(strict)
egen reg_year = group(reg_id year)
gen byte road_exposed = (proc_decay>0 | nc_proc_decay>0)
* cartel share of total road exposure (raw decays), turned on at the cartel treatment
gen total_decay = proc_decay + nc_proc_decay
gen cshare = proc_decay/total_decay if total_decay>0
replace cshare = 0 if missing(cshare)
gen cshare_o = cshare*post_cartel
qui count if road_exposed
di "road-exposed district-rows: " r(N)

foreach y in l_ing l_gas pov_rate {
  di _n "==================== `y' (road-exposed sample only) ===================="
  qui reghdfe `y' cz_decay_o cz_decay_c ncz_o if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (A) cartel intensity | non-cartel road : " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  qui reghdfe `y' cshare_o if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (B) cartel SHARE of road exposure      : " %7.4f _b[cshare_o] " [" %6.4f _se[cshare_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cshare_o]/_se[cshare_o]))
  qui reghdfe `y' cz_cover_o cz_cover_c if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (C) cover-bid density (conduct)        : " %7.4f _b[cz_cover_o] " [" %6.4f _se[cz_cover_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_cover_o]/_se[cz_cover_o]))
}
di _n "==== household_dose DONE ===="
