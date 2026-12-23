# Review of the housing work, 2026-12-23

What has to change for each piece to hold up at a strong venue. Covers the valuation-model paper and the
Compton and Lynwood analysis. Based on the code, plans and result files in this repository. Prior papers
were checked by abstract and selected passages, not read in full, unless the plan says otherwise.

| Piece | Compared against | Rigor now | Novelty now | Largest gap |
|---|---|---|---|---|
| Valuation-model audit | FAccT; *Journal of Urban Economics*, *Regional Science and Urban Economics* | Strong process, no result yet | Weak as framed | The headline mostly follows from a published measure |
| Compton and Lynwood | *Cityscape* Data Shop | Good for that venue | Modest and specific | Prices are assessor values, not checked against recorded sales |

Economics is judged mainly by journals, so "top conference" applies to the audit only if it is written for
a computing audience such as FAccT.

## 1. Valuation-model audit

**What is already strong.** Labels are blinded, the script refuses real ones until the plan is final, there is a
held-back confirmation period, and claims that failed checks were withdrawn in writing. Keep all of it.

**The headline is close to arithmetic.** With log errors the prediction cancels. A model's disparity
against assessed value equals its disparity against sale price minus the assessment gap. Avenancio-León and
Howard (2022) already estimate that gap. A changed verdict therefore mostly reports how large a known gap is
beside a threshold. Juni et al. (arXiv 2607.07852) already show a fairness verdict changing with the reference
label, and Ambrose et al. (2026) show the size of a racial gap in appraisals depends on the benchmark.

**The evidence is thin.** Two models and two group comparisons in one county give four verdicts, and they are
not independent. Adding models does not help, because the gap between benchmarks does not involve the model.
Adding counties does.

**Clustering is the main statistical problem.** With placebo maps that keep neighbors together, a verdict
changes for 28% of model results, and for 15% when larger areas are resampled.

### Changes, most important first

1. **Change the claim.** Ask what size of disparity an audit can resolve, given benchmark disagreement and
   clustered neighborhoods. The result is a number per setting and a rule for reporting "cannot tell". On the
   development period, rotated maps already suggest about 0.056 log points for Black versus White tracts and
   0.080 for Hispanic versus White, for the sale-versus-assessed gap. The plan's threshold is 0.02.
2. **Test published estimates against that limit.** Take disparity estimates from existing valuation-model
   studies and report which are larger than the limit for a comparable setting. This gives readers something
   they cannot get from the algebra.
3. **Choose the estimand before the inference.** "These neighborhoods differ by this much" needs only sampling
   error. "The difference goes with race" needs a comparison with other clustered patterns. The plan mixes
   the two. State the first as primary and the second as secondary, or the reverse, but do it before
   any real label is used.
4. **Fix the intervals.** Resample larger areas as the main version, add a spatial standard error, and report
   within-region comparisons. Show by simulation, with a known gap added, that the chosen interval covers
   at its stated rate and how much power it has.
5. **Add counties.** Target three or more with recorded sale prices and different assessment rules. If only one is
   available by 2027-03-15, present it as a case study and say so in the title or abstract.
6. **Justify each benchmark.** The assessed value is two tax years old, so a reviewer may call it a strawman.
   Document who uses each benchmark, for what decision, and with what lag. Show the one-year value next to it.
7. **Address the known alternatives.** Income, credit and housing quality differ between areas; only sold homes are
   seen; and it is not obvious whether overvaluation helps or hurts an owner. Each needs a test
   or a plain limit on the claim.
8. **Compare with a real tool.** Include the assessor's own public model, which is still not built here.

**Decision needed.** The earlier plan compared the San Gabriel Valley with South LA. The draft uses Cook County
because it publishes sale prices, and because California's Proposition 13 makes assessed value unusable as a
benchmark (`Q5-PROP13-GAP.md`). That is a sound reason, but it changes the paper and should be
decided on purpose, not inherited from a draft.

## 2. Compton and Lynwood

This suits a data and methods note. It is not a top-journal economics paper as designed: it is
descriptive, covers two similar cities, and identifies no causal effect. Stretching it to be one would cost more
than it returns.

New check, `analysis/price_percentile_check.py` (sampling error and the round-value filter):

| City | Debt ratio | Multiple of cap | 95% interval | Filter off | Homes a cap-level household can carry |
|---|---|---|---|---|---|
| Compton | 30% | 1.58x | 1.55 to 1.61 | 1.52x | 1.6% |
| Compton | 43% | 1.10x | 1.08 to 1.13 | 1.06x | 11.8% |
| Compton | 50% | 0.95x | 0.93 to 0.97 | 0.91x | 39.5% |
| Lynwood | 30% | 1.67x | 1.57 to 1.72 | 1.51x | 1.1% |
| Lynwood | 43% | 1.16x | 1.10 to 1.20 | 1.06x | 6.6% |
| Lynwood | 50% | 1.00x | 0.94 to 1.03 | 0.91x | 24.6% |

Intervals cover sampling of homes only, not error in the price proxy or the inputs. At 30% the
result is firm. At 43% it holds in both cities but shrinks to 6% over the cap without the filter. At
50% it is gone in Compton and undecided in Lynwood.

### Changes, most important first

1. **Check the price proxy.** Match a sample of homes to recorded sale prices, or compare the distribution with
   HMDA property values in the same tracts, and report the error.
2. **Lead with the share of homes within reach**, by debt ratio. It uses every home and does not depend on
   choosing the 25th percentile.
3. **Always state the debt ratio and its type.** The engine uses housing costs only. Lender limits of 45% to 50%
   usually count all debts.
4. **Describe the Lynwood run modestly.** The plan was fixed first, which is good practice. But Lynwood is close to
   Compton and only the labels were compared, so it shows the result carries over to one similar city.
5. **Do not call the engine check a validation.** In `analysis/hmda_validation.py`, the check divides the engine's
   required income by actual income using each buyer's own loan. That must land near the implied housing ratio over
   0.30, because both sides use the same payment formula. It tests the code, not the model. The useful
   evidence in that file is the ratio buyers actually carry.
6. **Limit one sentence.** The reports say that if a household at the cap cannot buy, no eligible household can.
   That holds only for the four-person cap and ignores larger households, which have higher caps, and savings.
7. **Clean up the retired figure.** `STATUS.md` still reports that 91% to 94% of assistance need is an income gap,
   which was dropped as a headline on 2026-11-27.

## 3. Order of work

1. Decide the valuation paper's claim and geography. Everything else depends on them.
2. Settle the estimand and intervals, then get a methods reader to review the plan before any real label is used.
3. Check the Compton price proxy, since the analysis freezes on 2027-04-01.
4. Look for a second and third county until 2027-03-15, then stop.

## Limits of this review

No real group result was computed or seen. The closest preprints were not read in full, so novelty statements mean
"not found in these searches".
