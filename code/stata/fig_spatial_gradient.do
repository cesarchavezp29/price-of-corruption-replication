* fig_spatial_gradient.do
* The spatial profile of the matched effect: negative against the route, positive 20-40 km out, back to zero
* by 60-80 km, and zero for the whole 0-40 km area taken together.
adopath ++ "c:/ado/plus"
clear all
set more off
global DOC "D:/Investigacion/LavaJato/docs"
global OVL "C:/Users/User/Desktop/Overleaf_PriceOfCorruption/figures"

import delimited "$DOC/matched_rings.csv", clear case(preserve)
tempfile a
save `a', replace
import delimited "$DOC/matched_net_and_far.csv", clear case(preserve)
rename spec ring
append using `a'

keep if inlist(ring,"0-5","5-10","10-20","20-40","40-60","60-80")
gen mid = .
replace mid = 2.5  if ring=="0-5"
replace mid = 7.5  if ring=="5-10"
replace mid = 15   if ring=="10-20"
replace mid = 30   if ring=="20-40"
replace mid = 50   if ring=="40-60"
replace mid = 70   if ring=="60-80"
gen lo = b - 1.96*se
gen hi = b + 1.96*se
sort outcome mid

local CRAN "230 45 90"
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
graph export "$OVL/fig_spatial_gradient.pdf", replace
di "wrote fig_spatial_gradient.pdf"
