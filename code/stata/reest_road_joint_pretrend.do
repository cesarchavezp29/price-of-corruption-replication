* reest_road_joint_pretrend.do
* THE authoritative pre-period diagnostic for the matched design, using the comparison road as the
* inference unit, which is the level the paper uses for the post estimates.
*
* The manuscript currently mixes two things. Appendix Table 15 reports a joint test over leads -4 to -2
* clustered on the PAIR, which rejects. The main text reads individual leads under the eight-road wild
* bootstrap, which does not. This runs the joint null at the road level so the two are comparable.
*
*   H0 : b(k=-4) = b(k=-3) = b(k=-2) = 0, tested jointly. In boottest one set of braces with
*        each constraint parenthesised is a JOINT test; separate brace groups would be independent tests.
*   inference : wild cluster bootstrap on the comparison road, Webb weights, 9999 reps
*               eight clusters at baseline and six under the tighter rule, so Rademacher enumeration
*               (2^8 = 256, 2^6 = 64) is too coarse and Webb is used
*   estimator : areg with pair-by-year dummies and district-within-pair absorbed, because boottest
*               cannot follow reghdfe with two absorbed fixed-effect sets
*
* Also emits the exact donor-frequency ledger, since the manuscript reports maximum reuse as both 12 and 14.

adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260811
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

capture which boottest
if _rc {
    di as error "boottest not installed"
    exit 111
}

tempname pf
tempfile res
postfile `pf' str8 rule str10 outcome str14 test double(stat p ncl npair) using "`res'", replace

foreach tag in g0 g4 {

  if "`tag'"=="g0" local rule "baseline"
  else             local rule "tighter"

  import delimited "$STA/stacked_matched_`tag'.csv", clear case(preserve)
  egen dpid   = group(dp)
  egen pyid   = group(py)
  egen pairid = group(pair)
  egen roadid = group(cmp_proc)

  qui sum roadid
  local NR = r(max)
  qui sum pairid
  local NP = r(max)

  di _n(2) "================================================================"
  di "  `rule' rule : `NP' pairs, `NR' comparison roads"
  di "================================================================"

  * ---------- donor-frequency ledger ----------
  di _n "---- pairs anchored per comparison road ----"
  preserve
  bysort pair: keep if _n==1
  qui levelsof cmp_proc, local(RD)
  local MX = 0
  foreach r of local RD {
     qui count if cmp_proc=="`r'"
     di "    " %-24s "`r'" "  " %2.0f r(N)
     if r(N) > `MX' local MX = r(N)
  }
  di "    maximum reuse = `MX' pairs on a single comparison road"
  restore

  * ---------- event dummies, k = -1 omitted ----------
  foreach k in -4 -3 -2 0 1 2 3 4 {
     if `k' < 0 local nm evm`=abs(`k')'
     else       local nm evp`k'
     capture drop `nm'
     qui gen `nm' = (evt==`k') * near_colluded
  }
  local ES evm4 evm3 evm2 evp0 evp1 evp2 evp3 evp4

  foreach y in l_ing l_gas pov_rate {

     di _n "-- `y' --"

     * reference fit, pair-clustered, to reproduce the appendix number
     qui reghdfe `y' `ES', absorb(dpid pyid) cluster(pairid)
     qui testparm evm4 evm3 evm2
     local p_pair = r(p)
     di "   joint leads, PAIR-clustered analytic      p = " %5.3f `p_pair'
     post `pf' ("`rule'") ("`y'") ("joint_pair") (r(F)) (`p_pair') (`NP') (`NP')

     * road-clustered analytic
     qui reghdfe `y' `ES', absorb(dpid pyid) cluster(roadid)
     qui testparm evm4 evm3 evm2
     local p_road = r(p)
     di "   joint leads, ROAD-clustered analytic      p = " %5.3f `p_road'  "   (`NR' clusters)"
     post `pf' ("`rule'") ("`y'") ("joint_road_a") (r(F)) (`p_road') (`NR') (`NP')

     * areg form so boottest can follow, verify it reproduces the coefficients
     qui areg `y' `ES' i.pyid, absorb(dpid) cluster(roadid)
     di "   areg check b(evm4) = " %7.4f _b[evm4] "  b(evm2) = " %7.4f _b[evm2]

     * JOINT wild cluster bootstrap on the comparison road
     capture noisily boottest {(evm4=0) (evm3=0) (evm2=0)}, cluster(roadid) weight(webb) reps(9999) nograph
     if _rc==0 {
        local p_wild = r(p)
        di "   joint leads, ROAD wild bootstrap (Webb)  p = " %5.3f `p_wild'
        post `pf' ("`rule'") ("`y'") ("joint_road_w") (.) (`p_wild') (`NR') (`NP')
     }
     else {
        di as txt "   joint wild bootstrap failed, rc=" _rc
        post `pf' ("`rule'") ("`y'") ("joint_road_w") (.) (.) (`NR') (`NP')
     }

     * individual leads under the same road bootstrap, for the main-text claim
     foreach v in evm4 evm3 evm2 {
        capture qui boottest {`v'}, cluster(roadid) weight(webb) reps(9999) nograph
        if _rc==0 {
           di "     `v' alone, road wild bootstrap        p = " %5.3f r(p)
           post `pf' ("`rule'") ("`y'") ("`v'_road_w") (.) (r(p)) (`NR') (`NP')
        }
     }

     * post effect at the same level, for reference
     qui areg `y' treat_post i.pyid, absorb(dpid) cluster(roadid)
     capture qui boottest treat_post, cluster(roadid) weight(webb) reps(9999) nograph
     if _rc==0 {
        di "   post effect, road wild bootstrap         b = " %7.4f _b[treat_post] "  p = " %5.3f r(p)
        post `pf' ("`rule'") ("`y'") ("post_road_w") (_b[treat_post]) (r(p)) (`NR') (`NP')
     }
  }
}

postclose `pf'
use "`res'", clear
export delimited using "$DOC/reest_road_joint_pretrend.csv", replace
list, noobs sepby(rule outcome)
di _n "==== reest_road_joint_pretrend DONE ===="
