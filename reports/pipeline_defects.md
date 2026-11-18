# Regex pipeline defects: audit against the frozen corpus

This audit covers `data/comments_merged.json` (84,816 comments) as processed by `analysis.build_frame` with language seed 0. It reproduces the published baseline exactly: **269 matched comments and 272 label assignments**. No pipeline code was changed. Every figure below was measured on that frame. The audit scripts are outside the repository, in a scratch directory.

Two kinds of evidence appear here, and they should be kept apart:

- **Mechanical counts** (pattern hits, mid-word spans, counterfactual re-runs, seed re-runs) are reproducible and need no judgment.
- **Semantic coding** (whether a match is inverted, or about something other than music) is the judgment of a single reader working through all 269 matches. It is not an annotated evaluation set and has no agreement statistic. Rows that were not flagged are **not** thereby validated: they were simply not obviously wrong.

Comment IDs are given in full. Author handles are omitted, including handles quoted inside comment text.

## Summary

Rows are ordered by how much each defect distorts a reported result.

| # | Defect | Status | Measured effect on this corpus | Published numbers affected |
|---|---|---|---|---|
| 1 | FORMAL_RESISTANCE is mostly generic praise plus templated spam | Confirmed | 138 of 166 FR matches (83%) come only from five praise phrases. 30 FR matches (18%) are one spam template posted by 30 accounts. Spam makes up 18 of 22 matches for BAILE INoLVIDABLE and 10 of 16 for DtMF | 269 headline, FR = 166, `formal_resistance_only` = 165, Fig. 06 per-song rates, Fig. 08 |
| 2 | English-only rules applied to a multilingual denominator | Confirmed | 261 of 269 matches are in English-coded rows. The rate is 0.89% over English-coded rows versus the published 0.32%. Spanish-coded rows (12,484) have 0 matches. Two Bad Bunny songs have 0 matches, and La Plena's only match is spam | 0.32% headline, Figs. 01, 02, 06 |
| 3 | Single-reader coding: matches whose meaning contradicts or misses the label | Confirmed (judgment) | 82 of 272 assignments (30%) are inverted, off-target, mechanical artefacts or spam. 82 of 269 rows (30%) have no assignment left once these are removed. Of the 104 rows carrying a non-FR label, 29 are wrong in every non-FR label they carry | All per-label counts |
| 4 | Short-text language codes are implausible and depend on the seed | Confirmed | 51% of short (<25 code points) language-coded rows get a code other than en/es/pt/ko/ja/fr/de/it, for example 2,189 rows coded "Somali". Across seeds 0 to 3, 10.4% of short rows change code, versus 1.6% of long rows | README language counts, `language_assignments`, Fig. 05 |
| 5 | Negation misses actual inversions | Confirmed | 11 assignments where the comment states the opposite of the label: 7 of 81 STD, 2 of 14 COM, 1 of 3 AFF, 1 FR | STD, COM, AFF, FR counts |
| 6 | Matched words refer to comments, cities, films or people, not music | Confirmed (judgment) | 29 assignments, including 4 of the 7 REGRESSIVE_LISTENING matches and 15 FR | REG = 7, FR = 166, STD = 81 |
| 7 | No word boundaries: matches start or end inside a word | Confirmed | 149 of 178 patterns have `boundary: false`. There are 15 mid-word spans in the corpus. 11 assignments rest only on such spans ("true art" inside "true artist", "song basic" inside "song basically") | FR, STD, and the Fig. 08 "true art" bar (5 of its 6 comments say "true artist") |
| 8 | "Optional" suffixes still require trailing whitespace | New | 11 patterns. 11 comments are not labelled STANDARDIZATION because the term is followed by punctuation or ends the comment: bare "Overrated" ×3 is skipped while "Overrated song" counts. Some of these patterns also accept any following word ("Soulless Nephilim side") | STD = 81 (an undercount of 11 against its own vocabulary) |
| 9 | `likes?` matches the word "like" | New | 2 of the 14 COMMODIFICATION matches: "music bot like hit after hit", "fake like her" | COM = 14 |
| 10 | Most of the vocabulary never fires, and a few patterns carry each label | Confirmed | 119 of 178 patterns have zero matches; PSEUDO has 25 of 26 dead. Five FR patterns produce 138 of 166 FR rows | Per-label counts read as findings |
| 11 | `min_confidence` is declared but not enforced | Partly confirmed (claim corrected) | `target_precision` is never read. `min_confidence` is read only to draw Fig. 07's tick marks. Enforcing it would drop 20 of the 81 STD matches | STD = 81, Fig. 07 |
| 12 | The mention regex leaves handle fragments | Confirmed | 832 replies keep a `-xxxx` fragment. As a result 39 rows are not flagged trivial when they should be, 196 rows get a different language code, 90 rows cross the 25-character line, 3 rows are not empty, and text gains 5,185 extra code points. Rule labels are unchanged (0) | `trivial_comments`, cleaned-length counts, language counts |
| 13 | Zero-width characters survive cleaning | New | 2,297 rows contain them. 16 rows contain nothing else, so they count as non-empty with length 1. The published "224 empty cleaned" should be 240, or 243 once the fragments in row 12 are removed | Cleaned-length table: empty = 224 |
| 14 | Lengths are code points compared across scripts | Confirmed (small) | Median cleaned length is 7 for CJK and 21 for Latin. 257 rows are ≥25 code points but <25 user-perceived characters | "Below 25 characters" counts, Figs. 03, 04 |
| 15 | The trivial flag treats short CJK, Hangul and other non-Latin words as trivial | Confirmed (small) | 120 of 14,464 trivial rows (0.8%), for example 自分, 我, はい, 인정!!!!! | `trivial_comments`, the "unknown" language share |
| 16 | Curly apostrophes defeat the 14 patterns and negations that use `'` | New (small) | 2,906 rows use a curly contraction (360 curly against 840 straight for "don't"). One FR match is missed | FR (−1) |
| 17 | The emoji-only detector is wrong in both directions | Confirmed, no effect | 42 flagged rows contain letters (mathematical fancy fonts). 213 emoji-only rows are missed (♥, ♀, ☠ and other BMP symbols). The flag feeds no published output | None |
| 18 | Unrelated negation suppresses a valid match | **Not confirmed** | Only 6 suppressions occur in the whole corpus, and all 6 are correct | None |
| 19 | Ingest drops fields, stringifies values and deduplicates by ID only | Confirmed in code, no effect | `reply` and `youtube_url` are merged back correctly by ID. There are no nulls to turn into "None". There are no duplicate IDs. `published_at` is an epoch string mislabelled ISO-8601 but is unused | None |
| 20 | Latent: invalid regexes are dropped silently, the documented `(?-i)` is invalid, vocabulary repeats across labels, captions are hardcoded | New, latent | No current effect: 178 of 178 patterns and 36 of 36 negations compile, there is 0 double counting, and every caption is currently accurate | Future runs |

---

## 1. FORMAL_RESISTANCE is mostly generic praise plus templated spam

**Code.** `regex_rules.yaml` contains the following one-word or stock-phrase FR patterns:

- `(so\s+)?underrated` (l. 572)
- `real\s+music` (l. 581)
- `timeless` (l. 599)
- `(so\s+)?refreshing` (l. 602)
- `breath\s+of\s+fresh\s+air` (l. 605)

Their only negations are `not refreshing` and `not timeless` (l. 617–621). No step checks what the praise refers to. Ingest deduplicates by comment ID only (`data_ingest.py:407–409`), so repeated or templated text is counted once per ID. That is by design, but it means spam is counted in full.

**Effect.**

FR is 166 of the 269 matched comments (62%). The five praise phrases account for nearly all of it. Rows overlap across phrases:

| Phrase | FR rows |
|---|---|
| underrated | 57 |
| refreshing | 29 |
| timeless | 26 |
| breath of fresh air | 17 |
| real music | 11 |

138 of the 166 FR rows (83%) have no FR span other than these five.

One spam template, "The/This/Your ⟨noun⟩ is underrated I/It ⟨stock sentence⟩", accounts for **30 FR matches**. The 30 rows come from 30 distinct accounts and use 21 distinct texts. All 30 are top-level comments, and 26 have zero likes. These are the only 30 occurrences of the template in the whole corpus, and every one of them is matched. The same accounts posted 3 more templated comments with other adjectives (for example "This performance is well made This deserves recognition."), which do not match. The template is:

- 30 of the 57 "underrated" rows (53%)
- 18% of FR
- 11% of all 269 matches

One account also posted a greeting four times on The Fate of Ophelia: "Hello from Bucharest, Romania - a big underrated city in Europe." All four are matched.

Effect on the per-song figure:

| Song | Matches | Spam template | Notes |
|---|---|---|---|
| BAILE INoLVIDABLE | 22 | 18 | |
| DtMF | 16 | 10 | |
| La Plena | 1 | 1 | Its only match |
| Man I Need | 68 | 1 | 63 of the 68 are FR, so the song's top rate (27.5 per 1,000) is mostly praise such as "so refreshing" and "breath of fresh air" |

**Examples.**

- `UgzCsKyk2CWZ84HqMhN4AaABAg`: "The editing is underrated I will come back to watch it again." (DtMF)
- `UgydUyYLbeM3RJm59wt4AaABAg` and `Ugwaq65re0fVfokVjPl4AaABAg`: both read "The production quality is underrated I really appreciate the effort." They come from two different accounts.
- `UgwApxgyjqX05Wkzq6V4AaABAg.ANv5BcOd0hCAQ9qPaYi9_a`: "🟢 Hello from Bucharest, Romania - a big underrated city in Europe."

**Effect on published numbers.** The headline 269 includes 30 spam rows. FR = 166 and `formal_resistance_only` = 165 measure stock praise more than claims about form. In Fig. 06, the per-song rates for Bad Bunny's BAILE INoLVIDABLE and DtMF are mostly spam. In Fig. 08, the "underrated" bar (52 comments) is mostly the template.

## 2. English-only rules applied to a multilingual denominator

**Code.** `RuleMiner.match_dataframe` runs every pattern on every row, whatever its language (`rule_miner.py:296–301`). `analysis.summarize` computes `match_rate_percent = hits.mean()` over all rows (`analysis.py:57`). `figures.py:243–268` divides per-song counts by all comments.

**Effect.**

- 261 of the 269 matches are in rows coded `en` (29,271 rows). The rate over English-coded rows is **0.892%**, against the published **0.317%**.
- The 8 matches in non-English-coded rows are all English text that was misdetected (see section 4): "Most mid song ever" (no), "So underrated" (de), "Völlig Underrated" (da), "its terrible, elevator music..." (ca), "he doesnt write his own songs…" (af), "Mid song" (sv), "2:05 underrated fitttttt" (no), "JIN'S VOICE FEELS TIMELESS…" (de).
- Rows coded `es` (12,484) have **zero** matches. So do the `ko`, `pt` and `ja` rows.

Per song (en share = share of the song's comments coded `en`):

| Song | Comments | en share | Matches | Per 1,000 (all) | Per 1,000 (en) |
|---|---:|---:|---:|---:|---:|
| EoO | 2,341 | 10.4% | 0 | 0.00 | 0.00 |
| VeLDÁ | 1,858 | 3.6% | 0 | 0.00 | 0.00 |
| La Plena | 4,771 | 3.8% | 1 (spam) | 0.21 | 5.49 |
| VOY A LLeVARTE PA PR | 2,521 | 6.8% | 2 | 0.79 | 11.63 |
| BAILE INoLVIDABLE | 9,270 | 10.3% | 22 (18 spam) | 2.37 | 22.99 |
| Man I Need | 2,471 | 73.5% | 68 | 27.52 | 37.42 |

**Examples.** `UgwuW7mdT6sWTl7WQv94AaABAg.AJjC-P-dpYRAKhFiq6FqMJ` reads "So underrated" and is coded `de`. EoO has 1,092 Spanish-coded comments and none can match.

**Effect on published numbers.** The 0.32% headline, the full-corpus percentages in Figs. 01 and 02, and the per-song rates in Fig. 06 are all driven by the share of English comments. Low rates for Bad Bunny's songs reflect the language of the comments, not the absence of critique. The English-only denominator is itself unreliable, because short English text is often coded as another language (section 4).

## 3. Single-reader coding of all 272 assignments

**Method.** One reader read all 269 matched comments and flagged four categories, detailed in sections 1, 5, 6, 7 and 9. Some error types are mechanical and do not need judgment: mid-word spans, the `likes?` artefact and the spam template.

| Label | Matched | Inversion | Off-target | Artefact | Template spam | Not flagged |
|---|---:|---:|---:|---:|---:|---:|
| STANDARDIZATION | 81 | 7 | 9 | 3 | 0 | 62 |
| PSEUDO_INDIVIDUALIZATION | 1 | 0 | 0 | 0 | 0 | 1 |
| COMMODIFICATION_MARKET_LOGIC | 14 | 2 | 0 | 2 | 0 | 10 |
| REGRESSIVE_LISTENING | 7 | 0 | 4 | 0 | 0 | 3 |
| AFFECTIVE_PREPACKAGING | 3 | 1 | 1 | 0 | 0 | 1 |
| FORMAL_RESISTANCE | 166 | 1 | 15 | 7 | 30 | 113 |
| **Total** | **272** | **11** | **29** | **12** | **30** | **190** |

The categories are exclusive. For example, "zero efforts while performing" is counted as off-target even though it also has a mid-word span.

**Effect on published numbers.** 82 of 272 assignments (30%) are flagged. 82 of 269 rows (30%) are left with no unflagged label. Of the 104 rows in `other_labels`, 29 (28%) are wrong in every non-FR label they carry. Most of the 113 unflagged FR rows are still generic praise (section 1), not claims about musical form.

## 4. Short-text language codes are implausible and depend on the seed

**Code.** `preprocess.detect_language_safe` calls `langdetect.detect` on any cleaned text with three or more letters (`preprocess.py:215–223`). Nothing in `preprocess.py` sets a seed; only `analysis.build_frame` sets `DetectorFactory.seed` (`analysis.py:30`). Any other caller of `preprocess_dataframe` therefore gets nondeterministic codes.

**Effect.**

- 70,093 rows get a language code. 35,851 of them are short (<25 code points).
- Of those short rows, only 48.9% receive one of en, es, pt, ko, ja, fr, de or it.
- 24 long-tail codes (so, cy, sw, af, tl, et, sl, fi, ca, nl, id, tr, da, no, hr, sk, lt, sq, ro, vi, hu, lv, pl, cs) cover 19,898 rows, and 89.6% of those rows are short.
- **Seed instability.** 6,000 random short rows and 6,000 random long (≥50) rows were re-run with seeds 1, 2 and 3. **10.4%** of the short rows changed code under at least one seed, against **1.6%** of the long rows. For example, `UgwKpOfOs6yIOj_xxpR4AaABAg` "Swyper" is `en` at seed 0 and `cy` at seeds 1 to 3. `Ugyq-wb0ZzaaqzSWo_54AaABAg.APJCrOH7i3rAPlMsUCAi2t` "I’m here" flips between `da` and `en`.

In the table below, "English marker" is the share of rows containing at least one very common English word (the, you, love, so, I, ...). It is a heuristic, not a verified language label.

| Code | Rows | Short | Median length | English marker | Example short rows (ID · text) |
|---|---:|---:|---:|---:|---|
| so (Somali) | 2,189 | 88.7% | 9 | 16.4% | `Ugyf_F_h0AcifouSB-Z4AaABAg.ASjfyynsB2sASmcZA-P1V8` «Yes good job 👏» |
| nl (Dutch) | 2,882 | 94.3% | 6 | 11.9% | `UgzL_goLnxrrdlGfsCp4AaABAg.ATa9m8nZmISATcs-xbfEty` «Am here» |
| da (Danish) | 889 | 91.0% | 8 | 79.9% | `UgzL_goLnxrrdlGfsCp4AaABAg.ATa9m8nZmISATauBm32iLM` «I’m here» |
| cy (Welsh) | 979 | 90.5% | 9 | 30.9% | `Ugyf_F_h0AcifouSB-Z4AaABAg.ASjfyynsB2sASpCHOTPQq2` «Nobody cares» |
| sw (Swahili) | 639 | 97.3% | 7 | 11.3% | `UgzHI5-kEBnvCgi3LwR4AaABAg.AGpK1awGKiRAMIvda7B8Ug` «I will» |
| tr (Turkish) | 1,717 | 96.2% | 4 | 48.8% | `Ugyf_F_h0AcifouSB-Z4AaABAg.ASjfyynsB2sASmrgm4jG8o` «yeah» |
| af (Afrikaans) | 832 | 76.4% | 14 | 43.6% | `Ugyf_F_h0AcifouSB-Z4AaABAg.ASjfyynsB2sATM9niBDPjK` «Awesome dude🎉» |
| sl (Slovenian) | 529 | 80.9% | 14 | 28.5% | `Ugyf_F_h0AcifouSB-Z4AaABAg.ASjfyynsB2sATFDa4dRQoa` «Good job bro» |
| fi (Finnish) | 1,188 | 95.9% | 7 | 4.4% | `Ugyf_F_h0AcifouSB-Z4AaABAg.ASjfyynsB2sASx-MM3XRhK` «Hallelujah! ❤» |
| ro (Romanian) | 528 | 90.3% | 10 | 20.1% | `Ugyf_F_h0AcifouSB-Z4AaABAg.ASjfyynsB2sASs-SxeB1od` «Nice» |
| hu (Hungarian) | 309 | 89.3% | 11 | 19.1% | `Ugz5ZXcXu0ln8niYtI14AaABAg.AEoeClZPceCAEoqgyU4859` «Absolutely 🤍» |
| et (Estonian) | 578 | 83.4% | 12 | 22.0% | `UgzHI5-kEBnvCgi3LwR4AaABAg.AGpK1awGKiRAHEWHCMjeuw` «Seek Jesus first!❤» |
| sk (Slovak) | 267 | 88.4% | 14 | 50.2% | `Ugy6ur_97aULs_zyBYh4AaABAg.AEobk5LAOZHAGtR0wOSCeE` «love u alex» |
| ca (Catalan) | 1,255 | 81.5% | 13 | 15.4% | `Ugyf_F_h0AcifouSB-Z4AaABAg.ASjfyynsB2sASoVd3qZLDX` «Omg congrats ❤❤» |

Some tail codes, such as tl, id and vi, are plausible for parts of this audience. The examples above are not.

**Effect on published numbers.** The README's "29,271 English, 12,484 Spanish, 14,723 unknown", `summary.json.language_assignments` and Fig. 05 are detector outputs. About half of the short assignments are implausible, and one short assignment in ten depends on the seed. The README correctly says that the six rule counts do not depend on language. Every language-based denominator does, including the one in section 2.

## 5. Negation misses actual inversions

**Code.** Each label has a short list of literal negation constructions: STD `regex_rules.yaml:157–167`, PSEUDO 252–255, COM 349–354, REG 433–440, AFF 525–532, FR 617–621. A label is suppressed only if one of those exact strings appears (`rule_miner.py:234–239`). None of them covers "not the typical …", "non-…", "not … predictable", "doesn't feel forced", "doesn't make it boring", "doesn't write his own songs", "doesn't/weren't … radio friendly" or "not been done before".

**Effect.** 11 assignments where the comment asserts the opposite of the label (single-reader):

| Label | Comment ID | Excerpt |
|---|---|---|
| STD | `UgyBQ0Tg9CFEqbAeZYN4AaABAg.ANWhVnS9UgMANYWwGyPkMV` | "It's not the typical cookie cutter modern aggressive "message" slop…" |
| STD | `UgznUHM28hBp8B0a1it4AaABAg` | "a real creative & unique manifestation from some non-derivative parallel universe" |
| STD | `Ugz4d6C17dyZHv48sIh4AaABAg.AOznubb3xnhAP-avUIbEn6` | "some of the choices are not very safe or predictable" |
| STD | `UgyQxtKOatkbMcLH8v94AaABAg` | "I can't actually believe it's not been done before" |
| STD | `UgxYpuVhjS5YeG-aAwp4AaABAg.ADfRv7GKNppAG6AR8reTJp` | "…similar beat structure to another song doesn’t make it boring" |
| STD | `UgxdyesoCXd_JuFm0Mx4AaABAg` | "I cant believe i use to hate this man and his trash music and now … i focking love him" |
| STD | `Ugw3lDNv00w4gxqs-xB4AaABAg.ATVAcxmZGLpATWTZl1MUjE` | "some folks on here calling it trash. They're the trash" |
| COM | `UgwJD1mIcdIb7fHV8TN4AaABAg.ADfCq2OEI_MADgBZeIdRsy` | "it doesn't sound radio friendly, it won't do well in the charts" |
| COM | `UgwJD1mIcdIb7fHV8TN4AaABAg.ADfCq2OEI_MADiv-MZkHDv` | "her songs weren’t very radio friendly either" |
| AFF | `UgwumRLI5aWYh9ufjP14AaABAg.AJk6bEmRdlBAJnxbf_ayYJ` | "The soundtrack is modern and it doesn't feel forced." |
| FR | `UgwdNUGd3C1Xgh8PCbZ4AaABAg.AIMm_wM0tIAALDZTbxXfw1` | "he doesnt write his own songs. someone else does" |

As shares of each label: 7 of 81 STD (8.6%), 2 of 14 COM, 1 of 3 AFF, 1 of 166 FR.

**Effect on published numbers.** These rows inflate STD, COM and AFF. Section 18 shows that the matching suppression error, an unrelated negation removing a correct match, does not occur in this corpus. So in practice, negation errs only by under-suppressing.

## 6. Matched words refer to comments, cities, films or people, not music

**Code.** Single-word or stock patterns with no referent check: `generic` (STD l. 20), `(so\s+)?repetitive` (l. 130), `background\s+music` (REG l. 359), `brain\s*rot` (l. 388), `underrated` (FR l. 572), `experimental|avant[- ]?garde` (l. 543), and `(bold|brave|daring|courageous)\s+(…|move|…)` (l. 558).

**Effect.** 29 assignments (single-reader): 9 STD, 15 FR, 4 of the 7 REG, 1 of the 3 AFF.

- Replies praising another comment: "Underrated comment" ×4, e.g. `UgxPQvNKqCRnmJThYdt4AaABAg.ANvJ8k0vhl6AOuakLhhfBh`.
- People or commenters: `UgwdNUGd3C1Xgh8PCbZ4AaABAg.AIMm_wM0tIAAP5iNAXwSX7` "what that's just generic male jealousy"; `UgwumRLI5aWYh9ufjP14AaABAg.AJk6bEmRdlBAJn5Lomj0lD` "You all lack originality."; `Ugw6wIi_LRszS6Em7JV4AaABAg.AIAV8RYQpB9AIAd08Vb9Kg` "its repetitive spammy comments like yours".
- Other media: `Ugz0DIL6MLf6Inh4_CV4AaABAg` "sound like the background music in episode 1 of Minecraft story mode" (REG); `UgxfW-RFFfR9_vttvz94AaABAg` "Nothing says avant-garde interior design like a V10 engine block" (FR); `UgyDTJS-CiKCUAT46Cp4AaABAg` "the most daring move in the animation sector" (FR).
- Insults: `Ugykrm_UVYXgVEb2p9d4AaABAg.ATBuX-hFZWAATIcD3b9XCG` "Too much gaming gave you brainrot." (REG).
- Misread time reference: `UgxwOlVl40L5cDXH8VB4AaABAg.ADf2hOUH4FWAF60XePaI5L` "stop with the earlys 00s! this is MID 00S!" matches `(this|it)\s+is\s+(just\s+)?mid` (l. 109) as a "mid" (mediocre) verdict.

**Effect on published numbers.** REGRESSIVE_LISTENING = 7 rests on 3 relevant comments. FR and STD are inflated by 15 and 9 respectively.

## 7. No word boundaries: matches start or end inside a word

**Code.** `rule_miner._compile_pattern` adds `\b…\b` only when an entry sets `boundary: true` (`rule_miner.py:129–130`). 149 of the 178 positive patterns set `boundary: false`:

| Label | Patterns with `boundary: false` |
|---|---|
| STD | 40 of 47 |
| PSEUDO | 23 of 26 |
| COM | 25 of 29 |
| REG | 21 of 24 |
| AFF | 20 of 26 |
| FR | 20 of 26 |

Negations are never bounded (l. 178–180).

**Effect.** Every positive match span in the corpus was tested for a letter or digit on both sides of its start or end. There are 15 such spans, all in labelled rows:

| Pattern (`regex_rules.yaml` line) | Comment ID | Span ⟶ actual word |
|---|---|---|
| `(this\|it\|song\|track)\s+(is\s+)?(so\s+)?(basic\|boring\|bland)` (73) | `Ugytnf33p5kAId3twJJ4AaABAg.AT2jZf0P_w3AT4IxUs766Z` | "song basic" ⟶ "The song basically is about…" |
| same | `Ugz7ZyNigm-FXCRmEQB4AaABAg.AO5RynTis8rAO5WUqhcWl-` | "this is basic" ⟶ "this is basically the most common drum beat" |
| same (×2 in one comment) | `Ugw3xu-EClYKbVzYD4V4AaABAg.ASjMMmTXWALASl4a4XIJ7X` | "it bland" ⟶ "a bit bland" |
| `zero\s+(originality\|creativity\|effort)` (127) | `Ugy4QMZvVGw64pZQsQZ4AaABAg.AFMCWRMN5iiAHJFsmAlH-3` | "zero effort" ⟶ "zero efforts while performing" |
| `(this\s+)?(song\|music\|it)\s+(is\s+)?(just\s+)?(trash\|garbage)` (139) | `Ugwe5XWqPuaH0ZdS3JN4AaABAg` | "it garbage" ⟶ "shit garbage" (also matched properly by "garbage music") |
| `(doesn'?t\|does\s+not)\s+(…follow\s+(the\s+)?(trend\|…))` (546) | `Ugw0tK6g7lgjB3CrR4B4AaABAg`, `UgwHZiBaqtivHDw5a554AaABAg` | "doesn't follow trend" ⟶ "trends" (also matched by l. 596) |
| `(genuine\|real\|true\|actual)\s+(artistry\|art\|…)` (549) | `UgzWYmBDI5HoaD0L8-R4AaABAg.AH8YMQzLTOjASjwAYOzsQU`, `UgwtxHAet_ODzEdujyZ4AaABAg`, `Ugzz_jx0E9aoXiaCs9J4AaABAg`, `UgwQqMEvjH_4bVG3O2l4AaABAg`, `UgypYSgtUht_WDzJt7B4AaABAg`, `Ugz-l8AOKLw2YMFWVJR4AaABAg`, `Ugw7D1suIMDHpZnbhfp4AaABAg` | "true art" / "real art" ⟶ "true artist" / "real artists" |

11 label assignments depend only on mid-word spans: 7 FR ("artist") and 4 STD ("basically" ×2, "bit bland", "efforts").

**Effect on published numbers.** FR −7 and STD −4, before any semantic judgment. Fig. 08 shows a "true art" bar with 6 comments. Five of those six say "true artist", which is praise for a person, not a claim about art.

## 8. "Optional" suffixes still require trailing whitespace (new)

**Code.** 11 patterns end in `\s+(…)?`, for example:

- `(overrated|overhyped)\s+(and|but|af|…)?` (l. 142)
- `(rip\s*off|knock\s*off|ripoff|knockoff)\s+(of|from)?` (l. 58)
- `(brain\s*dead|…)\s+(music|listening)?` (l. 365)
- `(emotional?\s+)?manipulat(ion|ive|ing|ed)\s+(…)?` (l. 451)

The suffix group is optional but the whitespace before it is not. Such a pattern therefore matches the head word only when a space follows it, whatever comes next.

**Effect.**

- Comments where the head term is followed by punctuation or ends the comment get no label. This happens to 11 STANDARDIZATION rows and 1 REGRESSIVE_LISTENING row:
  - "Overrated" alone ×3: `UgwYM1EPvHicAxax_XF4AaABAg.AS2JzvIlRn1AS4f7TUx_q5`, `UgzRY_UcSWIPgaX3u6V4AaABAg.ANv1sIbRe9NANvBibuVIq8`, `UgwGPV8lHLywfzS7phR4AaABAg`
  - "It’s freaking annoying and overrated."
  - "rip off/copycat not original at all" (`UgwJD1mIcdIb7fHV8TN4AaABAg.ADfCq2OEI_MAHF9mNmuXlF`)
  - "She’s a lady gaga, Britney and Christina rip off. Without the talent." (`UgzhQUFL1KVVPcGBW-N4AaABAg.ADf6hNScBuvADf_K97zrbQ`)
- Meanwhile `Ugwp4tP5rZH6z9MAvkl4AaABAg.AEofk7D10mhAM0czW1uwCA` "Overrated song" is counted.
- For the same reason, the qualifier never narrows anything. `(soulless|lifeless|sterile)\s*(music|…)?` matched "Her Soulless Nephilim side" (`UgxPdaoh2rV8_Pgc8xJ4AaABAg.AJjEuSkvQZ-AKWbof9hRix`). The `manipulat…` pattern fired on 4 comments. None of them describes emotionally manipulative music: three are about people, and one is about auto-tune ("Auto-tune manipulation & synthetic vocals").

**Effect on published numbers.** STD = 81 undercounts its own vocabulary by 11 (14%), and inclusion depends on punctuation. STD and AFF include unqualified hits.

## 9. `likes?` matches the word "like" (new)

**Code.** `(bot|fake|bought|purchased)\s+(views?|streams?|followers?|likes?|plays?)` (`regex_rules.yaml:322`, no boundary). `likes?` matches "like".

**Effect.** The pattern has 3 hits in the whole corpus, and 2 of them are "like":

- `UgxWuzUMqRWtYDG-p-x4AaABAg`: "Im convinced Bad Bunny is a music bot like hit after hit after hit". This is praise.
- `UgwoWL19MScGsmi_0z94AaABAg.AFMG63cZ4b1ATV4UXuaw6p`: "who would want to be fake like her".

**Effect on published numbers.** COMMODIFICATION = 14 includes 2 (14%) produced by this artefact.

## 10. Most of the vocabulary never fires, and a few patterns carry each label

**Code.** `regex_rules.yaml` configures 178 positive patterns.

**Effect.** 119 of the 178 patterns match **nothing** in the corpus, even before negation:

| Label | Patterns with zero matches | Top patterns (labelled rows) |
|---|---|---|
| STD | 21 of 47 | `formulaic\|cookie-cutter\|generic\|…` 19; `rip off…` 13; `(this\|it\|song\|track) … (basic\|boring\|bland)` 7; `(trash\|garbage) (music\|song…)` 6 |
| PSEUDO | 25 of 26 | `(carbon copy\|clone) of` 1 (`UgwSHAJ0UL_I2CpwBvF4AaABAg.AEp9gkQQMZaAFO9SHYCely` "literally are carbon copy of buttons", a copying claim rather than one about branding) |
| COM | 20 of 29 | `cash grab\|money grab` 3; `(bot\|fake\|bought…) (views\|…likes?)` 3 |
| REG | 20 of 24 | `background music\|…\|elevator music` 3 (5 before negation); `brain rot` 2 |
| AFF | 23 of 26 | Three patterns with 1 match each |
| FR | 10 of 26 | underrated 57, refreshing 29, timeless 26, breath of fresh air 17, real music 11 |

**Effect on published numbers.** The six per-label counts are counts of a few stock phrases, not of the theoretical categories. PSEUDO_INDIVIDUALIZATION = 1 and AFFECTIVE_PREPACKAGING = 3 mainly show that their vocabulary does not occur in YouTube comments, not that listeners do not make those arguments.

## 11. `min_confidence` is declared but not enforced; `target_precision` is never read

**Code.** `RuleMiner` never reads `labels.yaml` (its docstring says so at `rule_miner.py:88–89`). A repository-wide search finds `target_precision` only in `labels.yaml`. `min_confidence` **is** read by `figures.py:275–276`, which uses it to draw the dotted ticks in Fig. 07 and to compute `below_configured_minimum` in `rule_weights.csv`. It never filters anything.

**Effect.** If the minimums were enforced, 20 of the 81 STD matches (all with weight below 0.50) would be dropped. All other labels would be unchanged.

**Effect on published numbers.** STD = 81 would be 61 under the project's own declared thresholds. The suspicion that these keys are "never read by any code" is **overstated** for `min_confidence`.

## 12. The mention regex leaves handle fragments

**Code.** `_MENTION_RE = re.compile(r"@[\w.]+")` (`preprocess.py:42`) stops at the first hyphen. Auto-generated YouTube handles end in `-xxxx`.

**Effect.**

- 838 rows contain a hyphenated handle. 832 of them, all replies, keep a `-xxxx` fragment in `clean_text`, often after a leading zero-width space.
- A counterfactual re-run removed the whole handle and kept every other step the same. Compared with it, the fragments cause the following:
  - **39 rows** are not flagged trivial when they should be, for example `Ugzeuq4SkmFl1Hezk_d4AaABAg.AG35Q1L2y3OAOZEgLhZb8f` "-sl9if 🤍", which is also coded `da`.
  - 3 rows that would be empty are not.
  - Text gains 5,185 code points (median 5 per row), and 90 rows move from <25 to ≥25 characters.
  - **196 rows (23%) get a different language code**, for example `Ugy6ur_97aULs_zyBYh4AaABAg.AEobk5LAOZHAMyZVgcGZUQ` "-d7m how did he mock god?", coded `cy` instead of `en`.
  - **No rule label changes.**
- The fragment is visible in 4 matched rows, for example `Ugxh0ZgaDFrLGfuYtIR4AaABAg.AOBX4tqd38WATc5NBT5HWe`, whose raw text "@⟨handle⟩-w6j Yeah! same beat it is 😂" becomes "-w6j Yeah! same beat it is 😂".

**Effect on published numbers.** `trivial_comments` = 14,464 is short by 39. The cleaned "below 25" count of 50,308 is short by 90. "Empty" is short by 3. Language counts shift by 196 rows. The 269/272 baseline is unaffected.

## 13. Zero-width characters survive cleaning (new)

**Code.** `clean_text` collapses `\s+` and strips (`preprocess.py:43, 121–122`). Python's `\s` does not match U+200B (zero-width space) or U+2060 (word joiner), and NFKC does not remove them.

**Effect.** 2,297 cleaned rows contain zero-width or format characters, and 2,091 start with U+200B. **16 rows contain nothing else.** Each counts as a non-empty, length-1 comment, for example:

- `UgwwfgQdLOFRamVFEUt4AaABAg.AJcA-W4ZVloATBbEB30Pdg`: raw text is just U+2060.
- `Ugyccrh4YT9DdFAmKEZ4AaABAg.ATCSyzifSngATFJKeFxVyq`: raw text is U+200B followed by a mention.

**Effect on published numbers.** The README and `summary.json` report 224 empty cleaned comments. The true count is 240, or 243 with the fragments in section 12 removed. Every ZWSP-prefixed row's length is also inflated by one.

## 14. Lengths are code points compared across scripts

**Code.** `text_length = len(text)` (`preprocess.py:157`), and raw length is `str.len()` (`analysis.py:42`). Both count Unicode code points.

**Effect.**

| Dominant script | Median cleaned length (code points) |
|---|---|
| CJK | 7 |
| Arabic | 14 |
| Cyrillic | 16 |
| Hiragana | 18 |
| Latin | 21 |
| Hangul | 25 |

7,579 rows have more code points than grapheme clusters (user-perceived characters), mostly emoji with skin-tone modifiers or ZWJ sequences. 257 rows count as ≥25 characters but are <25 graphemes.

**Effect on published numbers.** "Below 25 characters" (48,862 raw, 50,308 cleaned) and Figs. 03 and 04 treat a 7-character Chinese comment and a 7-character English comment as the same length. The threshold effect is small (257 rows). The cross-script comparison is not meaningful.

## 15. The trivial flag treats short CJK, Hangul and other non-Latin words as trivial

**Code.** `is_empty_or_trivial`: fewer than 3 `str.isalpha` characters means trivial (`preprocess.py:231–259`). The same three-letter rule forces language `unknown` (`preprocess.py:219–221`).

**Effect.** 120 of the 14,464 trivial rows have only non-Latin letters:

| Script | Trivial rows |
|---|---|
| Hangul | 47 |
| CJK | 22 |
| Cyrillic | 20 |
| Arabic | 10 |
| Hiragana | 4 |
| Thai | 3 |
| Other | 14 |

Examples: `UgzfsJ3q8kv2qeYsfs94AaABAg.ASo1YQACtGhASqL5E8pFyh` "自分" ("oneself"), `Ugx8UJZo1Nfvb8Kr2CZ4AaABAg.AIKzeBGhfVUAILEqoe2ir-` "はい" ("yes"), `UgxTt6HoRBFt4kG1yE94AaABAg.AJkqg05KZGkAKaUAZQYlR_` "인정!!!!!" ("agreed"). As a share, the flag catches 28% of CJK-dominant rows against 8.7% of Latin rows.

**Effect on published numbers.** `trivial_comments` and the "unknown" language share are affected by about 120 rows (0.8% of trivial). The effect is small, but it applies to the scripts in which one or two characters form a full word.

## 16. Curly apostrophes defeat the 14 patterns and negations that use `'` (new)

**Code.** Patterns written as `doesn''?t`, `don''?t`, `that''?s` and so on (YAML `''` is `'`) accept only U+0027. NFKC leaves U+2019 (’) unchanged.

**Effect.**

- 2,906 cleaned rows contain a curly contraction. For example, "don’t" appears 360 times against 840 for "don't", and "doesn’t" 93 times against 152 for "doesn't".
- Re-running the rules with ’ mapped to ' changes exactly one label: `Ugw0tK6g7lgjB3CrR4B4AaABAg.AFMHjUYN5hEAFMJUQkNbS0` "She truly doesn’t follow trends she is ALWAYS making them" is missed as FR.
- No negation is lost on this corpus, but the same gap applies to all 14 negation and positive patterns that use an apostrophe.

**Effect on published numbers.** FR is short by 1. Elsewhere this is latent.

## 17. The emoji-only detector is wrong in both directions, but nothing consumes it

**Code.** `_EMOJI_PATTERN` treats the entire range U+10000–U+10FFFF (all supplementary planes), dingbats, variation selectors and ZWJ as emoji (`data_ingest.py:56–63`). `_is_emoji_only` flags text if nothing else remains (`data_ingest.py:283–287`).

**Effect.**

- 6,207 rows are flagged. The `emoji` library considers 6,377 rows emoji-only, and 6,164 rows are in both sets.
- **42 flagged rows contain letters** by `str.isalpha`. All 42 use Mathematical Alphanumeric "fancy font" letters, for example `Ugxzb_b0TRpvasYhjkB4AaABAg.AIGpDO-pg1dAJao2jAOTXO` "𝓨𝓮𝓼" and `UgxbcwDePCfuuC1XcL14AaABAg.APCA_JzwuqAAPWT9Wewge9` "𝚒𝚖 𝚜𝚘𝚘𝚘𝚘𝚘 𝚜𝚘𝚛𝚛𝚢❤". NFKC later turns these into "Yes" and "im sooooo sorry❤", so 30 of the flagged rows become non-trivial text downstream.
- No rare-CJK case was observed, although the code would also flag supplementary-plane CJK.
- **213 rows** that the library considers emoji-only are missed, because of BMP symbols outside the dingbats block: U+2640 ♀ (125 occurrences), U+2665 ♥ (83), U+2642 ♂ (44), U+2620 ☠ (33), U+261D ☝ (27), U+263A ☺ (17), U+2B50 ⭐ (10), U+203C ‼ (8). Examples: `Ugyf_F_h0AcifouSB-Z4AaABAg.ASjfyynsB2sASveVrJgNVn` "♥♥♥" and `Ugyf_F_h0AcifouSB-Z4AaABAg.ASjfyynsB2sASozkKqIuXx` "☠️☠️☠️…💀💀".

**Effect on published numbers.** None. `_emoji_only` reaches only `df.attrs["profile"]` and a log line. `summary.json`, `figures.py` and the notebook do not use it.

## 18. Unrelated negation suppresses a valid match: not confirmed

**Code.** Any negation match anywhere in the comment suppresses the whole label (`rule_miner.py:234–247`).

**Effect.** The rules were re-run over all 84,816 rows, recording every row where a positive pattern matched and a negation also matched (`negated=True`). There are only **6** such rows in the entire corpus, and in all 6 the negation is the same construction as the positive hit, so the suppression is correct:

| Label | Comment ID | Positive hit ⟶ negation hit |
|---|---|---|
| STD | `UgyBF9--XRWv-hCRr8h4AaABAg.APwHSD9ZzaRAQu7fttuR8a` | "heard this before" ⟶ "I have never heard this before" |
| REG | `UgzRaj85lzjJBv88xnx4AaABAg` | "Background music" ⟶ "Background music name?" |
| REG | `UgxBo320Fip9d8I7gKp4AaABAg` | "background music" ⟶ "a perfect background music for movie!" |
| AFF | `Ugyfq8kFy2rg1dzPODh4AaABAg.ALGTnRCVymcAOjZo1Zj70k` | "manipulation" ⟶ "Auto-tune manipulation & synthetic vocals" |
| AFF | `UgwApxgyjqX05Wkzq6V4AaABAg.ANv5BcOd0hCAOFxRXQRv-H` | "manipulating" ⟶ "using and manipulating her" |
| AFF | `UgwGW3MhcPF0Sb6Dv9l4AaABAg.AQNViHu4cL3ASX8u83tdlU` | "manipulated" ⟶ "manipulated them into your hand" |

**Effect on published numbers.** None on this corpus. The comment-wide scope is real in the code but has produced no wrong suppression here. On this data, negation fails by omission (section 5), not by over-reach.

## 19. Ingest drops fields, stringifies values and deduplicates by ID only: confirmed in code, no effect here

**Code.**

- `validate_schema` keeps only `_ALL_FIELDS` (`data_ingest.py:34–46, 383–386`), so `reply`, `youtube_url`, `channel` and `heart` are dropped.
- `_load_json_file` applies `.astype(str)` to every column (`data_ingest.py:242`).
- Deduplication uses `comment_id` only (`data_ingest.py:407–409`).

**Effect.**

- `analysis.build_frame` merges `reply` and `youtube_url` back by ID with `validate="one_to_one"` (`analysis.py:31–36`). Both are present and correct in the frame, and `reply` is a real boolean.
- The corpus has no null values in any field, so no `"None"` or `"nan"` strings are created.
- `votes` like "1.1K" parse to 1100, and no `like_count` is null.
- The `time_parsed` float is aliased to `published_at` and becomes the string `"1771896135.798376"`, although the schema describes it as ISO-8601. No output uses it.
- There are 0 duplicate comment IDs, so deduplication is a no-op. The 20,084 repeated texts are kept as separate rows by design. Their effect on matches is the spam in section 1.

**Effect on published numbers.** None on this corpus. These would become real defects for any caller that uses `ingest()` without the merge, or for an input with nulls.

## 20. Latent defects with no current effect (new)

- **Invalid patterns are dropped silently.** `_compile_pattern` logs a warning and returns `None` on `re.error` (`rule_miner.py:134–143`). The YAML header documents "Use (?-i) to make a specific pattern case-sensitive" (`regex_rules.yaml:4`), but Python 3.12 rejects `(?-i)Mid` with "missing :". A test config with one such pattern compiled only 1 of its 2 patterns. Today all 178 positive patterns and all 36 negations compile.
- **Vocabulary repeats across labels.** "overhyped" appears in STD (l. 142) and COM (l. 334), "knockoff" in STD (l. 58) and PSEUDO (l. 207), and "clone … of" in STD (l. 26) and PSEUDO (l. 240). This can produce spurious multi-label overlaps. None of the 3 current multi-label rows is caused by it.
- **Figure captions are hardcoded.** Several captions are fixed strings: "Unknown includes 14,464 … plus 259 other detection failures" (`figures.py:240`), "269 comments matched any label; the remaining 84,547…" and "one formal-resistance overlap" (l. 108), and "All three pairs include standardization…" with the pair list itself (l. 366–376). All are accurate for this run but will not update if the rules, data or seed change.

---

## Suspected defects that were wrong or overstated

- **The `min_confidence`/`target_precision` keys are "never read".** This is true only for `target_precision`. `min_confidence` is read by `figures.py:275–276` for Fig. 07's ticks and the `below_configured_minimum` column. It is never enforced (section 11).
- **Comment-wide negation suppresses valid hits through unrelated phrases.** Not confirmed. Only 6 suppressions occur and all are correct (section 18).
- **The emoji detector counts rare CJK as emoji.** The code would do this, but no case occurs in this corpus. All 42 letter-bearing false positives are mathematical fancy-font letters. The detector's errors also have no effect on any published number (section 17).
- **Stringification of None and booleans on load.** The code does it, but the corpus has no nulls, and the one boolean that matters (`reply`) is merged back from the source. There is no effect (section 19).
- **"zero efforts" as a word-boundary defect.** It is a mid-word match, but "zero effort(s)" means the same thing either way. The real problem is that the comment is about dance effort, not originality (section 6).
- **"MID 00S" as a mid-word match.** The span "this is MID" does not cut a word. It is a lexical misreading of "mid-2000s" by `(this|it)\s+is\s+(just\s+)?mid` (section 6).
- **CJK and Hangul trivial flags.** Real, but small: 120 rows, or 0.8% of trivial rows (section 15).
- **Seeding.** `analysis.py` does seed langdetect, so the published run is reproducible. The defect is that `preprocess_dataframe` itself is unseeded and short-text codes are unstable across seeds (section 4).
