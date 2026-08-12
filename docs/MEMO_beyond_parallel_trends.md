# Beyond Parallel Trends applied to the colluded-road design — empirical memo

Method: Callaway, Dyal, Sant'Anna & Tsyawo, *Beyond Parallel Trends: An Identification-Strategy-Robust
Approach to Causal Inference with Panel Data*, arXiv:2511.21977.

Code: `code/build/build_beyondpt.py`, `beyondpt_aggregate.py`, `beyondpt_falsification.py`.
Output: `docs/beyondpt_{distances,attgt,grid,loo,heldout,placebo_rmk32}_*.csv`.

**Verdict: the competitive-road pool does not provide sufficient close support. The method cannot carry an
independent estimate here.** The exercise is still informative, and Section 6 says what it establishes.

---

## 1. Implementation

### 1.1 Mapping

| Paper | Here |
|---|---|
| group *g* | road catchment: districts whose centroid is within 10 km of the road |
| treated group | colluded road catchment, treated at its tender year `t*_g` |
| comparison groups | competitive road catchments, never treated by collusion |
| micro unit *i* | **district** |
| outcome `Y_it` | district-year mean log income, mean log consumption, poverty rate (ENAHO 2004–2023) |

The unit is the district, not the household, and this is forced. `Sigma_g` is a covariance of outcomes
*across the S pre-treatment periods*, which requires units observed in every one of those periods. ENAHO is
a repeated cross-section: households are not followed, districts are.

The estimand is the effect of collusion conditional on a road being procured. Comparison catchments also
received a road; what they did not receive is a rigged tender.

### 1.2 Estimator, verbatim from the paper

- `d_g^mean(S) = sqrt( (mu_g − mu_1)' ((Sigma_1 + Sigma_g)/2)^{-1} (mu_g − mu_1) )` (p. 20)
- `d_g^dist = (1/J) Σ_j (Q̂_1(u_j) − Q̂_g(u_j))² / sqrt((σ̂_1² + σ̂_g²)/2)`, J = 100 (p. 20)
- `ATT̂(h) = Ȳ_{1,t} − Σ_g ŵ_g Ȳ_{g,t}`, `ŵ_g = K(d̂_g/h)·p̂_g / Σ_g' K(d̂_g'/h)·p̂_g'` (p. 19)
- `Ĝ* = {g : K(d̂_g/h) > 0}` (p. 21); `p̂_g` ∝ catchment size
- Kernels: uniform `1{|u|≤1}` primary, Epanechnikov `0.75(1−u²)1{|u|≤1}` robustness (Assumption 8)
- Inference: `V = Var(Y|G=1)/p_1 + Var(Y|G∈G*)/p_{G*}` (Theorem 2, p. 22)
- Staggered: close groups formed separately per `(g,t)` using only pre-`t*_g` calendar years; `ATT(g,t)`
  aggregated to event time and to an overall effect (Section 7.2, p. 23)

**Estimand note.** This is a comparison of post-treatment outcomes **in levels**, not of changes. It is not
nested in the matched DiD and the two are not required to agree.

### 1.3 Two things I did not build

**`G*_dist(S)` for S > 1 is not implemented.** The paper defines the sample distributional distance only
over the period immediately preceding treatment — its `Q_g` is explicitly "the quantile function of the
outcome distribution for group g in the period immediately preceding treatment". `G*_dist(S)` requires
equality of the **joint** distribution across S periods, and no joint sample distance is given. Building
one (multivariate Wasserstein, optimal transport, or a product of marginals, which is a different object)
would be inventing an estimator. Only `dist(1)` is run. This matters, because `dist(S)` is the only
definition that covers all five identification strategies; `mean(S)` covers DiD, IFE, linear trends and
dynamic panel, but **not** CiC or lagged-outcome unconfoundedness (Proposition 1, p. 14).

**No bandwidth was selected.** Assumption 7 requires only `h_n ↓ 0` with `sqrt(n_min)·h_n² → ∞`; the paper
gives no finite-sample selector. A grid fixed in advance is reported in full:
`h_mean ∈ {0.25, 0.50, 0.75, 1.00, 1.50, 2.00, 3.00}`, `h_dist ∈ {0.05, 0.10, 0.20, 0.30, 0.50, 0.75, 1.00}`.

### 1.4 Overlap

The paper's groups partition the units; road catchments do not. Of 418 districts within 10 km of some road,
**166 (40%) are within 10 km of more than one**.

- *Primary rule*: each district goes to the single nearest road, so groups are disjoint.
- *Robustness*: drop every contested district. This leaves 21 colluded and **4** competitive groups.

---

## 2. Support diagnostics

### 2.1 Support fails before any bandwidth is chosen

The binding constraint is not closeness. It is that `Sigma_g` over S periods needs more units observed in
*all* S pre-periods than there are periods (`n_g > S`), and catchments are small. Competitive catchment
sizes are **{1, 1, 2, 7, 8, 16, 19, 31}** districts.

| | colluded roads with a computable distance | competitive roads available |
|---|---|---|
| all Anexo 2 roads | 53 | 10 |
| with ENAHO districts assigned | 31 | 8 |
| **S = 2** | **15** | **5** |
| **S = 3** | **10** | **5** |
| **S = 4** | **6** | **3** |

Cell failures: 336 of 795 fail because a catchment has ≤ S usable units; 14 because the pre-window predates
ENAHO 2004. At S=4, **47 of 53 colluded roads (89%) drop out before closeness is even evaluated.**

### 2.2 Support frontier (uniform kernel, `d_mean`) — treated retained / distinct competitive roads retained

| h | S=2 income | S=2 consumption | S=2 poverty | S=3 income | S=4 income |
|---|---|---|---|---|---|
| 0.25 | 2 / 2 | 1 / 2 | 1 / 1 | 0 / 0 | 0 / 0 |
| 0.50 | 5 / 2 | 8 / 3 | 6 / 2 | 1 / 1 | 1 / 1 |
| 0.75 | 9 / 3 | 12 / 4 | 10 / 3 | 5 / 2 | 2 / 1 |
| 1.00 | 13 / 4 | 13 / 4 | 14 / 5 | 7 / 3 | 3 / 1 |
| 1.50 | 15 / 5 | 15 / 5 | 15 / 5 | 10 / 3 | 6 / 2 |
| 2.00 | 15 / 5 | 15 / 5 | 15 / 5 | 10 / 5 | 6 / 3 |
| 3.00 | 15 / 5 | 15 / 5 | 15 / 5 | 10 / 5 | 6 / 3 |

**The number of distinct competitive roads carrying positive weight never exceeds five, at any bandwidth,
at any S, for any outcome.** At `h ≤ 0.5` it is one to three.

Relative to the full treated pool: at S=2, h=1.0 (income), 13 of 53 colluded roads are supported —
**40 of 53 (75%) have no usable close comparison.** Of the 15 feasible roads, 2 have zero close comparisons,
5 have exactly one, 7 have two, 1 has three or more.

### 2.3 The same two roads carry the exercise

Weights at S=2, h=1.0 (income). Eight of the thirteen supported colluded roads rest entirely on the pair
{LP-11-2007, LP-8-2007}:

```
LP-1-2007    LP-1-2008:1.00              LP-19-2009   LP-1-2008:0.24  LP-12-2016:0.76
LP-10-2012   LP-1-2008:0.24 LP-11:0.53 LP-8:0.24     LP-2-2014    NO CLOSE COMPARISON
LP-12-2009   LP-11-2007:0.69  LP-8-2007:0.31         LP-20-2006   LP-1-2008:1.00
LP-12-2010   LP-11-2007:0.69  LP-8-2007:0.31         LP-22-2007   LP-1-2008:1.00
LP-16-2012   LP-11-2007:0.69  LP-8-2007:0.31         LP-24-2009   LP-11-2007:0.69  LP-8-2007:0.31
LP-19-2007   LP-11-2007:1.00                          LP-25-2006   LP-11-2007:1.00
LP-3-2012    LP-11-2007:0.69  LP-8-2007:0.31         LP-6-2010    NO CLOSE COMPARISON
LP-6-2014    LP-11-2007:0.64  LP-8-2007:0.36
```

LP-9-2008 never receives weight at `h ≤ 1`. This is the **same** concentration that motivated the exercise,
not a fix for it.

---

## 3. Estimates

Overall ATT, post periods k ∈ {2,3,4}, uniform kernel, `d_mean`. `se_paper` is Theorem 2 aggregated across
treated roads **as if independent**, which they are not — they share comparison roads — so it understates
uncertainty. `se_road` is the dispersion of road-level effects.

**Log income**

| S | h | ATT | se_paper | se_road | treated | cmp roads |
|---|---|---|---|---|---|---|
| 2 | 0.25 | +0.067 | 0.197 | 0.027 | 2 | 2 |
| 2 | 0.50 | +0.040 | 0.090 | 0.067 | 5 | 2 |
| 2 | 0.75 | +0.023 | 0.078 | 0.044 | 9 | 3 |
| 2 | 1.00 | +0.004 | 0.076 | 0.044 | 13 | 4 |
| 2 | 1.50 | −0.046 | 0.067 | 0.054 | 15 | 5 |
| 2 | 2.00 | −0.189 | 0.061 | 0.074 | 15 | 5 |
| 2 | 3.00 | −0.463 | 0.056 | 0.068 | 15 | 5 |
| 3 | 1.00 | −0.014 | 0.082 | 0.050 | 7 | 3 |
| 4 | 1.00 | +0.011 | 0.109 | 0.044 | 3 | 1 |

**Log consumption**: h=0.50 −0.047, h=0.75 −0.027, h=1.00 −0.018, h=1.50 −0.105, h=2.00 −0.155, h=3.00 −0.375.

**Poverty rate**: h=0.50 +0.024, h=0.75 +0.003, h=1.00 −0.015, h=1.50 +0.016, h=2.00 +0.041, h=3.00 +0.170.

**The estimates are monotone in the bandwidth and go to zero as "close" becomes strict.** The large negative
numbers appear only at `h ≥ 2`, where the kernel admits every competitive road regardless of distance and
`ATT̂` degenerates to a raw cross-sectional level gap — colluded roads run through poorer districts, which is
exactly the level difference a DiD removes.

Kernel makes little difference at tight h (income h=1.00: uniform +0.004, Epanechnikov +0.000) and matters
only where support has already failed (h=3.00: −0.463 vs −0.296).

`dist(1)` gives the same picture: income +0.007 (h=0.20), +0.013 (h=0.50), −0.039 (h=1.00);
consumption +0.010, −0.029, −0.090; poverty +0.031, +0.064, +0.070.

Event time is flat (S=2, h=1.0, income): k=0 −0.033, k=1 +0.084, k=2 +0.048, k=3 −0.057, k=4 +0.019.

### 3.1 Leave-one-comparison-road-out (S=2, h=1.0)

| outcome | full | −LP-1-2008 | −LP-11-2007 | −LP-12-2016 | −LP-8-2007 | −LP-9-2008 |
|---|---|---|---|---|---|---|
| income | +0.004 | +0.078 (n8) | **−0.155 (n4)** | +0.014 (n12) | −0.101 (n6) | +0.004 (n13) |
| consumption | −0.018 | +0.029 (n8) | −0.108 (n4) | −0.018 (n12) | −0.038 (n7) | −0.018 (n13) |
| poverty | −0.015 | −0.015 (n13) | −0.028 (n3) | −0.015 (n13) | +0.009 (n8) | −0.034 (n12) |

Removing one competitive road swings income from +0.078 to −0.155 and cuts the supported treated roads from
13 to 4. There is no stable estimate to report.

### 3.2 Overlap rule flips the sign

Dropping contested districts instead of assigning them to the nearest road leaves **4** competitive groups,
of which 2 are usable, and gives income −0.095 (h=0.75, n=4), −0.090 (h=1.00, n=6); consumption −0.131,
−0.089; poverty +0.088, +0.040. A first-order design choice the method forces on us moves the answer from
zero to roughly the matched-DiD magnitude. That is what insufficient support looks like.

---

## 4. The paper's own falsification tests

### 4.1 Remark 3.2 — close comparison groups must agree after treatment

Share of one-way F tests across close comparison groups rejecting equality of post-period means:

| h | income | consumption | poverty | median p (income) |
|---|---|---|---|---|
| 0.50 | 0.00 | 0.00 | 0.00 | 0.80 |
| 0.75 | 0.00 | 0.07 | 0.00 | 0.66 |
| 1.00 | 0.04 | 0.05 | 0.11 | 0.66 |
| 1.50 | 0.50 | 0.27 | 0.27 | 0.13 |
| 2.00 | 0.58 | 0.51 | 0.44 | 0.03 |
| 3.00 | **0.95** | **0.95** | **1.00** | 0.00 |

Read this carefully. Remark 3.2 says that *true* close comparison groups must agree after treatment. We do
not know `G*`; we estimate it very noisily from tiny groups. A high post-treatment discrepancy rate is
therefore equally consistent with misclassifying which groups are close — which the held-out test in 4.2
shows is happening — as with a violation of the identifying assumptions. So this is evidence that
Beyond-PT cannot be run here, **not** additional evidence against the causal effect. What it does rule out
is reporting the `h ≥ 1.5` estimates as if they were Beyond-PT estimates: at those bandwidths the method's
own internal consistency check fails, so whatever they measure, it is not the object the method targets.

### 4.2 Held-out pre-period

Groups are selected on `t*−1` and `t*−2`; the same estimator is then applied at `t*−3`, which played no part
in selection. Under Assumption 6 the population distance is zero for a close group, so the held-out gap
should also be near zero.

| outcome | h | gap at t*−1 | gap at t*−2 | **gap at t*−3 (held out)** |
|---|---|---|---|---|
| income | 0.50 | +0.017 | −0.004 | **−0.176** |
| income | 0.75 | +0.043 | +0.004 | **−0.162** |
| income | 1.00 | +0.010 | −0.039 | **−0.121** |
| consumption | 0.75 | −0.052 | −0.086 | −0.042 |
| consumption | 1.00 | −0.028 | −0.071 | −0.015 |
| poverty | 1.00 | −0.036 | −0.027 | −0.045 |

**Income fails.** Catchments matched to within a hundredth of a log point in the two selection years sit
12–18 log points apart in the immediately preceding year. Closeness in income does not generalise one year
back, so `Ĝ*` is fitting sampling noise and Proposition 4's consistency does not hold at these catchment
sizes. Consumption and poverty pass: their held-out gaps track the selection-period gaps.

This is independent corroboration of the earlier lead-by-lead diagnostic, where income alternated sign
across `k = −4, −3, −2` while consumption and poverty did not. Pre-treatment income around these roads is
too volatile relative to catchment size to support level matching.

---

## 5. Benchmark against the existing designs

Post-treatment effect, k ∈ {2,3,4}.

| design | income | consumption | poverty | support |
|---|---|---|---|---|
| canonical matched baseline | −0.144 (0.032) | −0.114 (0.033) | +0.068 (0.020) | 43 pairs, 8 roads, N=4,257 |
| tighter caliper (g4) | −0.168 (0.053) | −0.160 (0.041) | +0.109 (0.026) | 18 pairs, 6 roads, N=1,506 |
| no replacement | −0.078 | −0.087 | +0.064 | 9 pairs, 9 roads, none significant |
| **Beyond-PT, h=1.00, S=2** | **+0.004 (0.076)** | **−0.018 (0.067)** | **−0.015 (0.033)** | **13 treated, 4 cmp roads** |
| **Beyond-PT, h=0.75, S=2** | **+0.023 (0.078)** | **−0.027 (0.074)** | **+0.003 (0.042)** | **9 treated, 3 cmp roads** |
| Beyond-PT, h=2.00, S=2 | −0.189 (0.061) | −0.155 (0.051) | +0.041 (0.029) | 15 treated, 5 roads — **fails Remark 3.2** |
| Beyond-PT, nocontest, h=1.00 | −0.090 | −0.089 | +0.040 | 6 treated, **2** cmp roads |

---

## 6. What this does and does not establish

**Does not establish that the household effect is zero.** Beyond-PT compares post-treatment *levels*; the
matched design compares *changes*. Different estimands, different assumptions, no requirement to agree. A
level comparison resting on two to five donor catchments, one of which contains a single district, is very
noisy, and selecting donors on estimated pre-period levels at these catchment sizes attenuates toward zero
mechanically. Reading `+0.004` as a refutation would be a mistake.

**Does establish three things.**

1. **The competitive-road pool cannot support an identification-strategy-robust design.** Never more than
   five distinct comparison roads carry weight, 75% of colluded roads have no close comparison, and the
   whole exercise leans on LP-11-2007 and LP-8-2007 — the same concentration the matched design already has.
   Enlarging the donor pool is not a refinement here, it is a precondition.

2. **No bandwidth in this design delivers a usable −14%.** The bandwidths that generate an effect of that
   size fail Remark 3.2 at rejection rates of 50% to 95%, so they are not producing Beyond-PT estimates at
   all. This is a statement about what this estimator can deliver here, not about the size of the true
   effect, which the matched DiD estimates under different assumptions.

3. **Income is the weakest of the three outcomes, and now for a second independent reason.** Catchments
   matched on two pre-treatment years diverge by 12–18 log points in a third. Consumption and poverty pass
   the same test. If any of the three household outcomes should be presented with more caution, it is income.

**Recommendation.** Do not add this as a headline design. It belongs in the appendix as a support diagnostic:
the distance matrix, the support frontier table, and the Remark 3.2 rejection rates. Its honest contribution
is a clean statement of the design's real constraint — the number of independent competitive road catchments —
which is the same constraint the no-replacement exercise and the HonestDiD breakdown values already point to.
