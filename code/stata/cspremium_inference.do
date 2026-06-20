* cspremium_inference.do -- referee §7: corridor-level inference on the corruption premium.
* The premium (dose_bribed) is identified off ~3 bribed corridors, NOT thousands of district-years.
* District clustering understates SE (pseudoreplication). This file: corridor clustering, wild-cluster
* bootstrap at corridor level, leave-one-corridor-out, per-corridor estimates, and RANDOMIZATION
* INFERENCE assigning the bribed label among eligible corridors. Expect the tight interval to widen.
clear all
set more off
import delimited "D:\Investigacion\LavaJato\data\processed\stata\triplediff_dist.csv", clear varnames(1) bindquote(strict)
gen post        = (gvar_open>0 & year>=gvar_open)
gen dose        = lkm*post
gen dose_bribed = lkm*post*bribed_campos
egen reg_year   = group(reg_id year)
* corridor identity = max-km tramo crossing the district (clock_tramo); "none" for never-treated
encode clock_tramo, gen(corr)
qui levelsof corr if exposed==1, local(corrs)
local ncorr : word count `corrs'

di _n "==================== EFFECTIVE NUMBER OF TREATED CLUSTERS ===================="
preserve
  keep if exposed==1
  bysort corr: keep if _n==1
  di "exposed corridors (clusters that carry treatment): `ncorr'"
  list clock_tramo, clean noobs
restore
preserve
  keep if bribed_campos==1
  duplicates drop bribed_tramo, force
  di _n "BRIBED corridors (clusters that identify the PREMIUM):"
  list bribed_tramo, clean noobs
restore

foreach y in l_ing l_gas pov_rate {
  di _n "################################ OUTCOME: `y' ################################"

  di _n "---- (a) baseline: cluster at DISTRICT (the manuscript spec) ----"
  qui reghdfe `y' dose dose_bribed, absorb(ubi_id reg_year) cluster(prov_id)
  di "  dose_bribed (premium) = " %7.4f _b[dose_bribed] "  SE(prov) = " %7.4f _se[dose_bribed] ///
     "  p = " %5.3f 2*ttail(e(df_r), abs(_b[dose_bribed]/_se[dose_bribed]))

  di _n "---- (b) cluster at CORRIDOR (the assignment level) ----"
  qui reghdfe `y' dose dose_bribed, absorb(ubi_id reg_year) cluster(corr)
  di "  dose_bribed = " %7.4f _b[dose_bribed] "  SE(corridor) = " %7.4f _se[dose_bribed] ///
     "  p = " %5.3f 2*ttail(e(df_r), abs(_b[dose_bribed]/_se[dose_bribed]))

  di _n "---- (c) WILD-CLUSTER BOOTSTRAP at corridor level (few clusters: ~`ncorr') ----"
  qui reghdfe `y' dose dose_bribed, absorb(ubi_id reg_year) cluster(corr)
  capture noisily boottest dose_bribed, weighttype(webb) reps(9999) nograph cluster(corr)

  di _n "---- (d) LEAVE-ONE-CORRIDOR-OUT (drop each bribed corridor's districts) ----"
  foreach bc in IIRSA_NORTE IIRSA_SUR_T2 IIRSA_SUR_T3 {
    qui reghdfe `y' dose dose_bribed if bribed_tramo!="`bc'", absorb(ubi_id reg_year) cluster(corr)
    di "  drop `bc': premium = " %7.4f _b[dose_bribed] "  SE = " %7.4f _se[dose_bribed]
  }

  di _n "---- (e) PER-CORRIDOR premium (each bribed corridor vs clean+never-treated) ----"
  foreach bc in IIRSA_NORTE IIRSA_SUR_T2 IIRSA_SUR_T3 {
    qui reghdfe `y' dose dose_bribed if (bribed_tramo=="`bc'") | (bribed_campos==0), ///
        absorb(ubi_id reg_year) cluster(corr)
    di "  `bc' only: premium = " %7.4f _b[dose_bribed] "  SE = " %7.4f _se[dose_bribed]
  }
}

di _n "==================== (f) RANDOMIZATION INFERENCE over the bribed label (corridor level) ===================="
* Observed: among exposed corridors, those whose tramo is in the Campos-bribed set are "bribed".
* Permute: assign the SAME NUMBER of bribed corridors at random among eligible exposed corridors,
* rebuild dose_bribed, recompute premium. p = share of |perm| >= |obs| over reps.
foreach y in l_ing l_gas pov_rate {
  qui reghdfe `y' dose dose_bribed, absorb(ubi_id reg_year) cluster(corr)
  local obs = _b[dose_bribed]
  * number of distinct bribed corridors (by clock_tramo)
  qui levelsof corr if exposed==1, local(elig)
  local nelig : word count `elig'
  preserve
    keep if bribed_campos==1
    qui levelsof corr, local(bset)
    local nb : word count `bset'
  restore
  local ge = 0
  local reps = 2000
  set seed 20260617
  forvalues r = 1/`reps' {
    qui {
      * random corridor-level draw of `nb' bribed corridors among exposed
      preserve
        keep if exposed==1
        bysort corr: keep if _n==1
        gen u = runiform()
        sort u
        gen pb = (_n<=`nb')
        keep corr pb
        tempfile pm
        save `pm'
      restore
      merge m:1 corr using `pm', nogen keep(master match)
      replace pb = 0 if missing(pb)
      gen pdose_bribed = lkm*post*pb
      reghdfe `y' dose pdose_bribed, absorb(ubi_id reg_year) cluster(corr)
      if abs(_b[pdose_bribed]) >= abs(`obs') local ge = `ge'+1
      drop pb pdose_bribed
    }
  }
  di "  `y': observed premium = " %7.4f `obs' "  RI p (corridor label) = " %5.3f `ge'/`reps' ///
     "  [`nb' bribed of `nelig' exposed corridors, `reps' reps]"
}

di _n "==== cspremium_inference DONE ===="
