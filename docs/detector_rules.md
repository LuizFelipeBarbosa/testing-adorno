# Detector rules

How regex detectors are written, scored and reported. Committed and tagged `concepts-v1` together with `docs/concepts.md`, `docs/codebook_v2_supplement.md` and `annotation/split.csv`, before any detector pattern exists. The git history is the record of that order.

## What had already been seen

These rules are not a pre-registration in the full sense. When they were written, the first round of results was known: every estimate in `reports/results.json`, all 269 comments matched by the old rules, the comments behind the failed harmony-and-form measure, and the handful of comments coded as specific about the music. The choice of concepts, the new codes and the thresholds below were made with that knowledge. What is fixed in advance is the scoring: which items are held out, what counts as good enough, and what may be reported at each level.

## Yardstick

A detector is scored against the model raters' consensus codes (`docs/codebook.md` and `docs/codebook_v2_supplement.md`) for the concept's yardstick as given in `docs/concepts.md`. An item whose yardstick field is unresolved between raters is left out of that concept's scoring and counted.

A yardstick field is itself only trusted if the author's blind codes agree with it: Cohen's κ of at least 0.6 on the blind sheet's probability items. Between 0.4 and 0.6 the detector's scores are reported with a caveat. Below 0.4 the concept is not scored. Where the field is too rare on the blind sheet to estimate κ, scores are reported and labelled "yardstick not human-validated".

## Split

`annotation/split.csv`, produced by `split.py` with a fixed seed.

- **Development:** all 269 items of the old-regex stratum (their texts are printed in earlier reports), plus a random half of each other stratum.
- **Held-out:** the other half of each of the six other strata: a probability sample of the 84,547 comments the old rules did not match, with weights N_h / n_h recomputed for the half.
- Halves are drawn within stratum and script group.
- The Portuguese and Korean supplement sample is halved the same way and is used only to score patterns in those languages.

Pattern writers see the unlabelled corpus, the development items with their codes, `docs/concepts.md` and the two coding guides. They do not see held-out codes, the sample frame, the split file, `reports/` or `article/`.

## Scoring

Held-out scoring is run once, on the commit tagged `detectors-v1`, and its output hash is recorded. A pattern changed after that is reported next to the original score, never in place of it, unless a new held-out sample is drawn.

Per concept, on held-out, weighted to the non-R corpus:

- precision, recall and F1 with 95% intervals;
- separately for top-level comments and replies;
- separately for English and Spanish (and for Portuguese and Korean from the supplement);
- again leaving out wordless comments, and again leaving out held-out items whose normalised text also occurs among development items.

Number of held-out positives: 30 or more, "estimated"; 10 to 29, "indicative"; fewer than 10, "not estimable".

## Reporting tiers

| Tier | Condition on held-out | What may be reported from the detector |
|---|---|---|
| A | Precision at least 0.80 and recall at least 0.60, with lower interval bounds of at least 0.70 and 0.45; at least 30 positives; English and Spanish precision within 0.10 of each other, and recall likewise | Corpus-wide prevalence; comparisons by song and by language |
| B | The precision condition holds; recall fails or is not estimable | Counts of verified hits, as lower bounds |
| C | Otherwise | Nothing beyond its scores. The sample estimate stands alone. |

A detector's scores are published whatever its tier.

For a Tier A concept, three numbers are given side by side:

1. the direct sample estimate from the coded sample (the anchor);
2. the raw number of detector hits in the corpus (description only);
3. a difference estimate: exact coded counts in the old-regex stratum, plus detector hits among the other 84,547 comments, plus the weighted sum over held-out of (yardstick − detector). This is unbiased whatever the detector's quality, and is narrower than the direct estimate only if the detector tracks the yardstick.

Per-song and per-language comparisons carry the caveat that language and artist are confounded in this corpus.

## Rare concepts

For concepts with too few positives to score (those marked "retrieve then verify every hit" in `docs/concepts.md`):

1. Broad retrieval patterns are written on development data.
2. They are run on the full corpus.
3. Every hit is coded by two independent rater passes under the same coding guides. If a concept's patterns return more than 1,500 hits, a random sample of 1,500 is coded and the verified count is estimated with an interval.
4. The author confirms the positives, not blind, and this is stated.
5. Reported: the verified count as a lower bound; the words "recall unknown"; and a ceiling taken from the upper interval bound of the direct sample estimate.

## Circularity check

Detectors are tuned to, and scored on, codes assigned by one model. As an independent check, the author codes, without knowing which is which, the held-out items where detector and yardstick disagree for each Tier A or B concept, mixed with an equal number where they agree. The share of disagreements in which the author sides with the detector is reported.

## Critic threads

The "turning on critics" test does not select threads by regex. Every top-level comment with at least one stored reply is coded for stance; every stored reply under the critical ones is coded; and two control parents per critical parent, matched on song and number of replies, are coded the same way. Rule 4a of `docs/decision_rules.md` (as clarified in the addendum) is applied unchanged, with a bootstrap over threads, once for all critical parents and once for parents whose ground is sameness or industry. The criticism detector is then scored against this census.
