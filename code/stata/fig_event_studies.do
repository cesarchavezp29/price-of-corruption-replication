* fig_event_studies.do -- all four event-study figures of the paper, drawn in Stata.
* Replaces the Python versions so that palette, legend placement and window are identical across figures.
* House palette: navy 1f3b63, cranberry a01441, green 3f7d4e, orange d68910, grey 8a8a8a.
* Legend sits BELOW the x-axis title, outside the plot region. No shaded post-period band.
* Window -4..+4 with the year before the tender as the omitted reference.

clear all
set more off
set scheme s2color
graph set window fontface "Times New Roman"

global STA "D:/Investigacion/LavaJato/code/stata"
global DOC "D:/Investigacion/LavaJato/docs"
global OVL "C:/Users/User/Desktop/Overleaf_PriceOfCorruption/figures"

local NAVY   navy
local CRAN   cranberry
local GREEN  dkgreen
local ORANGE orange
local GREY   gs9

* =====================================================================
* (1) Matched road-package event study            -> fig_stacked_eventstudy
* =====================================================================
import delimited "$DOC/stacked_event_study.csv", clear varnames(1) case(preserve)
keep if inrange(evt, -4, 4)
gen lo = coef - 1.96*se
gen hi = coef + 1.96*se
* small horizontal offsets so the three series do not sit on top of each other
gen x = evt
replace x = evt - 0.16 if outcome == "l_gas"
replace x = evt + 0.16 if outcome == "pov_rate"
sort outcome x

twoway ///
 (rcap hi lo x if outcome=="l_gas",     lcolor(`CRAN')  lwidth(medthin)) ///
 (connected coef x if outcome=="l_gas", lcolor(`CRAN')  mcolor(`CRAN')  msymbol(O) msize(medlarge)) ///
 (rcap hi lo x if outcome=="l_ing",     lcolor(`NAVY')  lwidth(medthin)) ///
 (connected coef x if outcome=="l_ing", lcolor(`NAVY')  mcolor(`NAVY')  msymbol(S) msize(medlarge)) ///
 (rcap hi lo x if outcome=="pov_rate",  lcolor(`GREEN') lwidth(medthin)) ///
 (connected coef x if outcome=="pov_rate", lcolor(`GREEN') mcolor(`GREEN') msymbol(T) msize(medlarge)) ///
 , yline(0, lcolor(`GREY') lpattern(dash) lwidth(thin)) ///
   xline(-0.5, lcolor(`GREY') lpattern(shortdash) lwidth(thin)) ///
   xlabel(-4(1)4, labsize(medsmall)) ylabel(, angle(0) labsize(medsmall) format(%4.2f)) ///
   xtitle("Years since the tender", size(medium) margin(t=2)) ///
   ytitle("Colluded minus matched competitive", size(medium)) ///
   legend(order(2 "Consumption" 4 "Income" 6 "Poverty rate") ///
          rows(1) position(6) ring(1) region(lstyle(none)) size(medsmall) symxsize(6)) ///
   graphregion(color(white)) plotregion(lstyle(none)) ysize(3.2) xsize(5.4)
graph export "$OVL/fig_stacked_eventstudy.pdf", replace

* =====================================================================
* (2)-(4) Four-estimator cartel event studies
*   premean centring  -> main figures      (fig_robust_cartel_*)
*   raw centring      -> appendix figures  (fig_robust_cartel_*_raw)
* =====================================================================
capture program drop esfour
program define esfour
    args csv stem ylab mode
    import delimited "$STA/`csv'", clear varnames(1) case(preserve)
    keep if inrange(evt, -4, 4)

    * re-centre each estimator on its own pre-period mean, as the paper does
    if "`mode'" == "premean" {
        bysort method: egen double _pre = mean(cond(evt < 0, b, .))
        replace b = b - _pre
    }
    replace b  = b*100
    replace se = se*100
    gen lo = b - 1.96*se
    gen hi = b + 1.96*se

    * offsets keep the four estimators legible at each event year
    gen x = evt
    replace x = evt - 0.18 if method == "TWFE"
    replace x = evt - 0.06 if method == "CS"
    replace x = evt + 0.06 if method == "dCDH"
    replace x = evt + 0.18 if method == "Borusyak"
    sort method x

    twoway ///
     (rcap hi lo x if method=="TWFE",     lcolor(navy) lwidth(vthin)) ///
     (connected b x if method=="TWFE",     lcolor(navy) mcolor(navy) msymbol(O) msize(vsmall)) ///
     (rcap hi lo x if method=="CS",       lcolor(cranberry) lwidth(vthin)) ///
     (connected b x if method=="CS",       lcolor(cranberry) mcolor(cranberry) msymbol(S) msize(vsmall)) ///
     (rcap hi lo x if method=="dCDH",     lcolor(dkgreen) lwidth(vthin)) ///
     (connected b x if method=="dCDH",     lcolor(dkgreen) mcolor(dkgreen) msymbol(T) msize(vsmall)) ///
     (rcap hi lo x if method=="Borusyak", lcolor(orange*0.9) lwidth(vthin)) ///
     (connected b x if method=="Borusyak", lcolor(orange*0.9) mcolor(orange*0.9) msymbol(D) msize(vsmall)) ///
     , yline(0, lcolor(gs9) lpattern(dash) lwidth(thin)) ///
       xline(-0.5, lcolor(gs9) lpattern(shortdash) lwidth(thin)) ///
       xlabel(-4(1)4, labsize(medsmall)) ylabel(, angle(0) labsize(medsmall)) ///
       xtitle("Years since first nearby cartel tender", size(medium) margin(t=2)) ///
       ytitle("`ylab'", size(medium)) ///
       legend(order(2 "TWFE" 4 "Callaway-Sant'Anna" 6 "de Chaisemartin-D'Haultfoeuille" 8 "Borusyak et al.") ///
              rows(2) position(6) ring(1) region(lstyle(none)) size(medsmall) symxsize(6)) ///
       graphregion(color(white)) plotregion(lstyle(none)) ysize(3.2) xsize(5.4)
    graph export "$OVL/`stem'.pdf", replace
end

esfour "es_robust_cartel_l_ing.csv"    "fig_robust_cartel_l_ing"      "Income (%)"     "premean"
esfour "es_robust_cartel_l_gas.csv"    "fig_robust_cartel_l_gas"      "Consumption (%)" "premean"
esfour "es_robust_cartel_pov_rate.csv" "fig_robust_cartel_pov_rate"   "Poverty (pp)"   "premean"
esfour "es_robust_cartel_l_ing.csv"    "fig_robust_cartel_l_ing_raw"  "Income (%)"     "raw"
esfour "es_robust_cartel_l_gas.csv"    "fig_robust_cartel_l_gas_raw"  "Consumption (%)" "raw"

di _n "==== fig_event_studies DONE ===="
