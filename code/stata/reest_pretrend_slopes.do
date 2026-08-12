* reest_pretrend_slopes.do
* Balance on pre-treatment outcome SLOPES, not just on pre-treatment levels.
*
* The design's remaining vulnerabilities are not average pre-trends, which pass under comparison-road
* inference, but the isolated consumption imbalance at k = -4 and the fact that the matches stay
* geographically loose. A slope diagnostic speaks to both: if the treated and control arms of a pair were
* already moving differently before the tender, the matched contrast is picking up divergence that predates
* the treatment.
*
* For every pair and arm, the pre-period slope is the coefficient of a district-year regression of the
* outcome on calendar year over evt < 0. The diagnostic is the within-pair difference of those slopes.
* This is a balance check and NOT a new estimator; nothing here is used to re-estimate any effect.

adopath ++ "c:/ado/plus"
clear all
set more off
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

tempname pf
tempfile res
postfile `pf' str8 rule str10 outcome int pair double(slope_t slope_c gap) using "`res'", replace

foreach tag in g0 g4 {

  if "`tag'"=="g0" local rule "baseline"
  else             local rule "tighter"

  import delimited "$STA/stacked_matched_`tag'.csv", clear case(preserve)
  keep if evt < 0
  egen pairid = group(pair)
  egen roadid = group(cmp_proc)
  qui sum pairid
  local NP = r(max)

  di _n(2) "=========== `rule' rule, pre-period slopes over `NP' pairs ==========="

  foreach y in l_ing l_gas pov_rate {
     forvalues p = 1/`NP' {
        local st = .
        local sc = .
        capture qui reg `y' year if pairid==`p' & near_colluded==1
        if _rc==0 & e(N) > 2 local st = _b[year]
        capture qui reg `y' year if pairid==`p' & near_colluded==0
        if _rc==0 & e(N) > 2 local sc = _b[year]
        if `st' < . & `sc' < . post `pf' ("`rule'") ("`y'") (`p') (`st') (`sc') (`st'-`sc')
     }
  }
}

postclose `pf'
use "`res'", clear

di _n "==================== WITHIN-PAIR DIFFERENCE IN PRE-PERIOD SLOPES ===================="
di "  a mean gap indistinguishable from zero says the two arms were not already diverging"
foreach r in baseline tighter {
  di _n "-- `r' --"
  foreach y in l_ing l_gas pov_rate {
     qui count if rule=="`r'" & outcome=="`y'"
     local n = r(N)
     if `n' < 3 continue
     qui ttest gap==0 if rule=="`r'" & outcome=="`y'"
     di "  " %-9s "`y'" "  pairs=" %3.0f `n' "  mean gap=" %8.5f r(mu_1) ///
        "  se=" %7.5f r(se) "  p=" %5.3f r(p) ///
        "  [share of pairs with a negative gap: " %4.2f r(mu_1) "]"
     qui sum gap if rule=="`r'" & outcome=="`y'", detail
     di "              median " %8.5f r(p50) "  iqr [" %8.5f r(p25) ", " %8.5f r(p75) "]"
  }
}

export delimited using "$DOC/pretrend_slopes.csv", replace
di _n "==== reest_pretrend_slopes DONE ===="
