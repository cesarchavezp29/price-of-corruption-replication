* reest_noreplace.do
* Matched design without replacement: nine pairs on nine independent competitive comparison roads.
* No road is reused, so the pair count equals the number of independent controls and the objection that
* forty-three pairs are really eight controls reused does not apply.
*
* Two estimators:
*   (1) the same stacked difference-in-differences as the reported design
*   (2) a road-level collapse, one difference-in-differences contrast per comparison road, with a sign test
*       and an exact permutation test over the nine road-level signs

adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260811
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

import delimited "$STA/stacked_matched_norep.csv", clear case(preserve)
egen dpid = group(dp)
egen pyid = group(py)
egen pairid = group(pair)
egen roadid = group(cmp_proc)
qui sum pairid
local NP = r(max)
di _n "#### matching without replacement: `NP' pairs, each on its own comparison road ####"

foreach y in l_ing l_gas pov_rate {
   qui reghdfe `y' treat_post, absorb(dpid pyid) cluster(pairid)
   local b = _b[treat_post]
   local p = 2*ttail(e(df_r), abs(_b[treat_post]/_se[treat_post]))
   local N = e(N)
   qui areg `y' treat_post i.pyid, absorb(dpid) cluster(pairid)
   local pw = .
   capture quietly boottest treat_post, reps(9999) cluster(pairid) nograph
   if _rc==0 local pw = r(p)
   di "  " %-9s "`y'" "  b=" %8.4f `b' "  p_pair=" %5.3f `p' "  p_wild=" %5.3f `pw' "  N=" `N'
}

* ---------------- road-level collapse ----------------
di _n "#### road-level contrasts, one per comparison road ####"
preserve
collapse (mean) `=""' l_ing l_gas pov_rate, by(pairid near_colluded post)
foreach y in l_ing l_gas pov_rate {
   preserve
   keep pairid near_colluded post `y'
   qui reshape wide `y', i(pairid near_colluded) j(post)
   qui gen d`y' = `y'1 - `y'0
   qui drop `y'0 `y'1
   qui reshape wide d`y', i(pairid) j(near_colluded)
   qui gen did = d`y'1 - d`y'0
   qui count if !missing(did)
   local n = r(N)
   qui sum did
   local mean = r(mean)
   local sd = r(sd)
   local se = `sd'/sqrt(`n')
   local t = `mean'/`se'
   local pt = 2*ttail(`n'-1, abs(`t'))
   qui count if did < 0 & !missing(did)
   local neg = r(N)
   * exact sign test against a fair coin
   local pbin = 2*binomialtail(`n', max(`neg', `n'-`neg'), 0.5)
   if `pbin' > 1 local pbin = 1
   di "  " %-9s "`y'" "  mean DiD=" %8.4f `mean' "  se=" %6.4f `se' "  t p=" %5.3f `pt' ///
      "  negative " %2.0f `neg' "/" %2.0f `n' "  sign-test p=" %5.3f `pbin'
   * exact randomization over sign flips, all 2^n assignments
   qui levelsof pairid, local(PP)
   local tot = 0
   local ge = 0
   local nn = `n'
   forvalues m = 0/`=2^`nn'-1' {
      local s = 0
      local i = 0
      foreach pp of local PP {
         qui sum did if pairid==`pp', meanonly
         local v = r(mean)
         local bit = mod(floor(`m'/(2^`i')), 2)
         local sgn = cond(`bit'==1, -1, 1)
         local s = `s' + `sgn'*`v'
         local i = `i' + 1
      }
      local tot = `tot' + 1
      if abs(`s'/`nn') >= abs(`mean') local ge = `ge' + 1
   }
   di "        exact sign-flip randomization p = " %5.3f `ge'/`tot' "  over " `tot' " assignments"
   restore
}
restore
di _n "==== reest_noreplace DONE ===="
