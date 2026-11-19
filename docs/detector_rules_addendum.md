# Detector rules: departures

Departures from `docs/detector_rules.md` (tag `concepts-v1`), recorded as they are made and before the results they affect are computed.

## Critic threads

1. **Second pass on parents is partial.** The first rater pass coded all 3,475 reply-bearing top-level comments. The second pass re-coded the 163 that the first pass found critical, plus a random 350 of the others. A parent counts as critical only if both passes say so (160 do; 3 were set aside). The random 350 give the rate at which the first pass missed critical parents.
2. **Replies per thread are capped at 150.** Three threads have more stored replies than that (the largest has 987); coding them whole would make a single rater batch of several hundred items. The first 150 stored replies of each are coded and 2,073 replies are left out. Results are also reported without the largest 5% of threads.
3. **Controls.** Two per critical parent, same song, coded positive or neutral, nearest in stored reply count: 320 in all, with no song running short.
