* household_dose_size.do -- referee: is the dose gradient corruption or ROAD SIZE? Road-exposed sample only,
* control for nearby road SIZE (log total reference value; total road amount). If the cartel gradient collapses
* under the size control, it was road size. Lead spec = (A) cartel intensity holding non-cartel road AND size
* fixed. Caveat: cartel value coverage is partial (37 processes), so value-based controls use the valued subset.
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_placebo_panel.csv", clear varnames(1) bindquote(strict)
egen reg_year = group(reg_id year)
gen byte road_exposed = (proc_decay>0 | nc_proc_decay>0)
gen trv = cartelval_10km + nc_value_10km
gen lrv = log(1+trv)
gen lrv_o = lrv*post_cartel
gen total_decay = proc_decay + nc_proc_decay
qui summ total_decay if total_decay>0
gen ztrd = total_decay/r(sd)
gen ztrd_o = ztrd*post_cartel
gen cshare = proc_decay/total_decay if total_decay>0
replace cshare = 0 if missing(cshare)
gen cshare_o = cshare*post_cartel
gen vshare = cartelval_10km/trv if trv>0
replace vshare = 0 if missing(vshare)
gen vshare_o = vshare*post_cartel

foreach y in l_ing l_gas pov_rate {
  di _n "==================== `y' (road-exposed) ===================="
  qui reghdfe `y' cz_decay_o cz_decay_c ncz_o if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (A0) cartel intensity | non-cartel road, NO size : " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  qui reghdfe `y' cz_decay_o cz_decay_c ncz_o ztrd_o if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (A1) + total road amount control                 : " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  qui reghdfe `y' cz_decay_o cz_decay_c ncz_o lrv_o if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (A2) + log nearby road value control             : " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  qui reghdfe `y' cshare_o lrv_o if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (B)  decay-share + value control                 : " %7.4f _b[cshare_o] " [" %6.4f _se[cshare_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cshare_o]/_se[cshare_o]))
  qui reghdfe `y' vshare_o lrv_o if road_exposed, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (C)  value-weighted share + value control        : " %7.4f _b[vshare_o] " [" %6.4f _se[vshare_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[vshare_o]/_se[vshare_o]))
}
di _n "==== household_dose_size DONE ===="
