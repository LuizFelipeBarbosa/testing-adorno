# Detector rules: departures

Departures from `docs/detector_rules.md` (tag `concepts-v1`), recorded as they are made and before the results they affect are computed.

## Critic threads

1. **Second pass on parents is partial.** The first rater pass coded all 3,475 reply-bearing top-level comments. The second pass re-coded the 163 that the first pass found critical, plus a random 350 of the others. A parent counts as critical only if both passes say so (160 do; 3 were set aside). The random 350 give the rate at which the first pass missed critical parents.
2. **Replies per thread are capped at 150.** Three threads have more stored replies than that (the largest has 987); coding them whole would make a single rater batch of several hundred items. The first 150 stored replies of each are coded and 2,073 replies are left out. Results are also reported without the largest 5% of threads.
3. **Controls.** Two per critical parent, same song, coded positive or neutral, nearest in stored reply count: 320 in all, with no song running short.

## Unresolved codes in yardsticks

Made after the first yardstick prevalences (`supplement.concept_yardsticks` in `reports/results.json`) had been seen, and before any detector pattern was written.

Until this change, a field on which the raters disagreed and no third pass settled it was allowed to take any value the codebook allows when a yardstick was evaluated. For the yardsticks that read the secondary mode (`MODE or MODE2 = X`), which raters agree on least, this made many items unresolved for concepts that neither rater had proposed: an item coded MODE2 = EMO by one pass and none by the other counted as possibly RESEMBLE, BODY and QUOTE as well.

From now on, in yardsticks only, an unresolved field may take only the values its raters actually gave (pass A's, pass B's, and pass C's where a third pass coded the item). An item is unresolved for a concept only if those values give different answers. Where a pass did not code the item at all, the field may still take any allowed value. Consensus is unchanged; it now also records, for each unresolved field, the values the passes gave (`annotation_data.consensus_candidates` and `supplement_candidates`).

The decision rules of `docs/decision_rules.md` are not affected: their shares still let an unresolved field take any allowed value, and the `rules`, `descriptive`, `agreement` and `regex_baseline` sections of `reports/results.json` are byte-identical before and after. Only `supplement.concept_yardsticks` changed. Items unresolved for each concept among the 1,999 sampled (before → after): 3 recognition and resemblance 160 → 7; 4 emotional release 157 → 13; 5 bodily response 167 → 1; 6 belonging and roll-calls 14 → 7; 8 part over whole 160 → 7; 15 analysing the music 3 → 1; every other concept unchanged.

## Reporting tiers

Settled before any real detector pattern existed (only the placeholder worked example was in `detectors/`).

1. **The gap.** The table in `docs/detector_rules.md` defines Tier B as "the precision condition holds; recall fails or is not estimable". A detector with good precision that misses Tier A for another reason (fewer than 30 positives with recall meeting its thresholds, or English and Spanish more than 0.10 apart) met neither the A row nor the B row as written, and would have fallen to C below detectors with worse recall.
2. **Resolution.** Tier B is: the precision condition holds and the detector is not Tier A, whatever the reason (recall fails, recall not estimable, fewer than 30 positives, or English/Spanish parity). What may be reported from a Tier B detector is unchanged: counts of verified hits, as lower bounds.
3. **The precision condition** is precision of at least 0.80 with a lower interval bound of at least 0.70. English/Spanish parity is a condition of Tier A only, not part of the precision condition.

## Rare concepts: second pass is partial

Recorded before any retrieval search was run on the corpus. The rule said every hit is coded by two independent rater passes. Instead, the first pass codes every retrieved candidate, and the second pass codes the candidates that the first pass made an instance of any retrieval concept, plus a random 300 of the rest. A candidate counts as verified only if both passes make it an instance. The random 300 give the rate at which the first pass missed instances; those misses are estimated, not recovered. Raters are not told which search retrieved a candidate, and every candidate is coded afresh, including those already in the coded sample.
