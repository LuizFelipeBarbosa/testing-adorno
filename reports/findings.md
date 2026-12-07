# Findings

Status: **checked by the owner where a check exists.** Every figure was coded by a language model. The owner has since coded 150 comments blind, and every first-round verdict passed the agreement check unchanged. The thread, conversation and exchange codings have no human check (see "Status").

This file reports what the rebuilt study found and replaces the first-round findings. Every number is listed with its source file in `reports/findings_numbers.json` and checked by `check_article.py reports/findings.md reports/findings_numbers.json`.

## The short version

1. **The comment sections are mostly praise that names nothing musical, and belonging.** About half of top-level comments with words are positive and name no feature of the music: 49.2% (45.2–53.2%). Roll-calls, greetings and fan talk make up 27.6–27.7% of all comments. Saying anything specific about how the music sounds is about one top-level comment in two hundred: 0.52% (0.22–1.33%).
2. **Adorno's account fits this, and the fit is cheap.** Of the first round's pre-set rules, three returned "consistent", one returned "in tension" from a measure that turned out not to measure form, and the rest were "not informative", "not yet verified", "not testable" or descriptive. His essay explains enthusiasm, criticism and mockery alike, so consistency confirms little.
3. **On what listeners talk about, his "rarely or never about harmony and form" fits; "mainly about melody" does not.** Talk about harmony or form is in 0.06% (0.03–0.54%) of top-level comments with words, melody is almost never named, and voice and lyrics lead. The harmony-and-form measure was built after the first one failed, so this is a post hoc test.
4. **Commenters do voice his critique, rarely.** At least 261 comments say the music is samey or copied, at least 72 object to promotion, at least 9 say an artist's individuality is manufactured. These are floors with unknown recall. Adorno expects such comments; they are not counter-evidence.
5. **Fans do turn on critics, but the pre-set test did not reach a verdict.** Replies under critical comments attack the person far more often than replies under other comments: 28.9–31.1% of replies against 4.9–6.4%. The pre-specified verdict is "not informative"; a third rater pass added afterwards turns it "consistent".
6. **Conversations did not become critical.** The owner's hypothesis that criticism emerges in dialogue is "indeterminate" under its pre-set rule; no sampled thread produced a critique that no single comment made.
7. **Regex mostly failed.** Of the pattern detectors scored once on held-out data, one per concept and one per musical element, only the roll-call detector met the bar for corpus-wide counts.

## Status: what the owner has checked

| Check | What it is | Result |
|---|---|---|
| Blind sheet | 150 sampled comments coded by the owner without seeing the model codes. Sets the agreement gate (Cohen's κ, a measure of agreement beyond chance) | Done. κ between the owner and the model: stance 0.84, MUSIC 0.87, object 0.82, mode 0.70, attacks on a person 0.92. The stance of the comment a reply answers is weak, 0.30. Every first-round verdict passes the gate unchanged |
| MUSIC audit | The owner confirms, not blind, each sampled comment the model coded as specific about the music | Done: 14 confirmed |
| Circularity check | Blind: every held-out item where the roll-call detector and the model codes disagree, plus as many where they agree | Done. Of 66 disagreements the owner sided with the detector in 17. Of 66 agreements the owner agreed in 62. Against the owner's answers the detector's precision is about 0.88 and its recall 0.83 (indicative, no interval) |
| Retrieval confirmation | The owner confirms, not blind, each verified instance of the rare concepts | Done: 707 of 823 confirmed. Bodily response 143, ambivalence 145, voicing standardization 238, pseudo-individualization 9, commodity critique 61, analysing the music 83, harmony or form talk 28 |
| Detector yardsticks | The agreement gate applied to the codes each detector was scored against (`reports/detector_yardstick_gate.json`) | Seven yardsticks are human-validated, harmony-or-form talk passes with a caveat, turning on critics fails (κ below 0.4), and the rest are too rare or read a code that is not on the blind sheet. Only the roll-call detector stays reportable |
| Radio-essay quotations | The quotations from "A Social Critique of Radio Music" were recovered from a web page in fragments and must be checked against the 1945 print text | Pending |
| Census, conversation and exchange codings | Coded by two model passes | No human check exists |

The counts under "Part 2 results" are those both model passes accepted. The owner-confirmed counts are the ones in the table above and in the article.

## How to read the numbers

- **The sample.** 1,999 comments drawn at random within groups (strata) from the 84,816 stored comments. Each was coded by two independent passes of a language model under `docs/codebook.md` and `docs/codebook_v2_supplement.md`, with a third pass where they disagreed. Estimates are weighted back to the corpus.
- **The yardstick.** For each concept, the combination of codes that defines it (`docs/concepts.md`, mapped in `yardstick.py`). A "direct sample estimate" is the weighted share of sampled comments that meet the yardstick.
- **Populations.** "All comments" means all 84,816 stored comments, replies and wordless ones included. "TLNT" means top-level comments with words: top-level comments with at least one letter in any script. "Replies with words" is the same for replies. The three give very different shares, so each figure says which it uses.
- **Intervals.** Every interval is 95%. A figure such as "4.8–5.3% (3.4–7.3%)" (concept 3, TLNT) means 4.8% if comments the raters could not agree on are counted out, 5.3% if they are counted in, and an interval from 3.4% to 7.3% that covers both. For very rare categories the interval method adds a small prior count to every stratum, which pushes the interval up; the interval can then lie entirely above the point estimate (concept 13 among all comments: 0.03% (0.05–0.57%)).
- **Detectors.** Regex pattern sets written to find a concept. "Precision" is the share of a detector's hits that meet the yardstick; "recall" is the share of yardstick comments the detector finds. Both are measured on the "held-out" half of the sample, which the pattern writers never saw.
- **Tiers.** Set in advance in `docs/detector_rules.md`. Tier A (precision at least 0.80, recall at least 0.60, enough positives, similar in English and Spanish) allows corpus-wide counts. Tier B allows counts of verified hits. Tier C allows nothing beyond the detector's own scores.
- **Lower bounds.** For rare concepts, broad searches retrieved candidates and two rater passes verified them. A verified count is a floor: the searches miss an unknown number ("recall unknown").
- **Pre-specified and post hoc.** A verdict is pre-specified when its rule was committed before the data it judges were coded. Anything else is post hoc and is marked so where it is reported.

## What Adorno does and does not claim

The 17 concepts are defined from his text in `docs/concepts.md`; the quotations and how strongly each is put are in `docs/adorno_claims.md` (the ledger).

- **He describes listeners** (Part 1 of the concepts): enthusiasm without musical content, recognition, emotional and bodily response, belonging, fans doing the promotion, reaction to parts over wholes, claims that an artist is different, hostility to critics, ambivalence.
- **He does not say critical listeners are impossible.** His essay expects criticism and absorbs it: resistance survives as spite, mockery is neutralised, and seeing through the system need not change anything. "It is the paradox of the situation that it is almost insuperably difficult to break through this thin veil." (OPM p. 47). So Part 2, commenters who voice his critique or analyse the music, is description, not refutation. The essay must not be set up to claim otherwise.
- **Only two statements commit him to something comments could contradict** (ledger, section 3). One is that "neither the material itself nor observation of the listeners supports the assumption of such unilateral acceptance." (OPM p. 45). The other: "Listeners to popular music speak mainly about melody and rhythm, sometimes about instrumentation, rarely or never about harmony and form." (OPM p. 28 n. 1).
- **Most of his claims cannot be tested with comments**: how attentively people listen, what they feel, what music does to them. `docs/concepts.md`, "Not operationalised", lists them. Comments show what a self-selected minority wrote, not how anyone listened.

## The 17 concepts in one table

Direct sample estimates are from `reports/results.json` (`supplement.concept_yardsticks`). Detector scores are held-out scores from `reports/detector_eval.json`: precision / recall, with the number of held-out positives in brackets; their intervals are under "How far regex got". Verified counts are from `reports/retrieval_results.json`, with the sample's interval converted to comments by the same file (share × 84,816).

| # | Concept: what counts | All comments | TLNT | Verified at least (sample's range, comments) | Detector: precision / recall (positives) | Tier |
|---|---|---|---|---|---|---|
| 1 | Enthusiasm that names no musical item: positive, no element of the music mentioned | 29.4% (26.9–32.2%) | 49.2% (45.2–53.2%) | | 0.69 / 0.54 (302) | C |
| 2 | Repeated formulas: text or template also posted by another author | no yardstick; see "How standardized the comments are" | | | no detector | |
| 3 | Recognition and resemblance: says the song sounds like something else | 1.7–1.8% (1.3–2.8%) | 4.8–5.3% (3.4–7.3%) | | 0.48 / 0.33 (29) | C |
| 4 | Emotional release: reports an emotional effect or personal meaning | 4.0–4.3% (3.2–5.7%) | 7.4–7.8% (5.7–10.0%) | | 0.60 / 0.22 (70) | C |
| 5 | Bodily response: dancing, working out, driving to it | 0.43–0.44% (0.27–1.18%) | 0.69–0.72% (0.29–1.66%) | 191 (226–998) | 0.35 / 0.14 (8) | C |
| 6 | Belonging and roll-calls: who is here, where from, fan-group talk | 27.6–27.7% (25.0–30.7%) | 13.7–14.1% (11.1–17.1%) | | 0.82 / 0.90 (150) | **A** |
| 7 | Fans doing the promotion: calls to stream, view counts as targets | 3.9% (2.9–5.3%) | 4.7% (3.2–6.7%) | | 0.62 / 0.74 (30) | C |
| 8 | Part over whole: timestamp, bare lyric quote, or one section reacted to | 3.3–3.5% (2.6–4.7%) | 8.2–8.5% (6.4–10.9%) | | 0.91 / 0.63 (60) | C |
| 9 | Asserting this artist is different: "real music, unlike the rest" | 0.34% (0.28–0.91%) | 1.3% (0.8–2.4%) | | no correct hit / none found (7) | C |
| 10 | Turning on critics: attacking critics instead of answering them | 0.51% (0.29–1.30%) | 0.43% (0.13–1.25%) | | no correct hit / none found (4) | C |
| 11 | Ambivalence: both positive and negative about the song | 0.44% (0.37–1.02%) | 1.4% (0.8–2.5%) | 164 (313–866) | 0.16 / 0.15 (17) | C |
| 12 | Voicing standardization: negative because it is samey or a copy | 0.28% (0.21–0.93%) | 0.08% (0.05–0.55%) | 261 (175–788) | 0.79 / 0.65 (7) | C |
| 13 | Voicing pseudo-individualization: an artist's distinctiveness is manufactured | 0.03% (0.05–0.57%) | none of 933 sampled (up to 0.47%) | 9 (41–486) | no positives held out | C |
| 14 | Voicing the commodity critique: objects to labels, marketing, plugging | 0.23–0.24% (0.16–0.88%) | 0.04% (0.02–0.51%) | 72 (132–746) | 0.15 / 0.11 (3) | C |
| 15 | Analysing the music: says something specific and checkable about the sound | 0.15% (0.13–0.70%) | 0.52% (0.22–1.33%) | 93 (113–589) | 0.17 / 0.86 (7) | C |
| 16 | Talking about harmony or form: chords, key, how parts are arranged | 0.03% (0.05–0.57%) | 0.06% (0.03–0.54%) | 33 (42–487) | 0.74 / 0.59 (3) | C |
| 17 | Elements named (one row each): voice | 0.82% (0.65–1.52%) | 2.8% (1.9–4.3%) | | 0.34 / 0.42 (17) | C |
| | melody | 0.07% (0.08–0.62%) | 0.12% (0.06–0.60%) | | 1.00 / 0.67 (3) | C |
| | rhythm or beat | 0.38% (0.34–0.93%) | 1.0% (0.7–1.8%) | | 0.90 / 0.85 (20) | C |
| | instruments or production | 0.35% (0.30–0.91%) | 0.94% (0.58–1.78%) | | 0.62 / 0.85 (13) | C |
| | harmony (includes vocal harmonies) | 0.03% (0.05–0.58%) | 0.01% (0.01–0.48%) | | 1.00 / 1.00 (1) | C |
| | form (includes a section merely named) | 0.25% (0.22–0.81%) | 1.0% (0.6–2.0%) | | 0.48 / 0.89 (11) | C |
| | lyrics | 1.3% (1.1–2.2%) | 2.7% (1.9–4.0%) | | 0.53 / 0.26 (39) | C |

Notes on the table:

- For concept 10 the yardstick differs by level: for replies it is a reply that dismisses a negative parent, for top-level comments any personal attack, whoever the target. The proper test is the census below.
- Element rows count a mention only when something is said about the element, so a bare "the vocals." is not counted.
- These concept estimates let a disputed code take only the values its raters gave (`docs/detector_rules_addendum.md`). The first-round rules let it take any allowed value, so the same quantity can differ slightly between the two: analysing the music is 0.52% (0.22–1.33%) here and 0.52–0.57% (0.21–1.40%) under rule 1.
- None of the 17 concept estimates has a pre-set pass or fail threshold. They are description. The verdicts are those of the first-round rules, the census and the conversation analysis.

## Part 1 results: the listener behaviour Adorno describes

### Pre-specified verdicts (first round, rules tagged `codebook-v1`)

These rules were committed before any comment was coded (`docs/decision_rules.md`), with clarifications written after the two rater passes but before any estimate (`docs/decision_rules_addendum.md`). All are on TLNT. "Consistent" never means "confirmed".

| Rule | Adorno's statement | Measure | Result | Pre-specified verdict |
|---|---|---|---|---|
| 1 | Most listeners do not follow the music (OPM p. 39) | Share specific about the music (MUSIC level 2 or 3) | 0.52–0.57% (0.21–1.40%) | Consistent (upper bound below 5%) |
| 1b | Standardization is perceptible (OPM p. 45) | At least one human-verified comment calling the song a copy or noting a resemblance | 9 human-verified comments | Consistent |
| 2 | Music is "largely a social cement" (OPM p. 39) | Release + Belonging against Argument (primary mode) | 33.6–34.4% (29.9–38.3%) against 1.7–2.5% (1.1–3.8%) | Consistent |
| 3 | Two types, "rhythmically obedient" and "emotional" (OPM pp. 40–42) | Emotional and bodily responses (primary mode) | Emotional 6.7–7.5% (5.0–9.7%); bodily 0.6–1.4% (0.2–2.7%) | Descriptive only |
| 4a | Fans turn on critics (OPM p. 44) | In the sample: replies disagreeing with a critical parent | Only 11 such replies | Not informative (fewer than 50); tested properly by the census |
| 4b | "Corniness", revenge once plugging stops, forced and self-mocking enthusiasm (OPM pp. 43–46) | None | Not measured | Not testable: one snapshot of current hits |
| 4c | Acceptance is not "unilateral" (OPM p. 45) | Share negative or mixed | 3.6% (2.5–5.3%) | Not informative until one such comment is human-verified; then consistent |
| 5a | Fan mail: no musical item mentioned (1945) | Share of positive comments naming no musical element | 88.6% (85.3–91.1%) | Consistent (lower bound above 80%) |
| 5b | Fan mail: no criticism offered (1945) | Share negative or mixed | 3.6% (2.5–5.3%) | Not informative (between 2% and 10%) |
| 5c | Fan mail repeated the announcer's phrases (1945) | Duplicate measures | See "How standardized the comments are" | Descriptive only |
| 6 | "rarely or never about harmony and form" (OPM p. 28 n. 1) | Among TLNT naming melody, rhythm, instruments, harmony or form: share naming harmony or form | 45.1% (28.9–61.4%), 22 of 73 sampled | "In tension"; the measure failed (below) |

**Rules 4c and 5b pull in opposite directions**, as `docs/decision_rules.md` notes in advance ("What these rules cannot reach"). A negative share between 2% and 10% fits the 1941 essay and does not fit a literal transfer of the 1945 fan mail; neither is contradicted.

### Caution on rule 6

**Rule 6 failed as a measurement.** Reading the comments behind it after the result showed that 21 of the 22 were coded FORM because they named a section ("The intro goes really hard") and nothing more; one mentioned harmony. The code let any named section count as talk about form. This judgement was made after seeing the result, so the "in tension" verdict stays in the record but should not be used either way. The replacement measure (concept 16) is reported under Part 2 as a post hoc test.

### What the concepts show (description)

- **Enthusiasm without musical content dominates.** It is 49.2% (45.2–53.2%) of TLNT and 23.7% (20.5–27.2%) of replies with words. Of the positive TLNT, 88.6% name no musical element (rule 5a).
- **Belonging is the main activity of replies:** 34.0% (30.4–37.9%) of replies with words, against 13.7–14.1% (11.1–17.1%) of TLNT. Answers to roll-calls alone are 32.7% (29.0–36.6%) of replies with words. The detector-based count is under "How far regex got".
- **Emotional release**, 7.4–7.8% (5.7–10.0%) of TLNT, is far more common than **bodily response**, 0.69–0.72% (0.29–1.66%). The emotional yardstick includes joy and memories, so it does not isolate the release whose content, for Adorno, "can only be frustration".
- **Part over whole**, 8.2–8.5% (6.4–10.9%) of TLNT, mostly means timestamps, bare lyric quotes and a named section. Naming a section and reacting only to it is 5.1% (3.6–7.1%) of TLNT. Timestamping is also a platform habit.
- **Recognition and resemblance**, 4.8–5.3% (3.4–7.3%) of TLNT, and **fans doing the promotion**, 4.7% (3.2–6.7%), are each about one top-level comment in twenty.
- **Asserting that this artist is different** is rare: 1.3% (0.8–2.4%) of TLNT. So are **turning on critics** in the sample, 0.51% (0.29–1.30%) of all comments, and **ambivalence**, 1.4% (0.8–2.5%) of TLNT with at least 164 verified comments in the corpus. Ambivalent and negative comments together are what rule 4c counts.
- **Elements named.** Among TLNT, voice (2.8%) and lyrics (2.7%) are named most, then rhythm (1.0%), a named section (1.0%) and instruments or production (0.94%). Melody is almost never named (0.12%) and harmony essentially never (1 sampled comment). Voice and lyrics are not in Adorno's list.

None of this can show why commenters write this way, whether the enthusiasm is "standardized" in his sense, or how anyone listened.

## Part 2 results: commenters who voice his critique or analyse the music

Part 2 is not a test by counter-example. Adorno says standardisation is "not so hidden as to be imperceptible altogether" (OPM p. 45) and that seeing it changes little (OPM p. 47), so a commenter who calls a song formulaic makes a kind of remark his account already expects. The one Part 2 count that bears on a statement he could have got wrong is concept 16.

### Pre-specified verdicts

Only two Part 2 counts had a pre-set rule. Concept 15 (analysing the music) is the measure of rule 1, "consistent" above. Rule 1b, that standardization is perceptible, needs one human-verified case and is "consistent". Concepts 12 to 16 have no thresholds: their counts are description.

### Counts

Rare concepts were counted by "retrieve then verify". Broad searches pulled 2,779 candidate comments from the corpus. A first rater pass coded all of them; a second pass coded every candidate the first pass accepted plus a random 300 of the rest. A comment is verified only if both passes accept it. Recall is unknown.

| # | Concept | TLNT (sample) | Verified at least | Sample's range in comments | Search precision (verified / coded) | Found only by other searches |
|---|---|---|---|---|---|---|
| 12 | Voicing standardization | 0.08% (0.05–0.55%) | 261 | 175–788 | 0.60 (237 / 393) | 24 |
| 13 | Voicing pseudo-individualization | none sampled | 9 | 41–486 | 0.03 (1 / 33) | 8 |
| 14 | Voicing the commodity critique | 0.04% (0.02–0.51%) | 72 | 132–746 | 0.28 (64 / 232) | 8 |
| 15 | Analysing the music | 0.52% (0.22–1.33%) | 93 | 113–589 | 0.08 (93 / 1,179) | 0 |
| 16 | Talking about harmony or form | 0.06% (0.03–0.54%) | 33 | 42–487 | 0.35 (19 / 55) | 14 |

The same procedure found at least 191 comments of bodily response and at least 164 of ambivalence (Part 1).

What the counts say:

- **Voicing standardization** is the most common form of the critique: at least 261 comments, against a sample range of 175–788. Many of these accuse a song of copying one particular other song, which is a plagiarism charge more than Adorno's point about a type of music; the results do not separate the two. Most criticism gives no reason at all. Among the 160 critical top-level comments of the census, both rater passes coded 89 as bare dislike and 12 as calling the song a copy or samey.
- **Voicing pseudo-individualization** almost never happens: 9 verified comments, 8 of them found by other searches. Its code is also the least reliable: the two rater passes agreed at κ 0.50 on the sample.
- **The commodity critique** is rare (72 verified). Some of it accuses fraud (bought views), which assumes unbought popularity would be genuine, close to the opposite of Adorno's view; the results do not separate that subset.
- **Analysing the music** is rare: at least 93 comments in the corpus, 0.52% (0.22–1.33%) of TLNT. The search's precision was low (0.08): most comments with technical words say nothing checkable.

### Harmony and form (post hoc test of OPM p. 28 n. 1)

The `form_talk` code replaced the failed FORM measure. It was written and frozen (tag `concepts-v1`) after the first-round results, including the comments behind the failed rule 6, had been seen, and no threshold was set for it. Everything in this subsection is therefore post hoc.

- Talk about harmony or form (chords, key, how parts are arranged) is 0.06% (0.03–0.54%) of TLNT, 3 of 933 sampled, with at least 33 verified comments in the corpus. Two of them: "5 bars per phrases instead of typical 4 bar phrases" and "Extremely similar the Pussycat Dolls Song:BUTTONS. It's even in the same key."
- For comparison, rhythm is named in 1.0% (0.7–1.8%) of TLNT. The upper bound for harmony-or-form talk lies below the lower bound for rhythm.
- Read against "Listeners to popular music speak mainly about melody and rhythm, sometimes about instrumentation, rarely or never about harmony and form." (OPM p. 28 n. 1), the "rarely" part fits. "Mainly about melody" does not: melody is named in 0.12% of TLNT, and voice and lyrics, which he does not list, are named most. This describes commenters, not listeners.

## Turning on critics: the critic-threads census

Adorno: "Hence, they turn their hatred rather on those who point to their dependence than on those who tie their bonds." (OPM p. 44). The sample had too few cases (11), so a census was run (`docs/codebook_census.md`; rules in `docs/detector_rules.md`, "Critic threads", and its addendum).

**Design.** All 3,475 top-level comments with stored replies were coded for stance. A parent counts as critical (negative or mixed about the song) only if two passes agree: 160 do. Each got two control parents from the same song with a similar number of replies (320 in all). All 1,534 stored replies under critical and control parents were coded by two passes, up to 150 replies per thread (2,073 replies in three very long threads were left out). Rule 4a is applied unchanged. "Consistent" needs both (i) among replies that disagree with a critical parent, the share that attack the person (DISMISS or BOTH) has a lower bound above 50%, and (ii) personal attacks are more common under critical parents than under controls, with intervals that do not overlap. The intervals here describe variation between threads, not sampling error.

| Measure | Two passes (pre-specified) | With third pass (added afterwards) |
|---|---|---|
| Replies certainly in the domain (the rule needs at least 50) | 195 | 211 |
| (i) Disagreeing replies that attack the person | 55.5–73.5% (47.5–80.1%) | 66.8–68.2% (58.2–75.0%) |
| (ii) Personal attacks, replies under critical parents | 28.9–31.1% (20.6–47.9%) | 29.5% (20.9–46.9%) |
| (ii) Personal attacks, replies under control parents | 4.9–6.4% (1.8–11.0%) | 5.5% (2.0–9.5%) |
| Verdict | **Not informative**: (ii) holds, but the interval for (i) reaches below 50% | Consistent |

**The pre-specified verdict is "not informative".** The two passes left 43 replies unresolved, which widened (i). A third pass on the 386 disputed replies was added after the two-pass result had been computed. With it, (i) clears 50% and the verdict is "consistent". That second verdict is post hoc and must be reported as such. The same holds for the sensitivity checks: leaving out the largest 5% of threads, or the parents that were in the main sample, gives "not informative" on two passes and "consistent" with the third.

**The narrower test cannot be run.** Adorno's target is "those who point to their dependence", which the closest codes render as critics who call the song samey or industry-made. Only 15 parents qualify, with 7 disagreeing replies: "not informative" under both versions.

**Description (two passes).** Under critical parents, replies that take the song's side attacked the person in 65% of resolved cases (136 of 209). The first pass misses few critical parents: the second pass found 1 among 350 random non-critical ones.

What this cannot show: that the hostility is hatred turned away from "those who tie their bonds", or that it is particular to music. There is no comparison corpus.

## Conversations: does criticism emerge in dialogue?

**The hypothesis** is the owner's: single comments are mostly not critical, but conversations become critical when read as dialogue. Its testable form (`docs/dialogue_rules.md`, tag `dialogue-v1`, fixed before any thread was coded as a whole) is that some threads say something critical that no single comment in them says. A thread is "emergent" if, taken whole, it voices a critique, says something specific about the music, or argues both sides, where no single comment does.

**Design.** There are 939 conversation threads (at least 3 replies, at least 2 people, someone speaking twice). A stratified sample of 200, with critical-parent threads oversampled, was read to the first 25 replies and coded by two passes. The rule: a lower bound of the emergent share above 10% is consistent with the hypothesis; an upper bound below 2% is against it; anything else is indeterminate.

| Share of conversation threads | Estimate | Pre-specified reading |
|---|---|---|
| Emergent (any kind) | 3.4–4.5% (1.8–8.7%) | Indeterminate |
| Emergent critique or specificity (argument left out) | 0.00–0.60% (0.06–3.57%) | Indeterminate |
| of which emergent critique | 0 of 200 sampled (up to 2.43%) | |
| Emergent argument (a case and a counter-case exchanged) | 3.4–3.9% (1.8–7.9%) | |
| Critical in any way | 9.8–10.9% (6.5–16.5%) | description |

**The pre-specified verdict is "indeterminate" on both measures.** What emerges, when anything does, is argument, not critique: no sampled thread produced a critique that a single comment had not already made. Among critical threads, 58.9–67.7% are critical only through one comment. In most threads someone answers a reply once (77.4–85.0%); a sustained back-and-forth is rare (2.8–10.3%). The most common topic is the fans themselves (43.8–48.3%); the song is the topic of 19.0–20.8%.

Neither measure could read "against": their upper bounds, 8.7% and 3.57%, are above the 2% bar. Emergent critique alone has no rule of its own, and even there none in 200 sampled threads gives an upper bound of 2.43% under the interval method (see the limits). The rule is not retuned here.

## Critical exchanges: is critique built between speakers? (post hoc)

**Why it was added.** The conversation analysis counted three critiques (sameness, false difference, promotion) and only critique that no single comment contains. The owner pointed out that Adorno's target is also the system the music is made in, and that a critique one commenter starts and others extend was counted as nothing new. This test (`docs/exchange_rules.md`, `docs/codebook_exchange.md`, tag `exchanges-v1`) was written after the conversation result had been read. Its rules were fixed before any exchange was coded.

**Design.** A search of the whole corpus, then coding of everything found: threads containing a comment both retrieval passes accepted for concepts 12 to 14, threads matching a broad search for talk about the industry, music as a product, the treatment of artists and listeners' taste, critical census parents on the ground of copying or the industry, and conversation-sample threads with a critique. That gave 359 exchanges in 288 threads; long threads were read in windows around the candidate comments. Two passes coded seven critiques (the three above plus commodity, control, dependence and the treatment of artists, which is not in Adorno's two texts) and whether a later speaker adds a ground, an example or a further critique. "Built in dialogue" means a second speaker supplies part of the critique. The reading: a lower bound above one half supports the hypothesis, an upper bound below one fifth goes against it.

| | Exchanges, both passes | Reading |
|---|---|---|
| Voicing any critique | 211 | |
| Voicing a critique of the system | 70, in 64 threads | |
| of which promotion / commodity / control / dependence / treatment of artists | 24 / 20 / 20 / 14 / 6 | |
| A critique no single comment states (emergent) | none, in either pass | |
| Built in dialogue | 46 to 55; 20.6–31.4% of critical exchanges (15.3–37.6%) | Indeterminate |
| Built in dialogue, critique of the system | 27.3–46.2% (16.9–56.8%) | Indeterminate |
| One speaker voices the critique alone | 148 | |
| Rejected by going after the critic / with reasons alone | 45 / 16 | |

**The verdict is "indeterminate" on both measures, and well short of a majority.** No exchange voiced a critique that a single comment had not already stated, including among the 145 exchanges found only by the word search. Where critique appears it is mostly one commenter's; a second speaker adds to it in roughly a fifth to a third of critical exchanges.

**Cautions.** The search favours single comments: 191 of the critical exchanges were found through a comment already coded critical on its own. Recall is unknown, so the counts are floors. Both passes are the same language model and no person has coded any exchange.

## How far regex got

**Method.** Patterns in English, Spanish, Portuguese and Korean were written on the development half of the sample, which includes all 269 comments the old regex matched. They were scored once, at tag `detectors-v1`, on the 865 held-out comments. The output hash is recorded in `reports/detector_eval_record.json`, and the detectors have not changed since. Portuguese and Korean patterns were also scored on a separate held-out sample of 150 comments per language.

### Held-out scores

All detectors were scored once against the model codes; applying the human agreement gate afterwards (`reports/detector_yardstick_gate.json`) validates seven yardsticks, passes harmony-or-form talk with a caveat, fails turning on critics, and leaves the rest unvalidated (too rare or reading a secondary-mode code not on the blind sheet).

| Concept | Positives | Precision (interval), hits | Recall (interval), found | Tier | What failed |
|---|---|---|---|---|---|
| 1 Enthusiasm, no musical item | 302 | 0.69 (0.60–0.76), 180/252 | 0.54 (0.46–0.61), 180/302 | C | precision; recall; English and Spanish differ |
| 3 Recognition and resemblance | 29 | 0.48 (0.25–0.75), 14/26 | 0.33 (0.19–0.61), 14/29 | C | precision; recall; under 30 positives |
| 4 Emotional release | 70 | 0.60 (0.34–0.78), 30/40 | 0.22 (0.14–0.42), 30/70 | C | precision; recall |
| 5 Bodily response | 8 | 0.35 (0.15–0.78), 3/11 | 0.14 (0.09–0.64), 3/8 | C | too few positives |
| 6 Belonging and roll-calls | 150 | 0.82 (0.75–0.88), 127/170 | 0.90 (0.83–0.94), 127/150 | A | nothing |
| 7 Fans doing the promotion | 30 | 0.62 (0.40–0.77), 22/37 | 0.74 (0.49–0.86), 22/30 | C | precision; Spanish recall |
| 8 Part over whole | 60 | 0.91 (0.65–0.93), 42/53 | 0.63 (0.44–0.76), 42/60 | C | lower interval bounds only |
| 9 Asserting difference | 7 | 0.00 (0.09–0.86), 0/3 | 0.00 (0.08–0.74), 0/7 | C | too few positives; no correct hit |
| 10 Turning on critics | 4 | 0.00 (0.10–0.88), 0/1 | 0.00 (0.05–0.67), 0/4 | C | too few positives |
| 11 Ambivalence | 17 | 0.16 (0.11–0.70), 4/16 | 0.15 (0.11–0.69), 4/17 | C | precision; recall |
| 12 Voicing standardization | 7 | 0.79 (0.20–0.89), 5/6 | 0.65 (0.19–0.86), 5/7 | C | too few positives |
| 13 Voicing pseudo-individualization | 0 | 0.00 (0.10–0.87), 0/1 | no positives | C | no positives |
| 14 Voicing commodity critique | 3 | 0.15 (0.10–0.78), 1/4 | 0.11 (0.09–0.79), 1/3 | C | too few positives |
| 15 Analysing the music | 7 | 0.17 (0.11–0.54), 6/55 | 0.86 (0.22–0.90), 6/7 | C | precision; too few positives |
| 16 Harmony or form talk | 3 | 0.74 (0.13–0.90), 1/2 | 0.59 (0.13–0.88), 1/3 | C | too few positives |
| 17 Voice | 17 | 0.34 (0.17–0.71), 12/21 | 0.42 (0.20–0.78), 12/17 | C | precision; recall |
| 17 Melody | 3 | 1.00 (0.13–0.90), 2/2 | 0.67 (0.12–0.90), 2/3 | C | too few positives |
| 17 Rhythm | 20 | 0.90 (0.30–0.91), 17/20 | 0.85 (0.30–0.89), 17/20 | C | lower interval bounds; under 30 positives |
| 17 Instruments | 13 | 0.62 (0.22–0.84), 12/18 | 0.85 (0.24–0.90), 12/13 | C | precision; under 30 positives |
| 17 Harmony | 1 | 1.00 (0.13–0.90), 1/1 | 1.00 (0.13–0.90), 1/1 | C | too few positives |
| 17 Form | 11 | 0.48 (0.20–0.80), 9/14 | 0.89 (0.23–0.90), 9/11 | C | precision; under 30 positives |
| 17 Lyrics | 39 | 0.53 (0.26–0.77), 21/35 | 0.26 (0.16–0.60), 21/39 | C | precision; recall |

"Positives" are held-out comments that meet the yardstick: 30 or more counts as "estimated", fewer than 10 as "not estimable". With few positives an interval is very wide and can sit away from the point estimate.

### Why most detectors failed

- **Too few positives.** Most Part 2 concepts have fewer than 10 held-out positives, so no detector could pass, however good. This was expected for the "retrieve then verify" concepts.
- **Development scores did not carry over.** On the development half, which the pattern writers saw, several detectors looked strong: fans doing the promotion had precision 0.92 (held-out 0.62); asserting difference had precision 0.82 and recall 0.92 (held-out: no correct hit); voicing standardization had 0.88 and 1.00. These development figures are from `reports/generated/detector_eval_development.json`, a rebuilt file outside version control produced from the same detector files. The development half contains all the old-regex comments; the held-out half contains none.
- **Top-level comments and replies differ.** The enthusiasm detector has precision 0.83 on top-level comments and 0.60 on replies; part over whole has recall 0.71 and 0.52.
- **Languages differ.** Enthusiasm precision is 0.63 in English and 0.76 in Spanish; promotion recall is 0.84 in English and 0.36 in Spanish. In Portuguese and Korean the enthusiasm detector did about as well as overall (precision 0.78 and 0.80), but the roll-call detector did not (precision 0.70 in Portuguese and 0.38 in Korean, on 20 and 8 hits).
- **Close misses.** Part over whole (0.91 / 0.63) and rhythm (0.90 / 0.85) pass on their point estimates and fail on the lower bounds of their intervals.

### Belonging and roll-calls, the one Tier A detector

Tier A allows three figures side by side (`reports/detector_results.json`):

| Figure | Value |
|---|---|
| Direct sample estimate (the anchor), all comments | 27.6–27.7% (25.0–30.7%), that is 23,415–23,472 comments (21,185–26,002) |
| Raw detector hits (description only) | 24,164 comments (28.5%) |
| Difference estimate: detector hits corrected by the held-out sample | 22,035–22,122 comments (19,905–24,243), 23.5–28.6% of all comments |

The difference estimate's interval is 0.90 times as wide as the direct estimate's, so the detector adds a little precision. Two cautions. When held-out comments whose text also occurs in the development half are left out, precision falls to 0.77 (0.67–0.83), below the Tier A threshold of 0.80 (the tier itself is judged on the full held-out set): short roll-call answers such as "me" repeat across the corpus. And the yardstick reads the secondary-mode code, which is not on the blind sheet, so the blind sheet can fail it but cannot fully validate it (`evaluate_detectors.py --apply-yardstick-gate` reports this as "not human-validated", and the figures stay reportable with that label). Its main human anchor is instead the blind circularity check (`reports/circularity_results.json`, summarised in "Status" above): of 66 disagreements between detector and model codes, the owner sided with the detector in 17, and against the owner's answers the detector's indicative precision is about 0.88 and recall 0.83 (no interval).

**By song and language.** These are raw hit shares, not corrected estimates. Language and artist are confounded: six of the fifteen songs are by one Spanish-language artist, so a difference between languages may be a difference between songs, and the reverse.

| Song | Artist | All comments | Top-level | Replies |
|---|---|---|---|---|
| BAILE INoLVIDABLE | Bad Bunny | 48.5% | 21.4% | 52.7% |
| Don't Say You Love Me | Jin | 42.5% | 13.5% | 47.0% |
| La Plena | W Sound (Beéle Westcol Ovy On The Drums) | 40.5% | 9.4% | 50.9% |
| Ordinary | Alex Warren | 38.6% | 19.4% | 40.8% |
| The Fate of Ophelia | Taylor Swift | 34.1% | 12.5% | 36.8% |
| NUEVAYoL | Bad Bunny | 30.7% | 13.1% | 37.7% |
| VOY A LLeVARTE PA PR | Bad Bunny | 20.1% | 10.9% | 28.9% |
| like JENNIE | JENNIE | 19.5% | 8.2% | 21.7% |
| VeLDÁ | Bad Bunny ft. Omar Courtz & Dei V | 17.9% | 9.2% | 31.4% |
| DtMF | Bad Bunny | 17.4% | 11.4% | 21.1% |
| EoO | Bad Bunny | 17.0% | 10.4% | 23.1% |
| undressed | sombr | 9.3% | 4.5% | 15.0% |
| Man I Need | Olivia Dean | 8.7% | 7.4% | 9.9% |
| Sports car | Tate McRae | 3.4% | 4.7% | 2.5% |
| Golden | HUNTR/X | 2.5% | 5.1% | 2.2% |

| Detected language | Comments | All comments | Top-level | Replies |
|---|---|---|---|---|
| English | 27,772 | 13.0% | 9.8% | 14.1% |
| Spanish | 11,857 | 25.5% | 10.4% | 32.7% |
| Portuguese | 846 | 21.6% | 7.9% | 28.3% |
| Korean | 1,149 | 4.6% | 8.8% | 4.1% |
| Undetermined | 43,192 | 40.1% | 12.8% | 44.9% |

The spread between songs comes mostly from replies, that is, from how many roll-call threads a video's comment section happens to hold. 43,192 comments have no detected language, 36,645 of them replies. The Portuguese and Korean rows rest on a detector that scored poorly in those languages.

### The criticism detectors against the census

The rules said a criticism detector would be scored against the census. No such detector was built. Three concept detectors were scored instead against the census codes for all 3,475 reply-bearing top-level comments (first-pass codes, unweighted):

| Detector | Census code | Precision (interval), hits | Recall (interval), found |
|---|---|---|---|
| 11 Ambivalence | mixed stance | 0.15 (0.08–0.26), 10/66 | 0.42 (0.22–0.63), 10/24 |
| 12 Voicing standardization | negative or mixed, ground COPY | 0.45 (0.24–0.68), 10/22 | 0.83 (0.52–0.98), 10/12 |
| 14 Voicing commodity critique | negative or mixed, ground INDUSTRY (an approximate match, flagged in the file) | 0.00 (0.00–0.17), 0/20 | 0.00 (0.00–0.60), 0/4 |

The standardization detector finds most of the sameness criticism, but more than half its hits are something else. The other two are not usable.

### What the detectors may and may not be used for

Only the roll-call figures above are reportable. `reports/detector_results.json` also holds raw hit counts and difference estimates for every Tier C detector; the rules forbid publishing them, and the file marks each one not reportable. For Tier C concepts the direct sample estimate stands alone.

## The old pipeline, measured

The first version's regex labels matched 269 comments (0.32% of the corpus). All of them were coded as part of the sample (`reports/results.json`, `regex_baseline`; defects in `reports/pipeline_defects.md`).

- The "counter-evidence" label, `FORMAL_RESISTANCE`, matched 166 comments; 0 of them say anything specific about the music. 138 came only from five praise phrases such as "underrated" and "timeless".
- The five critique labels were right 55% of the time (57 of 104) and found 4.9% (3.0–6.3%) of the corpus's negative or mixed comments about the song or artist.
- The rules were English-only: 261 of the 269 matches are in English-coded rows, and Spanish-coded rows had none.

So the published rate was neither a floor nor a ceiling on anything: about half of it was praise mislabelled as resistance, and the rules missed most of the criticism.

## How standardized the comments are

Full-corpus duplicate measures (`standardization.py`; concept 2 and rule 5c):

| Measure | Share of rows |
|---|---|
| Exact text occurs elsewhere, no length floor (mostly short replies such as "me", "yes", "❤") | 28.4% |
| Same, texts of at least 30 characters | 4.35% |
| Same, repeated by a different author | 1.00% |
| Near-duplicates across authors | 1.44% |
| Shared templates across authors (numbers and dates masked) | 4.89% |
| Emoji only | 7.87% |

Replies concentrate under a few posts: 20 parent threads hold 23.3% of all replies (15,587 of 66,766). Most long repeats are one account reposting. Without a comparison corpus, none of this says whether these levels are high for YouTube, and the promotional text that would correspond to Adorno's "announcer" was not collected.

## Departures from the pre-specified rules

Each is recorded in the doc named; results that depend on one are marked where they are reported.

1. **Decision-rule clarifications after coding** (`docs/decision_rules_addendum.md`): written after both rater passes, before any estimate. They include dropping rule 4c's "lower bound above 0", which the interval method always meets.
2. **Concepts, new codes and detector thresholds were chosen after the first-round results had been seen** (`docs/detector_rules.md`, "What had already been seen"). Only the scoring procedure was fixed in advance.
3. **The failed harmony-and-form measure was replaced by `form_talk`** after the first-round result and the comments behind it had been seen. The rule 6 verdict was set aside after the fact.
4. **Disputed codes in yardsticks** may take only the values their raters gave. This was changed after the first yardstick estimates had been seen and before any pattern was written (`docs/detector_rules_addendum.md`). The first-round rules are unaffected.
5. **Tier B was redefined** to cover any good-precision detector that misses Tier A, before any real pattern existed (same addendum).
6. **Census, partial second pass on parents:** 163 critical plus 350 random parents were re-coded, not all 3,475. Replies were capped at 150 per thread.
7. **Census third reply pass, post hoc:** added after the two-pass result was computed; it changes the verdict from "not informative" to "consistent". The two-pass verdict is the pre-specified one.
8. **Census without a human gate:** the agreement gate cannot be applied, since no census item has human codes.
9. **No criticism detector:** the one the rules said would be scored against the census was never built; three concept detectors were scored instead, one against an approximate code.
10. **Retrieval, partial second pass:** the second pass coded the first pass's instances plus a random 300, not every candidate. This was recorded before any search was run. The owner's confirmation of verified instances is not blind, as the rules say.
11. **Critical-exchanges test, post hoc:** added after the conversation result had been read, with a wider list of critiques and a weaker measure (`docs/exchange_rules.md`). Its rules were fixed before any exchange was coded.

## Limits, in order of importance

1. **Comments are not listening.** Commenters are a self-selected minority writing public text after the fact, the kind of first-hand report Adorno said to distrust. A low share of analytical comments fits inattentive listening and fits attentive listeners who do not write analysis under music videos.
2. **The yardstick is a language model, and one model family.** Two passes of the same model agree closely (κ 0.88 on primary mode, 0.95 on stance, 0.70 on melody), which shows consistency, not correctness. Detectors were tuned to and scored on that same model's codes, which is why the circularity check matters. The human checks that exist rest on one coder who knows the hypotheses, and no person has coded the census, conversation or exchange sets.
3. **The corpus is a truncated, popularity-sorted scrape.** Each of the 15 primary video URLs stops between 977 and 1,258 top-level comments; there are 15 songs on 20 videos, one snapshot. Not every stored reply was retrieved, and deleted comments are missing. Estimates describe these 84,816 rows and nothing wider.
4. **No comparison corpus.** Nothing here can be attributed to popular music as opposed to YouTube comment sections in general: not the enthusiasm, not the hostility to critics, not the duplicates.
5. **Concepts and thresholds were chosen after the first-round results had been seen.** The held-out scoring and the census, conversation and retrieval procedures were fixed before their data were coded; the choice of what to measure was not.
6. **Lower bounds with unknown recall.** Verified counts are floors. The cross-search counts show the searches miss instances: for ambivalence, 74 of 164 verified comments came from other concepts' searches. Verified also means only that two model passes agreed. Reading a random draw of verified comments turned up some that a strict reading would reject, such as praise for this song that calls other music a money grab, counted as commodity critique. The owner's confirmation is what settles those.
7. **The interval method is harsh on rare categories.** It adds a prior count to every stratum, so rare-category intervals sit high and can exclude the point estimate. It keeps upper bounds above the conversation rule's 2% bar even where nothing was found (0 emergent critiques in 200 threads still gives 2.43%), and it makes the tier conditions hard to meet with few positives. The verdicts are reported as the rules give them and are not retuned.
8. **Consistency is cheap.** Adorno hedges ("most", "largely"), and his essay accounts for acceptance, enthusiasm, mockery and resistance alike. Only two of his statements could be contradicted by comments. One was not. The other fits only in part: its "mainly about melody" does not hold for these commenters, in a post hoc test.

## What remains to do

1. The radio-essay quotations are checked against the 1945 print text and given page numbers.
2. No person has coded the critic-threads census, the conversations or the critical exchanges. A blind sheet for them would test the results that rest on replies.
3. The branch is pushed, so that the article's link to the definitions, rules and results resolves.
