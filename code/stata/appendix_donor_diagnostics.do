* appendix_donor_diagnostics.do
* The four donor-scarcity diagnostics that belong next to the reported matched estimator.
*
*   (A) effective number of donors: pairs per comparison road, and the reuse distribution
*   (B) leave-one-comparison-road-out on the POST effect, eight refits
*   (C) matching without replacement, one pair per road
*   (D) pre-trend decomposition: each lead on its own, so a slope can be told from one odd lead
*
* Everything runs on the baseline matched panel, which is the object the paper reports.

adopath ++ "c:/ado/plus"
clear all
set more off
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

tempname pf
tempfile res
postfile `pf' str12 block str10 outcome str24 detail double(b se p n) using "`res'", replace

* ================= (A) and (B) on the baseline panel =================
import delimited "$STA/stacked_matched_g0.csv", clear case(preserve)
egen dpid = group(dp)
egen pyid = group(py)
egen pairid = group(pair)

di _n "==================== (A) EFFECTIVE DONORS ===================="
preserve
bysort pair: keep if _n==1
qui levelsof cmp_proc, local(RD)
di "  pairs: " _N
foreach r of local RD {
   qui count if cmp_proc=="`r'"
   di "    " %-22s "`r'" "  pairs anchored: " %2.0f r(N)
}
restore
qui levelsof cmp_proc, local(ROADS)
local NR : word count `ROADS'
di "  distinct comparison roads: `NR'"

di _n "==================== (B) LEAVE-ONE-COMPARISON-ROAD-OUT ===================="
foreach y in l_ing l_gas pov_rate {
   qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
   local b0 = _b[treat_post]
   di _n "  -- `y' -- full sample b = " %7.4f `b0'
   post `pf' ("LOO") ("`y'") ("full") (_b[treat_post]) (_se[treat_post]) ///
        (2*ttail(e(df_r),abs(_b[treat_post]/_se[treat_post]))) (e(N))
   foreach r of local ROADS {
      qui count if cmp_proc!="`r'"
      if r(N) > 100 {
         capture qui reghdfe `y' treat_post if cmp_proc!="`r'", absorb(dpid pyid) cluster(pairid)
         if _rc==0 {
            di "     drop " %-22s "`r'" "  b=" %8.4f _b[treat_post] "  p=" ///
               %5.3f 2*ttail(e(df_r),abs(_b[treat_post]/_se[treat_post])) "  N=" %5.0f e(N)
            post `pf' ("LOO") ("`y'") ("`r'") (_b[treat_post]) (_se[treat_post]) ///
                 (2*ttail(e(df_r),abs(_b[treat_post]/_se[treat_post]))) (e(N))
         }
      }
   }
}

* ================= (D) pre-trend decomposition =================
di _n "==================== (D) LEADS ONE AT A TIME ===================="
foreach k in -4 -3 -2 0 1 2 3 4 {
   if `k' < 0 local nm evm`=abs(`k')'
   else       local nm evp`k'
   qui gen `nm' = (evt==`k') * near_colluded
}
foreach y in l_ing l_gas pov_rate {
   qui reghdfe `y' evm4 evm3 evm2 evp0 evp1 evp2 evp3 evp4, absorb(dpid pyid) cluster(pairid)
   di "  " %-9s "`y'" ":  k=-4 " %7.4f _b[evm4] " (p " %5.3f 2*ttail(e(df_r),abs(_b[evm4]/_se[evm4])) ")" ///
      "   k=-3 " %7.4f _b[evm3] " (p " %5.3f 2*ttail(e(df_r),abs(_b[evm3]/_se[evm3])) ")" ///
      "   k=-2 " %7.4f _b[evm2] " (p " %5.3f 2*ttail(e(df_r),abs(_b[evm2]/_se[evm2])) ")"
   foreach v in evm4 evm3 evm2 {
      post `pf' ("LEADS") ("`y'") ("`v'") (_b[`v']) (_se[`v']) ///
           (2*ttail(e(df_r),abs(_b[`v']/_se[`v']))) (e(N))
   }
   qui testparm evm4 evm3 evm2
   di "        joint pre-trend p = " %5.3f r(p)
   post `pf' ("LEADS") ("`y'") ("joint") (.) (.) (r(p)) (e(N))
}

* ================= (C) without replacement =================
di _n "==================== (C) WITHOUT REPLACEMENT ===================="
import delimited "$STA/stacked_matched_norep.csv", clear case(preserve)
egen dpid = group(dp)
egen pyid = group(py)
egen pairid = group(pair)
qui sum pairid
di "  pairs = " r(max) ", each on its own comparison road"
foreach y in l_ing l_gas pov_rate {
   qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
   di "  " %-9s "`y'" "  b=" %8.4f _b[treat_post] "  se=" %6.4f _se[treat_post] ///
      "  p=" %5.3f 2*ttail(e(df_r),abs(_b[treat_post]/_se[treat_post])) "  N=" e(N)
   post `pf' ("NOREP") ("`y'") ("norep") (_b[treat_post]) (_se[treat_post]) ///
        (2*ttail(e(df_r),abs(_b[treat_post]/_se[treat_post]))) (e(N))
}

postclose `pf'
use "`res'", clear
export delimited using "$DOC/appendix_donor_diagnostics.csv", replace
di _n "==== appendix_donor_diagnostics DONE ===="
