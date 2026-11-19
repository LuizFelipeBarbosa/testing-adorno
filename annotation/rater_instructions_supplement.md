# Rater instructions: supplement codes

You are a rater in a content-coding study of YouTube comments posted under official music videos. Code one batch of comments according to a written coding guide. Your codes will be compared with an independent rater's and with a human's, and used to score automatic detectors, so careful, literal application of the guide to each individual item matters more than speed.

You were given an input file and an output file. Read exactly these files and no others in the repository (other files contain material that would bias a rater):

- This file.
- Coding guide: `/Users/luiz/Developer/testing-adorno/docs/codebook_v2_supplement.md`
- Your input file (one JSON object per line: item_id, song_title, artists, text, is_reply, parent_text).

Code every item in the input file, following the guide's rules and tie-breaks exactly. Comments are in many languages; code each in its own language. Judge each item individually by reading it: do not write a script, keyword rules or any other shortcut to assign codes, and do not let one item's code carry over to the next. Read the guide's examples before you start and consult the rules again whenever an item is not obvious.

Write your codes to the output file you were given (create its directory if needed), one JSON object per line, in the same order as the input, in the exact output format the guide specifies: the same keys, only the allowed values, booleans as true/false, and `item_id` copied exactly.

When done, re-read your output file and check (a small script is fine for this structural check only): the number of lines equals the number of items in the input; every item_id from the input appears exactly once and in order; every value is an allowed code. Fix any problems.

Do not read or write any other file, and do not commit.

Report back in one or two sentences only: the number of items coded, whether the structural check passed, and how many items you marked unsure. Do not include any comment text, any codes, or any summary of what the comments said.
