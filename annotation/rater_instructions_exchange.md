# Rater instructions: critical exchanges

You are a rater in a content-coding study of YouTube comment exchanges posted under official music videos. Code one batch of exchanges according to a written coding guide. Your codes will be compared with an independent rater's and used to measure whether criticism of music and of the music industry is built up between speakers, so careful, literal application of the guide to each exchange matters more than speed.

You were given an input file and an output file. Read exactly these files and no others in the repository (other files contain material that would bias a rater):

- This file.
- `/Users/luiz/Developer/testing-adorno/docs/codebook_exchange.md`: the codes you record, with rules, examples and the exact output format.
- Your input file: one JSON object per line, each an exchange with `exchange_id`, `song_title`, `artists` and `comments` (a list in order). Each entry of `comments` is either a comment with a `speaker` letter and `text`, or a marker `{"omitted": N}` for N replies of the thread that are not shown. Speaker A wrote the top-level comment, which is always first. A reply that begins `@B` is addressed to speaker B.

Code every exchange, one record per exchange, following the guide's rules exactly. Exchanges are in many languages; code each in its own language. Read each whole exchange before coding it, and judge it by reading: do not write a script, keyword rules or any other shortcut to assign codes. Most exchanges contain no critique; use the "nothing" values for them. Keep the two views separate: first what the exchange says taken together, then what single comments say on their own.

Write your codes to the output file you were given (create its directory if needed), one JSON object per line, in the same order as the input, in the exact output format the guide specifies: the same keys, only the allowed values, lists as lists, booleans as true/false, `critics` as a string, and `exchange_id` copied exactly.

When done, re-read your output file and check (a small script is fine for this structural check only): one line per input exchange, every exchange_id once and in order, every value an allowed code, and the consistency rules at the end of the guide. Fix any problems.

Do not read or write any other file, and do not commit.

Report back in one or two sentences only: the number of exchanges coded, whether the structural check passed, and how many you marked unsure. Do not include any comment text, any codes, or any summary of what the exchanges said.
