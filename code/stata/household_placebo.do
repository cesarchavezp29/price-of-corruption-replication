* household_placebo.do -- referee concern 1: is the cartel coefficient a corruption effect or a road effect?
* Horse race: cartel exposure vs NON-cartel MTC road exposure, same proximity construction, same spec.
* If non-cartel roads give the same negative, it is a roads-hurt-periphery result; if only cartel does, it is
* the corruption premium.
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_placebo_panel.csv", clear varnames(1) bindquote(strict)
egen reg_year = group(reg_id year)
foreach y in l_ing l_gas pov_rate {
  di _n "==================== `y' ===================="
  qui reghdfe `y' cz_decay_o cz_decay_c, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (1) cartel only       : " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  qui reghdfe `y' ncz_o, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (2) non-cartel roads  : " %7.4f _b[ncz_o] " [" %6.4f _se[ncz_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[ncz_o]/_se[ncz_o]))
  qui reghdfe `y' cz_decay_o cz_decay_c ncz_o, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (3) both: cartel      : " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  di "      both: non-cartel  : " %7.4f _b[ncz_o] " [" %6.4f _se[ncz_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[ncz_o]/_se[ncz_o]))
}
di _n "==== household_placebo DONE ===="
