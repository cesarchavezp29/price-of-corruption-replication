* fig_bid_price.do
* Procurement-side figures for the winning-bid result.
*
*   Panel (a) where winning bids sit inside the legal band. Peruvian procurement admitted offers between
*            90 and 110 per cent of the reference value. Colluded winners bunch at the ceiling, competitive
*            winners at the floor.
*   Panel (b) the same contrast within firm. Fourteen firms won both colluded and competitive tenders, and
*            these are the firms that identify the conditional estimate.
*
* Palette and layout follow the manuscript convention: named colours, legend below the x title, no title.

adopath ++ "c:/ado/plus"
clear all
set more off
global DOC "D:/Investigacion/LavaJato/docs"
global FIG "D:/Investigacion/LavaJato/paper2/figures"

import delimited "$DOC/bid_price_panel.csv", clear case(preserve) encoding(UTF-8)
destring bid_ratio colluded, replace force
drop if missing(bid_ratio, colluded)
gen pct = bid_ratio * 100

* ---------------- panel (a): distribution inside the legal band ----------------
twoway (histogram pct if colluded==1, width(2) start(86) percent color(cranberry%55) lcolor(none)) ///
       (histogram pct if colluded==0, width(2) start(86) percent color(navy%55) lcolor(none)),   ///
   xline(90 110, lpattern(dash) lcolor(gs7) lwidth(medthin))                                      ///
   xlabel(86(4)114, labsize(small)) ylabel(, angle(0) labsize(small) grid glcolor(gs14))          ///
   xtitle("Winning bid as a percentage of the reference value", size(small) margin(t=2))          ///
   ytitle("Share of tenders (%)", size(small))                                                    ///
   legend(order(1 "Colluded" 2 "Competitive") rows(1) position(6) ring(1) size(small) region(lstyle(none))) ///
   graphregion(color(white)) plotregion(color(white)) name(bidA, replace)
graph export "$FIG/fig_bid_band_dist.pdf", replace as(pdf)

* ---------------- panel (b): within-firm contrast ----------------
preserve
collapse (mean) pct (count) n=pct, by(winner colluded)
reshape wide pct n, i(winner) j(colluded)
keep if !missing(pct0) & !missing(pct1)
gen gap = pct1 - pct0
sort gap
gen id = _n
qui count
local NF = r(N)
di _n "firms winning both colluded and competitive tenders: `NF'"
qui sum gap
di "mean within-firm gap: " %5.2f r(mean) " pp"

twoway (rspike pct0 pct1 id, horizontal lcolor(gs10) lwidth(medthin))            ///
       (scatter id pct0, msymbol(O) msize(medium) mcolor(navy))                  ///
       (scatter id pct1, msymbol(O) msize(medium) mcolor(cranberry)),            ///
   xline(90 110, lpattern(dash) lcolor(gs7) lwidth(medthin))                     ///
   ylabel(none) yscale(off)                                                      ///
   xlabel(86(4)114, labsize(small)) xtitle("Winning bid as a percentage of the reference value", size(small) margin(t=2)) ///
   ytitle("")                                                                     ///
   legend(order(2 "Competitive tenders" 3 "Colluded tenders") rows(1) position(6) ring(1) size(small) region(lstyle(none))) ///
   graphregion(color(white)) plotregion(color(white)) name(bidB, replace)
graph export "$FIG/fig_bid_within_firm.pdf", replace as(pdf)
restore

di _n "==== fig_bid_price DONE ===="
