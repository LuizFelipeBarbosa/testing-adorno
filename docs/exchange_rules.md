# Critical exchanges: rules

Fixed before any exchange is coded, and tagged `exchanges-v1` together with `docs/codebook_exchange.md` and `annotation/exchange/search_patterns.yaml`.

This test was added after the conversation analysis (`docs/dialogue_rules.md`) had been run and read. It is post hoc and is reported as such.

## The claim under test

The conversation analysis asked whether a thread, read whole, voices a critique that no single comment in it voices. In 200 sampled conversation threads it found none.

That test left two things open, and the author raised both:

1. **Its critique was narrow.** It counted three claims: sameness, false difference and promotion. Adorno's critique is also of the system the music is made in: its commodity character, the concentration of control, and listeners' dependence. Those are added here, with the treatment of artists as a further code that is not in his two texts.
2. **It counted only critique that no single comment contains.** A critique that one speaker starts and others take up, extend or force the critic to defend was counted as nothing new. The weaker form of the hypothesis is tested here: where critique appears, it is built in the exchange between speakers.

## What had been seen when this was written

Everything in `reports/findings.md`, including the conversation result (no emergent critique in 200 threads), the verified comments for concepts 12 to 14, and the census of critic threads. No exchange had been coded with the guide used here.

## Which exchanges are read

This is a search followed by coding of everything found. It is not a probability sample, so it gives counts that are floors and shares that describe the exchanges found.

**Candidate comments**, in threads whose top-level comment is stored with at least one stored reply:

- (a) comments both retrieval passes accepted as voicing standardization, pseudo-individualization or the commodity critique (concepts 12, 13, 14);
- (b) comments matching the search patterns in `annotation/exchange/search_patterns.yaml`, which cover talk about the industry, music made as a product, the treatment of artists, and listeners' taste;
- (c) top-level comments that both census passes coded as critical on the ground of copying or of the industry;
- (d) the top-level comment of each thread in the conversation sample for which either pass recorded a critique or the topic INDUSTRY.

**Exchanges.** A thread with at most 40 stored replies is one exchange, shown whole. In a longer thread each candidate comment gets a window from 10 replies before it to 25 after it; a candidate that is the top-level comment gets the first 25 replies. Windows that overlap or touch are merged, and a merged window longer than 60 replies is split into consecutive parts of at most 60 replies, which is recorded. Each window or part is one exchange and is shown after the top-level comment, with a marker for replies left out.

Raters are not told which comment was the candidate, or that there was one. In a window that was not merged, the candidate is always the eleventh reply shown; raters are not told this either. The two passes read the exchanges in different orders.

Two independent rater passes. A code on which they disagree is unresolved and counted both ways, taking only the two values its raters gave.

## Definitions

From the codes in `docs/codebook_exchange.md`:

- **Critical exchange:** `critique` is not empty.
- **System critique:** `critique` contains PROMOTION, COMMODITY, CONTROL, LABOUR or DEPENDENCE. FALSE_DIFFERENCE and SAMENESS are reported beside it. LABOUR is also reported alone, because it is not a claim of Adorno's two texts.
- **Emergent:** `critique` contains a code that `single_critique` does not.
- **Built in dialogue:** emergent, or `development` is EXTENDED_OTHER. A second speaker supplies part of the critique.
- **Developed:** `development` is EXTENDED_SAME or EXTENDED_OTHER.
- **Arises in a reply:** `first_in` is REPLY.

## Reading the result

Among critical exchanges, the share built in dialogue, with a 95% interval from a bootstrap over threads (2,000 replicates):

| Result | Reading |
|---|---|
| Lower bound above 50% | Consistent with the hypothesis: where critique appears, it is mostly built between speakers |
| Upper bound below 20% | Against it: critique is mostly the work of single comments |
| Otherwise | Indeterminate |

The same is reported for exchanges voicing a system critique.

Reported alongside, as counts and as shares of critical exchanges:

- each critique code;
- emergent, developed, repeated only, and arising in a reply;
- the number of speakers taking part in the critique;
- how those who reject the critique answer it (REASONS, PERSONAL, BOTH);
- the same for conversation threads only (`docs/dialogue_rules.md`, "Population and sample").

## Limits stated in advance

- **The search favours single comments.** Candidates under (a) and (c) are comments already coded critical on their own, so exchanges found through them contain a single-comment critique by construction. Only candidates under (b) can lead to an exchange where no single comment is critical. The share that is emergent is therefore biased downward; the share built in dialogue less so, since it also counts a critique that others extend.
- **Recall is unknown.** Critical exchanges that contain none of the candidate comments are not read.
- **Threads are incomplete:** about 1,000 to 1,250 top-level comments per video were collected, not all replies were retrieved, there are no reply-to links, and long threads are read in windows. A critique that runs across two parts of a split window is read as two exchanges.
- **The rater is a language model**, both passes are the same model, and no person has coded any exchange.
- **The thresholds are the author's.** A majority is the natural reading of "critique is built in conversation"; 20% is an arbitrary lower mark.
- **Bearing on Adorno.** He expects the commodity character to be perceptible (OPM p. 45) and expects group talk around hits. A positive result shows that commenters build such critiques together under music videos. It does not show how anyone listens, and it does not contradict him.
