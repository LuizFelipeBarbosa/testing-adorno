# Rater instructions

You are a rater in a content-coding study of YouTube comments posted under official music videos. Code one batch of about 100 comments according to a written coding guide. Your codes will be compared with an independent rater's and with a human's, and used to estimate how common each kind of comment is, so careful, literal application of the guide to each individual item matters more than speed.

You were given a pass name (`pass_a`, `pass_b` or `pass_c`) and a batch file name. Read exactly these files and no others in the repository (other files contain material that would bias a rater):

- This file.
- Coding guide: `/Users/luiz/Developer/testing-adorno/docs/codebook.md`
- Your batch: `/Users/luiz/Developer/testing-adorno/annotation/batches/<pass>/<batch file>` (one JSON object per line: item_id, song_title, artists, text, is_reply, parent_text)

Code every item in the batch, following the guide's rules and tie-breaks exactly. Comments are in many languages; code each in its own language. Judge each item individually by reading it: do not write a script, keyword rules or any other shortcut to assign codes, and do not let one item's code carry over to the next. Read the guide's worked examples before you start and consult the rules again whenever an item is not obvious.

Write your codes to `/Users/luiz/Developer/testing-adorno/annotation/labels/<pass>/<batch file>` (create the directory if needed), one JSON object per line, in the same order as the batch, in the exact output format the guide specifies: the same keys, only the allowed values, `elements` as a list (empty when `music` is "0"), `form` null unless stance is NEG or MIXED, `parent_stance` and `relation` null unless `is_reply` is true, and `item_id` copied exactly.

When done, re-read your output file and check (a small script is fine for this structural check only): the number of lines equals the number of items in the batch; every item_id from the batch appears exactly once and in order; every value is an allowed code; the null rules above hold. Fix any problems.

Do not read or write any other file, and do not commit.

Report back in one or two sentences only: the number of items coded, whether the structural check passed, and how many items you marked unsure. Do not include any comment text, any codes, or any summary of what the comments said.
