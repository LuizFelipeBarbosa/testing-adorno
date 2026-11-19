# Conversation analysis: rules

Fixed before any thread is coded as a whole, and tagged `dialogue-v1` together with `docs/codebook_dialogue.md`.

## The claim under test

The author's hypothesis: individual comments are mostly not critical, but conversations become critical when read as dialogue. Put testably: there are threads whose exchange, taken together, says something critical that no single comment in the thread says on its own.

This is the testable form of what the first version of the essay called "collective decoding".

## What had been seen when this was written

The per-comment results for the sample and the critic-threads census, including: replies are individually no more argumentative than top-level comments; under critical top-level comments, replies that disagree mostly go after the person; and counts of census threads containing a reasoned counter or a criticizing reply. No thread had been coded as a whole.

## Population and sample

**Conversation threads:** top-level comments with at least 3 stored replies, written by at least 2 different people, in which at least one person speaks more than once (the author of the top-level comment replying counts). There are 939.

A stratified probability sample of 200 threads, by number of stored replies (3–9, 10–29, 30 or more) and by whether the top-level comment was coded critical in both census passes. Critical-parent threads are oversampled. Weights are N_h / n_h within strata; estimates are for the 939 conversation threads.

Raters see the top-level comment and the first 25 stored replies, with speakers labelled by letter. Longer threads are cut there, and this is recorded.

Two independent rater passes. A code on which they disagree is unresolved and counted both ways, taking only the two values its raters gave.

## Definitions

From the codes in `docs/codebook_dialogue.md`:

- **Critical thread:** `thread_critique` is not empty, or `thread_music` is 2 or 3, or `thread_reasons` is BOTH_SIDES.
- **Emergent:** the thread is critical in a way no single comment is. At least one of:
  - *emergent critique:* `thread_critique` contains a code that `single_critique` does not;
  - *emergent specificity:* `thread_music` is 2 or 3 and `single_music` is below 2;
  - *emergent argument:* `thread_reasons` is BOTH_SIDES and `single_reasons` is not.

The three kinds are reported separately. Emergent argument is the weakest: it means a case and a counter-case were exchanged, not that the thread reached a critique.

## Decision rule

Among conversation threads, with 95% intervals:

| Result | Reading |
|---|---|
| Lower bound of the emergent share above 10% | Consistent with the hypothesis |
| Upper bound below 2% | Against the hypothesis: conversations add almost nothing to what single comments say |
| Otherwise | Indeterminate |

The same is reported for emergent critique and emergent specificity together, leaving out emergent argument. If only emergent argument clears the bar, the finding is "conversations debate", not "conversations become critical", and is reported that way.

Reported alongside, as description:

- the share of conversation threads that are PARALLEL, RESPONSIVE and SUSTAINED;
- among threads with disagreement about the song, how it is carried on (REASONS, PERSONAL, BOTH);
- the share of critical threads that are critical only through a single comment.

## Limits stated in advance

- Threads are truncated: about 1,000–1,250 top-level comments per video were collected, not all stored replies were retrieved, and threads are read to 25 replies.
- "Conversation" is defined by who posts, not by reply-to links, which the data does not record.
- The rater is a language model, both passes are the same model, and no human has coded any thread.
- Bearing on Adorno: he expects group talk around hits (fan clubs, "the inside story", p. 25) and expects resistance to surface as attacks on critics (p. 44). A positive result here shows that argument and critique occur in exchanges under music videos. It does not show how anyone listens.
