# Claims ledger: article, notebooks and README against the frozen data

Audited on branch `adorno-validation` (HEAD `b9de691`), with `main` at `0d9a674` (same as `origin/main`). Dataset `data/comments_merged.json` SHA-256 `5791c24f…2bf`, rules `nlp_pipeline/regex_rules.yaml` SHA-256 `8bb5477a…f6e`. Every "reproduced" verdict below was recomputed in this audit with the snippet cited, from the current code and data. Semantic correctness of regex matches was **not** judged.

Verdicts: **reproduced** (recomputed and matches), **wrong** (recomputed and does not match, or contradicted by the code), **unsupported** (nothing in the repo or data establishes it, or the data point the other way without strictly refuting it), **contradicted elsewhere** (conflicts with another of the audited documents or with the same document's own outputs), **not checkable** (external fact, semantic reading, or missing provenance).

## Summary

| Verdict | Article | Branch notebook | README | Main notebook | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| reproduced | 70 | 21 | 19 | 9 | 119 |
| wrong | 4 | 0 | 1 | 12 | 17 |
| unsupported | 2 | 1 | 1 | 6 | 10 |
| contradicted elsewhere | 0 | 0 | 0 | 6 | 6 |
| not checkable | 6 | 1 | 2 | 3 | 12 |
| **Rows** | **82** | **23** | **23** | **36** | **164** |

Section 5 lists 13 cross-document contradictions. Most restate rows above, so they are not counted again.

The headline pipeline numbers (84,816; 269; 272; 81/1/14/7/3/166; lengths; replies; 20,084; the seed-0 language counts) all reproduce exactly. The problems lie in attribution, provenance and interpretation.

Most consequential problems:

1. **Stitched quotation (ART-60/61).** The article has @Dr_Darrow use both "its terrible, elevator music..." and "another ordinary overprocessed pile of garbage…". These are two separate sibling replies in thread `Ugyr-uHqQzgLQZQtpVV4AaABAg`. The "elevator music" comment is by **@alwaysright3718** (`…ARLr7bZ93Vz`). @Dr_Darrow's comment (`…ARMvfD0ASKT`) matches REGRESSIVE_LISTENING only through "braindead". Every other quotation is attributed to the right author and song. The only wording changes are typographic (dash and quote marks), one dropped "Yeah, but", one added period, and the @ZhonWeak quote cut mid-clause.
2. **Footnote availability (ART-79/80).** `main` does not contain `analysis.py`, `figures.py`, `collect_comments.py` or `nlp_pipeline/tests/test_analysis.py`. Its notebook is the old unseeded one. None of the nine article figures and none of the seeded language counts can be regenerated from `main`. They exist only on the unmerged PR branch (`pr-1-reproducible-analysis` = `origin/devin/1790924535-reproducible-analysis` = this branch).
3. **The 450,000 cap is not the operative limit (ART-10).** The corpus holds 84,816 rows, 19% of the cap, so the cap never bound. Nothing in the repo's collection code limits comments per video. Even so, every one of the 15 primary URLs stops between **977 and 1,258 top-level comments**. In addition, 682 top-level comments have fewer stored replies than their own reply count, 3,737 replies short in total. Five of the 20 URLs (1,054 rows) are not in the CSV, so the current collector could not have produced them. The article describes a cap that did not shape the data and omits the per-video truncation that did.
4. **The main-notebook conclusion contradicts its own counts (MN-23, MN-26–MN-28, MN-32).** FORMAL_RESISTANCE has the most hits: 166, or 61.7% of matched comments. Yet the conclusion ranks it "Moderate" below COMMODIFICATION ("High", 14 hits), calls it "marginal" and "not the dominant mode", and says its "rarity is itself a finding".
5. **"Non-English comments are filtered out" is false (MN-35).** No language filter exists. The rules run on all 84,816 rows, and 8 of the 269 matches carry non-English language assignments.
6. **0.3171% is mis-rounded (ART-44, ART-66).** 269/84,816 = 0.31716%, which is 0.3172% at four decimals. The branch notebook prints 0.3172%.
7. **The repeated-text figure is mostly short fan reactions (ART-18).** Of the 20,084 repeats, 17,495 (87.1%) are under 10 characters ("me" alone recurs 2,407 times), 18,383 (91.5%) are replies and 18,057 (89.9%) come from a different author. Only 925 are 25 characters or longer, and 772 of those are the same author repeating themselves.
8. **Metadata joined by text on `main` (MN-25).** `main`'s tracked `reports/matched_comments_detailed.md` gives 10 of the 269 matched comments the wrong author and 5 the wrong song, because it looks metadata up by text. The branch report is correct; it is byte-identical to a fresh `analysis.py` export.
9. **Main-notebook pipeline descriptions are wrong (MN-14, MN-15, MN-18, MN-20).** No NONE label is ever assigned. Negation is comment-wide, not "preceded by" or "positional". The "sorted by confidence" sample is actually in file order.
10. **Stale README link (RD-02).** The README's "Essay source" link points at `portfolio-website/…/data/articles/adorno-culture-industry-youtube.js`. Portfolio commit `32537d2` moved the essay to `content/articles/adorno-culture-industry-youtube.md`.

Language-seed sensitivity (ART-13): seed 1 gives en 29,241 / es 12,439 / unknown 14,723 / 47 codes, with 2,873 rows reassigned versus seed 0. Seed 2 gives en 29,292 / es 12,478 / unknown 14,723 / 47 codes, with 2,725 rows reassigned. Across seeds 0–2, English moves by at most 51 (0.17%) and Spanish by at most 45 (0.36%). "Unknown" cannot move with the seed, because it is decided by the fewer-than-three-letters rule (14,464) or a detector exception (259). Rule counts are independent of the seed by construction.

Claims not checkable here: release dates of the 15 songs and the original ranking source (not retained); external facts (TikTok's description, Spotify's playlist, Adorno citations and page numbers, Adorno's death date); the reason for the 977–1,258 top-level plateau (not determinable from the repo); "differ slightly from the old unseeded notebook" (the old notebook stores only an unlabeled bar chart); semantic readings of comment content ("catharsis", "lyrics, translations, copypasta…"); and Python-version claims.

Reproduction: run everything from the repo root with `.venv/bin/python`. Snippet IDs (A0–A13) refer to the [Appendix](#appendix-reproduction-snippets). A0 builds the frame `f` used by most snippets, in about 1–3 minutes.

---

## 1. Published article (`portfolio-website/content/articles/adorno-culture-industry-youtube.md`)

Line numbers refer to the Markdown source.

| ID | Location | Claim (brief) | Verdict | Computed value | Reproduce |
| --- | --- | --- | --- | --- | --- |
| ART-01 | L4, L10 | 84,816 comments, 15 selected songs | reproduced | 84,816 rows, 84,816 unique cids; 15 `song_title`s | A2 (`comments`, `songs`) |
| ART-02 | L4, L14, L146 | Songs "released in 2025" / "first released in 2025" | not checkable | CSV `Subject` says so; no release dates or ranking source in repo | `cat data/youtube_urls.csv` |
| ART-03 | L4 | Rules match 269 comments (0.32%) | reproduced | 269; 0.317157% | A2 (`any_label`, `match_rate_percent`) |
| ART-04 | L8 | TikTok ranks by interactions, video info, account settings | not checkable | External source | n/a |
| ART-05 | L14 | Repo records 15 titles under "Most Streamed (Spotify) Songs Released in 2025" | reproduced | 15 rows, single `Subject` value | `pd.read_csv('data/youtube_urls.csv').Subject.value_counts()` |
| ART-06 | L14, L158 | Ranking source, stream totals, selection date, merge history not retained | reproduced | No such file or column in either branch (`git ls-tree -r main`, 25 files) | A12 |
| ART-07 | L16 | 84,816 distinct IDs across 20 video URLs | reproduced | 20 URLs | A1 |
| ART-08 | L16 | Collection CSV lists 15 URLs including a visualizer | reproduced | 15 unique URLs; EoO is `Visualizer` | A1 |
| ART-09 | L16 | Five song groups have two source URLs | reproduced | DtMF, Golden, The Fate of Ophelia, VOY A LLeVARTE PA PR, VeLDÁ. The 5 secondary URLs contribute **1,054 rows** (660 top-level, 394 replies): Tw08lNebAjE 763, kQHLx7Awnrc 240, 9NGm6uhoOvE 37, rokAOdCPlGU 10, alVxuz0Tqx4 4. Not disclosed in the article | A1 |
| ART-10 | L16 | Collection used youtube-comment-downloader, popularity sorting, **global 450,000 cap** | unsupported | The code (main nb cell 3, `collect_comments.py`) has that cap, but 84,816 = 19% of it, so it never bound. The repo code has **no per-video limit**, yet top-level comments per primary URL are 977–1,258 (table in A1 output below). The secondary URLs cannot come from the current CSV. Main cell 3 writes `data/youtube_comments.json`, not the frozen file | A1, A13; `grep -n "limit\|max" .venv/lib/python3*/site-packages/youtube_comment_downloader/downloader.py` |
| ART-11 | L16 | Method does not establish complete retrieval | reproduced | Stronger evidence: 682 top-level comments have fewer stored replies than their `replies` field, 3,737 replies short in total | A13 |
| ART-12 | L18 | Five solo Bad Bunny entries + VeLDÁ collaboration | reproduced | DtMF, BAILE INoLVIDABLE, NUEVAYoL, EoO, VOY A LLeVARTE PA PR; VeLDÁ = "Bad Bunny ft. Omar Courtz & Dei V" | `cat data/youtube_urls.csv` |
| ART-13 | L18 | Seeded run: 29,271 en, 12,484 es, 14,723 unknown | reproduced | Seed 0 exact. Seed 1: 29,241 / 12,439 / 14,723 (2,873 rows reassigned). Seed 2: 29,292 / 12,478 / 14,723 (2,725 rows reassigned). Max spread across seeds: en 51, es 45, unknown 0 | A2, A5 |
| ART-14 | L18 | 47 categories including unknown | reproduced | 47 (47 under seeds 1 and 2 as well) | A2, A5 |
| ART-15 | L18 | Short strings can receive unreliable named assignments | reproduced | 15,537 non-trivial comments under 10 cleaned chars; 13,839 get a non-English named code. "yes"→tr 556×, "meee"→nl 361×, "here"→da 202×, "same"→id 159× | A11 |
| ART-16 | L18, L28 | 14,464 comments have fewer than 3 alphabetic chars after cleaning | reproduced | 14,464; `is_trivial` ≡ alpha<3 on clean text | A2 (`trivial_comments`), A11 |
| ART-17 | L20 | Replies 66,766 rows, 78.72% | reproduced | 66,766; 78.7186% | A2 (`reply_rows`) |
| ART-18 | L20 | 20,084 texts repeat earlier wording (newline-normalized, trimmed, lowercased) | reproduced | 20,084 (3,118 distinct texts; 23,202 rows in repeated groups). Decomposition in the table below | A2, A4 |
| ART-19 | L20 | Replies and repeated text make independent-listener interpretations inappropriate | reproduced | Premises reproduced (ART-17, ART-18); 91.5% of repeats are replies | A4 |
| ART-20 | L22 fig 05 | Detection seeded at 0; accuracy not measured | reproduced | `DetectorFactory.seed = language_seed` in `build_frame`; no evaluation data in repo. Published PNG shows the same counts; "Other (37 codes)" = 14,685 | `analysis.py` L30 |
| ART-21 | L26 | Raw median 19, cleaned median 18 | reproduced | 19.0 / 18.0 | A2 (`lengths`) |
| ART-22 | L26 | Cleaning normalizes Unicode/entities, removes URLs and mentions, collapses whitespace | reproduced | `preprocess.clean_text`: NFKC, double `html.unescape`, URL and `@[\w.]+` removal, `\s+`→space | code read |
| ART-23 | L26 | Mean cleaned word count 7.69 | reproduced | 7.6932 | A2 |
| ART-24 | L26 | 50,308 (59.3%) < 25 and 66,332 (78.2%) < 50 cleaned | reproduced | 50,308 (59.31%); 66,332 (78.21%) | A2 |
| ART-25 | L26 | Raw counts 48,862 and 65,359 | reproduced | 48,862; 65,359 | A2 |
| ART-26 | L28 | "Trivial" 14,464 (~17.1%), overlaps short groups | reproduced | 17.05%; 14,319 of them < 25 cleaned chars, 145 ≥ 25 | A11 |
| ART-27 | L28 | Brief reactions, timestamps and emoji are prominent | reproduced | Emoji-only 6,207 (7.3%); 59.3% < 25 chars. Timestamps (`\d{1,2}:\d{2}`) are only 1,481 (1.7%), a weak basis for "prominent" | A11 |
| ART-28 | L30 fig 03 | 224 empty strings after cleaning | reproduced | 224 (raw: 0) | A2 |
| ART-29 | L32 fig 04 | Medians range from 13 to 36.5 characters | reproduced | Min 13 (Don't Say You Love Me, The Fate of Ophelia, like JENNIE); max 36.5 (Sports car) | A7 |
| ART-30 | L34 | Proportions and upper tails differ by song | reproduced | 90th percentile ranges 64 (La Plena) to 139 (NUEVAYoL) | A7 |
| ART-31 | L34 | No equality-of-distributions test applied | reproduced | No such test anywhere in code (`grep -rn "ks_2samp\|kruskal\|mannwhitney" *.py nlp_pipeline`) | grep |
| ART-32 | L38 | Historical exports contain lyrics, translations, stories, copypasta, community-building | not checkable | Semantic reading of `reports/top_*_by_song.md` (files exist on both branches) | n/a |
| ART-33 | L44 | Ingestion validates schema, dedups IDs, flags emoji-only; rules apply positive patterns and comment-wide negation across six labels | reproduced | `validate_schema` steps 5–7; `RuleMiner.match_text` | code read |
| ART-34 | L46 | Multi-label; preserves ingested text alongside cleaned text | reproduced | 3 rows carry 2 labels; `raw_text` + `clean_text` columns | A3 |
| ART-35 | L48–55 | Illustrative vocabulary per label | reproduced | Every listed phrase triggers its label, except **bare "carbon copy"**, which matches nothing: the PSEUDO pattern needs `carbon copy of <word>` | A10 |
| ART-36 | L57 | Rules applied to the entire multilingual corpus | reproduced | All 84,816 rows evaluated; 8 of 269 matches are non-`en` (no 2, de 2, ca 1, af 1, da 1, sv 1) | A3 |
| ART-37 | L59 | Each pattern has a weight from 0 to 1 | reproduced | 178 patterns, weights 0.45–0.92 | A10 |
| ART-38 | L59 | Reported "confidence" = max configured weight among matching patterns | reproduced | `max_conf = max(max_conf, confidence)` | `rule_miner.py` `match_text` |
| ART-39 | L59 | No annotated evaluation set | reproduced | No annotation or gold file in either tree | A12 |
| ART-40 | L59, L112 | `labels.yaml` minimums and precision targets not enforced | reproduced | `RuleMiner` never loads `labels.yaml`. 20 of 81 STANDARDIZATION matches are below its declared 0.50 minimum | A3 |
| ART-41 | L61 | Any negation anywhere suppresses the whole label | reproduced | `neg_pattern.search(text)` over the full comment | `rule_miner.py` `match_text` |
| ART-42 | L61 | "…doesn't feel forced" matches AFFECTIVE_PREPACKAGING via "feel forced" | reproduced | `UgwumRLI5aWYh9ufjP14AaABAg.AJk6bEmRdlBAJnxbf_ayYJ`, @danette26, Golden, weight 0.55 | A6 |
| ART-43 | L61 | "a complex commercial entertainment product" can go unmatched | reproduced | `UgzKwnNxZyv3Sc-LCMJ4AaABAg.AMV7AOm0YqEAMXS8cmJBZq`, @ZhonWeak, Golden, no labels | A6 |
| ART-44 | L63 | "269 of 84,816 comments: 0.3171%" | **wrong** | 0.317157% → **0.3172%** at 4 dp (branch notebook prints 0.3172%). The 0.32% is correct | `print(f"{100*269/84816:.4f}")` |
| ART-45 | L63 | Remaining 84,547 comments | reproduced | 84,547 | A3 |
| ART-46 | L65 fig 01 | 84,547 / 165 FR-only / 104 other-five; one FR overlap; log scale | reproduced | 84,547 / 165 / 104; 1 comment is FR+STD; `set_xscale("log")` | A2 (`formal_resistance_only`, `other_labels`), A3 |
| ART-47 | L71 | 81 STANDARDIZATION, mean weight 0.64 | reproduced | 81; 0.6435 | A3 |
| ART-48 | L71 | @surferboypizza12, "Ordinary": "this is literally a basic radio song, is so generic" | reproduced | `Ugzji4LVHqijbYsSc4F4AaABAg.AHC5p9Qy076ASXWpq0EhC9`; author ✓, song ✓, reply; exact wording; STANDARDIZATION 0.80 ("generic", "basic radio") | A6 |
| ART-49 | L71 | @dominichern9446, "The Fate of Ophelia": "a generic boring comment…" | reproduced | `UgwvEKI8iJIsET0KCNx4AaABAg.ANqEC7ORHS_AO3yNAmMEvq`; ✓; reply; exact (source ends with "…"); STANDARDIZATION 0.80 | A6 |
| ART-50 | L71 | @azraksash, "Sports car": "It actually sounds like generic K pop…" | reproduced | `UgxwOlVl40L5cDXH8VB4AaABAg.ADf2hOUH4FWADyK0naY0Lt`; ✓; reply; exact; STANDARDIZATION 0.80 | A6 |
| ART-51 | L73 | @The_Null_Theory, "Golden": "purposely generic mind rot songs…" | reproduced | `Ugy7LJtnTm266OUhvAd4AaABAg.AJkqpDocmtJAQtlQxj6MJL`; ✓; reply; exact. Matches **STANDARDIZATION (0.80, "generic") and REGRESSIVE_LISTENING (0.55, "mind rot")**: one of the 3 multi-label rows. The article does not say so | A6 |
| ART-52 | L73 | @iam1hobbit: "too many kpop songs today are custom built for tiktok — …" | reproduced | `Ugyk8AQwtdfTVm37YDt4AaABAg.AJk-3EvjEq3AJkjlYo28PH`; ✓ Golden; reply. Source uses " - ", not "—". Label is **COMMODIFICATION_MARKET_LOGIC (0.85, "built for tiktok")**, not STANDARDIZATION, although it sits in the Standardization section. The article does not claim a label | A6 |
| ART-53 | L81 | One PSEUDO_INDIVIDUALIZATION match: @bailee7696, "Sports car", "literally are carbon copy of buttons", 0.75 | reproduced | `UgwSHAJ0UL_I2CpwBvF4AaABAg.AEp9gkQQMZaAFO9SHYCely`; ✓; reply (source starts with a mention, "@BNV_STUDIO", removed by cleaning) | A3, A6 |
| ART-54 | L83 | @ruskiwaffle1991, "Golden": "Funny thing is, K-pop is one of the most corporate music genres…" | reproduced | `UgyPpT0SkL8ArFYJzVd4AaABAg.AK0VdoA_o5NALlUECqnqQ8`; ✓; reply; article adds a final period; COMMODIFICATION 0.75 ("corporate music") | A6 |
| ART-55 | L83 | @ZhonWeak: "what makes a song nice isn't just the names…and the producers." | reproduced | `UgzKwnNxZyv3Sc-LCMJ4AaABAg.AMV7AOm0YqEAMXSxzKor9X`; ✓ Golden; reply. The quote is cut mid-clause with an added period; the source continues "…and the producers who engineer the sounds and instrumentals (basically your DJ for the layman)". COMMODIFICATION 0.75 ("commercial music") | A6 |
| ART-56 | L83 | Both examples match COMMODIFICATION / MARKET LOGIC in code | reproduced | See ART-54/55 | A6 |
| ART-57 | L85 | 14 market-logic matches, mean 0.77 | reproduced | 14; 0.7736 | A3 |
| ART-58 | L85 | @fonumanukeu-bv9ty: "it was probably just a money grab" | reproduced | `UgwuW7mdT6sWTl7WQv94AaABAg.AJjC-P-dpYRAL1RR9xZYBu`; ✓ Golden; reply; COMMODIFICATION 0.78 ("money grab") | A6 |
| ART-59 | L91 | Seven REGRESSIVE_LISTENING matches, mean 0.70 | reproduced | 7; 0.7043 | A3 |
| ART-60 | L91 | @Dr_Darrow, "Ordinary", uses "its terrible, elevator music..." | **wrong** | That text is `Ugyr-uHqQzgLQZQtpVV4AaABAg.ARLJk52UAq-ARLr7bZ93Vz` by **@alwaysright3718** (reply to @wmf1595), REGRESSIVE 0.82 via "elevator music"; language assigned `ca`. @Dr_Darrow has exactly one comment in the corpus | A6 |
| ART-61 | L91 | Same sentence presents both phrases as one commenter's | **wrong** | Stitched from two separate sibling replies under parent `Ugyr-uHqQzgLQZQtpVV4AaABAg` (author @Алекс-Кузма) | A6 |
| ART-62 | L91 | @Dr_Darrow: "another ordinary overprocessed pile of garbage … braindead ordinaries." | reproduced | `Ugyr-uHqQzgLQZQtpVV4AaABAg.ARLJk52UAq-ARMvfD0ASKT`; ✓ Ordinary; reply; exact; REGRESSIVE 0.82 via "braindead" | A6 |
| ART-63 | L93 | Popularity sorting affects what the collector encounters | not checkable | Code uses `SORT_BY_POPULAR`; no comparison data exists (as the article itself says) | code read |
| ART-64 | L97 | FR largest at 166, then STANDARDIZATION 81; STANDARDIZATION leads only among the other five | reproduced | 166 > 81 > 14 > 7 > 3 > 1 | A3 |
| ART-65 | L99 fig 02 | 272 assignments across 269 comments | reproduced | 272; 269 | A2 |
| ART-66 | L101–110 | Table: counts, mean and max weights for six labels; "269 / 84,816 = 0.3171%" | reproduced | Table exact: means 0.6435, 0.75, 0.7736, 0.7043, 0.6667, 0.4841; maxima 0.85, 0.75, 0.88, 0.82, 0.80, 0.82. The footnote's 0.3171% should be 0.3172% (counted once, under ART-44) | A3 |
| ART-67 | L112 | FR matches often rely on "underrated", "timeless", "refreshing" | reproduced | 129 of 166 FR matches contain underrated/timeless/refreshing/breath-of-fresh-air spans; 127 contain only such spans; 122 of 166 carry weight 0.45 | A9 |
| ART-68 | L112 | FR mean weight 0.48; no minimum-weight filter applied | reproduced | 0.4841; no filter in code | A3 |
| ART-69 | L114, fig 08 | Phrase chart counts each comment once per exact phrase; replaces token-frequency plots | reproduced | `figures.py` uses a per-comment phrase set; `main`'s `word_freq_chart` counts every token. Top STD phrase "generic" 17; top FR "underrated" 52 | A9 |
| ART-70 | L118 fig 07 | Dotted ticks are `labels.yaml` minimums, not enforced | reproduced | `figures.py` reads `min_confidence` only for plotting | code read |
| ART-71 | L122 fig 09 | Exactly 3 two-label comments, each STD + {market logic, regressive, FR}; none with 3+ | reproduced | Label-count distribution {0: 84,547, 1: 266, 2: 3}; pairs STD+COMM (@ceej93, undressed), STD+REG (@The_Null_Theory, Golden), STD+FR (@RAMBO5-g6t, BAILE) | A3 |
| ART-72 | L126 fig 06 | Per-1,000 rates; second series excludes FR | reproduced | Code as described. Range 0 (EoO, VeLDÁ) to 27.5 (Man I Need: 68 matches, 63 of them FR) | A3 |
| ART-73 | L132 | @ivobaki3751 "Golden" quotation | reproduced | `UgwIFz4c9xxqkLXJrT54AaABAg.AJlXvUmlSH4AOUwykMyaao`; ✓; reply; exact | A6 |
| ART-74 | L134 | Detector labels it standardization | reproduced | STANDARDIZATION 0.85 ("same pattern"), the top-weighted STD match | A6 |
| ART-75 | L136 | @sandyg4646 challenges another user: "k pop is extremely formulaic…what does that tell you?" | reproduced | `UgwumRLI5aWYh9ufjP14AaABAg.AJk6bEmRdlBAMOrdImDass`; ✓; Golden; reply to @Belphaggor. Wording: the article drops the leading "Yeah, but " and turns straight double quotes into curly single quotes. STANDARDIZATION 0.80 ("formulaic"); the article states no label | A6 |
| ART-76 | L138 | @estuchedepeluche2212 on "undressed"; code matches standardization, not FR; spelling is the commenter's | reproduced | `UgyjribltXi8rONfki94AaABAg`; ✓; **top-level**; STANDARDIZATION 0.55 ("Derivative"); no FR; source has "Umberto Ecco". Article changes `"…"` to `‘…’` | A6 |
| ART-77 | L146 | Rules match 269 of 84,816 stored comments, 15 songs | reproduced | Same as ART-03 | A2 |
| ART-78 | L146 | Unit tests and notebook audits establish computational consistency | reproduced | `pytest nlp_pipeline/tests -q` → 112 passed; notebook assertions hold | `python -m pytest nlp_pipeline/tests -q` |
| ART-79 | L158 fn 1 | Repo has "frozen dataset, selected song list, pipeline, notebook and **reproducible chart code**" | **wrong** | `main`: dataset (LFS pointer, oid = 5791c2…), CSV, pipeline and notebook present, but **no `figures.py`, `analysis.py`, `collect_comments.py` or `test_analysis.py`**. `main`'s notebook is unseeded and draws none of the 9 article figures. Chart code exists only on the unmerged branch | A12 |
| ART-80 | L156 works cited 5 | "Analysis code, frozen corpus and song metadata" at the GitHub URL | unsupported | On `main` the rule counts can be regenerated (old notebook), but the seeded language counts, the summary table and the figures cannot | A12 |
| ART-81 | L8, L69, L75, L79, L89, L155 | Adorno died 1969; quotations and page numbers; Spotify playlist includes older releases | not checkable | External | n/a |
| ART-82 | L4 vs L16 | "84,816 YouTube comments associated with 15 selected songs" without noting 20 URLs in the summary | not checkable | Editorial scope; the body discloses 20 URLs | n/a |

**Repeated-text decomposition (ART-18).** Key = `raw_text.str.strip().str.lower()`; a repeat is any row after the first occurrence of its key, in file order (A4).

| Subset of the 20,084 repeats | Rows | Share |
| --- | ---: | ---: |
| Normalized text < 10 chars | 17,495 | 87.1% |
| 10–24 chars | 1,664 | 8.3% |
| ≥ 25 chars | 925 | 4.6% |
| Emoji-only (ingest flag) | 3,803 | 18.9% |
| Trivial (< 3 letters after cleaning) | 9,372 | 46.7% |
| Empty after cleaning | 90 | 0.4% |
| Author had already posted the same text (same-author repeat) | 2,027 | 10.1% |
| Different author from every earlier occurrence | 18,057 | 89.9% |
| Repeat row is a reply | 18,383 | 91.5% |
| Repeat row is top-level | 1,701 | 8.5% |
| Same song as an earlier occurrence | 16,443 | 81.9% |
| ≥ 25 chars and same-author | 772 | 3.8% |
| ≥ 25 chars and different author | 153 | 0.8% |

Most frequent keys: "me" 2,407; "yo" 842; "❤" 667; "yes" 591; "meee" 391. Among matched comments, 14 of 269 are repeats (255 distinct normalized texts). Several are templated FR texts posted by different accounts ("This video is underrated I will come back…").

## 2. Notebook on this branch (`testing-adorno.ipynb`)

| ID | Location | Claim (brief) | Verdict | Computed value | Reproduce |
| --- | --- | --- | --- | --- | --- |
| NB-01 | cell 0 | 84,816 comments · 15 songs · six categories | reproduced | 84,816; 15; 6 | A2 |
| NB-02 | cell 0 | Run All never contacts YouTube | reproduced | No downloader import in any code cell | dump of code cells |
| NB-03 | cell 1 | Five solo Bad Bunny entries + one collaboration | reproduced | See ART-12 | CSV |
| NB-04 | cell 1 | 20 source URLs vs 15 in CSV, including a visualizer; not one video per song | reproduced | See ART-07/08/09 | A1 |
| NB-05 | cell 1 | Collection used a global 450,000-row cap | unsupported | See ART-10 | A1, A13 |
| NB-06 | cell 1 | Merge steps and per-video logs unavailable | reproduced | None in repo | A12 |
| NB-07 | cell 2 | Seeded assignments "differ slightly from the old unseeded notebook" | not checkable | `main` stores only an unlabeled bar chart. Seed-to-seed variation (2,873 rows, seed 1) suggests the scale | A5 |
| NB-08 | cell 2 | Text cleaning and rule counts unchanged from the old notebook | reproduced | `git diff main -- nlp_pipeline/preprocess.py` changes only an import and a docstring; `regex_rules.yaml` hash identical on both branches; `main` cell 22 shows the same six counts | A12 |
| NB-09 | cell 4 | Ingestion dedups comment IDs, not wording | reproduced | `drop_duplicates(subset="comment_id")` | code read |
| NB-10 | cell 5 log | "6207 rows contain emoji-only text" | reproduced | 6,207 | A11 |
| NB-11 | cell 5 output | comments 84,816; songs 15; URLs 20; replies 66,766; repeats 20,084; trivial 14,464 | reproduced | All six exact | A2 |
| NB-12 | cell 6 output | Per song × URL counts (20 rows) | reproduced | All 20 match (e.g. Golden alVxuz0Tqx4 = 4, yebNIHKAC4A = 9,372) | A1 |
| NB-13 | cell 8 output | Length table (19/18, 48,862/50,308, 65,359/66,332, 0/224); mean wc 7.69; replies 78.72% | reproduced | All exact | A2 |
| NB-14 | cell 8 output | Full 47-row language table | reproduced | All 47 counts identical at seed 0 | A5 (seed 0 check) |
| NB-15 | cell 9 | Weights are max matching weight; `labels.yaml` minimums unenforced; comment-wide negation | reproduced | See ART-38/40/41 | code read |
| NB-16 | cell 10 output | Label table; "269 / 84,816 (0.3172%)"; 272 assignments; 3 multi-label | reproduced | Exact; **contradicts the article's 0.3171%** | A3 |
| NB-17 | cell 12 output | Top-3 examples per label (IDs, authors, spans) | reproduced | Same IDs in the same stable-sort order (e.g. REGRESSIVE: @arami187, @Dr_Darrow, @alwaysright3718) | A3 |
| NB-18 | cells 13–14 | 272 assignments over 269 comments; co-occurrence diagonal = all matches; 3 multi-label rows | reproduced | Matrix and 3 rows exact | A3 |
| NB-19 | cell 15 | Nine figures, CSVs, PNG/SVG/PDF; phrase chart counts comments once per phrase | reproduced | `figures.py` writes 9 PNG + 9 SVG + PDF + 6 CSV | code read |
| NB-20 | cell 17 | Exports never look up metadata by text | reproduced | `export_matches` uses frame rows; tracked `reports/matched_comments_detailed.md` is byte-identical to a fresh export; `matched_comments.json` has 269 unique IDs | A8 |
| NB-21 | cell 18 output | Dataset SHA-256 `5791c24f…2bf`; rules SHA-256 `8bb5477a…f6e` | reproduced | Both match (`shasum -a 256`). The stored output path `/home/ubuntu/repos/…` shows the outputs came from another machine; logs dated 2026-10-02 | `shasum -a 256 data/comments_merged.json nlp_pipeline/regex_rules.yaml` |
| NB-22 | cell 19 | 269 (0.32%), 166 FR, 81 STD; 66,766 reply rows | reproduced | Exact | A2 |
| NB-23 | cell 19 | Unit tests and assertions establish computational consistency, not semantic validity | reproduced | 112 tests pass; assertions hold | pytest |

## 3. README on this branch

| ID | Location | Claim (brief) | Verdict | Computed value | Reproduce |
| --- | --- | --- | --- | --- | --- |
| RD-01 | L3–5 | 84,816 comments, 15 songs; 269 match (0.32%) | reproduced | Exact | A2 |
| RD-02 | L10 | "Essay source" link to `portfolio-website/blob/main/data/articles/adorno-culture-industry-youtube.js` | **wrong** | Path removed in portfolio commit `32537d2` ("Store articles as Markdown/HTML files"); the essay is now `content/articles/adorno-culture-industry-youtube.md`. GitHub itself was not queried | `git -C ../portfolio-website log --all --oneline -- data/articles/adorno-culture-industry-youtube.js` |
| RD-03 | L9, L57 | Nine figures | reproduced | 9 | `figures.py` |
| RD-04 | L17 | Five solo Bad Bunny + VeLDÁ | reproduced | See ART-12 | CSV |
| RD-05 | L17 | Ranking source, stream totals, snapshot date not retained | reproduced | None in repo | A12 |
| RD-06 | L17 | Spotify *Top Tracks of 2025 Global* is not a release-year filter | not checkable | External | n/a |
| RD-07 | L19 | 20 source URLs vs 15; five songs with two URLs; includes a visualizer | reproduced | See ART-07/08/09 | A1 |
| RD-08 | L21 | Global 450,000-comment cap | unsupported | See ART-10 | A1, A13 |
| RD-09 | L21 | 66,766 replies (78.72%) | reproduced | Exact | A2 |
| RD-10 | L21 | 20,084 repeated normalized texts beyond first occurrence | reproduced | Exact; see the decomposition table | A4 |
| RD-11 | L25 | Python 3.11+ required | not checkable | Not tested on other versions | n/a |
| RD-12 | L50 | CLI accepts `--dataset`, `--output`, `--language-seed` (default 0) | reproduced | Plus `--figures` | `analysis.py` `main()` |
| RD-13 | L54 | `summary.json` has counts, length stats, language seed, input SHA-256 hashes | reproduced | Keys present, including `dataset_sha256` and `rule_config_sha256` | `reports/generated/summary.json` |
| RD-14 | L55 | `matched_comments.json`: one record per matched ID with metadata and spans | reproduced | 269 records, 269 unique IDs | A8 |
| RD-15 | L56–57 | Detailed report repeats multi-label rows per section; `figures/` has PNG/SVG/PDF/CSV | reproduced | Code as described | code read |
| RD-16 | L59 | Seeded run 29,271 / 12,484 / 14,723 | reproduced | Exact at seed 0; see ART-13 for other seeds | A2, A5 |
| RD-17 | L59 | Six rule counts do not change with the seed | reproduced | Rules read only `clean_text`, which does not depend on the seed. The old unseeded notebook shows identical counts | code read; `main` nb cell 22 |
| RD-18 | L63–66 | Pipeline steps: ingest, preprocess, match, ID-based audit | reproduced | Code as described | code read |
| RD-19 | L70–75 | Measurement table (8 numbers) | reproduced | All exact | A2 |
| RD-20 | L79–88 | Rule table; 272 assignments across 269; three two-label rows; pairs; diagonal semantics | reproduced | Exact | A3 |
| RD-21 | L90 | `labels.yaml` minimums, accuracy targets, sarcasm and quoted-voice policies are not implemented | reproduced | `RuleMiner` never reads `labels.yaml`. Note: `labels.yaml` also says "NONE is set automatically", but no code assigns a NONE label (`grep -rn NONE *.py nlp_pipeline/*.py` → nothing) | grep |
| RD-22 | L112 | `collect_comments.py` uses the 15-row CSV and popularity order, refuses to overwrite, reports partial failures | reproduced | Code as described | `collect_comments.py` |
| RD-23 | L47, L127 | Tests cover repeated-text metadata provenance; tracked matched report regenerated by comment ID | reproduced | `test_analysis.py::test_repeated_text_retains_comment_metadata`; tracked report identical to fresh export | A8 |

## 4. Old notebook on `main` (`git show main:testing-adorno.ipynb`)

Cells are numbered from 0 in notebook order.

| ID | Location | Claim (brief) | Verdict | Computed value | Reproduce |
| --- | --- | --- | --- | --- | --- |
| MN-01 | cells 0, 41 | Corpus is "the 15 most-streamed songs of 2025" | contradicted elsewhere | The article, README and branch notebook define the selection as songs *released* in 2025 and say no ranking was retained | `cat data/youtube_urls.csv` |
| MN-02 | cells 0, 41 | 84,816 (~85,000) comments from 15 tracks | reproduced | 84,816; 15 titles (20 URLs, not stated) | A2 |
| MN-03 | cell 0 table; cells 16, 32 | FORMAL_RESISTANCE = "counter-evidence", "moments that genuinely resist the Culture Industry" | contradicted elsewhere | Article L46: "a candidate interpretation, not established counter-evidence"; 127 of 166 FR matches rest only on underrated/timeless/refreshing/breath-of-fresh-air spans | A9 |
| MN-04 | cell 2 | Source is Spotify *Top Tracks of 2025 Global*, "top 50 songs with most streams" | contradicted elsewhere | Article L14 and README L17 say the selection differs from that playlist. Playlist content is not checkable here | n/a |
| MN-05 | cell 3 | Collection code: all comments per video, global cap 450,000, saved to `data/youtube_comments.json` | unsupported | As provenance of the frozen file: 84,816 < 450,000; 977–1,258 top-level per primary URL with no per-video limit in code; 5 URLs not in the CSV; output name differs from `comments_merged.json` | A1, A13 |
| MN-06 | cell 5 | If Adorno is right, sections should be dominated by short, low-information reactions; length as an information proxy | contradicted elsewhere | Article L28/L34: shortness alone cannot establish passive consumption | n/a |
| MN-07 | cell 8 | "The vast majority of comments are under 100 characters" | reproduced | 77,443 of 84,816 source texts (91.3%) under 100 chars | A11 |
| MN-08 | cell 8 | Distribution "consistent with Adorno's theory of passive, low-effort consumption" | contradicted elsewhere | Same as MN-06 | n/a |
| MN-09 | cell 8 | Short comments include single words ("fire", "mid") | unsupported | Cleaned, lowercased comments equal to "fire": **0**; equal to "mid": **1** (45 are "🔥"-type) | A11 |
| MN-10 | cell 10 output | Top 10 commenters (@martasouza5096 111, @sarascialdoni. 106, …, @Karmamusic-1 42) | reproduced | All 10 exact | `f.author.value_counts().head(10)` |
| MN-11 | cells 11, 13 | Long or most-replied comments are catharsis, glamor, heartwarming stories, copypasta | not checkable | Semantic reading | n/a |
| MN-12 | cell 13 | Quote *"Anyone here in September 2025?"* (Soliyana-c1g, 2025) | **wrong** (wording) | `UgxrvtHZLFW_rtvVfgx4AaABAg`, @Soliyana-c1g, Ordinary, top-level, 6.3K votes; actual text "Anyone here in September 2025❤" (no question mark) | A6 |
| MN-13 | cell 15 | "Finding critique through engagement metrics was a dead end" | unsupported | Based only on reading top-25 lists; no measurement | n/a |
| MN-14 | cell 16 | "NONE label — auto-assigned when no critique dimension triggers" | **wrong** | No code produces a NONE column or label; only `labels.yaml` describes it | `grep -rn NONE analysis.py figures.py nlp_pipeline/*.py` |
| MN-15 | cell 16 | "Negation suppression — patterns *preceded by* negation words are excluded" | **wrong** | Suppression is comment-wide: any configured negation regex anywhere suppresses the whole label | `rule_miner.py` `match_text` |
| MN-16 | cell 16 | "Preserve voice — no lowercasing" | reproduced | `clean_text` does not lowercase (matching is case-insensitive) | code read |
| MN-17 | cell 19/20 outputs | 84,816 rows; 0 duplicate IDs; 0 empty; emoji-only 6,207 (7.3%); trivial 14,464 (17.1%); cleaned length mean 39.872, median 18, p25 6, p75 44, max 5,093; word count mean 7.693, max 935 | reproduced | All exact | A2, A11 |
| MN-18 | cell 21 | Classifier uses "positional matching"; "not really formulaic" is suppressed | **wrong** (positional) | The example is suppressed (negation `not\s+(really\s+)?(formulaic…)`), but nothing is positional: negations apply comment-wide | A10 |
| MN-19 | cells 22, 24 outputs | 269 (0.32%); per-label hits, averages, minima, maxima | reproduced | Exact (minima 0.45, 0.75, 0.50, 0.55, 0.55, 0.45) | A3 |
| MN-20 | cell 26 | "Sample matched comments per label, sorted by confidence" | **wrong** | Cell 27 uses `head(3)` in file order; its own STD output reads 0.50, 0.80, 0.50 | `f[f.rule_STANDARDIZATION].head(3).rule_STANDARDIZATION_conf` |
| MN-21 | cell 28 | Standardization is "the most prevalent critique dimension" | reproduced | True only if FR is excluded: 81 of the 106 assignments across the five critique labels. FR (166) is larger | A3 |
| MN-22 | cell 30 | Regressive-listening matches show "listeners describe atrophied engagement patterns" | unsupported | 7 unvalidated rule matches | A3 |
| MN-23 | cell 32 | "A preponderance of FORMAL_RESISTANCE detections would challenge the thesis; their rarity is itself a finding" | **wrong** | FR is the most frequent label: 166 of 269 matched comments (61.7%); 165 FR-only versus 104 comments with any other label | A3 |
| MN-24 | cell 33 output | 166 FR detections; top 8 by confidence | reproduced | 166 | A3 |
| MN-25 | cell 40; `main:reports/matched_comments_detailed.md` | Export with "full metadata (author, song, likes, replies)" | **wrong** | Metadata looked up by text (last occurrence wins): **10 of 269 matched comments get the wrong author, 5 the wrong song**. Example: `UgzCsKyk2CWZ84HqMhN4AaABAg` @SalmanKhan-y2p5u is reported as @NicholasHarris-b4u | A8 |
| MN-26 | cell 41 table | STANDARDIZATION "Highest" rule hits | **wrong** | Highest rule hits = FR 166; STD 81 is second overall (highest only among the five) | A3 |
| MN-27 | cell 41 table | COMMODIFICATION "High — algorithmic/label critique second-most common" | **wrong** | 14 hits (0.017%): third overall, ranked above FR's 166 ("Moderate"); second only among the five critique labels | A3 |
| MN-28 | cell 41 table | FORMAL_RESISTANCE "Moderate — counter-evidence present but modest" | **wrong** | Largest label (166) | A3 |
| MN-29 | cell 41 table | REGRESSIVE Low, AFFECTIVE Low, PSEUDO Rare | reproduced | 7, 3, 1 | A3 |
| MN-30 | cell 41 interp. 1 | "Adorno's critique persists — a detectable subset of listeners articulates each dimension" | unsupported | Each label has ≥ 1 rule match (PSEUDO exactly 1), but no match is validated as articulation | A3 |
| MN-31 | cell 41 interp. 2 | "Standardization dominates — the most common critique" | contradicted elsewhere | Article L97: the ordering cannot be treated as relative prevalence; FR outnumbers it | A3 |
| MN-32 | cell 41 interp. 3 | "Formal Resistance is real but marginal … not the dominant mode … supports Adorno's pessimism" | **wrong** | FR is the dominant rule output: 61.7% of matched comments | A3 |
| MN-33 | cell 41 interp. 4 | PSEUDO rarity "reflects how effectively it works as ideology" | unsupported | Article L81 says the opposite ("cannot show that an ideology is especially effective") | n/a |
| MN-34 | cell 41 interp. 5 | The comment section is a product of the same algorithmic logic | not checkable | No measurement in the repo | n/a |
| MN-35 | cell 41 limitations | "Non-English comments (a significant fraction) are filtered out" | **wrong** | No language filter: all 84,816 rows are matched, and 8 of 269 matches carry non-`en` codes. The "significant fraction" part holds: 55,545 (65.5%) are not `en`; 40,822 (48.1%) have another named code | A3, A5 |
| MN-36 | cell 41 | Regex misses implicit or metaphorical critique; future work | not checkable | Methodological statement | n/a |

## 5. Cross-document contradictions

| # | Between | Conflict | Data say |
| --- | --- | --- | --- |
| X1 | Article L63, L110 vs branch notebook cell 10 | 0.3171% vs 0.3172% | 0.3172% |
| X2 | Main notebook cells 0, 2, 41 vs article, README, branch notebook | "15 most-streamed songs of 2025" / Top Tracks playlist vs "songs released in 2025; ranking not retained" | Only the CSV `Subject` string exists |
| X3 | Main notebook cell 41 table vs its own cells 22/24 | FR "Moderate", COMM "High" vs 166 and 14 hits | FR 166 > STD 81 > COMM 14 |
| X4 | Main notebook cell 32 ("rarity is itself a finding") vs its own cell 33 output | FR rare vs 166 detections | FR is 61.7% of matched comments |
| X5 | Main notebook limitations vs article L57, README L96, code | "Non-English filtered out" vs "applied to the entire multilingual corpus" | Rules applied to all rows |
| X6 | Main notebook cells 0/16/32 vs article L46 | FR is counter-evidence vs candidate interpretation | n/a (interpretive) |
| X7 | Main notebook cells 5/8 vs article L28/L34 | Shortness as evidence of passivity vs not evidence | n/a (interpretive) |
| X8 | Main notebook interp. 4 vs article L81 | PSEUDO rarity shows ideology works vs cannot show this | n/a (interpretive) |
| X9 | Main notebook cell 16 and `labels.yaml` vs code | NONE auto-assigned vs never assigned | No NONE output |
| X10 | Main notebook cells 16/21 vs article L61, README L90, code | "Preceded by" or positional negation vs comment-wide | Comment-wide |
| X11 | Article footnote 1 vs `main` tree | Chart code available vs absent on `main` | Present only on the unmerged branch |
| X12 | Article L91 vs data | @Dr_Darrow said both phrases vs two authors | @alwaysright3718 + @Dr_Darrow |
| X13 | Article front matter `date: 2026-02-25` vs branch history | The article cites seeded results produced by commit `b9de691` (2026-10-02) | The latest stored comment timestamp is 2026-02-25 05:53 UTC, i.e. the scrape day; the current article text postdates that by months with no revision note |

---

## Appendix: reproduction snippets

All snippets run from the repo root with `.venv/bin/python` and assume A0 has run (`f`, `src`, `LABELS`, `RULE_COLUMNS`).

**A0 – setup**
```python
import json, re, itertools
import pandas as pd
from pathlib import Path
from analysis import build_frame, summarize, LABELS, RULE_COLUMNS
f = build_frame(Path("data/comments_merged.json"), 0)      # seed 0; 1–3 min
s = summarize(f)
src = pd.read_json("data/comments_merged.json")
hits = f[RULE_COLUMNS].any(axis=1)
```

**A1 – URLs, secondary sources, top-level per video**
```python
csv = pd.read_csv("data/youtube_urls.csv"); urls = set(csv["YouTube URL"])
src["top"] = ~src.reply; src["in_csv"] = src.youtube_url.isin(urls)
g = src.groupby(["song_title", "youtube_url"]).agg(rows=("cid", "size"), top=("top", "sum"), in_csv=("in_csv", "first"))
print(src.youtube_url.nunique(), len(urls), (src.groupby("song_title").youtube_url.nunique() > 1).sum())
print(g); print((~src.in_csv).sum(), (~src.in_csv & src.top).sum())          # 1054, 660
print(g[g.in_csv].top.min(), g[g.in_csv].top.max())                          # 977, 1258
```
Top-level counts for the primary URLs: BAILE 1,253; Don't Say 1,258; DtMF 1,189; EoO 1,114; Golden 1,144; La Plena 1,203; Man I Need 1,212; NUEVAYoL 1,191; Ordinary 1,234; Sports car 1,098; Ophelia 1,252; VOY 1,080; VeLDÁ 1,123; like JENNIE 977; undressed 1,062. Secondary URLs: 458, 4, 33, 156, 9.

**A2 – summary numbers** (identical to `python analysis.py` → `reports/generated/summary.json`)
```python
print(json.dumps({k: v for k, v in s.items() if k != "language_assignments"}, indent=1))
la = s["language_assignments"]; print(la["en"], la["es"], la["unknown"], len(la))
```

**A3 – labels, weights, overlaps, language of matches**
```python
for L in LABELS:
    w = f.loc[f["rule_" + L], f"rule_{L}_conf"]; print(L, len(w), round(w.mean(), 4), w.min(), w.max())
nl = f[RULE_COLUMNS].sum(axis=1); print(nl.value_counts().to_dict(), int(f[RULE_COLUMNS].sum().sum()))
print((f.rule_FORMAL_RESISTANCE & ~f[RULE_COLUMNS[:5]].any(axis=1)).sum(), f[RULE_COLUMNS[:5]].any(axis=1).sum())
for a, b in itertools.combinations(LABELS, 2):
    c = (f["rule_" + a] & f["rule_" + b]).sum(); c and print(a, b, c)
print(f[hits].language.value_counts().to_dict())
import yaml; mins = {k: v.get("min_confidence") for k, v in yaml.safe_load(open("nlp_pipeline/labels.yaml"))["labels"].items()}
print((f.loc[f.rule_STANDARDIZATION, "rule_STANDARDIZATION_conf"] < mins["STANDARDIZATION"]).sum())   # 20
```

**A4 – repeated-text decomposition**
```python
key = f.raw_text.str.strip().str.lower(); dup = key.duplicated()
r = f[dup].assign(key=key[dup], klen=key[dup].str.len())
same_author = pd.DataFrame({"k": key, "a": f.author}).duplicated(["k", "a"])[dup]
same_song = pd.DataFrame({"k": key, "s": f.song_title}).duplicated(["k", "s"])[dup]
print(len(r), (r.klen < 10).sum(), ((r.klen >= 10) & (r.klen < 25)).sum(), (r.klen >= 25).sum(),
      r._emoji_only.sum(), r.is_trivial.sum(), (r.text_length == 0).sum(),
      same_author.sum(), (~same_author).sum(), r.reply.sum(), (~r.reply).sum(), same_song.sum(),
      ((r.klen >= 25) & same_author).sum(), ((r.klen >= 25) & ~same_author).sum())
print(key[key.isin(key[dup])].value_counts().head(5))
```

**A5 – language seeds** (rules do not depend on the seed; only `language` is recomputed)
```python
from langdetect import DetectorFactory
from nlp_pipeline.preprocess import detect_language_safe
for seed in [1, 2]:
    DetectorFactory.seed = seed
    lang = f.clean_text.apply(detect_language_safe); vc = lang.value_counts()
    print(seed, vc["en"], vc["es"], vc["unknown"], len(vc), (lang != f.language).sum())
print((f.language != "en").sum(), (~f.language.isin(["en", "unknown"])).sum())   # 55545, 40822
```

**A6 – quotation lookup** (find by text, then report cid, author, song, reply, labels)
```python
def find(fragment):
    m = f[f.raw_text.str.contains(re.escape(fragment), case=False)]
    for _, r in m.iterrows():
        print(r.comment_id, r.author, r.song_title, "reply" if r.reply else "top", r.language,
              [(L, r[f"rule_{L}_conf"], [s[2] for s in r[f"rule_{L}_spans"]]) for L in LABELS if r["rule_" + L]])
for q in ["basic radio song, is so generic", "generic boring comment", "generic K pop from like 5",
          "purposely generic mind rot", "custom built for tiktok", "carbon copy of buttons",
          "most corporate music genres", "names on the song title", "probably just a money grab",
          "its terrible, elevator music", "overprocessed pile of garbage", "behind curtains in kpop",
          "extremely formulaic in its approach", "As Umberto Ecco said", "doesn't feel forced",
          "complex commercial entertainment product", "Anyone here in September 2025"]:
    print("##", q); find(q)
print(src[src.cid == "Ugyr-uHqQzgLQZQtpVV4AaABAg"][["author", "text"]])   # common parent of the two "Dr_Darrow" phrases
print(f[f.author == "@Dr_Darrow"].comment_id.tolist())                      # one comment only
```

**A7 – per-song cleaned-length quantiles (fig. 04)**
```python
st = f.groupby("song_title").text_length.quantile([.25, .5, .75, .9]).unstack()
st["n"] = f.groupby("song_title").size(); print(st.sort_values(0.5)); print(st[0.5].min(), st[0.5].max())
```

**A8 – export provenance (branch vs `main`)**
```bash
python analysis.py >/dev/null && diff -q reports/matched_comments_detailed.md reports/generated/matched_comments_detailed.md && echo identical
python -c "import json; m=json.load(open('reports/generated/matched_comments.json')); print(len(m), len({r['comment_id'] for r in m}))"
```
```python
# main notebook cell 40 logic: metadata dict keyed by text, last occurrence wins
lookup = {c.get("text", ""): c for c in json.load(open("data/comments_merged.json"))}
mm = f[hits]
print(sum(lookup[t]["author"] != a for t, a in zip(mm.text, mm.author)),        # 10
      sum(lookup[t]["song_title"] != s for t, s in zip(mm.text, mm.song_title)))  # 5
```

**A9 – formal-resistance phrases**
```python
from collections import Counter
broad = re.compile(r"underrated|timeless|refreshing|breath of fresh air", re.I)
fr = f[f.rule_FORMAL_RESISTANCE].rule_FORMAL_RESISTANCE_spans
print(fr.map(lambda sp: any(broad.search(x[2]) for x in sp)).sum(), fr.map(lambda sp: all(broad.search(x[2]) for x in sp)).sum())
print((f.loc[f.rule_FORMAL_RESISTANCE, "rule_FORMAL_RESISTANCE_conf"] == 0.45).sum())
for L in ["STANDARDIZATION", "FORMAL_RESISTANCE"]:
    c = Counter(); [c.update({re.sub(r"\s+", " ", x[2].lower()).strip() for x in sp}) for sp in f.loc[f["rule_" + L], f"rule_{L}_spans"]]
    print(L, c.most_common(5))
```

**A10 – vocabulary and weights**
```python
import yaml
from nlp_pipeline.rule_miner import RuleMiner
rm = RuleMiner()
for p in ["all songs sound the same", "formulaic", "generic", "cookie-cutter", "brand over substance",
          "manufactured identity", "carbon copy", "carbon copy of", "carbon copy of buttons", "algorithm bait",
          "industry plant", "cash grab", "made for TikTok", "background music", "elevator music", "mind rot",
          "engineered emotion", "fake deep", "feel forced", "breaks the mold", "genuine artistry",
          "underrated", "timeless", "not really formulaic"]:
    print(repr(p), [k for k, v in rm.match_text(p).items() if v.matched])
rules = yaml.safe_load(open("nlp_pipeline/regex_rules.yaml"))["rules"]
w = [p["confidence"] for L in rules for p in rules[L]["patterns"]]; print(len(w), min(w), max(w))
```

**A11 – short strings, trivial, emoji, timestamps, single words**
```python
alpha = f.clean_text.map(lambda t: sum(ch.isalpha() for ch in t))
print(f.is_trivial.sum(), (f.is_trivial == (alpha < 3)).all(), (f.is_trivial & (f.text_length < 25)).sum())
print(((f.language == "unknown") & ~f.is_trivial).sum())                       # 259
short = f[~f.is_trivial & (f.text_length < 10)]; print(len(short), (~short.language.isin(["en", "unknown"])).sum())
for t in ["yes", "meee", "here", "same"]:
    print(t, f[f.raw_text.str.strip().str.lower() == t].language.value_counts().head(2).to_dict())
print(f._emoji_only.sum(), f.raw_text.str.contains(r"\b\d{1,2}:\d{2}\b").sum())
print((src.text.astype(str).str.len() < 100).sum())                             # 77443
k = f.clean_text.str.strip().str.lower(); print((k == "fire").sum(), (k == "mid").sum())
print(f.text_length.describe(), f.word_count.max(), f.author.value_counts().head(10))
```

**A12 – repository contents**
```bash
git ls-tree -r --name-only main                     # 25 files; no analysis.py / figures.py / collect_comments.py / test_analysis.py
git rev-parse main origin/main pr-1-reproducible-analysis origin/devin/1790924535-reproducible-analysis HEAD
git show main:data/comments_merged.json | head -3   # LFS pointer, oid sha256:5791c24f…
git diff main -- nlp_pipeline/preprocess.py         # import + docstring only
git show main:nlp_pipeline/regex_rules.yaml | shasum -a 256   # 8bb5477a… (unchanged)
```

**A13 – reply completeness**
```python
top = src[~src.reply].copy()
present = src[src.reply].cid.str.split(".").str[0].value_counts()
gap = (pd.to_numeric(top.replies.replace("", "0")) - top.cid.map(present).fillna(0)).clip(lower=0)
print((gap > 0).sum(), int(gap.sum()))   # 682 top-level comments, 3,737 replies short
```
