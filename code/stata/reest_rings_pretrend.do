* reest_rings_pretrend.do
* Does the outer ring have a pre-trend? A 20-40 km placebo that returns a significant effect of the opposite
* sign is either spatial displacement, in which case it should open after the tender like the inner-ring
* effect, or a static difference between the two arms that the pair-by-year fixed effects do not absorb, in
* which case it should already be visible before the tender. The leads discriminate.
adopath ++ "c:/ado/plus"
clear all
set more off
set seed 20260811
global STA "D:/Investigacion/LavaJato/data/processed/stata"
foreach tag in r0005 r2040 {
  if "`tag'"=="r0005" local lab "0-5 km (inner)"
  else                local lab "20-40 km (outer placebo)"
  import delimited "$STA/stacked_matched_`tag'.csv", clear case(preserve)
  egen dpid=group(dp)
  egen pyid=group(py)
  egen pairid=group(pair)
  egen roadid=group(cmp_proc)
  foreach k in -4 -3 -2 0 1 2 3 4 {
     if `k'<0 local nm evm`=abs(`k')'
     else local nm evp`k'
     qui gen `nm'=(evt==`k')*near_colluded
  }
  di _n(2) "=========== `lab' ==========="
  foreach y in l_ing l_gas l_indinc {
     capture qui reghdfe `y' evm4 evm3 evm2 evp0 evp1 evp2 evp3 evp4, absorb(dpid pyid) cluster(pairid)
     if _rc continue
     qui testparm evm4 evm3 evm2
     local pj=r(p)
     di "  " %-10s "`y'" "  leads: k=-4 " %7.4f _b[evm4] "  k=-3 " %7.4f _b[evm3] "  k=-2 " %7.4f _b[evm2] ///
        "   joint p(pair)=" %5.3f `pj'
     di "              post:  k=+2 " %7.4f _b[evp2] "  k=+3 " %7.4f _b[evp3] "  k=+4 " %7.4f _b[evp4]
  }
}
di _n "==== reest_rings_pretrend DONE ===="
