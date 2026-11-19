# Coding guide: conversations

Version: draft (frozen with tag `dialogue-v1` after a pilot).

Each item is one comment thread from under an official music video: a top-level comment and the replies stored under it, in order. Speakers are labelled A, B, C… within the thread (A wrote the top-level comment). You code the **thread as a whole**: one record per thread.

The definitions of MUSIC levels and of stance are those of `docs/codebook.md`; read that guide first. Everything here is about this video's song or artist unless it says otherwise.

## General rules

1. Read the whole thread before coding anything.
2. Code what is said. Do not infer irony, sincerity or automation.
3. Threads are in many languages, sometimes several at once. Code each in its own language.
4. Every code has a "nothing" value. Most threads get it on most codes. When in doubt, use the lower or the "nothing" value.
5. Set `unsure` to true whenever you could not code the thread with confidence.

## A. `exchange`: how the speakers relate to each other

| Code | Meaning |
|---|---|
| PARALLEL | Speakers post side by side. Each answers the top-level comment or adds their own remark; nobody responds to what another reply says. Roll-call answers and strings of agreement are PARALLEL. |
| RESPONSIVE | At least one comment responds to the content of another speaker's comment (answers it, disputes it, builds on it), but no exchange runs to a third linked turn. |
| SUSTAINED | A back-and-forth: a speaker is answered and responds again, so that at least three linked turns exist between at least two speakers. |

## B. `topic`: what the thread is mainly about

One of: SONG (the music, lyrics, performance), ARTIST (the person, career), VIDEO (video, film, visuals), FANS (fandoms, streaming, charts, each other), INDUSTRY (labels, promotion, the business), OTHER.

## C. `disagreement` and `manner`

`disagreement`: true if speakers take opposing positions about the song, the artist or the music. Disagreement about anything else is false.

`manner` (only if `disagreement` is true, otherwise NONE): how the disagreement is carried on.

| Code | Meaning |
|---|---|
| REASONS | Positions are argued: speakers give reasons and answer each other's claims |
| PERSONAL | Speakers go after each other, or after "haters" or "fans", without arguing the claim |
| BOTH | Both happen |
| NONE | No disagreement, or positions are only stated |

## D. What the thread as a whole says

For these three codes, pool everything the thread says about this song or its music, across all speakers and turns, as if it were one text written by several hands.

**`thread_reasons`**: reasons given for a judgement about the song or its music.

| Code | Meaning |
|---|---|
| NONE | No reasons; only verdicts, reactions, greetings, or talk about other things |
| ONE_SIDE | Reasons are given, all pointing the same way |
| BOTH_SIDES | Reasons are given for opposing judgements: a case and a counter-case |

**`thread_music`**: the MUSIC level (`0`, `1`, `1L`, `2`, `3`, as in `docs/codebook.md`) of the thread taken together. Example: one speaker says the song copies another song, a second names which part, a third says it is the same bass line under a different vocal. No single comment is specific, but together they state something a listener could check: level 2.

**`thread_critique`**: which of these the thread, taken together, says about this song, this artist, or current music in general. A list; empty if none.

| Code | Meaning |
|---|---|
| SAMENESS | The music is formulaic, generic, a copy, interchangeable with other music |
| FALSE_DIFFERENCE | An artist's distinctiveness or individuality is manufactured or only apparent |
| PROMOTION | Success or sound is the product of promotion, money, labels, algorithms or manufactured fame |

A critique counts only if the thread asserts it. A thread in which one speaker asserts it and the rest reject it still counts: the thread voices it.

## E. What the most developed single comment says

Now look at the comments one at a time.

- **`single_music`**: the highest MUSIC level reached by any one comment on its own.
- **`single_critique`**: the list of critique codes (as in D) that some one comment asserts on its own.
- **`single_reasons`**: NONE, ONE_SIDE or BOTH_SIDES, for the one comment that goes furthest on its own. BOTH_SIDES here means a single comment itself weighs a case and a counter-case.

By construction the thread-level codes in D can never be lower than these.

## Worked examples (invented)

| Thread | Coding |
|---|---|
| A: "who's here in 2026?" B: "me" C: "yo 🙋" D: "here from Peru" | PARALLEL, FANS, no disagreement; D codes NONE / 0 / []; E the same |
| A: "this is so generic" B: "you have no taste" A: "cry about it" | SUSTAINED, SONG, disagreement true, PERSONAL; thread_reasons NONE; thread_music 0; thread_critique [SAMENESS]; single_critique [SAMENESS] |
| A: "sounds like that 2010 hit" B: "which one?" A: "the one with the whistle hook" C: "same four chords and the same drop before the chorus honestly" | SUSTAINED, SONG, no disagreement; thread_reasons ONE_SIDE; thread_music 2; thread_critique [SAMENESS]; single_music 2 (C alone is specific); single_critique [SAMENESS] |
| A: "love her voice" B: "it's all studio though" C: "she sang it live last week, same notes" B: "one live clip doesn't prove much, the chorus is stacked with doubles" | SUSTAINED, SONG, disagreement true, REASONS; thread_reasons BOTH_SIDES; thread_music 2; thread_critique []; single_music 2; single_reasons ONE_SIDE |
| A: "why is this everywhere" B: "label money" C: "and every playlist has it at the top" D: "it's a good song tho" | RESPONSIVE, INDUSTRY, disagreement false; thread_reasons ONE_SIDE; thread_critique [PROMOTION]; single_critique [PROMOTION] (B asserts it alone) |
| A: "the verse is boring" B: "the verse is what sets up the chorus, without it the drop wouldn't land" A: "fair, but it's the same trick as her last three singles" | SUSTAINED, SONG, disagreement true, REASONS; thread_reasons BOTH_SIDES; thread_music 3; thread_critique [SAMENESS]; single_music 3 (B); single_critique [SAMENESS] |

## Output format

One JSON object per line, one per thread, in the order given:

```json
{"thread_id": "D001", "unsure": false, "exchange": "SUSTAINED", "topic": "SONG", "disagreement": true, "manner": "REASONS", "thread_reasons": "BOTH_SIDES", "thread_music": "2", "thread_critique": [], "single_reasons": "ONE_SIDE", "single_music": "2", "single_critique": []}
```
