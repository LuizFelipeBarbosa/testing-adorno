# Human coding: what to do

Four tasks. Steps 1 and 2 go in that order: the first is blind, the second is not. The circularity check is a separate blind task. The retrieval confirmation is not blind and comes last.

## Before you start

Read both coding guides:

1. `docs/codebook.md`: the nine v1 codes (`object` to `relation`).
2. `docs/codebook_v2_supplement.md`: the five supplement codes (`distinct` to `voices_pseudo`).

Until you have finished step 1, do **not** open `annotation/human/blind_key.csv`, any `annotation/labels*` folder (`labels`, `labels_v2`), any `annotation/batches*` folder, or `reports/`. They show the model codes, which items the models disagreed on, or which items were targeted.

## Step 1: the blind sheet (150 comments)

1. Copy `blind_sheet.csv` to **`annotation/human/blind_labels.csv`**.
2. Open it in a spreadsheet or a text editor and fill the 14 code columns for every row. Do not change `item_id`. The text columns (`song_title` to `text`) are not read, so it does not matter if your spreadsheet alters them.
3. Save it as CSV in UTF-8 with the same columns (in a spreadsheet: "CSV UTF-8"). Every one of the 150 items must appear exactly once and be fully coded.

Allowed values. Codes are case-insensitive and surrounding spaces are ignored. True/false columns take `true` or `false` (`yes`/`no` and `1`/`0` also work).

| Column | Allowed values | Leave empty when |
|---|---|---|
| `object` | `M` `V` `A` `S` `C` `I` `N` | never |
| `mode` | `ARGUE` `EMO` `BODY` `SOCIAL` `FAN` `RESEMBLE` `QUOTE` `REACT` `JOKE` `TALK` `OTHER` (primary mode only; there is no `mode2` column) | never |
| `music` | `0` `1` `1L` `2` `3` | never |
| `elements` | any of `VOICE` `MELODY` `RHYTHM` `INSTR` `HARMONY` `FORM` `LYRICS`, each at most once, separated by `;`, `,` or spaces (e.g. `VOICE;LYRICS`) | `music` is `0` (must be empty then) |
| `stance` | `POS` `NEG` `MIXED` `NONE` | never |
| `form` | `BARE` `COPY` `DATED` `INDUSTRY` `CRAFT` `FATIGUE` `MORAL` | `stance` is `POS` or `NONE` (must be empty then; required for `NEG`/`MIXED`) |
| `attacks_person` | true / false | never |
| `parent_stance` | `POS` `NEG` `MIXED` `NONE` | top-level comments, `is_reply` = False (must be empty then; required for replies) |
| `relation` | `AGREE` `COUNTER` `DISMISS` `BOTH` `OTHER` | top-level comments, as for `parent_stance` |
| `distinct` | true / false | never |
| `social_kind` | `ROLLCALL_PROMPT` `ROLLCALL_ANSWER` `ORIGIN` `CAMPAIGN` `FANDOM` `NONE` (`ROLLCALL_ANSWER` only for replies) | never |
| `industry_talk` | `CRITIQUE_THIS` `CRITIQUE_OTHER` `CRITIQUE_GENERAL` `NEUTRAL` `NONE` | never |
| `form_talk` | `SECTION` `STRUCTURE` `HARMONY` `NONE` | never |
| `voices_pseudo` | true / false | never |

The "nothing" values (`NONE`, `false`) must be written out; an empty cell in a column marked "never" is an error.

## Step 2: the MUSIC audit (not blind)

Only after step 1 is saved: copy `music_audit_sheet.csv` to **`annotation/human/music_audit.csv`** and fill its `confirmed` column with `yes` or `no` for every row (does the comment really say something specific about the music, MUSIC 2 or 3?). This sheet shows the model's MUSIC level, which is why it comes second. Keep every row and its `item_id`; the other columns are not read.

## Then run

From the repository root, in this order:
```
.venv/bin/python estimates.py
.venv/bin/python evaluate_detectors.py --apply-yardstick-gate
```

It checks both files and stops with a list of problems (file, line, item and the offending column and value) if any cell is invalid, an item is missing or repeated, or an item is not in the blind set; fix them and run it again. `--allow-invalid` drops and reports bad rows instead of stopping. If it stops because the model raters' supplement labels (`annotation/labels_v2`) are incomplete, that is not a problem with your files; `--skip-supplement` runs the v1 part alone. When it succeeds, `reports/results.json` has `meta.inputs_present.human_blind_labels` and `meta.inputs_present.music_audit` set to true, and human agreement under `agreement.human_vs_consensus` (v1 codes) and `supplement.agreement.human_vs_consensus` (supplement codes). The second command, `evaluate_detectors.py --apply-yardstick-gate`, then applies your agreement to the detectors: it applies the yardstick gate of `docs/detector_rules.md` to the held-out detector scores sealed in `reports/detector_eval.json` (nothing is scored again and that file is not changed), writes `reports/detector_yardstick_gate.json` and prints how many concepts passed, failed or could not be judged. It stops if `reports/results.json` does not match your sheet as it is now, for example after you corrected a cell: run `estimates.py` again, then the second command. After both, run `.venv/bin/python detector_estimates.py` (or the rest of the re-run sequence in the main `README.md`): a detector's corpus figures then count as reportable only if its tier allows it and its yardstick did not fail the gate.

## Circularity check

A separate blind task, independent of steps 1 and 2. `circularity_sheet.csv` holds 132 comments, each with one yes/no question (the `question` column). Answer it for the comment in `text`; for a reply (`is_reply` = True), `parent_text` is the comment it answers. Judge by the definitions below, not by what you think a model or a pattern would say.

1. Copy `circularity_sheet.csv` to **`annotation/human/circularity_answers.csv`**.
2. Fill `answer` with `yes` or `no` for every row. If you are unsure, still choose, and write `yes` in `unsure`; otherwise leave `unsure` empty. Do not change `id`; the other columns are not read.
3. Save it as CSV in UTF-8 with the same columns. Every row must appear exactly once.

Until you have finished, do **not** open `annotation/human/circularity_key.csv` (it says which comments are which), any `annotation/labels*` folder or any `annotation/batches*` folder.

### 6. Belonging and roll-calls

Question on the sheet: "Does this comment ask who is here or still listening, answer such a question, say where the commenter is from or which generation they belong to, or speak as a member of the fan group?"

**Counts.** A comment that asks who is present or still listening, answers such a question, states where the commenter is from or which generation they belong to, or speaks as a member of the fan group.

- `Who's still listening in 2026? 🙋` (prompt)
- A reply `me` or `aqui 🙋‍♀️` under that prompt (answer)
- `Saludos desde México 🇲🇽` (Greetings from Mexico) (origin)
- `우리 팬들은 항상 여기 있어요` (We fans are always here) (fandom)

**Does not count.**

- A bare `me` under a parent that is not a roll-call prompt.
- Calls to raise the numbers: `Let's get this to 1 billion` (concept 7; CAMPAIGN takes precedence in the supplement).
- Devotion to the artist with no group talk: `She deserves the world` (FAN mode).
- A place named as a memory, not an origin: `This reminds me of my trip to Lisbon` (EMO).
- Conversation with one other commenter: `Thanks for the recommendation!` (TALK).

Then run, from the repository root:

```
.venv/bin/python circularity_sheet.py analyze
```

It checks the file, stops with a list of problems if a row is missing, repeated or not answered, and writes `reports/circularity_results.json`.

## Retrieval confirmation (not blind)

Do this last, after step 1 and the circularity check: the file shows which concept the model raters assigned to each comment.

`annotation/retrieval/to_confirm.csv` lists the 823 comments that two model passes both coded as an instance of a rare concept (columns `item_id`, `concept`, `song`, `text`, `parent_text`, `confirmed`). A comment that counts for two concepts has two rows.

1. Copy `to_confirm.csv` to **`annotation/retrieval/human_confirmed.csv`**. Do not fill in `to_confirm.csv` itself: the analysis rewrites it on every run.
2. For each row, decide whether the comment in `text` is an instance of the concept in `concept`, by that concept's "Counts" and "Does not count" in `docs/concepts.md`. Write `yes` or `no` in `confirmed`. A row left empty is treated as not reviewed, so you can do the concepts that matter most first (12 to 16, 468 rows).
3. Save it as CSV in UTF-8 with the same columns. Do not change `item_id` or `concept`.

Then run, from the repository root:

```
.venv/bin/python retrieval_verify.py analyze
```

It writes the counts restricted to the comments you confirmed into `reports/retrieval_results.json` under `human_confirmed`.
