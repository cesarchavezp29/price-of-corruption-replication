* reest_honestdid_matched.do
* Rambachan-Roth sensitivity applied to the MATCHED event study of Figure 8, which is the design that
* carries the corruption-specific household conclusion. The appendix previously applied this only to the
* coarse broad-exposure event study.
*
* Window -4..+4 with k = -1 omitted, exactly as Figure 8. Coefficients are entered in event order so that
* the pre-period occupies the first three positions and the post-period the last five.
* Relative-magnitudes restriction: post-period deviation from parallel trends is allowed to be up to Mbar
* times the largest pre-period deviation.

adopath ++ "c:/ado/plus"
clear all
set more off
global STA "D:/Investigacion/LavaJato/data/processed/stata"
global DOC "D:/Investigacion/LavaJato/docs"

capture which honestdid
if _rc {
    di as error "honestdid not installed"
    exit 111
}

foreach tag in g0 g4 {
  foreach y in l_ing l_gas pov_rate {

    import delimited "$STA/stacked_matched_`tag'.csv", clear case(preserve)
    egen dpid = group(dp)
    egen pyid = group(py)
    egen pairid = group(pair)

    * event dummies in explicit order, k = -1 omitted
    foreach k in -4 -3 -2 0 1 2 3 4 {
        if `k' < 0 local nm evm`=abs(`k')'
        else       local nm evp`k'
        qui gen `nm' = (evt==`k') * near_colluded
    }

    qui reghdfe `y' evm4 evm3 evm2 evp0 evp1 evp2 evp3 evp4, absorb(dpid pyid) cluster(pairid)
    di _n "======== `tag'  `y' ========"
    di "  pre  k=-4,-3,-2 : " %7.4f _b[evm4] "  " %7.4f _b[evm3] "  " %7.4f _b[evm2]
    di "  post k= 0..4    : " %7.4f _b[evp0] "  " %7.4f _b[evp1] "  " %7.4f _b[evp2] "  " %7.4f _b[evp3] "  " %7.4f _b[evp4]

    * relative-magnitudes sensitivity on the average post effect
    capture noisily honestdid, pre(1/3) post(4/8) mvec(0(0.25)2) coefplot omit
    if _rc {
        di as txt "  honestdid failed with rc=" _rc ", reporting the hand-computed RM bound instead"
        * largest absolute pre-period coefficient as the reference deviation
        local mx = max(abs(_b[evm4]), abs(_b[evm3]), abs(_b[evm2]))
        qui lincom (evp2 + evp3 + evp4)/3
        local bp = r(estimate)
        local sp = r(se)
        di "  post(2..4) = " %7.4f `bp' " (SE " %6.4f `sp' "), largest |pre| = " %6.4f `mx'
        forvalues i = 0(2)8 {
            local mb = `i'/4
            local lo = `bp' - (`mb'*`mx' + 1.96*`sp')
            local hi = `bp' + (`mb'*`mx' + 1.96*`sp')
            di "    Mbar=" %4.2f `mb' "  RM 95% CI [" %7.4f `lo' ", " %7.4f `hi' "]" ///
               cond(`lo'<0 & `hi'>0, "   includes zero", "")
        }
    }
  }
}
di _n "==== reest_honestdid_matched DONE ===="
