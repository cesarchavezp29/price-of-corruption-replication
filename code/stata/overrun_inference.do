* overrun_inference.do -- referee §3: small-sample inference battery on the bribe-overrun association.
* N=25 Odebrecht-Peru projects (Campos et al.). Treatment = documented bribe (soborno_legal).
* Outcome = cost overrun % of initial investment (sobrecosto_pct).
* Referee demands: RI over bribe labels, HC2/HC3, wild bootstrap, leave-one-project-out,
* leave-one-megaproject-out, medians/ranks/quantiles, alternative treatments, unknown-as-separate.
* NB: this is DESCRIPTIVE. The point is honest small-sample inference, not a causal elasticity.
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\lavajato\odebrecht_campos_peru.csv", clear varnames(1) bindquote(strict)

destring inv_ini_usd_m costo_fin_usd_m sobrecosto_pct soborno_usd_m soborno_legal ///
    soborno_legal_o_media manip_licitacion n_reneg, replace force
gen lnI0 = ln(inv_ini_usd_m)
encode sector, gen(sec)
gen bribe = soborno_legal
* bribe amount / ratio (treat missing amount among bribed as 0 only where bribe==0)
replace soborno_usd_m = 0 if missing(soborno_usd_m) & bribe==0
gen bribe_ratio = soborno_usd_m/inv_ini_usd_m
gen anyimplic = en_roster=="True"

di _n "==================== N and means ===================="
count
tabstat sobrecosto_pct, by(bribe) stat(n mean p50 sd min max)

di _n "==================== (1) BASELINE OLS: bivariate + controls, HC2/HC3 ===================="
regress sobrecosto_pct bribe, vce(hc2)
estimates store m_biv_hc2
regress sobrecosto_pct bribe, vce(hc3)
regress sobrecosto_pct bribe i.sec lnI0 anio, vce(hc2)
estimates store m_ctrl_hc2
regress sobrecosto_pct bribe i.sec lnI0 anio, vce(hc3)

di _n "==================== (2) RANDOMIZATION INFERENCE over the bribe label ===================="
* permute the 10 bribe labels among the 25 projects; p = share |perm b| >= |obs b|
capture noisily ritest bribe _b[bribe], reps(20000) nodots seed(20260617): regress sobrecosto_pct bribe
capture noisily ritest bribe _b[bribe], reps(20000) nodots seed(20260617): regress sobrecosto_pct bribe i.sec lnI0 anio

di _n "==================== (3) WILD BOOTSTRAP (no clusters, Webb weights) ===================="
regress sobrecosto_pct bribe
capture noisily boottest bribe, weighttype(webb) reps(9999) nograph
regress sobrecosto_pct bribe i.sec lnI0 anio
capture noisily boottest bribe, weighttype(webb) reps(9999) nograph

di _n "==================== (4) LEAVE-ONE-PROJECT-OUT ===================="
qui regress sobrecosto_pct bribe
local full = _b[bribe]
di "full-sample beta = " %6.2f `full'
gen loo_b = .
forvalues i = 1/`=_N' {
    qui regress sobrecosto_pct bribe if _n!=`i'
    qui replace loo_b = _b[bribe] in `i'
}
tabstat loo_b, stat(n mean min max) format(%6.2f)
list proyecto bribe loo_b if abs(loo_b-`full')>8, clean noobs

di _n "==================== (5) LEAVE-ONE-MEGAPROJECT-OUT (group by roster) ===================="
* drop each named megaproject in turn (roster_proyecto groups tramos of the same corridor)
levelsof roster_proyecto if roster_proyecto!="", local(megas)
foreach g of local megas {
    qui regress sobrecosto_pct bribe if roster_proyecto!="`g'"
    di "drop {`g'}: beta = " %6.2f _b[bribe] "  (n=" e(N) ")"
}

di _n "==================== (6) MEDIANS / RANKS / QUANTILES ===================="
ranksum sobrecosto_pct, by(bribe)
capture noisily qreg sobrecosto_pct bribe, quantile(0.5)

di _n "==================== (7) ALTERNATIVE TREATMENTS ===================="
di "-- documented-bribe amount (US\$m):"
regress sobrecosto_pct soborno_usd_m, vce(hc3)
di "-- bribe / project-cost ratio:"
regress sobrecosto_pct bribe_ratio, vce(hc3)
di "-- aggravated collusion (manip_licitacion):"
regress sobrecosto_pct manip_licitacion, vce(hc3)
di "-- any judicial implication (en_roster):"
regress sobrecosto_pct anyimplic, vce(hc3)
di "-- broad: legal-or-media documented bribe:"
regress sobrecosto_pct soborno_legal_o_media, vce(hc3)

di _n "==================== (8) UNKNOWN CODED SEPARATELY ===================="
* 'no documented bribe' is not 'clean'. Code three buckets: confirmed bribe (legal),
* implicated-but-no-project-payment (legal_o_media but not legal), and no documented evidence.
gen status3 = 0
replace status3 = 2 if soborno_legal==1
replace status3 = 1 if soborno_legal==0 & soborno_legal_o_media==1
label define st3 0 "no documented evidence" 1 "implicated, no project payment" 2 "confirmed bribe"
label values status3 st3
tabstat sobrecosto_pct, by(status3) stat(n mean p50)
regress sobrecosto_pct ib0.status3, vce(hc3)

di _n "==== overrun_inference DONE ===="
