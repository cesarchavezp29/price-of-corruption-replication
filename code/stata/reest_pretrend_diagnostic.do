* reest_pretrend_diagnostic.do
* What produces the pre-period rejection? Decompose the leads k = -4, -3, -2 individually instead of
* reading the joint test, on the baseline matched panel.
*
*   (1) each lead on its own, full sample, so a smooth slope can be told from one odd year
*   (2) leave-one-comparison-road-out for every lead, eight refits per lead
*   (3) each pair's own contribution to each lead, to see whether a handful of packages carry it
*   (4) the calendar years the bad leads fall in, to see whether they cluster in one macro period

adopath ++ "c:/ado/plus"
clear all
set more off
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

tempname pf
tempfile res
postfile `pf' str10 outcome int k str12 spec double(b se p) str24 dropped using "`res'", replace

import delimited "$STA/stacked_matched_g0.csv", clear case(preserve)
egen dpid = group(dp)
egen pyid = group(py)
egen pairid = group(pair)
egen roadid = group(cmp_proc)
qui sum roadid
local NR = r(max)
qui sum pairid
local NP = r(max)
di _n "#### baseline matched panel: `NP' pairs, `NR' comparison roads ####"

foreach k in -4 -3 -2 0 1 2 3 4 {
   if `k' < 0 local nm evm`=abs(`k')'
   else       local nm evp`k'
   qui gen `nm' = (evt==`k') * near_colluded
}
local ES evm4 evm3 evm2 evp0 evp1 evp2 evp3 evp4

* ---------- (1) full-sample leads ----------
di _n "---- leads on the full sample ----"
foreach y in l_ing l_gas pov_rate {
   qui reghdfe `y' `ES', absorb(dpid pyid) cluster(pairid)
   di "  " %-9s "`y'" ":  k=-4 " %7.4f _b[evm4] " (p " %5.3f 2*ttail(e(df_r),abs(_b[evm4]/_se[evm4])) ")" ///
      "   k=-3 " %7.4f _b[evm3] " (p " %5.3f 2*ttail(e(df_r),abs(_b[evm3]/_se[evm3])) ")" ///
      "   k=-2 " %7.4f _b[evm2] " (p " %5.3f 2*ttail(e(df_r),abs(_b[evm2]/_se[evm2])) ")"
   foreach v in evm4 evm3 evm2 {
      local kk = subinstr("`v'","evm","-",1)
      post `pf' ("`y'") (`kk') ("full") (_b[`v']) (_se[`v']) (2*ttail(e(df_r),abs(_b[`v']/_se[`v']))) ("none")
   }
}

* ---------- (2) leave-one-comparison-road-out ----------
di _n "---- leave-one-comparison-road-out, leads only ----"
qui levelsof cmp_proc, local(ROADS)
foreach y in l_ing l_gas pov_rate {
   di "  == `y' =="
   foreach r of local ROADS {
      qui count if cmp_proc == "`r'"
      local nobs = r(N)
      capture qui reghdfe `y' `ES' if cmp_proc != "`r'", absorb(dpid pyid) cluster(pairid)
      if _rc == 0 {
         di "    drop " %-20s "`r'" "  k=-4 " %7.4f _b[evm4] "  k=-3 " %7.4f _b[evm3] "  k=-2 " %7.4f _b[evm2] ///
            "   post(2..4) " %7.4f (_b[evp2]+_b[evp3]+_b[evp4])/3
         foreach v in evm4 evm3 evm2 {
            local kk = subinstr("`v'","evm","-",1)
            post `pf' ("`y'") (`kk') ("loo") (_b[`v']) (_se[`v']) (2*ttail(e(df_r),abs(_b[`v']/_se[`v']))) ("`r'")
         }
      }
   }
}

* ---------- (3) pair-level lead contributions ----------
di _n "---- pair-level raw lead gaps, colluded minus competitive within pair-year ----"
preserve
keep if inrange(evt, -4, -1)
collapse (mean) l_ing l_gas pov_rate, by(pairid cmp_proc evt near_colluded)
reshape wide l_ing l_gas pov_rate, i(pairid cmp_proc evt) j(near_colluded)
foreach y in l_ing l_gas pov_rate {
   gen g_`y' = `y'1 - `y'0
}
* express each lead relative to the pair's own k=-1 gap, which is the omitted category
foreach y in l_ing l_gas pov_rate {
   bysort pairid (evt): egen double base_`y' = max(cond(evt==-1, g_`y', .))
   gen d_`y' = g_`y' - base_`y'
}
di "  distribution of the within-pair lead gap by k, relative to k=-1"
foreach y in l_ing l_gas {
   di "   `y':"
   tabstat d_`y', by(evt) stats(n mean p50 sd min max) format(%8.3f)
}
di _n "  by comparison road, mean lead gap over k=-4..-2 (income)"
tabstat d_l_ing if evt < -1, by(cmp_proc) stats(n mean) format(%8.3f)
restore

* ---------- (4) calendar concentration of the leads ----------
di _n "---- calendar years occupied by the leads ----"
preserve
keep if inrange(evt, -4, -2)
contract year evt
qui reshape wide _freq, i(year) j(evt)
list, noobs
restore

postclose `pf'
use "`res'", clear
export delimited using "$DOC/reest_pretrend_diagnostic.csv", replace
di _n "==== reest_pretrend_diagnostic DONE ===="
