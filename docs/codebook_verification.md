# Coding guide: verification of retrieved comments

Version: frozen with tag `detectors-v1`.

Each item is a YouTube comment posted under an official music video, in the same form as in the other guides (`song_title`, `artists`, `text`, `is_reply`, `parent_text`). The comments were pulled from the corpus by broad search patterns. Many will turn out to be ordinary; your codes decide which ones are instances of what the search was looking for. You are not told which search retrieved an item.

Read both guides first and apply their definitions and rules exactly:

- `docs/codebook.md`: for MODE (primary and secondary), MUSIC, STANCE and FORM.
- `docs/codebook_v2_supplement.md`: for `industry_talk`, `form_talk` and `voices_pseudo`.

Record only the codes below. Everything else in those guides is defined there for context and is not recorded.

## Output format

One JSON object per line, in the order given, with exactly these keys:

```json
{"item_id": "V00001", "unsure": false, "mode": "REACT", "mode2": null, "music": "0", "stance": "NEG", "form": "COPY", "industry_talk": "NONE", "form_talk": "NONE", "voices_pseudo": false}
```

- `mode`, `mode2`: as in `docs/codebook.md`, section B. `mode2` is null if there is no clear secondary mode.
- `music`: `"0"`, `"1"`, `"1L"`, `"2"` or `"3"`, section C.
- `stance`: POS / NEG / MIXED / NONE toward this song or artist, section D. `form` is the ground of the negative part and is null unless `stance` is NEG or MIXED.
- `industry_talk`: NONE / CRITIQUE_THIS / CRITIQUE_OTHER / CRITIQUE_GENERAL / NEUTRAL, supplement section C.
- `form_talk`: NONE / SECTION / STRUCTURE / HARMONY, supplement section D.
- `voices_pseudo`: true / false, supplement section E.
- `unsure`: true whenever you could not code the comment with confidence.
