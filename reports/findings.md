# Findings

Status: **provisional**. Every estimate below comes from the model raters' consensus on the 1,999-comment sample. The author's 150 blind codes are not in yet, so no verdict has passed its agreement gate. Numbers are from `reports/results.json`; rules are from `docs/decision_rules.md` and `docs/decision_rules_addendum.md`.

"TLNT" means top-level comments with at least one letter (an estimated 16,391 of the 18,050 top-level comments, the sum of the sample weights in that domain). Ranges such as "0.5–0.6%" give the estimate with unresolved rater disagreements counted out and in; intervals are 95%.

## The short version

1. **The original hypothesis tested the wrong claim.** Adorno does not say critical comments are impossible ("On Popular Music", pp. 44, 45, 47). Finding them refutes nothing.
2. **The regex pipeline did not measure what it claimed.** Its "counter-evidence" label, `FORMAL_RESISTANCE`, matched 166 comments, none of which says anything specific about the music. The five critique labels together are right 55% of the time and find about 5% of the criticism that is there.
3. **What the comments look like, measured properly:** about 1 top-level comment in 200 says anything specific about how the music sounds. Nine in ten positive comments mention no musical feature. A third are emotional release or belonging; about 2% argue anything. Criticism exists (3.6%) and half of it is bare dislike.
4. **That picture matches what Adorno described, and the match is cheap.** His account absorbs almost any pattern of comments. Only two of his statements could have been contradicted here; neither clearly was.

## Verdict per claim

| # | Adorno's claim | What was measured | Result | Verdict (provisional) |
|---|---|---|---|---|
| 1 | Most listeners hear by recognition and do not follow the music (p. 39) | Share of TLNT saying something specific and checkable about the music (MUSIC ≥ 2) | 0.5–0.6%, interval 0.2–1.4% (9 of 933 sampled) | Consistent (upper bound below 5%) |
| 1b | Standardization is perceptible (p. 45) | Comments calling the song a copy or noting a resemblance | Model-coded: resemblance is the main mode of 4.6–5.4% of TLNT | Not yet verified: needs one human-coded case |
| 2 | Music is "largely a social cement" (p. 39) | Release + Belonging versus Argument, among TLNT | 33.6–34.4% (interval 29.9–38.3%) versus 1.7–2.5% (interval 1.1–3.8%) | Consistent |
| 3 | Two types: "rhythmically obedient" and "emotional" (pp. 40–42) | Emotional and bodily responses among TLNT | Emotional 6.7–7.5%; bodily 0.6–1.5% | Descriptive only |
| 4a | Fans turn on critics (p. 44) | Replies that disagree with a critical parent: attack the person or answer the claim? | Only 11 such replies in the sample (8 attack the person) | Not informative: fewer than 50 cases |
| 4b | "Corny", revenge after plugging, self-mockery (pp. 43–46) | none | n/a | Not testable |
| 4c | Acceptance is not unilateral (p. 45) | Share of TLNT that are negative or mixed | 3.6%, interval 2.5–5.3% | Not informative until one case is human-verified; then consistent |
| 5a | Fan mail: "No musical item was mentioned" (1945) | Share of positive TLNT that mention no musical element | 88.6%, interval 85.3–91.1% | Consistent (lower bound above 80%) |
| 5b | Fan mail: "no criticism was offered" (1945) | Share of TLNT that are negative or mixed | 3.6%, interval 2.5–5.3% | Not informative (between the 2% and 10% thresholds) |
| 5c | Fan mail repeated the announcer's phrases (1945) | Duplicate and template measures | See below | Descriptive only |
| 6 | Listeners speak "mainly about melody and rhythm… rarely or never about harmony and form" (p. 28, n. 1) | Among TLNT mentioning melody, rhythm, instrumentation, harmony or form | Harmony or form: 45%, interval 29–61% (22 of 73) | Rule says "in tension"; see the caution below |

### Caution on rule 6

The pre-set rule returns "in tension", and that verdict should not be used. Reading the 22 comments behind it shows why: 21 were coded FORM because they name a section ("The intro goes really hard!", "nice bridge in the middle", "El outro wow..."). Only one mentions harmony. Naming a section and reacting to it is not talk about musical form in Adorno's sense; it is closer to what he predicts on p. 18, stronger reactions "to the part than to the whole". The fault is in how I wrote the code for FORM, which let any mention of a section count. This judgement was made after seeing the result, so it is reported as a failed measurement, not as a finding either way.

What does stand as description: among TLNT, voice (2.8%) and lyrics (2.7%) are the elements mentioned most, then rhythm (1.0%), section names (1.0%) and instrumentation or production (0.9%). Melody is almost never named (0.1%), and harmony essentially never (one comment in the sample).

### The suggestive result that did not reach its threshold

Rule 4a had too few cases for a verdict, but one comparison in it is large: of the 19 sampled replies under a critical parent comment, 8 attack another commenter (48%, interval 21–76%), against 3.5% (interval 2.4–5.2%) of replies under non-critical parents. A study that sampled critical threads on purpose could test this properly.

## What the comments are

Top-level comments with words (primary mode, by family):

| Family | Share | Interval |
|---|---|---|
| Immediate reaction (unreasoned evaluation, resemblance, lyric quote or timestamp) | 49.1–49.9% | 45.1–53.9% |
| Belonging (roll-calls, greetings, fandom, devotion to the artist) | 26.3–27.1% | 22.8–30.9% |
| Other (jokes, chat, spam) | 14.9–15.7% | 12.2–18.8% |
| Release (emotional or bodily response) | 7.3–8.1% | 5.5–10.4% |
| Argument (reasons, analysis, interpretation) | 1.7–2.5% | 1.1–3.8% |

Replies are a different kind of text: 42% Belonging (mostly answers to roll-calls), 37% conversation and other, 2–3% Argument. Only 9–10% of replies are about the song at all.

Stance among TLNT: 55.5% positive, 40.9% none, 2.3% negative, 1.4% mixed. Of the negative or mixed ones, about half give no ground (bare dislike) and about a third name a specific fault.

Specificity about the music among TLNT: 90.6% nothing; 7.9% name an element and evaluate it; 1.0% interpret the lyrics; 0.5–0.6% say something specific; none in the sample relate parts to the whole (upper bound 0.5%).

## How standardized the comments are (`standardization.py`, full corpus)

- Without a length floor, 28.4% of rows share their exact text with another row. The largest groups are "me", "yo", "❤", "yes" and "same" (sizes in `reports/generated/top_clusters.json`), almost all of them replies.
- Those replies answer a few posts: 20 parent threads hold 23.3% of all replies (15,587 of 66,766).
- Among texts of 30 or more characters, 4.35% are exact repeats, but only 1.00% repeat a different author. Most long repeats are one account reposting.
- Near-duplicates across authors: 1.44% of eligible rows. Shared templates across authors (dates and numbers masked): 4.89%.
- Emoji-only: 7.87% of rows.
- There is no comparison corpus, so none of this says whether these levels are high or low for YouTube.

## The regex pipeline, measured

All 269 regex matches were coded as part of the sample.

| Label | Matches | Meet the label's criterion | Precision |
|---|---|---|---|
| STANDARDIZATION | 81 | 52 | 64% |
| COMMODIFICATION_MARKET_LOGIC | 14 | 3 | 21% |
| REGRESSIVE_LISTENING | 7 | 2 | 29% |
| AFFECTIVE_PREPACKAGING | 3 | 0 | 0% |
| PSEUDO_INDIVIDUALIZATION | 1 | 1 | 100% |
| Five critique labels pooled | 104 comments | 57 | 55% |
| FORMAL_RESISTANCE | 166 | 0 | 0% |

Criterion for the critique labels: about this song or artist, with a negative or mixed stance. Criterion for `FORMAL_RESISTANCE`: about this song or artist and says something specific about the music.

Recall: the five critique labels find 4.9% (interval 3.0–6.3%) of the corpus's negative or mixed comments about the song or artist. `FORMAL_RESISTANCE` matched 1 of the 19 sampled comments that say something specific about the music, and that one is not about the song.

So the published "0.32%" was neither a floor nor a ceiling on anything: about half of it was praise mislabelled as counter-evidence, and the rules missed roughly 95% of the criticism.

## Limits, in order of importance

1. **Comments are not listening.** Commenters are a self-selected minority writing public text after the fact, the kind of evidence Adorno said to distrust. A low share of analytical comments fits inattentive listening and fits attentive listeners who do not write analysis under music videos.
2. **The corpus is a truncated convenience scrape.** Popularity-sorted, about 1,000–1,250 top-level comments per video, 15 songs, one snapshot; deleted and moderated comments are missing. Estimates describe these 84,816 stored rows and nothing wider.
3. **No comparison corpus.** Nothing here can be attributed to pop music as opposed to YouTube comment sections in general.
4. **The instrument is a language model, and validation is thin.** Two passes by the same model agree closely (κ 0.88–0.95 on the main dimensions, lower on some single elements such as melody at 0.70), which shows consistency, not correctness. Validation rests on one human coder who knows the hypotheses, and it is not done yet.
5. **Rare categories.** The main estimate rests on 9 sampled comments. It supports "well under 5%" and does not support a precise rate.
6. **Consistency is cheap.** Adorno hedges ("most", "largely"), and his essay explains acceptance, enthusiasm, mockery and resistance alike. The ledger in `docs/adorno_claims.md` found two statements comments could contradict. Rule 6 was one and its measurement failed; the other (acceptance is not unilateral) is met.
7. **Some rules were clarified after labelling.** See the addendum for what had been seen at that point.

## Still to do

- Author codes the 150 items in `annotation/human/blind_sheet.csv`, saved as `blind_labels.csv`, then confirms the 16 items in `music_audit_sheet.csv`. Re-running `estimates.py` then applies the agreement gates.
- Radio-essay quotations were recovered in fragments from the web page; each needs checking against the print text before publication.
