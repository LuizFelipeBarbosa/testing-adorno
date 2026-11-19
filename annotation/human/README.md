# Human coding: what to do

Two steps, in this order. The first is blind, the second is not.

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

From the repository root:

```
.venv/bin/python estimates.py
```

It checks both files and stops with a list of problems (file, line, item and the offending column and value) if any cell is invalid, an item is missing or repeated, or an item is not in the blind set; fix them and run it again. `--allow-invalid` drops and reports bad rows instead of stopping. If it stops because the model raters' supplement labels (`annotation/labels_v2`) are incomplete, that is not a problem with your files; `--skip-supplement` runs the v1 part alone. When it succeeds, `reports/results.json` has `meta.inputs_present.human_blind_labels` and `meta.inputs_present.music_audit` set to true, and human agreement under `agreement.human_vs_consensus` (v1 codes) and `supplement.agreement.human_vs_consensus` (supplement codes).
