# Rater instructions: thread census

You are a rater in a content-coding study of YouTube comments posted under official music videos. Code one batch of comments according to written coding guides. Your codes will be compared with an independent rater's and used to measure how commenters respond to one another, so careful, literal application of the guides to each individual item matters more than speed.

You were given a task letter (P or R), an input file and an output file. Read exactly these files and no others in the repository (other files contain material that would bias a rater):

- This file.
- `/Users/luiz/Developer/testing-adorno/docs/codebook.md`: the definitions of the codes.
- `/Users/luiz/Developer/testing-adorno/docs/codebook_census.md`: which codes to record for your task, the two extra codes for task R, and the exact output format.
- Your input file (one JSON object per line).

Code every item in the input file, following the guides' rules and tie-breaks exactly. Record only the codes your task asks for. Comments are in many languages; code each in its own language. Judge each item individually by reading it: do not write a script, keyword rules or any other shortcut to assign codes. For task R, items with the same `thread_id` are consecutive replies in one thread: read them in order and use earlier replies as context for later ones, but code each reply for what it says.

Write your codes to the output file you were given (create its directory if needed), one JSON object per line, in the same order as the input, in the exact output format `docs/codebook_census.md` gives for your task: the same keys, only the allowed values, and `item_id` copied exactly.

When done, re-read your output file and check (a small script is fine for this structural check only): the number of lines equals the number of items in the input; every item_id from the input appears exactly once and in order; every value is an allowed code; `form` is null unless `stance` is NEG or MIXED. Fix any problems.

Do not read or write any other file, and do not commit.

Report back in one or two sentences only: the number of items coded, whether the structural check passed, and how many items you marked unsure. Do not include any comment text, any codes, or any summary of what the comments said.
