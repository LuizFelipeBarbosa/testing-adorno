# Testing Adorno

In 1941, Theodor Adorno described popular-music listeners as hearing by recognition, treating hit songs as a "social cement," and saying almost nothing about the music itself (*On Popular Music*, 1941; *A Social Critique of Radio Music*, 1945). This repository tests those claims empirically against **84,816 YouTube comments across 15 hit songs first released in 2025**—and asks a sharper epistemological question: *could comments even have shown him wrong?*

The comment sections look remarkably like Adorno's portrait: roughly half of top-level comments praise the song without naming anything musical, more than a quarter of all comments are roll-calls and fan belonging, specific musical analysis is about one top-level comment in two hundred, critics are attacked roughly five times as often as matched commenters, and critique in conversation is mostly a solo voice. Yet the fit is **epistemologically cheap**. Because Adorno's framework absorbs enthusiasm, indifference, mockery, and sporadic insight alike, consistency confirms very little—and on one of the few concrete details comments *can* contradict ("mainly about melody"), commenters name the voice and lyrics instead and almost never name the melody.

> **Read the results:**
> - **General-reader essay:** [`article/adorno-culture-industry-youtube.md`](article/adorno-culture-industry-youtube.md) (long form: [`article/full-version.md`](article/full-version.md))
> - **Curated critical conversations & interactive browser:** [`reports/critical_conversations.md`](reports/critical_conversations.md) · [`reports/critical_conversations.html`](reports/critical_conversations.html) · [`reports/critical_conversations.json`](reports/critical_conversations.json)
> - **Interactive walkthrough:** [`testing-adorno.ipynb`](testing-adorno.ipynb) (runs locally in seconds without the 52 MB corpus)
> - **Full technical findings & verdicts:** [`reports/findings.md`](reports/findings.md)
> - **Audit of the earlier essay (retired regex baseline):** [`reports/claims_ledger.md`](reports/claims_ledger.md) & [`reports/pipeline_defects.md`](reports/pipeline_defects.md)

---

## Key Findings at a Glance

| Dimension | Finding (95% Interval / Floor) | Method & Validation |
|---|---|---|
| **Praise without musical content** | **49.2%** (45.2–53.2%) of top-level comments with words (TLNT) | Stratified sample (`n = 1,999`); blind κ = 0.84 (stance), 0.87 (music) |
| **Belonging & roll-calls** | **27.6–27.7%** (25.0–30.7%) of all comments (**34.0%** of replies; **13.7–14.1%** TLNT) | Sample + sole **Tier A** regex detector (`24,164` raw hits, 28.5%; held-out P = 0.82, R = 0.90; blind circularity P ≈ 0.88, R ≈ 0.83) |
| **Musical analysis (`MUSIC ≥ 2`)** | **0.52%** (0.22–1.33%) of TLNT; **≥ 83** confirmed corpus-wide | Sample + MUSIC audit (`0.51%` floor) + retrieve-verify-confirm |
| **Parts of the music named** | **Voice 2.84%**, **Lyrics 2.69%**, Rhythm 1.04%, **Melody 0.12%**, Harmony 0.01% | Contradicts Adorno's "mainly about melody"; **harmony/form** is **0.06%** (0.03–0.54%, post hoc; ≥ 28 confirmed) |
| **Commenters voicing Adorno's critique** | **≥ 238** standardization, **≥ 61** commodity critique, **≥ 9** pseudo-individualization | Retrieve-then-verify (`2,779` candidates → `823` dual-pass verified → **707** owner-confirmed floors) |
| **Turning on critics (thread census)** | Personal attacks **~5×** higher under critics: **28.9–31.1%** vs. **4.9–6.4%** under controls | Full census (`3,475` reply-bearing parents → `160` critical, `320` matched controls, `1,534` replies); 2-pass verdict **not informative**, 3-pass post hoc **consistent** |
| **Emergent critique in dialogue** | **0** emergent critiques in 200 sampled threads; **0** in 359 targeted exchanges | Pre-specified dialogue sample (`dialogue-v1`) & post hoc critical exchanges (`exchanges-v1`); both **indeterminate** |
| **Anatomy of 211 critical exchanges** | **148** solo critic vs. **46–55** built in dialogue (20.6–31.4%); **70** system critique; **196** start in replies | Dual-pass coded (`exchanges-v1`); rejected with personal attack/both in **≥ 45** vs. reasons only in **≥ 16** |

---

## Visual Highlights

![What top-level comments do](article/figures/01_what_comments_do.png)
*Half of top-level comments with words praise the song without naming anything in the music; among replies, roll-calls and belonging surge to 34.0%.*

![Replies under critics vs matched comments](article/figures/03_replies_to_critics.png)
*Across all 160 critical top-level threads and 320 same-song controls, replies under critics attack the person roughly five times as often.*

![Inside the 211 critical exchanges](article/figures/08_exchange_critique_anatomy.png)
*Inside the 211 exchanges that voice critique: sameness dominates (163), 70 critique the industry system behind the music, 196 begin inside replies, and rejections lean personal (≥ 45) rather than reasoned (≥ 16).*

---

## Study Architecture

```mermaid
flowchart TD
    Corpus["Frozen Corpus: 84,816 YouTube Comments (15 Hits of 2025)"]
    Corpus --> Sample["Stratified Sample (n = 1,999) + Standards & Duplicates"]
    Corpus --> Retrieve["Retrieve-then-Verify (2,779 Candidates)"]
    Corpus --> Census["Full Thread Census (3,475 Parents -> 160 Critical vs 320 Controls)"]
    Corpus --> Dialogue["Whole-Conversation Sample (200 of 939 Threads)"]
    Corpus --> Exchanges["Post Hoc Critical Exchanges (359 Candidate Exchanges)"]

    Sample --> Dev["Development Half + Stratum R"]
    Sample --> HeldOut["Sealed Held-Out Half (detectors-v1)"]
    Dev --> Detectors["4-Language Regex Detectors (frozen detectors/)"]
    Detectors --> HeldOut
    HeldOut --> Gate["Human Blind Sheet (150) & Circularity Check (132)"]
    Gate --> TierA["Tier A Reportable: Roll-Calls Only (24,164 Hits)"]

    Retrieve --> Confirm["Owner Confirmation (707 / 823 Confirmed Floors)"]

    Sample --> Reports["Stored Reports (reports/*.json)"]
    TierA --> Reports
    Confirm --> Reports
    Census --> Reports
    Dialogue --> Reports
    Exchanges --> Reports

    Reports --> Checks["check_article.py + verify_all.py + article_figures.py + Notebook"]
```

---

## Voices from the Corpus

Numbers show how rare critique is; reading real threads shows what it sounds like across languages *(illustrative excerpts, not a random sample)*:

> **Adorno's "thin veil" in one sentence** (*undressed*, owner-confirmed ambivalence & standardization):
> *"Derivative, not quite original, familiar, comforting, but oh, so good. As Umberto Ecco said: 'The cliches are talking and they are having a ball!'"*

> **Joint system critique in dialogue** (`X156`, *Sports car*, dual-pass coded `CONTROL`, `FALSE_DIFFERENCE`, `SAMENESS`, `EXTENDED_OTHER`):
> - **Speaker A:** *"The originality in her videos is astounding. No one is doing it like her."*
> - **Speaker B:** *"You you think she makes the videos by herself? Major Label decides everything."*
> - **Speaker G:** *"Her creative input on this music video was minimal to none. Her record label is crafting an image for her."*

**Explore all 211 agreed critical exchanges and 7 agreed emergent debates** (speaker-anonymized verbatim transcripts across English, Spanish, and Korean; no 52 MB corpus required):
- **Curated reading guide (14 thematic showcases + full 46-exchange built-in-dialogue index):** [`reports/critical_conversations.md`](reports/critical_conversations.md)
- **Self-contained interactive browser (search, song, critique-code, and response filters):** [`reports/critical_conversations.html`](reports/critical_conversations.html)
- **Structured machine-readable archive:** [`reports/critical_conversations.json`](reports/critical_conversations.json)

Additional bilingual and Korean exchanges (`X156`, `X184`, `X081`, `X257`) and owner-confirmed comments are also rendered dynamically in Section 7 of [`testing-adorno.ipynb`](testing-adorno.ipynb).

---

## Validation Status & Scientific Guardrails

- **Completed human checks (all 4 integrated):** (1) 150 blind-coded sample comments (every first-round verdict passed the agreement gate unchanged; `parent_stance` κ = 0.30 failed Concept 10's detector yardstick gate); (2) `MUSIC ≥ 2` audit (`14` confirmed); (3) blind circularity check on `132` held-out roll-call decisions; (4) manual confirmation of `707` of `823` dual-pass verified rare-concept instances.
- **Unchecked by a human:** the critic-thread census, whole-conversation sample, and critical-exchange codings rest on dual-pass language-model coding alone. The 1945 radio-essay quotations have not yet been verified against print page numbers (`docs/adorno_claims.md`).
- **Frozen invariants:** `detectors/` is sealed at git tag `detectors-v1`; `reports/detector_eval.json` is verified against its SHA-256 in `reports/detector_eval_record.json`; every number and quotation in all three prose documents is mechanically verified by `check_article.py`.

---

## Quick Start & One-Command Verification

Requires **Python 3.11+** and [Git LFS](https://git-lfs.com/) (only needed for `data/comments_merged.json`; the notebook and figure generation run without LFS).

```bash
git clone https://github.com/LuizFelipeBarbosa/testing-adorno.git
cd testing-adorno
git lfs install && git lfs pull        # fetches data/comments_merged.json (52 MB)

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# One-command full verification (frozen detectors, SHA-256 hashes, 3 docs, pytest, notebook)
python verify_all.py                   # or: make verify
python verify_all.py --fast            # quick guard + hash + document check (make verify-fast)

# Explore interactively or regenerate all 8 figures
jupyter lab testing-adorno.ipynb
python article_figures.py              # writes article/figures/01..08.png (make figures)
```

---

## Detailed Reproduction Commands

<details>
<summary><strong>Click to expand stage-by-stage reproduction commands</strong></summary>

Each command is tagged by what re-running it does: **safe** (writes nothing tracked), **re-run** (deterministically rewrites tracked outputs under `reports/` or `annotation/` from stored labels), **one-off** (built samples/batches once; outputs are stored), or **sealed** (ran once at `detectors-v1` and must not be re-run).

> **Note:** Model coding itself is not re-run by any script. Every label file under `annotation/` was produced by language-model raters following `annotation/rater_instructions*.md` and the codebooks in `docs/`, and is stored in the repository.

### Re-running the full analysis from stored labels

```bash
python standardization.py --cluster-labels annotation/cluster_labels.json   # safe
python estimates.py                                                         # re-run -> reports/results.json
python critic_census.py analyze                                             # re-run -> reports/census_results.json
python dialogue_threads.py analyze                                          # re-run -> reports/dialogue_results.json
python critical_exchanges.py analyze                                        # re-run -> reports/exchange_results.json
python retrieval_verify.py analyze                                          # re-run -> reports/retrieval_results.json
python evaluate_detectors.py --apply-yardstick-gate                         # re-run -> reports/detector_yardstick_gate.json
python detector_estimates.py                                                # re-run -> reports/detector_results.json
python circularity_sheet.py analyze                                         # re-run -> reports/circularity_results.json
python article_figures.py                                                   # re-run -> article/figures/*.png
python extract_critical_conversations.py                                    # re-run -> reports/critical_conversations.{json,md,html}
python verify_all.py                                                        # safe: guards, hashes, 3 docs, pytest, notebook
```

### Unit tests, document checks, and notebook execution

```bash
python -m pytest tests/ -q                                                  # safe: full unit test suite (make test)
python check_article.py                                                     # safe: short article vs article/numbers.json
python check_article.py article/full-version.md article/full-version-numbers.json
python check_article.py reports/findings.md reports/findings_numbers.json
jupyter nbconvert --to notebook --execute --inplace testing-adorno.ipynb    # reads reports/*.json & small tracked files only
```

### Individual stages & one-off builders

**Sample, split & rater batches (one-off):**
```bash
python sampling.py                     # annotation/sample_frame.csv, strata.json, batches/pass_a|pass_b, pilot/
python split.py                        # annotation/split.csv (tagged concepts-v1)
python supplement_sampling.py          # annotation/supplement/ (Portuguese & Korean supplement)
python make_pass_c.py                  # annotation/batches/pass_c (v1 disagreements)
python make_pass_c_v2.py               # annotation/batches_v2/pass_c (supplement disagreements)
```

**Detectors (frozen at `detectors-v1`):**
```bash
python run_detectors.py                # safe -> reports/generated/detectors/
python evaluate_detectors.py --half development   # safe -> reports/generated/detector_eval_development.json
python make_detector_workspace.py      # safe -> detector_workspace/ (ignored)
# python evaluate_detectors.py --half held_out --unseal   # SEALED — ran once at detectors-v1; refuses to re-run
```

**Retrieval, census, dialogue, exchanges & human sheets:**
```bash
python retrieval_verify.py batches && python retrieval_verify.py second-pass   # one-off
python critic_census.py parents                                                # one-off
python critic_census.py replies --second-pass-batches                          # one-off
python critic_census.py replies --reply-batches --max-replies-per-thread 150   # one-off
python critic_census.py replies --third-pass-batches                           # one-off
python dialogue_threads.py sample                                              # one-off
python critical_exchanges.py frame                                             # one-off
python blind_set.py --music-audit                                              # re-run -> annotation/human/music_audit_sheet.csv
```

**Archived baseline (`nlp_pipeline/`) & optional live scraping:**
```bash
python analysis.py --figures           # safe -> reports/generated/ (archived 269-match English-only baseline)
python collect_comments.py --output data/new_collection.json --max-comments 450000   # optional live scrape; never overwrites frozen corpus
```

</details>

---

## Repository Layout

```text
README.md, pyproject.toml, requirements.txt, Makefile
verify_all.py                    One-command verification harness (guards, SHA-256, docs, pytest, notebook)
testing-adorno.ipynb             Self-contained interactive walkthrough of all stored results & real excerpts

article/                         Publication-ready essays, sourced numbers, and figures:
  adorno-culture-industry-youtube.md, numbers.json
  full-version.md, full-version-numbers.json
  figures/                       8 editorial PNGs generated by article_figures.py
article_figures.py               Draws article/figures/01..08.png directly from reports/*.json
check_article.py                 Mechanically checks every number and quotation against its JSON/doc source

data/                            Frozen corpus comments_merged.json (Git LFS) & youtube_urls.csv
docs/                            Ledger, concept definitions, codebooks, and pre-committed decision rules:
  adorno_claims.md               Every Adorno quotation and claim (ledger)
  concepts.md                    The 17 concepts and their yardsticks (tag concepts-v1)
  codebook.md, codebook_v2_supplement.md, codebook_census.md,
  codebook_dialogue.md, codebook_exchange.md, codebook_verification.md
  decision_rules.md (+ _addendum), detector_rules.md (+ _addendum),
  dialogue_rules.md (tag dialogue-v1), exchange_rules.md (tag exchanges-v1)

Sample & first-round analysis
  sampling.py, split.py, supplement_sampling.py, make_pass_c.py, make_pass_c_v2.py
  annotation_data.py, yardstick.py, estimates.py, standardization.py

Frozen four-language regex detectors (tag detectors-v1 — do not modify)
  detectors/                     Normalisation, language ID, YAML cues/lexicons, composites
  run_detectors.py, evaluate_detectors.py, detector_estimates.py, make_detector_workspace.py

Rare concepts, census, conversations & human validation
  retrieval_verify.py, critic_census.py, dialogue_threads.py, critical_exchanges.py
  extract_critical_conversations.py, blind_set.py, circularity_sheet.py

tests/                           Unit & regression test suite (pytest tests/ -q)
annotation/                      Sample frames, splits, rater batches/labels, human/ sheets & confirmations
reports/                         findings.md, findings_numbers.json, all 8 results JSONs,
                                 critical_conversations.{md,html,json},
                                 sealed detector_eval.json + _record.json, claims_ledger.md, pipeline_defects.md
nlp_pipeline/, analysis.py, figures.py, collect_comments.py
                                 Archived regex baseline (measured in findings.md) & optional live scraper
```

---

## Methodological Limits

- **Comments are not listening.** Commenters are a self-selected minority writing public text after the fact; rare musical analysis fits both inattentive listeners and attentive ones who do not write analysis under music videos.
- **One language-model family, partial human audit.** Blind coding (150 items), the MUSIC audit, the circularity check (132 items), and retrieval confirmation (707/823) validate the core main-sample dimensions and the Tier A roll-call detector, while revealing weak agreement on `parent_stance` (κ = 0.30). Census, dialogue, and critical-exchange codings have no human audit.
- **Truncated, popularity-sorted snapshot with no comparison corpus.** Results describe these 84,816 rows across 15 songs (6 by Bad Bunny) and cannot separate popular-music listening from YouTube comment norms in general.
- **Post hoc choices.** Concept definitions, Concept 16 (replacing Rule 6), the census's third pass, and the critical-exchanges follow-up were designed after earlier results had been seen; only their scoring procedures were fixed before their own data were coded.
- **Verified counts are floors with unknown recall**, and the Dirichlet interval method is conservative on rare categories.
- **Consistency is cheap.** Adorno's account absorbs praise, belonging, cynicism, and sporadic critique alike—so these comments illustrate him more than they test him.
