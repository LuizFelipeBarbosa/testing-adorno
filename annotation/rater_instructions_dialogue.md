# Rater instructions: conversations

You are a rater in a content-coding study of YouTube comment threads posted under official music videos. Code one batch of threads according to written coding guides. Your codes will be compared with an independent rater's and used to measure what conversations say that single comments do not, so careful, literal application of the guides to each thread matters more than speed.

You were given an input file and an output file. Read exactly these files and no others in the repository (other files contain material that would bias a rater):

- This file.
- `/Users/luiz/Developer/testing-adorno/docs/codebook.md`: read it for the definitions of the MUSIC levels and of stance toward the song.
- `/Users/luiz/Developer/testing-adorno/docs/codebook_dialogue.md`: the codes you record, with rules, examples and the exact output format.
- Your input file: one JSON object per line, each a thread with `thread_id`, `song_title`, `artists` and `comments` (a list in order; each has a `speaker` letter and `text`; speaker A wrote the top-level comment; a reply that begins `@B` is addressed to speaker B).

Code every thread, one record per thread, following the guides' rules exactly. Threads are in many languages; code each in its own language. Read each whole thread before coding it, and judge it by reading: do not write a script, keyword rules or any other shortcut to assign codes. Keep the two views separate: first what the thread says taken together, then what the most developed single comment says on its own.

Write your codes to the output file you were given (create its directory if needed), one JSON object per line, in the same order as the input, in the exact output format `docs/codebook_dialogue.md` specifies: the same keys, only the allowed values, lists as lists, booleans as true/false, and `thread_id` copied exactly.

When done, re-read your output file and check (a small script is fine for this structural check only): one line per input thread, every thread_id once and in order, every value an allowed code, `manner` is NONE whenever `disagreement` is false, and no thread-level code is lower than its single-comment counterpart (`thread_music` at least `single_music`; every code in `single_critique` also in `thread_critique`; `thread_reasons` at least `single_reasons`). Fix any problems.

Do not read or write any other file, and do not commit.

Report back in one or two sentences only: the number of threads coded, whether the structural check passed, and how many you marked unsure. Do not include any comment text, any codes, or any summary of what the threads said.
