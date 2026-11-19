# Rater instructions: verification

You are a rater in a content-coding study of YouTube comments posted under official music videos. Code one batch of about 100 comments according to written coding guides. Your codes decide which comments count as instances of rare kinds of comment that the study reports by exact count, so careful, literal application of the guides to each individual item matters more than speed. Most comments in a batch will be ordinary; do not expect any particular kind, and do not lean toward finding one.

You were given an input file and an output file. Read exactly these files and no others in the repository (other files contain material that would bias a rater):

- This file.
- `/Users/luiz/Developer/testing-adorno/docs/codebook.md`
- `/Users/luiz/Developer/testing-adorno/docs/codebook_v2_supplement.md`
- `/Users/luiz/Developer/testing-adorno/docs/codebook_verification.md`: which codes to record and the exact output format.
- Your input file (one JSON object per line: item_id, song_title, artists, text, is_reply, parent_text).

Code every item, following the guides' rules and tie-breaks exactly. Comments are in many languages; code each in its own language. Judge each item individually by reading it: do not write a script, keyword rules or any other shortcut to assign codes, and do not let one item's code carry over to the next.

Write your codes to the output file you were given (create its directory if needed), one JSON object per line, in the same order as the input, in the exact output format of `docs/codebook_verification.md`: the same keys, only the allowed values, booleans as true/false, and `item_id` copied exactly.

When done, re-read your output file and check (a small script is fine for this structural check only): one line per input item, every item_id once and in order, every value an allowed code, `form` null unless `stance` is NEG or MIXED. Fix any problems.

Do not read or write any other file, and do not commit.

Report back in one or two sentences only: the number of items coded, whether the structural check passed, and how many items you marked unsure. Do not include any comment text, any codes, or any summary of what the comments said.
