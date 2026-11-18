# Decision rules

Fixed before any comment in the sample is coded. This file and `docs/codebook.md` are committed and tagged `codebook-v1` before the first label file exists; the git history is the record of that order.

Raters never see this file. The codebook does not mention Adorno.

## What is being estimated

The population is the stored corpus: 84,816 comments on 20 YouTube videos for 15 songs, collected by popularity sort. Nothing here generalises to listeners, to all commenters on these videos, or to popular music in general.

Estimates come from the stratified sample defined in `sampling.py`, weighted back to the corpus. Top-level comments and replies are separate domains and are never pooled for the rules below.

**TLNT** means top-level comments that are not in the *trivial* band (the band is defined in `sampling.py`: no letters in any script).

All intervals are 95%. "Upper bound" and "lower bound" mean the ends of that interval.

A category is reported as a prevalence only if human-versus-model agreement on its dimension reaches Cohen's κ ≥ 0.6. Between 0.4 and 0.6 it is reported at family level with a caveat. Below 0.4 no prevalence is reported.

Mode families: Argument = ARGUE; Release = EMO, BODY; Belonging = SOCIAL, FAN; Immediate = RESEMBLE, QUOTE, REACT; Other = JOKE, TALK, OTHER. Rules use the primary mode.

## Rules

Page numbers refer to "On Popular Music" (1941) unless marked *Radio* ("A Social Critique of Radio Music", 1945). "Consistent" never means "confirmed": several of these claims are hedged ("most", "largely"), so consistency is cheap.

| # | Claim | Proxy in the comments | Consistent with the claim | In tension with the claim | Otherwise |
|---|---|---|---|---|---|
| 1 | Popular music is heard with inattention, by recognition, not "followed as a sequence of experiences… related to all the precedent and subsequent moments"; "most listeners… do not understand music as a language in itself" (p. 39) | Share of TLNT coded MUSIC ≥ 2 | Upper bound below 5% | Lower bound above 20% | Not informative |
| 1b | Standardization "is not so hidden as to be imperceptible altogether" (p. 45) | Human-verified comments with FORM = COPY or MODE = RESEMBLE | At least one exists | n/a | n/a |
| 2 | Music is "largely a social cement" (p. 39) | Among TLNT: Release + Belonging share versus Argument share | Release + Belonging is larger and the intervals do not overlap | Argument is larger and the intervals do not overlap | Not informative |
| 3 | Two types, "rhythmically obedient" and "emotional" (pp. 40–42) | EMO and BODY shares | n/a | n/a | Descriptive only |
| 4a | Listeners "turn their hatred rather on those who point to their dependence" (p. 44) | Among replies whose parent is NEG or MIXED and whose relation is COUNTER, DISMISS or BOTH: share that are DISMISS or BOTH. Baseline: `attacks_person` rate among replies to POS or NONE parents | Lower bound above 50%, and the rate of `attacks_person` under critical parents exceeds the baseline with non-overlapping intervals | Upper bound below 50% (most disagreement answers the claim) | Fewer than 50 such replies in the sample, or the interval spans 50% |
| 4b | "Corniness", revenge once plugging stops, forced and self-mocking enthusiasm (pp. 43–46) | none | n/a | n/a | Not testable: one snapshot of current hits |
| 4c | "neither the material itself nor observation of the listeners supports the assumption of such unilateral acceptance" (p. 45) | Share of TLNT with stance NEG or MIXED | Lower bound above 0 with human-verified cases | Upper bound below 0.5% (acceptance is effectively uniform) | Not informative |
| 6 | "Listeners to popular music speak mainly about melody and rhythm, sometimes about instrumentation, rarely or never about harmony and form" (p. 28, n. 1) | Among TLNT whose ELEMENTS include any of MELODY, RHYTHM, INSTR, HARMONY, FORM: share with MELODY or RHYTHM; share with INSTR; share with HARMONY or FORM | HARMONY-or-FORM upper bound below 10%, and below the MELODY-or-RHYTHM share with non-overlapping intervals | HARMONY-or-FORM lower bound above 25%, or above the MELODY-or-RHYTHM share with non-overlapping intervals | Fewer than 50 such comments, or neither condition met. VOICE and LYRICS shares are reported descriptively: he does not mention them |
| 5a | Fan mail: "No musical item was mentioned" (*Radio*) | Share of TLNT with stance POS that are MUSIC = 0 | Lower bound at or above 80% | Upper bound at or below 50% | Not informative |
| 5b | Fan mail: "no criticism was offered" (*Radio*) | Share of TLNT with stance NEG or MIXED | Upper bound below 2% | Lower bound above 10% | Not informative |
| 5c | Fan mail repeated the announcer's phrases, "standardized enthusiasm" (*Radio*) | Duplicate and template measures from `standardization.py` | n/a | n/a | Descriptive only: there is no comparison corpus and the promotional text was not collected |

## What these rules cannot reach

- **Attention while listening.** Rule 1 measures what a self-selected minority of listeners wrote afterwards, not how anyone listened. A low MUSIC ≥ 2 share is consistent with inattentive listening and equally with attentive listeners who do not write analysis under music videos.
- **Listeners who do not comment.** Nothing is known about them.
- **Rule 3** has no outcome that would count against the claim. It is reported as description.
- **Rule 1b** concerns the original framing of this project ("comments his theory predicts are impossible"), not Adorno. One verified comment settles it.
- **Rules 4c and 5b pull in opposite directions.** The 1941 essay denies "unilateral acceptance"; the 1945 fan mail contained "no criticism". A negative share between 0.5% and 2% is consistent with both; a share above 10% fits the essay and not a literal transfer of the fan-mail observation.
- **Rule 6** is the one place where Adorno states what listeners talk about. It is the most direct test available, and it still describes commenters, not listeners.
- **Rules 5a–5c** transfer an observation about private, solicited letters to one station in 1945 onto public comments. A mismatch counts against a literal transfer, not against the essay.

## Rare categories

For categories with fewer than about 10 human-coded positives, agreement cannot be estimated. Counts are given instead. Every item the model codes MUSIC ≥ 2 is checked by the author, non-blind and disclosed as such; reported counts of MUSIC ≥ 2 are those human-confirmed items, a lower bound.

## Regex baseline

All 269 regex-matched comments are in the sample. Regex precision for a label is the share of its matches that are about this song or artist (OBJECT M or A) with the stance the label implies:

- the five critique labels: stance NEG or MIXED;
- `FORMAL_RESISTANCE`: MUSIC ≥ 2 (the label claims recognition of "complexity, structural tension, anti-formula elements").

Recall is estimated from the non-regex strata: the weighted number of comments meeting the same criteria that no rule matched.
