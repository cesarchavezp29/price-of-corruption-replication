* reest_bidprice_firmcluster.do
* Table 6 columns (5) and (6) hold the winning firm fixed, so tenders repeat within firms and a
* heteroskedasticity-robust standard error treats them as independent. Only 14 firms carry both colluded and
* competitive tenders, so this is a small-cluster problem of the same kind the household side already handles.
*
* Reported here: standard errors clustered on the winning firm, a Webb-weight wild cluster bootstrap over the
* same firms, and two-way firm-and-year clustering where it is estimable.

adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260811
global DOC "D:/Investigacion/LavaJato/docs"

capture which boottest
if _rc {
    di as error "boottest not installed"
    exit 111
}

import delimited "$DOC/bid_price_panel.csv", clear case(preserve) encoding(UTF-8)
destring bid_ratio colluded lvr year n_post, replace force
drop if missing(bid_ratio, colluded)

egen fid  = group(winner)
egen yid  = group(year)
egen zid  = group(zone)
egen wid  = group(wtype)

* restrict to firms seen more than once, as Table 6 columns (5) and (6) do
bysort fid: gen byte _n1 = (_n==1)
bysort fid: egen _cnt = count(bid_ratio)
preserve
keep if _cnt > 1
qui sum fid
di _n "#### winner-firm FE sample ####"
qui levelsof fid, local(FF)
local NF : word count `FF'
qui count
di "  tenders = " r(N) ", firms seen more than once = `NF'"
bysort fid: egen _anyc = max(colluded)
bysort fid: egen _anyk = min(colluded)
qui count if _n1 & _anyc==1 & _anyk==0
di "  firms with both colluded and competitive tenders = " r(N)

foreach spec in 5 6 {
   if `spec'==5 {
      local desc "winner-firm FE"
      qui areg bid_ratio colluded, absorb(fid) vce(robust)
      local bR = _b[colluded]
      local sR = _se[colluded]
      qui areg bid_ratio colluded, absorb(fid) cluster(fid)
   }
   else {
      local desc "winner-firm + year FE"
      qui areg bid_ratio colluded i.yid, absorb(fid) vce(robust)
      local bR = _b[colluded]
      local sR = _se[colluded]
      qui areg bid_ratio colluded i.yid, absorb(fid) cluster(fid)
   }
   local bC = _b[colluded]
   local sC = _se[colluded]
   local pC = 2*ttail(e(df_r), abs(`bC'/`sC'))

   local pW = .
   capture qui boottest colluded, cluster(fid) weight(webb) reps(9999) nograph
   if _rc==0 local pW = r(p)

   di _n "  (`spec') `desc'"
   di "      b = " %7.4f `bC'
   di "      robust SE            " %6.4f `sR' "   p = " %5.3f 2*normal(-abs(`bR'/`sR'))
   di "      clustered on firm    " %6.4f `sC' "   p = " %5.3f `pC'
   di "      wild bootstrap firm               p = " %5.3f `pW'

   * two-way firm and year
   capture qui reghdfe bid_ratio colluded, absorb(fid yid) cluster(fid yid)
   if _rc==0 {
      di "      two-way firm and year " %6.4f _se[colluded] "   p = " ///
         %5.3f 2*ttail(e(df_r), abs(_b[colluded]/_se[colluded])) "   b = " %7.4f _b[colluded]
   }
   else di "      two-way firm and year : not estimable"
}
restore
di _n "==== reest_bidprice_firmcluster DONE ===="
