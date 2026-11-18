# Decision rules: clarifications

Written on 2026-11-18, after `docs/decision_rules.md` was tagged (`codebook-v1`) and after both rater passes were complete, but before any weighted estimate or rule verdict had been computed.

Implementing the rules exposed gaps and ambiguities in their wording. They are settled here. This is a departure from fixing everything in advance, and the article must say so.

What had been seen when this was written: the unweighted agreement between pass A and pass B for each dimension, and the raw number of items each pass coded MUSIC 2 or 3 (15 and 19 of 1,999). No weighted prevalence, no rule outcome, no human labels and no comment text from the sample had been seen. Each choice below was made on logical grounds, and where two readings were possible the one less favourable to a clean verdict was taken.

## Agreement gate

1. The gate uses human-versus-consensus Cohen's κ on the 110 probability items, unweighted. The design-weighted version is reported next to it.
2. Governing dimension per rule: rule 1 uses MUSIC ≥ 2 (binary); rule 2 uses mode family; rule 4a uses `relation` and `attacks_person`; rules 4c and 5b use stance; rule 5a uses stance and MUSIC (five levels, quadratic-weighted κ); rule 6 uses each element as a binary.
3. If the governing dimension has κ below 0.4, the rule's verdict is replaced by "not reportable: agreement too low". Between 0.4 and 0.6 the verdict is given with a caveat (the "family level" wording applies only to MODE). At 0.6 or above it is given plainly.
4. If the governing dimension is too rare in the human set to estimate κ (fewer than 10 human positives), the verdict is computed from the model consensus and labelled "model-coded; too rare for human agreement". For MUSIC ≥ 2 the human-confirmed count from the non-blind audit is reported beside it as a lower bound, together with the number of items in the 110 that the human coded MUSIC ≥ 2 and the model did not.

## Rule 4a

- "Rate of `attacks_person` under critical parents" means the rate among all replies whose parent is NEG or MIXED, matching the baseline's definition among all replies whose parent is POS or NONE.
- "Replies" means all replies, including trivial ones, in both groups.
- If the DISMISS-or-BOTH lower bound is above 50% but the `attacks_person` comparison does not hold, the verdict is "not informative". "Consistent" needs both.
- The sample-size guard (fewer than 50 such replies) is checked first.

## Rule 4c

Evaluated in this order: "in tension" if the upper bound is below 0.5%; otherwise "consistent" if at least one human-coded item in the blind set is a top-level, non-trivial comment with stance NEG or MIXED; otherwise "not informative". (The original "lower bound above 0" is always true under the interval method used and is dropped.)

## Rules 1b and 4c: "human-verified"

A case counts as human-verified when the author's own code for that item meets the condition, in the blind set or, for MUSIC, in the non-blind audit. Until then rule 1b is "not yet verified".

## Rule 6

The sample-size guard is checked first. VOICE and LYRICS shares are reported among TLNT comments that mention any element.

## Regex baseline

The criteria in `docs/decision_rules.md` do not distinguish between the five critique labels, so recall cannot be defined per label. Reported instead:

- Precision per label, as defined.
- Pooled precision for the five critique labels together.
- Pooled recall for the five critique labels: of all comments in the corpus that are about this song or artist (OBJECT M or A) with stance NEG or MIXED, the weighted share matched by any of the five labels. Numerator from stratum R; denominator from all strata, R included.
- Recall for `FORMAL_RESISTANCE`: of all comments with MUSIC ≥ 2, the weighted share matched by that label.

## Gate details settled during implementation

Three points above were still undefined when implemented. The stricter reading was taken in each case, before any estimate had been looked at:

- "Too rare" (fewer than 10 human positives) applies only to yes/no dimensions: MUSIC ≥ 2, `attacks_person`, and each element. Multi-category dimensions have no single positive category.
- Where a rule has several governing dimensions (rules 4a, 5a, 6), the worst outcome decides. Rule 6 is gated on all seven elements, although its verdict uses five.
- If κ cannot be computed for a reason other than rarity, the verdict is kept and labelled "agreement undefined".
- Rule 1b can be verified only by blind-set codes: the MUSIC audit does not record FORM or MODE.
