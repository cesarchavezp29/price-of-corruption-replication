* reconcile_robust_cartel.do -- (A) reconcile OLD corridor exposure vs NEW Indecopi cartel exposure on the
* same sample/spec; (B) overlap classification; (C) distance/decay robustness; (D) ENAHO weights; (E) SE
* inference variants. Main reference: cz_decay income -0.0164 (p=.027), consumption -0.0166 (p=.003).
* Decision rule (Carlos): a variant goes to appendix if equal-or-worse than the main result.
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_ma_panel_cartel.csv", clear varnames(1) bindquote(strict)
egen reg_year = group(reg_id year)
* OLD corridor measure (paper's): z(dlnMA_cons) x corridor opening clock
gen post_open = (gvar_open>0 & year>=gvar_open)
gen constr_o  = (gvar_build>0 & year>=gvar_build & year<gvar_open)
qui summ dlnma_cons if dlnma_cons>0
gen zc   = dlnma_cons/r(sd)
gen zc_o = zc*post_open
gen zc_c = zc*constr_o

*========================= (A) RECONCILIATION (FE ubi+reg#year, cluster region) =========================
di _n "==================== (A) OLD corridor vs NEW Indecopi cartel, same sample/spec ===================="
foreach y in l_ing l_gas pov_rate {
  di _n "---- `y' ----"
  qui reghdfe `y' zc_o zc_c, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (1) OLD only       : " %7.4f _b[zc_o] " [" %6.4f _se[zc_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[zc_o]/_se[zc_o]))
  qui reghdfe `y' cz_decay_o cz_decay_c, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (2) NEW only       : " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  qui reghdfe `y' zc_o zc_c cz_decay_o cz_decay_c, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (3) BOTH: old      : " %7.4f _b[zc_o] " [" %6.4f _se[zc_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[zc_o]/_se[zc_o]))
  di "      BOTH: new      : " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  gen oldXnew = zc_o*cz_decay_o
  qui reghdfe `y' zc_o zc_c cz_decay_o cz_decay_c oldXnew, absorb(ubi_id reg_year) cluster(reg_id)
  di "  (4) old x new int  : " %7.4f _b[oldXnew] " [" %6.4f _se[oldXnew] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[oldXnew]/_se[oldXnew]))
  drop oldXnew
}

*========================= (B) OVERLAP CLASSIFICATION =========================
di _n "==================== (B) DISTRICT OVERLAP: corridor(old) x cartel(new) ===================="
gen byte corr_ex = exposed==1
gen byte cart_ex = cartel_exposed==1
gen ov = 0
replace ov = 1 if corr_ex==1 & cart_ex==0
replace ov = 2 if corr_ex==0 & cart_ex==1
replace ov = 3 if corr_ex==1 & cart_ex==1
label define ovl 0 "neither" 1 "corridor-only" 2 "cartel-only" 3 "both"
label values ov ovl
preserve
collapse (mean) l_ing l_gas pov_rate (first) cart_ex, by(ubigeo ov)
tab ov
restore
di "  (mean outcomes by overlap class)"
tabstat l_ing l_gas pov_rate, by(ov) stat(mean) format(%6.3f)
* NEW effect among CARTEL-ONLY districts (off the old corridors) vs both
di _n "  NEW effect restricted to cartel-ONLY districts (drop corridor districts):"
foreach y in l_ing l_gas {
  qui reghdfe `y' cz_decay_o cz_decay_c if exposed==0, absorb(ubi_id reg_year) cluster(reg_id)
  di "    `y' (cartel-only sample): " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
}

*========================= (C) DISTANCE / DECAY ROBUSTNESS =========================
di _n "==================== (C) DISTANCE/DECAY (NEW measure, region cluster) ===================="
foreach y in l_ing l_gas {
  di _n "---- `y' ----"
  foreach T in cz_decay5 cz_decay10 cz_decay20 cz_n5 cz_n10 cz_n20 {
    qui reghdfe `y' `T'_o `T'_c, absorb(ubi_id reg_year) cluster(reg_id)
    di "  `T' : " %7.4f _b[`T'_o] " [" %6.4f _se[`T'_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[`T'_o]/_se[`T'_o]))
  }
}

*========================= (D) ENAHO WEIGHTS =========================
di _n "==================== (D) WEIGHTS (cz_decay) ===================="
foreach y in l_ing l_gas {
  qui reghdfe `y' cz_decay_o cz_decay_c, absorb(ubi_id reg_year) cluster(reg_id)
  di "  `y' unweighted     : " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  qui reghdfe `y' cz_decay_o cz_decay_c [aw=n_hog], absorb(ubi_id reg_year) cluster(reg_id)
  di "  `y' wtd by n_hog   : " %7.4f _b[cz_decay_o] " [" %6.4f _se[cz_decay_o] "] p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
}

*========================= (E) INFERENCE / SE VARIANTS =========================
di _n "==================== (E) SE VARIANTS (cz_decay) ===================="
foreach y in l_ing l_gas {
  di _n "---- `y' ----"
  qui reghdfe `y' cz_decay_o cz_decay_c, absorb(ubi_id reg_year) cluster(reg_id)
  di "  cluster region     : b " %7.4f _b[cz_decay_o] "  se " %6.4f _se[cz_decay_o] "  p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  qui reghdfe `y' cz_decay_o cz_decay_c, absorb(ubi_id reg_year) cluster(prov_id)
  di "  cluster province   : se " %6.4f _se[cz_decay_o] "  p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
  qui reghdfe `y' cz_decay_o cz_decay_c, absorb(ubi_id reg_year) cluster(ubi_id year)
  di "  two-way distr&year : se " %6.4f _se[cz_decay_o] "  p=" %5.3f 2*ttail(e(df_r),abs(_b[cz_decay_o]/_se[cz_decay_o]))
}
di _n "==== reconcile_robust_cartel DONE ===="
