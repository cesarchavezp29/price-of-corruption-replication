* household_beta3_bounds.do -- referee items: (1) is the corridor x cartel interaction beta3 driven by Madre de
* Dios / the gold collapse? Drop MdD and re-report. (2) Honest bounds on the colluded coefficient: minimum
* detectable effect and an Oster (2019) delta for selection on unobservables.
adopath ++ "c:/ado/plus"
clear all
set more off

*===================== (1) beta3 = Madre de Dios? =====================
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_ma_panel_cartel.csv", clear varnames(1) bindquote(strict)
egen reg_year = group(reg_id year)
gen dept = floor(ubigeo/10000)
gen post_open = (gvar_open>0 & year>=gvar_open)
gen constr_o  = (gvar_build>0 & year>=gvar_build & year<gvar_open)
qui summ dlnma_cons if dlnma_cons>0
gen zc   = dlnma_cons/r(sd)
gen zc_o = zc*post_open
gen zc_c = zc*constr_o
di _n "==================== (1) corridor x cartel interaction beta3, full vs drop-MdD ===================="
foreach y in l_ing l_gas pov_rate {
  gen oldXnew = zc_o*cz_decay_o
  qui reghdfe `y' zc_o zc_c cz_decay_o cz_decay_c oldXnew, absorb(ubi_id reg_year) cluster(reg_id)
  di "  `y' FULL      beta3 " %7.4f _b[oldXnew] " [" %6.4f _se[oldXnew] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[oldXnew]/_se[oldXnew]))
  qui reghdfe `y' zc_o zc_c cz_decay_o cz_decay_c oldXnew if dept!=17, absorb(ubi_id reg_year) cluster(reg_id)
  di "  `y' drop MdD  beta3 " %7.4f _b[oldXnew] " [" %6.4f _se[oldXnew] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[oldXnew]/_se[oldXnew]))
  qui reghdfe `y' zc_o zc_c cz_decay_o cz_decay_c oldXnew if mdd!=1 & lima_metro!=1, absorb(ubi_id reg_year) cluster(reg_id)
  di "  `y' drop MdD+Lima beta3 " %7.4f _b[oldXnew] " [" %6.4f _se[oldXnew] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[oldXnew]/_se[oldXnew]))
  drop oldXnew
}

*===================== (2) honest bounds on the colluded coefficient =====================
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel_v2.csv", clear varnames(1) bindquote(strict)
gen prov4 = floor(ubigeo/100)
gen dept2 = floor(ubigeo/10000)
egen dept_year = group(dept2 year)
egen prov_year = group(prov4 year)
keep if (col_n10>0 | cmp_n10>0)
di _n "==================== (2) MDE + Oster delta on colluded exposure (department x year) ===================="
foreach y in l_ing l_gas pov_rate {
  qui reghdfe `y' col_o cmp_o, absorb(ubi_id dept_year) cluster(prov4)
  local mde = 2.80*_se[col_o]
  di "  `y' : colluded b " %7.4f _b[col_o] "  se " %6.4f _se[col_o] "  MDE(80%,5%) " %6.4f `mde'
  * Oster delta: controlled = + road-size + competitive as observables, FE always included
  capture noisily {
    reg `y' col_o cmp_o vr_o i.ubi_id i.dept_year, cluster(prov4)
    local r2c = e(r2)
    psacalc delta col_o, mcontrol(i.ubi_id i.dept_year) rmax(min(1, 1.3*`r2c'))
    di "    Oster delta (beta->0, Rmax=1.3 Rtilde): " %6.3f r(delta)
  }
}
di _n "==== household_beta3_bounds DONE ===="
