* fig_spatial_gradient_common.do
* The distance profile restricted to the twenty pairs that have both arms populated in every ring, so the
* shape cannot come from which pairs survive at which distance. Companion panel to fig_spatial_gradient.
adopath ++ "c:/ado/plus"
clear all
set more off
global DOC "D:/Investigacion/LavaJato/docs"
global OVL "C:/Users/User/Desktop/Overleaf_PriceOfCorruption/figures"

import delimited "$DOC/gradient_checks.csv", clear case(preserve)
keep if inlist(spec,"0-5","5-10","10-20","20-40","40-60","60-80")
gen mid = .
replace mid = 2.5 if spec=="0-5"
replace mid = 7.5 if spec=="5-10"
replace mid = 15  if spec=="10-20"
replace mid = 30  if spec=="20-40"
replace mid = 50  if spec=="40-60"
replace mid = 70  if spec=="60-80"
gen lo = b - 1.96*se
gen hi = b + 1.96*se
sort outcome mid

local NAVY "31 59 99"
local GREEN "63 125 78"

twoway ///
 (rarea hi lo mid if outcome=="l_ing", color("`NAVY'%12") lwidth(none)) ///
 (connected b mid if outcome=="l_ing", lcolor("`NAVY'") mcolor("`NAVY'") msymbol(S) msize(medlarge) lwidth(medthick)) ///
 (rarea hi lo mid if outcome=="l_indinc", color("`GREEN'%12") lwidth(none)) ///
 (connected b mid if outcome=="l_indinc", lcolor("`GREEN'") mcolor("`GREEN'") msymbol(T) msize(medlarge) lwidth(medthick)) ///
 , yline(0, lcolor(gs8) lpattern(dash) lwidth(thin)) ///
   xlabel(2.5 "0-5" 7.5 "5-10" 15 "10-20" 30 "20-40" 50 "40-60" 70 "60-80", labsize(medsmall)) ///
   ylabel(-0.4(0.1)0.3, angle(0) labsize(medsmall) format(%4.1f) grid glcolor(gs14)) ///
   xtitle("Distance ring from the road route (km)", size(medium) margin(t=2)) ///
   ytitle("Colluded minus matched competitive", size(medium)) ///
   legend(order(2 "Household income" 4 "Independent earnings") rows(1) position(6) ring(1) ///
          region(lstyle(none)) size(medsmall)) ///
   graphregion(color(white)) plotregion(lstyle(none)) ysize(3.4) xsize(6.0)
graph export "$OVL/fig_spatial_gradient_common.pdf", replace
di "wrote fig_spatial_gradient_common.pdf"
