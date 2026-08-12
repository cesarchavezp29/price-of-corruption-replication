* contrast_difference.do -- Referee: make the corruption-specific contrast an ESTIMATED ROW, not a note.
* Section 5 defines the corruption-specific component as delta_C - delta_K (colluded minus competitive,
* net of the road). Table 9 displayed delta_C and delta_K separately, which invites reading significance
* of delta_C as significance of the difference. Here we estimate the linear combination directly and
* report point estimate, SE, 95% CI, analytic p and wild-cluster bootstrap p for every rung of the ladder.
*
* NOTE: boottest does NOT run after reghdfe with two absorbed FE sets. We therefore fit the identical
* model with areg (one absorbed FE + explicit year-interacted dummies), which admits boottest, and we
* verify the areg point estimates reproduce the reghdfe ones that Table 9 displays.

adopath ++ "c:/ado/plus"
clear all
set more off

import delimited "D:\Investigacion\LavaJato\data\processed\stata\household_anexo2_panel_v2.csv", ///
    clear varnames(1) bindquote(strict)

gen prov4 = floor(ubigeo/100)
gen dept2 = floor(ubigeo/10000)
egen dept_year = group(dept2 year)
egen prov_year = group(prov4 year)
keep if (col_n10>0 | cmp_n10>0)

gen byte hcol = col_n10>0
gen byte hcmp = cmp_n10>0
bysort prov4: egen pcol = max(hcol)
bysort prov4: egen pcmp = max(hcmp)

tempname pf
tempfile res
postfile `pf' str12 outcome str10 spec ///
    double(dc dk diff se lb ub p_analytic p_wild wlb wub dc_hdfe dk_hdfe nobs) using "`res'", replace

foreach y in l_ing l_gas pov_rate {
  forvalues s = 1/4 {

    preserve
    if `s' == 3 keep if pcol==1 & pcmp==1

    local vr ""
    if `s' == 4 local vr "vr_o"

    if `s' == 1 | `s' == 4 {
        local fe "dept_year"
        local sname "dept"
    }
    if `s' == 2 | `s' == 3 local fe "prov_year"
    if `s' == 2 local sname "prov"
    if `s' == 3 local sname "botharm"
    if `s' == 4 local sname "vrsize"

    * ---- reference fit (what Table 9 displays) ----
    qui reghdfe `y' col_o cmp_o `vr', absorb(ubi_id `fe') cluster(prov4)
    local bc_h = _b[col_o]
    local bk_h = _b[cmp_o]

    * ---- identical model via areg, which admits boottest ----
    qui areg `y' col_o cmp_o `vr' i.`fe', absorb(ubi_id) cluster(prov4)
    local N  = e(N)
    local df = e(df_r)
    local bc = _b[col_o]
    local bk = _b[cmp_o]

    qui lincom col_o - cmp_o
    local d  = r(estimate)
    local se = r(se)
    local pa = r(p)
    local tc = invttail(`df', 0.025)
    local lb = `d' - `tc'*`se'
    local ub = `d' + `tc'*`se'

    local pw = .
    local wl = .
    local wu = .
    capture quietly boottest col_o=cmp_o, reps(2999) nograph
    if _rc==0 {
        local pw = r(p)
        matrix CI = r(CI)
        capture local wl = CI[1,1]
        capture local wu = CI[1,2]
    }

    di "`y' `sname': dC=" %7.4f `bc' " (hdfe " %7.4f `bc_h' ")  dK=" %7.4f `bk' ///
       " (hdfe " %7.4f `bk_h' ")  diff=" %7.4f `d' " se=" %6.4f `se' ///
       "  p_a=" %5.3f `pa' "  p_wild=" %5.3f `pw' "  N=" `N'

    post `pf' ("`y'") ("`sname'") (`bc') (`bk') (`d') (`se') (`lb') (`ub') ///
              (`pa') (`pw') (`wl') (`wu') (`bc_h') (`bk_h') (`N')
    restore
  }
}

postclose `pf'
use "`res'", clear
format dc dk diff se lb ub p_analytic p_wild dc_hdfe dk_hdfe %9.4f
list outcome spec dc dc_hdfe dk dk_hdfe diff se p_analytic p_wild, noobs sepby(outcome)
export delimited using "D:\Investigacion\LavaJato\docs\contrast_difference.csv", replace

di _n "==== contrast_difference DONE ===="
