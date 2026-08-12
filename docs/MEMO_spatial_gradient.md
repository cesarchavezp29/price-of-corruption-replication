# Spatial dose-response and the outer-ring placebo

Same 43 baseline pairs read from `pair_balance_g0.csv`, same tender dates, same $-4..+4$ window, same
two-year post lag, same district-within-pair and pair-by-year fixed effects, same inference ladder. Only the
distance band defining a road's catchment moves. Rings are exclusive.

Code: `code/build/build_matched_rings.py`, `code/stata/reest_matched_rings.do`,
`code/build/check_ring_contamination.py`, `code/stata/reest_rings_pretrend.do`.

**Headline: the gradient is there and it is monotone. The 20-40 km placebo is not a null. It is
significantly positive, and that changes what the headline effect can be claimed to measure.**

---

## 1. Support

| ring | pairs | roads | districts | treated | control | rows |
|---|---|---|---|---|---|---|
| 0–5 km | 43 | 8 | 184 | 139 | 49 | 2,633 |
| 5–10 km | 20 | 6 | 136 | 102 | 36 | 1,341 |
| 10–20 km | 37 | 8 | 332 | 270 | 68 | 3,905 |
| 20–40 km | 43 | 8 | 554 | 471 | 128 | 7,688 |

The 5–10 km ring is the weakest rung: only 20 pairs survive with both arms populated.

## 2. The gradient

Coefficient, with the wild cluster bootstrap over comparison roads in braces.

| outcome | 0–5 km | 5–10 km | 10–20 km | 20–40 km |
|---|---|---|---|---|
| log income | **−0.111** {0.063} | −0.093 {0.295} | +0.024 {0.691} | **+0.128** {0.020} |
| log consumption | −0.093 {0.312} | −0.074 {0.232} | +0.083 {0.120} | **+0.119** {0.015} |
| poverty rate | +0.035 {0.655} | **+0.118** {0.065} | −0.055 {0.158} | **−0.077** {0.005} |
| log independent earnings | **−0.206** {0.063} | −0.135 {0.311} | −0.038 {0.716} | +0.147 {0.107} |

Income and independent earnings do exactly what localisation predicts: largest next to the route, smaller in
the second ring, gone by 10–20 km. Independent earnings, the margin the labour section identifies as robust,
has the steepest gradient of all, from $-0.206$ next to the road to $-0.038$ at 10–20 km.

Poverty does not follow the same shape, peaking in the 5–10 km ring rather than the innermost one.

## 3. The placebo fails, and not in a way contamination explains

The 20–40 km ring should be quiet. It is not: income $+0.128$, consumption $+0.119$, poverty $-0.077$, all
significant under the comparison-road bootstrap, all of the opposite sign to the headline.

**Contamination does not explain it.** The obvious mechanical story is that a far-ring control district sits
close to some other colluded road. Measured directly, the share of control districts within 10 km of any
colluded road is 38.8% in the 0–5 km ring, 27.8% at 5–10, 30.9% at 10–20 and **20.3% at 20–40**. Contamination
is highest where the effect is most negative and lowest where it turns positive, which is the opposite of
what the artefact would require.

**Timing does not explain it either.** Running the event study separately on the inner and outer rings, both
have small alternating leads and both jump after the tender:

| | k=−4 | k=−3 | k=−2 | k=+2 | k=+3 | k=+4 |
|---|---|---|---|---|---|---|
| income, 0–5 km | −0.030 | +0.060 | −0.035 | −0.168 | −0.179 | −0.152 |
| income, 20–40 km | +0.089 | −0.013 | +0.062 | +0.167 | +0.199 | +0.193 |

The outer-ring effect opens when the inner-ring effect opens. A static level difference between the two arms
that the fixed effects failed to absorb would already be visible in the pre-period. It is not.

## 4. What this means, stated plainly

The pattern that survives is **reallocation, not destruction**. Districts next to a colluded road do worse,
districts 20–40 km away do better, both starting after the tender, and the two are of comparable magnitude.
That is the signature of activity moving rather than disappearing.

This has three consequences the paper has to face.

1. **The 10 km headline estimate is a near-versus-far contrast, not a net welfare loss.** If the far ring is
   gaining what the near ring loses, the aggregate effect over the wider area could be much smaller than
   $-0.14$, possibly zero. The current manuscript reads the matched estimate as a loss in local welfare. That
   reading is not supported by these rings.

2. **The falsification test the design wanted is not available.** An outer ring that returns a large
   significant effect of the opposite sign cannot serve as a placebo. It can serve as evidence for
   displacement, but that is a different and weaker claim, and it rests on the same eight comparison roads.

3. **An alternative reading cannot be excluded.** A within-pair spatial gradient in outcomes, unrelated to
   the road, would also produce a negative inner ring and a positive outer ring. The flat pre-periods make a
   purely static version of that story unlikely, but a time-varying one moving with the tender year is not
   ruled out by anything run here.

## 5. Recommendation

Do not put the outer ring in the paper as a placebo. Either report the full gradient honestly as a
displacement result and soften the welfare language accordingly, or report the gradient only out to 10–20 km
and state that the design cannot separate a local loss from a local reallocation. The first is more
informative and more exposed. The second is defensible but concedes less.

Either way the current sentence that the household loss is a loss in local welfare needs qualifying. Nothing
in the manuscript has been changed pending that decision.

---

# Addendum: two cheap robustness runs

## Detection screens, leave-one-out

`code/build/reest_screens_loo.py`. The full-sample construction reproduces the manuscript exactly, level
0.877, dispersion 0.500, thin competition 0.546, which is what licenses reading the spread.

Dropping one award year at a time (16 refits) and one winning firm at a time among firms with three or more
wins (18 refits):

| screen | full sample | min | max |
|---|---|---|---|
| winning-bid level | 0.877 | **0.854** | **0.901** |
| bid dispersion | 0.500 | 0.463 | 0.516 |
| thin competition | 0.546 | 0.493 | 0.570 |

**The level screen beats the dispersion screen in 34 of 34 refits**, and the two ranges do not overlap: the
level screen's worst refit, 0.854, sits far above the dispersion screen's best, 0.516. No single year and no
single contractor carries the result. The weakest year is 2017 (0.854) and the weakest firms are Aramsa,
Cosapi and SVC at 0.868 to 0.870. The methodological claim is not one peculiar procurement episode.

## Pre-treatment outcome slopes, balance diagnostic

`code/stata/reest_pretrend_slopes.do`. For every pair and arm, the pre-period slope is the coefficient of a
district-year regression of the outcome on calendar year over $evt<0$. The diagnostic is the within-pair
difference of those slopes. This is a balance check, not an estimator.

| rule | outcome | pairs | mean gap | se | p |
|---|---|---|---|---|---|
| baseline | log income | 37 | +0.0133 | 0.0171 | 0.440 |
| baseline | log consumption | 37 | +0.0166 | 0.0167 | 0.327 |
| baseline | poverty rate | 37 | −0.0279 | 0.0174 | 0.117 |
| tighter | log income | 14 | +0.0340 | 0.0297 | 0.273 |
| tighter | log consumption | 14 | −0.0135 | 0.0252 | 0.601 |
| tighter | poverty rate | 14 | −0.0142 | 0.0402 | 0.730 |

Nothing rejects, on either rule, for any outcome. The two arms of a pair were not already moving apart before
the tender.

This speaks directly to the isolated $k=-4$ consumption imbalance. If that lead reflected a genuine
divergence already under way, the consumption slope gap would show it. It does not: $+0.017$ with $p=0.327$
at baseline and $-0.013$ with $p=0.601$ under the tighter rule, and the two carry opposite signs. The $k=-4$
observation is a level blip in one lead, not the visible end of a trend.

Poverty at baseline is the closest to rejecting, at $p=0.117$, and is the one cell worth mentioning if this
diagnostic reaches the appendix.

---

# Addendum 2: net spatial accounting and the far rings

Code: `code/build/build_matched_net_area.py`, `code/stata/reest_net_area.do`,
`code/stata/fig_spatial_gradient.do`.

## The net effect over 0–40 km is zero

Every district within 40 km of a road is collapsed into one observation per road-year, weighted by surveyed
households, so the unit is the whole local area rather than a district. Unit fixed effect is the pair-arm
area, time effect is pair-by-year, which is the collapsed analogue of the district-level design. 43 pairs,
721 area-year rows, median 12 districts per area.

| outcome | net 0–40 km | se | wild $p$ |
|---|---|---|---|
| log income | **−0.0009** | 0.0138 | 0.958 |
| log consumption | +0.0019 | 0.0153 | 0.913 |
| poverty rate | −0.0069 | 0.0111 | 0.740 |
| log independent earnings | −0.0240 | 0.0308 | 0.586 |

Income comes in at nine ten-thousandths of a log point against a headline of $-0.14$. The area-wide
average household outcome is indistinguishable from zero. That is a statement about the mean outcome over
the area, not an accounting identity, and Addendum 3 tests whether it survives being built in levels.

## The positive ring decays, which rules out the broader-shock reading

| ring | income | consumption | poverty | independent earnings |
|---|---|---|---|---|
| 0–5 | −0.111 | −0.093 | +0.035 | −0.206 |
| 5–10 | −0.093 | −0.074 | +0.118 | −0.135 |
| 10–20 | +0.024 | +0.083 | −0.055 | −0.038 |
| 20–40 | **+0.128** | **+0.119** | **−0.077** | +0.147 |
| 40–60 | +0.051 | +0.063 | −0.039 | −0.017 |
| 60–80 | −0.026 | +0.005 | +0.019 | +0.005 |
| 40–80 combined | +0.001 | +0.031 | −0.007 | −0.016 |

The profile is negative against the route, crosses zero between 10 and 20 km, peaks positive at 20–40 km,
and is back to zero by 60–80 km. Nothing beyond 40 km is significant under the comparison-road bootstrap.

This is the test that mattered. A differential shock to the geographies where colluded and competitive roads
happen to run would not decay back to zero at 60–80 km, it would persist. Reallocation over a few tens of
kilometres is exactly what a bounded profile looks like.

`figures/fig_spatial_gradient.pdf` plots income and independent earnings across the six rings.

## What the paper can now claim

The household result is not a net local welfare loss and should not be written as one. It is a change in the
**spatial incidence** of activity around a road package: households immediately around a colluded project
lose, households twenty to forty kilometres away gain, the two offset, and the whole area within forty
kilometres is unchanged.

That is a narrower claim than the current manuscript makes and a sharper one. It also sits comfortably with
the labour evidence, since independent earnings, the margin that opens early and is robust, has the steepest
spatial gradient of any outcome, from $-0.206$ against the route to zero by 40 km.

One caveat to carry. Net-zero over 0–40 km does not mean nobody was hurt. Losses concentrated on households
next to the works are real whether or not other households gained, and the distributional consequence is the
finding. What cannot be claimed is an aggregate loss for the area.

---

# Addendum 3: the two checks. One passes, one does not.

Code: `code/build/build_gradient_checks.py`, `code/stata/reest_gradient_checks.do`.

## Check A, the area aggregate in levels: PASSES

The 0–40 km net result was a household-weighted mean of log income, which is not an accounting identity.
Rebuilt as a weighted mean of real per-capita income in levels across the districts of the area, then logged,
under three weights. The third, 2007 census population, is time-invariant and predates most treatment, so it
cannot respond to it.

| outcome | surveyed households | surveyed persons | 2007 census population |
|---|---|---|---|
| log area income per capita | −0.0049 {0.853} | −0.0081 {0.717} | −0.0080 {0.803} |
| log area consumption per capita | −0.0100 {0.784} | −0.0113 {0.737} | −0.0036 {0.927} |
| poverty rate | −0.0069 {0.744} | −0.0074 {0.694} | −0.0106 {0.623} |

Zero under every weight, on the levels construction as on the log one. **The area-wide result is solid.**

## Check B, the profile on a fixed set of pairs: DOES NOT REPRODUCE

Only **20 of the 43 pairs** have both arms populated in all six rings, on 6 comparison roads. Re-estimating
the profile on that fixed set:

| ring | income, all pairs | income, common 20 | indep. earnings, all pairs | indep. earnings, common 20 |
|---|---|---|---|---|
| 0–5 | **−0.111** | **−0.029** | **−0.206** | **−0.125** |
| 5–10 | −0.093 | −0.093 | −0.135 | −0.135 |
| 10–20 | +0.024 | +0.061 | −0.038 | +0.063 |
| 20–40 | +0.128 | +0.083 | +0.147 | +0.101 |
| 40–60 | +0.051 | +0.075 | −0.017 | −0.016 |
| 60–80 | −0.026 | −0.032 | +0.005 | +0.031 |

**The sharp near-road income effect largely disappears when the pairs are held fixed**, from $-0.111$ to
$-0.029$. The positive band also stops decaying where it did: 40–60 km is $+0.075$ on common pairs against
$+0.051$ on all pairs, and it is the one cell that clears ten percent under the comparison-road bootstrap
($p=0.067$). Nothing else in the common-pair profile is significant.

Independent earnings holds its shape better: negative against the route, positive at 20–40 km, back to zero
by 40–60. But the innermost coefficient halves, from $-0.206$ to $-0.125$, and it is no longer distinguishable
from zero under the bootstrap ($p=0.171$).

Part of this is power. Twenty pairs on six roads is a much smaller design and the bootstrap has six clusters.
But the income coefficient at 0–5 km moving from $-0.111$ to $-0.029$ is a change in magnitude, not in
precision, and that cannot be attributed to power.

## Revised verdict

**The area-wide null is robust and can be written into the paper.** Averaged over 0–40 km, with weights in
levels and with fixed census population, the household effects are approximately zero.

**The distance profile is not clean enough to carry a displacement claim.** Once composition is held fixed
the near-road effect on income mostly goes away, so a material part of the apparent gradient was which pairs
enter which ring rather than distance itself. The independent-earnings shape survives qualitatively and is
the more promising of the two, but at half the magnitude and without significance.

## What this means for the paper

Do not put the gradient figure in the main text. The safest statement the evidence supports is narrower than
either the original welfare-loss reading or the displacement reading:

> The matched estimate is a contrast between districts immediately around a colluded road and districts
> around its matched competitive road. Averaged over the wider 40 km area the household effects are
> approximately zero, so the estimate should not be read as a net welfare loss for the region. Whether the
> difference reflects reallocation across space cannot be settled here, because the distance profile is not
> stable once the set of matched pairs is held fixed.

That concedes the aggregate-loss claim, which the levels aggregate genuinely refutes, without buying a
displacement mechanism the ring evidence does not support.
