* overrun_threecat.do -- Three-category overrun regression (referee: comparator transparency).
* Replaces the ambiguous documented-bribe-vs-"no evidence" binary with two explicit dummies:
*   status3 = 0  no documented evidence      (omitted category)
*   status3 = 1  judicially implicated, no project-specific payment
*   status3 = 2  confirmed documented bribe
* Reported both without controls and with the two control sets that appear in the manuscript:
*   set A = transport indicator + log initial investment + year   (Table 5 column 2)
*   set B = full sector fixed effects + log initial investment + year (Table 6 conditional row)
* DESCRIPTIVE. N=25. Not a causal elasticity.

clear all
set more off

import delimited "D:/Investigacion/LavaJato/data/processed/lavajato/odebrecht_campos_peru.csv", ///
    clear case(preserve) varnames(1)

* ---------- category coding ----------
gen byte cl  = (soborno_legal == 1)
gen byte clm = (soborno_legal_o_media == 1)

gen byte status3 = 0
replace status3 = 1 if cl == 0 & clm == 1
replace status3 = 2 if cl == 1

label define st3 0 "No documented evidence" 1 "Judicially implicated" 2 "Documented bribe"
label values status3 st3

di _n "==================== CATEGORY COUNTS AND MEANS ===================="
tabulate status3
tabstat sobrecosto_pct, by(status3) stats(n mean median sd) format(%9.3f)

* pooled non-bribe reference (what the +36 pp headline actually compares against)
gen byte notbribe = (cl == 0)
di _n "---- pooled: documented bribe vs ALL not documented as bribed ----"
tabstat sobrecosto_pct, by(notbribe) stats(n mean median) format(%9.3f)

* ---------- controls ----------
gen byte transport = (sector == "Transport")
gen double ln_inv  = ln(inv_ini_usd_m)
encode sector, gen(sec_id)

* ---------- (1) two dummies, no controls ----------
di _n "==================== (1) TWO DUMMIES, NO CONTROLS ===================="
eststo t1: reg sobrecosto_pct ib0.status3, vce(robust)
lincom 2.status3 - 1.status3
estadd scalar d_bi = r(estimate)
estadd scalar p_bi = r(p)
reg sobrecosto_pct ib0.status3, vce(hc3)
di "HC3 p, documented bribe: " 2*ttail(e(df_r), abs(_b[2.status3]/_se[2.status3]))

* ---------- (2) two dummies + control set A (transport indicator) ----------
di _n "==================== (2) + TRANSPORT, LOG SIZE, YEAR ===================="
eststo t2: reg sobrecosto_pct ib0.status3 transport ln_inv anio, vce(robust)
lincom 2.status3 - 1.status3
estadd scalar d_bi = r(estimate)
estadd scalar p_bi = r(p)
reg sobrecosto_pct ib0.status3 transport ln_inv anio, vce(hc3)
di "HC3 p, documented bribe: " 2*ttail(e(df_r), abs(_b[2.status3]/_se[2.status3]))

* ---------- (3) two dummies + control set B (sector fixed effects) ----------
di _n "==================== (3) + SECTOR FE, LOG SIZE, YEAR ===================="
eststo t3: reg sobrecosto_pct ib0.status3 i.sec_id ln_inv anio, vce(robust)
lincom 2.status3 - 1.status3
estadd scalar d_bi = r(estimate)
estadd scalar p_bi = r(p)
reg sobrecosto_pct ib0.status3 i.sec_id ln_inv anio, vce(hc3)
di "HC3 p, documented bribe: " 2*ttail(e(df_r), abs(_b[2.status3]/_se[2.status3]))

* ---------- export ----------
esttab t1 t2 t3 using "D:/Investigacion/LavaJato/paper2/tables/t1b_overrun_threecat.tex", ///
    replace nofloat booktabs se b(1) se(1) star(* 0.10 ** 0.05 *** 0.01) ///
    keep(1.status3 2.status3 transport ln_inv anio) ///
    coeflabels(1.status3 "Judicially implicated" 2.status3 "Documented bribe" ///
               transport "Transport" ln_inv "log initial investment" anio "Year") ///
    stats(N r2 d_bi p_bi, fmt(0 3 1 3) ///
          labels("N projects" "R-squared" "Bribe minus implicated (pp)" "p, bribe = implicated")) ///
    nonote nomtitles nonumbers collabels(none) ///
    prehead("{" "\def\sym#1{\ifmmode^{#1}\else\(^{#1}\)\fi}" "\begin{tabular}{l*{3}{c}}" "\toprule" ///
            "                    &\shortstack{(1)\\ no controls} &\shortstack{(2)\\ +transport,\\ size, year} &\shortstack{(3)\\ +sector FE,\\ size, year} \\") ///
    postfoot("\bottomrule" "\end{tabular}" "}")

di _n "==================== DONE ===================="
