# Testing Adorno

## The question and the short answer

Theodor Adorno described popular-music listeners as hearing by recognition, using music as a "social cement" and saying almost nothing about the music itself ("On Popular Music", 1941; "A Social Critique of Radio Music", 1945). This project asks whether **84,816 stored YouTube comments on 15 songs first released in 2025** look like that, and whether they could have shown him wrong.

**Short answer, provisional.** On a stratified sample of 1,999 coded comments, the comment sections are mostly praise that names nothing musical, and belonging: about half of top-level comments with words are positive and name no feature of the music, 49.2% (45.2–53.2%), and saying anything specific about how the music sounds is about one top-level comment in two hundred, 0.52% (0.22–1.33%). Adorno's account fits this, but the fit is cheap, because his essay explains enthusiasm, criticism and mockery alike; of the two statements comments could contradict, "rarely or never about harmony and form" fits (0.06% (0.03–0.54%), a post hoc test) and "mainly about melody" does not. Commenters do voice his critique, rarely (at least 261 comments say the music is samey or copied); fans do turn on critics, though the pre-set test did not reach a verdict; conversations did not become critical; and of the regex detectors scored on held-out data, only the roll-call detector met the bar for corpus-wide counts.

Read [`reports/findings.md`](reports/findings.md) for the full statement of results, verdict by verdict, with intervals, departures from the pre-set rules and limits. A draft article for a general reader is in [`article/`](article/) (`adorno-culture-industry-youtube.md`, with its table of sourced numbers `numbers.json`); it is in progress. The [earlier published essay](https://github.com/LuizFelipeBarbosa/portfolio-website/blob/main/content/articles/adorno-culture-industry-youtube.md) rests on the retired regex baseline; section 1 of [`reports/claims_ledger.md`](reports/claims_ledger.md) audits it.

## Status

**Model-coded, human checks pending, nothing validated yet.** Every figure was coded by a language model and has not been checked by a person. The owner's blind codes on 150 comments are not in, so no result has passed the human agreement check the rules require; the MUSIC audit, the circularity check of the roll-call detector, the confirmation of the 823 verified rare-concept instances and the check of the radio-essay quotations are pending too. Until the blind sheet is in, describe every figure as "coded by a model, not yet checked by a person". Verdicts can still change: a rule whose governing code has κ below 0.4 becomes "not reportable".

## Layout

```text
README.md, requirements.txt      This file; pinned packages for the analysis and the notebook
testing-adorno.ipynb             Short walk through the stored results in reports/*.json (no heavy stage)

data/                            Frozen corpus comments_merged.json (Git LFS) and the song list youtube_urls.csv
docs/                            What is measured and how it is judged:
  adorno_claims.md                 every Adorno quotation and claim (the ledger)
  concepts.md                      the 17 concepts, each with its yardstick in the codes (tag concepts-v1)
  codebook.md                      v1 comment codes (tag codebook-v1)
  codebook_v2_supplement.md        five supplement codes (tag concepts-v1)
  codebook_census.md, codebook_dialogue.md, codebook_verification.md
                                   coding guides for the census, conversations and retrieval verification
  decision_rules.md (+ _addendum)  first-round rules and verdict thresholds, fixed before coding
  detector_rules.md (+ _addendum)  how detectors are written, scored, tiered and reported; census rules
  dialogue_rules.md                the conversation hypothesis and its decision rule (tag dialogue-v1)
  exchange_rules.md                post hoc follow-up: is critique built between speakers? (tag exchanges-v1)

Sample and first-round estimates
  sampling.py                    stratified probability sample, pilot set and rater batches -> annotation/
  split.py                       development / held-out halves of the sample -> annotation/split.csv
  supplement_sampling.py         Portuguese and Korean supplement for language-specific scoring
  make_pass_c.py, make_pass_c_v2.py
                                 third-pass rater batches where passes A and B disagree (v1, supplement)
  annotation_data.py             shared loading, validation and consensus code for the label files
  yardstick.py                   each concept's yardstick as a test on an item's consensus codes
  estimates.py                   weighted estimates, rater agreement, rule verdicts -> reports/results.json
  standardization.py             corpus-wide duplicate and template measures (concept 2, rule 5c)

Detectors (regex, four languages)
  detectors/                     normalisation, language, cue store (cues/, lexicons/), context helpers,
                                 concept composites; WRITING_PATTERNS.md and ADDING_A_LANGUAGE.md
  run_detectors.py               apply every detector to the corpus -> reports/generated/detectors/
  evaluate_detectors.py          score detectors against yardsticks (development free; held-out sealed)
  detector_estimates.py          corpus figures the rules allow -> reports/detector_results.json
  make_detector_workspace.py     the pattern writers' workspace -> detector_workspace/ (ignored)

Rare concepts, census, conversations
  retrieval_verify.py            "retrieve then verify" counts -> reports/retrieval_results.json
  critic_census.py               threads under critical comments, rule 4a -> reports/census_results.json
  dialogue_threads.py            whole-conversation analysis -> reports/dialogue_results.json
  critical_exchanges.py          critical-exchanges follow-up -> reports/exchange_results.json

Human checks and documents
  blind_set.py                   the blind sheet and the MUSIC audit sheet -> annotation/human/
  circularity_sheet.py           the circularity sheet for the roll-call detector, and its analysis
  check_article.py               checks a document's numbers and quotations against their sources

Archived baseline and collection
  nlp_pipeline/                  the original regex pipeline (regex_rules.yaml, labels.yaml), kept as a
                                 measured baseline; also holds every unit test (nlp_pipeline/tests/)
  analysis.py, figures.py        baseline CLI and figures; figures.py also holds the shared plot style
  collect_comments.py            optional live scrape; not part of reproduction

annotation/                      Sample frames, strata and splits; rater batches (batches*/) and labels
                                 (labels*/) for every coding task; census/, dialogue/, retrieval/,
                                 supplement/, pilot/; rater_instructions*.md; human/ (the owner's sheets)
reports/                         findings.md (current results), findings_numbers.json (its sourced numbers),
                                 the results JSON files above, detector_eval.json and _record.json (sealed),
                                 claims_ledger.md, pipeline_defects.md, historical exploratory exports
reports/generated/               Rebuilt outputs (ignored by Git)
article/                         Draft article and numbers.json (in progress)
```

## Setup

You need Python 3.11+ and [Git LFS](https://git-lfs.com/). Run every command from the repository root. Install both requirement files: `requirements.txt` alone lacks `langdetect`, `pydantic` and `pytest`.

```bash
git clone https://github.com/LuizFelipeBarbosa/testing-adorno.git
cd testing-adorno
git lfs install
git lfs pull                       # fetches data/comments_merged.json

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r nlp_pipeline/pipeline_requirements.txt

python -m pytest nlp_pipeline/tests -q
```

## Reproduce

Each command below is marked by what re-running it does:

- **safe**: writes nothing tracked (only `reports/generated/`, `detector_workspace/` or nothing at all);
- **re-run**: deterministic; rewrites tracked files under `reports/` or `annotation/` from the stored inputs. Re-run these when inputs change, for example after the owner's files arrive;
- **one-off**: drew a sample or built rater batches once. The output is stored and there is no reason to rebuild it; some of these scripts refuse to overwrite;
- **sealed**: ran once and must not be run again.

**The coding itself is not re-run by any script.** Every label file was produced by language-model raters following `annotation/rater_instructions*.md` and the guides in `docs/`, reading the stored batches: `annotation/labels/` and `labels_v2/` (passes A, B and C), `pilot/`, `supplement/labels*/`, `census/labels/`, `dialogue/labels/` and `dialogue/pilot/`, and `retrieval/labels/`. They are stored, not regenerated. `annotation/cluster_labels.json`, the labels for the largest duplicate clusters, is likewise a stored input to `standardization.py`.

### Re-running the analysis from the stored labels

This is the sequence to run after any input changes. Every step is **re-run** or **safe**:

```bash
python standardization.py --cluster-labels annotation/cluster_labels.json   # safe
python estimates.py                  # reports/results.json; reads standardization.json for rule 5c
python critic_census.py analyze      # reports/census_results.json
python dialogue_threads.py analyze   # reports/dialogue_results.json
python critical_exchanges.py analyze # reports/exchange_results.json
python retrieval_verify.py analyze   # reports/retrieval_results.json, annotation/retrieval/to_confirm.csv
python evaluate_detectors.py --apply-yardstick-gate   # reports/detector_yardstick_gate.json once the blind sheet is in; writes nothing before
python detector_estimates.py         # reports/detector_results.json; reads results.json, detector_eval.json and the gate file
python check_article.py reports/findings.md reports/findings_numbers.json   # safe, read-only
jupyter nbconvert --to notebook --execute --inplace testing-adorno.ipynb
```

`estimates.py` gives byte-identical output if you leave out `--timestamp`. `detector_estimates.py` and `retrieval_verify.py analyze` also record the current commit in their `meta`, so those fields change with HEAD. `retrieval_verify.py analyze` reads `reports/results.json`, so run it after `estimates.py`.

### Every stage

**Archived regex baseline** (`nlp_pipeline/`). It matched 269 comments (0.32% of the corpus); every match is coded in the sample and measured in `reports/findings.md` ("The old pipeline, measured") and [`reports/pipeline_defects.md`](reports/pipeline_defects.md).

```bash
python analysis.py --figures         # safe: summary, matched-comment reports, figures -> reports/generated/ (several minutes)
```

Language detection is seeded (`--language-seed`, default 0); `--dataset` and `--output` are also accepted.

**Sample and split.**

```bash
python sampling.py                   # one-off: annotation/sample_frame.csv, strata.json, batches/pass_a|pass_b, pilot/ (several minutes)
python split.py                      # one-off: annotation/split.csv, tagged concepts-v1 before any pattern existed
python supplement_sampling.py        # one-off: annotation/supplement/ (Portuguese and Korean held-out supplement)
python make_pass_c.py                # one-off: annotation/batches/pass_c from v1 passes A and B (overwrites)
python make_pass_c_v2.py             # one-off: annotation/batches_v2/pass_c for the supplement codes (refuses without --force)
```

All are seeded and deterministic; `sampling.py` rewrites its tracked files with identical content.

**First-round estimates.**

```bash
python estimates.py                  # re-run: reports/results.json
```

It needs passes A and B; pass C, the owner's blind labels and the MUSIC audit are optional and their presence is recorded in `meta.inputs_present`. `--allow-invalid` drops and reports bad rows instead of stopping; `--skip-supplement` runs the v1 part alone.

**Detectors.**

```bash
python run_detectors.py              # safe: reports/generated/detectors/ (--jobs sets worker processes)
python evaluate_detectors.py --half development   # safe: reports/generated/detector_eval_development.json and error lists
python make_detector_workspace.py    # safe: detector_workspace/ (ignored), what pattern writers may see
python evaluate_detectors.py --apply-yardstick-gate   # re-run: reports/detector_yardstick_gate.json (after the blind sheet and estimates.py)
python detector_estimates.py         # re-run: reports/detector_results.json
```

`python evaluate_detectors.py --half held_out --unseal` is **sealed**. It ran once, on a clean tree at tag `detectors-v1`, and wrote `reports/detector_eval.json` and `reports/detector_eval_record.json` (the commit and the output's hash). It refuses to run again; do not try to make it.

It ran before the owner's blind sheet existed, so every yardstick there is "not yet human-validated". `--apply-yardstick-gate` applies the yardstick gate of `docs/detector_rules.md` to those stored scores afterwards, without scoring again: it checks `reports/detector_eval.json` against the hash in its record, refuses a `reports/results.json` that does not reflect the current `annotation/human/blind_labels.csv`, and writes `reports/detector_yardstick_gate.json` (per concept: the gate and the agreement behind it, the sealed tier, and whether the concept is still reportable). It never changes the sealed files, and without the blind sheet it writes nothing. When the gate file exists, `detector_estimates.py` treats a concept as reportable only if its tier allows it and its yardstick did not fail the gate, and refuses a gate file written from other inputs.

**Rare concepts: retrieve then verify.**

```bash
python retrieval_verify.py batches       # one-off: candidates and pass A batches; refuses unless HEAD is a clean tree at detectors-v1
python retrieval_verify.py second-pass   # one-off: pass B batches
python retrieval_verify.py analyze       # re-run: reports/retrieval_results.json and annotation/retrieval/to_confirm.csv
```

**Critic-threads census.**

```bash
python critic_census.py parents                          # one-off: Task P batches, pass A
python critic_census.py replies --second-pass-batches    # one-off: pass B parents
python critic_census.py replies --reply-batches --max-replies-per-thread 150   # one-off: Task R batches (cap recorded in census/replies_selection.json)
python critic_census.py replies --third-pass-batches     # one-off: pass C replies, added after the two-pass result
python critic_census.py analyze                          # re-run: reports/census_results.json
```

**Conversations.**

```bash
python dialogue_threads.py sample    # one-off: thread sample, pilot and rater batches -> annotation/dialogue/
python dialogue_threads.py analyze   # re-run: reports/dialogue_results.json
python critical_exchanges.py frame   # one-off: candidate exchanges, pilot and rater batches -> annotation/exchange/
python critical_exchanges.py analyze # re-run: reports/exchange_results.json
```

**Human sheets.**

```bash
python blind_set.py --music-audit        # re-run: annotation/human/music_audit_sheet.csv
python circularity_sheet.py analyze      # after circularity_answers.csv exists: reports/circularity_results.json
```

`blind_set.py --languages ... --seed ...` drew the blind sheet and `circularity_sheet.py sheet` drew the circularity sheet; both are **one-off** and refuse to redraw. Both circularity subcommands refuse to run if `detectors/` differs from the tag `detectors-v1`.

**Documents and notebook.**

```bash
python check_article.py reports/findings.md reports/findings_numbers.json   # safe: every number and quotation in the findings against its source
python check_article.py                                                      # safe: the draft article against article/numbers.json
python check_article.py article/full-version.md article/full-version-numbers.json  # safe: the long version of the article
python article_figures.py                                                    # re-run: the article's charts -> article/figures/
jupyter nbconvert --to notebook --execute --inplace testing-adorno.ipynb    # reads reports/*.json only; runs in seconds
```

The notebook never contacts YouTube and does not need the corpus file. Its outputs are stored in the repository, so re-execute it after the results change.

## What the owner still has to do

In this order (details and allowed values in [`annotation/human/README.md`](annotation/human/README.md)):

1. **Blind sheet.** Copy `annotation/human/blind_sheet.csv` to `annotation/human/blind_labels.csv` and fill every code column, the v1 codes of `docs/codebook.md` and the supplement codes of `docs/codebook_v2_supplement.md`, for all 150 comments. Until it is done, do not open `blind_key.csv`, any `annotation/labels*` or `annotation/batches*` folder, or `reports/`.
2. **MUSIC audit**, not blind. Copy `annotation/human/music_audit_sheet.csv` to `annotation/human/music_audit.csv` and fill `confirmed` with `yes` or `no`.
3. Run `python estimates.py`, then `python evaluate_detectors.py --apply-yardstick-gate`, then the rest of the re-run sequence above. Every verdict is then re-read through the agreement gate; the second command applies the detector yardstick gate to the sealed held-out scores (`reports/detector_yardstick_gate.json`), and `detector_estimates.py` then marks a concept reportable only if its tier allows it and its yardstick did not fail the gate. `reports/findings.md` must be updated.
4. **Circularity check**, blind. Copy `annotation/human/circularity_sheet.csv` (132 comments) to `annotation/human/circularity_answers.csv`, answer `yes` or `no` for each, then run `python circularity_sheet.py analyze`. Only then may the roll-call figures be called validated.
5. **Retrieval confirmation**, not blind. Confirm the 823 verified instances in `annotation/retrieval/to_confirm.csv`, save them as `annotation/retrieval/human_confirmed.csv` (columns `item_id`, `concept`, `confirmed`), then run `python retrieval_verify.py analyze`.
6. **Radio-essay quotations.** The six quotations from "A Social Critique of Radio Music" were recovered from a web page in fragments; check each against the 1945 print text and add page numbers (`docs/adorno_claims.md`, "Sources and conventions").

The remaining items, about the article, are listed under "What remains to do" in `reports/findings.md`.

## Limits

- **Comments are not listening.** Commenters are a self-selected minority writing public text after the fact.
- **The yardstick is one language-model family.** Two passes agreeing shows consistency, not correctness; detectors were tuned to and scored on the same model's codes.
- **The corpus is a truncated, popularity-sorted scrape**: 15 songs on 20 videos, one snapshot. Estimates describe these 84,816 rows and nothing wider.
- **No comparison corpus.** Nothing can be attributed to popular music rather than to YouTube comment sections.
- **Concepts and thresholds were chosen after the first-round results had been seen**; only the scoring procedures were fixed before their data were coded.
- **Verified counts are floors with unknown recall**, and the interval method is harsh on rare categories.
- **Consistency is cheap.** Adorno's account absorbs acceptance, enthusiasm, mockery and resistance alike.

## Optional new collection

Live scraping is separate from reproduction:

```bash
python collect_comments.py --output data/new_collection.json --max-comments 450000
```

It reads `data/youtube_urls.csv`, sorts by popularity, refuses to overwrite existing files or the frozen corpus, and reports partial failures. A new scrape will differ from the frozen corpus, which also contains five video URLs that are not in the CSV. Merging or replacing that corpus would be a separate research decision.
