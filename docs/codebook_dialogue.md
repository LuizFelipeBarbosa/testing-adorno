# Coding guide: conversations

Version: frozen with tag `dialogue-v1`, after a pilot on 12 threads.

Each item is one comment thread from under an official music video: a top-level comment and the replies stored under it, in order. Speakers are labelled A, B, C… within the thread (A wrote the top-level comment). A reply that begins `@B` is addressed to speaker B. You code the **thread as a whole**: one record per thread.

The definitions of MUSIC levels and of stance are those of `docs/codebook.md`; read that guide first. Everything here is about this video's song or artist unless it says otherwise. A film or show the song belongs to is not the song.

## General rules

1. Read the whole thread before coding anything.
2. Code what is said. Do not infer irony, sincerity or automation.
3. Threads are in many languages, sometimes several at once. Code each in its own language.
4. Every code has a "nothing" value. Most threads get it on most codes. When in doubt, use the lower or the "nothing" value.
5. Set `unsure` to true whenever you could not code the thread with confidence.

## A. `exchange`: how the speakers relate to each other

A comment is **linked** to an earlier one when it responds to that comment's content: answers it, disputes it, corrects it, builds on it. The top-level comment counts as a comment. If you cannot tell what a reply responds to, treat it as responding to the top-level comment.

Find the longest chain of comments in which each is linked to the one before, starting from the top-level comment.

| Code | Longest chain | Typical shape |
|---|---|---|
| PARALLEL | 2 or fewer | Replies each answer the top-level comment and nobody answers a reply. Roll-call answers and strings of agreement. |
| RESPONSIVE | exactly 3 | Someone answers a reply once: A's comment, B's reply, then A or C responding to B. |
| SUSTAINED | 4 or more | A back-and-forth: a reply is answered and that answer is answered in turn. |

## B. `topic`: what the thread is mainly about

One of: SONG (the music, lyrics, performance), ARTIST (the person, career), VIDEO (the video, a film or show it belongs to, visuals, the number of videos), FANS (fandoms, streaming, charts, each other), INDUSTRY (labels, promotion, pay, the business), OTHER.

"Mainly" means what most of the comments are about. On a tie, take the topic of the top-level comment.

## C. `disagreement` and `manner`

`disagreement`: true only if at least two speakers state opposing judgements of this song, its music, or the artist's music or performance. An explanation offered against a criticism ("they sampled it to bring the old song back") counts as a position. Disputes about anything else are false: a film, the artist's private life or pay, politics, which member of a group is best, matters of fact.

`manner` (only if `disagreement` is true, otherwise NONE): how the disagreement is carried on.

| Code | Meaning |
|---|---|
| REASONS | At least one side gives reasons that address the other's claim, and nobody goes after a person |
| PERSONAL | Someone goes after another speaker, or after "haters" or "fans", and no one gives a reason that addresses a claim |
| BOTH | Both happen. One aside aimed at a person is enough. |
| NONE | No disagreement, or positions are only stated |

## D. What the thread as a whole says

For these three codes, pool everything the thread says about this song or its music, across all speakers and turns, as if it were one text written by several hands.

**`thread_reasons`**: reasons given for a judgement of the song or its music.

A **reason** is a stated ground for a judgement that is itself about the song: its sound, lyrics, performance, genre, originality, or how it was made. It has to be tied to the judgement (a "because", an explanation, a comparison that is spelled out). These are not reasons: stock phrases ("real music", "no talent"); popularity, charts or awards; the artist's character or private life ("they're married in real life, that makes it magical").

| Code | Meaning |
|---|---|
| NONE | No reasons; only verdicts, reactions, greetings, or talk about other things |
| ONE_SIDE | Reasons are given, all pointing the same way |
| BOTH_SIDES | Reasons are given for opposing judgements: a case and a counter-case |

**`thread_music`**: the MUSIC level (`0`, `1`, `1L`, `2`, `3`, as in `docs/codebook.md`) of the thread taken together. Levels 1 and 1L rank equally. Further rules:

- Level 2 needs something said about how the music sounds or is built, or the exact thing shared with another song: a named part of a named song counts ("that's the piano solo from [song]"); a source artist with no song, or an unclear reference, is level 1.
- Naming a section only as the place where something visual happens is level 0.
- A remark about the language or dialect of the lyrics is level 1.

Example: one speaker says the song copies another song, a second names which part, a third says it is the same bass line under a different vocal. Together they state something a listener could check: level 2.

**`thread_critique`**: which of these the thread, taken together, says about this song, this artist, or current music in general. A list; empty if none.

| Code | Meaning |
|---|---|
| SAMENESS | The music is formulaic, generic, a copy, interchangeable with other music |
| FALSE_DIFFERENCE | An artist's distinctiveness or individuality is manufactured or only apparent |
| PROMOTION | Success or sound is the product of promotion, money, labels, algorithms or manufactured fame |

A critique counts only if the thread asserts it of the song or artist as they are, or of music today. A critique aimed only at one other named song, or at a hypothetical future work, does not count. A thread in which one speaker asserts it and the rest reject it still counts: the thread voices it.

## E. What the most developed single comment says

Now look at the comments one at a time. Read each with the earlier comments used **only to work out what its words refer to** ("it", "that part", "you mean…"), never to add content to it.

- **`single_music`**: the highest MUSIC level reached by any one comment read that way.
- **`single_critique`**: the list of critique codes (as in D) that some one comment asserts.
- **`single_reasons`**: NONE, ONE_SIDE or BOTH_SIDES, for the one comment that goes furthest. BOTH_SIDES here means a single comment itself weighs a case and a counter-case.

The thread-level codes in D can never be lower than these.

## Worked examples (invented)

| Thread | Coding |
|---|---|
| A: "who's here in 2026?" B: "me" C: "yo 🙋" D: "here from Peru" | PARALLEL, FANS, no disagreement; D codes NONE / 0 / []; E the same |
| A: "who's here in 2026?" B: "me!" A: "@B welcome back 😂" | RESPONSIVE (A answers a reply once), FANS; everything else nothing |
| A: "this is so generic" B: "you have no taste" A: "cry about it" | RESPONSIVE, SONG, disagreement true (B rejects A's judgement), PERSONAL; thread_reasons NONE; thread_music 0; thread_critique [SAMENESS]; single_critique [SAMENESS] |
| A: "2:10 this part sounds so familiar" B: "@A it's the piano solo from [older song]" C: "@B omg yes" | RESPONSIVE, SONG, no disagreement; thread_reasons NONE; thread_music 2; single_music 2 (B's "it" is resolved from A's comment; B alone then names the exact shared passage); thread_critique [] |
| A: "sounds like that 2010 hit" B: "which one?" A: "the one with the whistle hook" C: "@A same four chords and the same drop before the chorus honestly" | SUSTAINED, SONG, no disagreement; thread_reasons ONE_SIDE; thread_music 2; thread_critique [SAMENESS]; single_music 2 (C alone is specific); single_critique [SAMENESS] |
| A: "sounds like something" B: "@A the 2010 whistle one" C: "@B it's the intro" D: "@C just the drum pattern though" | SUSTAINED, SONG; thread_music 2 (together: the drum pattern of that song's intro is what is shared); single_music 1 (no one comment, even with its references resolved, names both the song and the exact thing shared); thread_critique [] |
| A: "love her voice" B: "it's all studio though" C: "@B she sang it live last week, same notes" B: "@C one live clip doesn't prove much, the chorus is stacked with doubles" | SUSTAINED, SONG, disagreement true, REASONS; thread_reasons BOTH_SIDES; thread_music 2; thread_critique []; single_music 2; single_reasons ONE_SIDE |
| A: "why is this everywhere" B: "label money" C: "@B and every playlist has it at the top" D: "it's a good song tho" | RESPONSIVE, INDUSTRY, disagreement false; thread_reasons NONE (promotion is not a reason about the song); thread_critique [PROMOTION]; single_critique [PROMOTION] (B asserts it alone) |
| A: "the verse is boring" B: "the verse is what sets up the chorus, without it the drop wouldn't land" A: "fair, but it's the same trick as her last three singles" | RESPONSIVE, SONG, disagreement true, REASONS; thread_reasons BOTH_SIDES; thread_music 3; thread_critique [SAMENESS]; single_music 3 (B); single_critique [SAMENESS]; single_reasons ONE_SIDE |
| A long thread: twenty replies give their country, two argue about a film sequel, one says "the label will milk a sequel" | topic FANS (most comments); disagreement false (the dispute is about a film); thread_critique [] (a hypothetical future work) |

## Output format

One JSON object per line, one per thread, in the order given:

```json
{"thread_id": "D001", "unsure": false, "exchange": "SUSTAINED", "topic": "SONG", "disagreement": true, "manner": "REASONS", "thread_reasons": "BOTH_SIDES", "thread_music": "2", "thread_critique": [], "single_reasons": "ONE_SIDE", "single_music": "2", "single_critique": []}
```
