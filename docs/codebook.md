# Comment coding guide

Version: draft (frozen as `codebook-v1` after the pilot; any later change requires re-coding everything).

You are coding YouTube comments posted under official music videos. Each item gives you:

- `song_title`, `artists`: the video the comment was posted under.
- `text`: the comment, exactly as posted.
- `is_reply`, `parent_text`: for replies, the top-level comment that started the thread.

You are describing what each comment says. You are not judging whether it is good, sincere, or written by a bot.

## General rules

1. Code what the text asserts. Do not infer irony, sincerity or automation.
2. Code the comment in whatever language it is written in. If you cannot understand it well enough to code it, set `unsure` to true and code as much as you can.
3. STANCE is always about **this video's song or artist**, not about other music, the film, or other people.
4. For replies, use `parent_text` only to resolve what words like "it", "same", "this" or "you" refer to. A bare agreement ("fr", "same", "exactly") takes the parent's stance, but never its MUSIC level.
5. When torn between two MUSIC levels, take the lower. When stance is unclear, use NONE.
6. A comment with no words (only emoji, punctuation, digits): OBJECT = N, MODE = REACT, MUSIC = 0, and a stance only if the emoji are unambiguous (hearts, fire → POS; vomiting, thumbs down → NEG).

## A. OBJECT: what most of the words are about

Choose one. If two are equally present, take the one mentioned first.

| Code | Meaning |
|---|---|
| M | The song itself: its sound, lyrics, vocal performance |
| V | The video, a film or show it belongs to, visuals, choreography, fashion |
| A | The artist as a person, star or career |
| S | The commenter's own life, memories, mood |
| C | Other commenters, the fandom, the comment section |
| I | The industry, platform, charts, view counts, other artists or genres |
| N | No determinable object; spam; off-topic |

## B. MODE: what the comment is doing

Choose one primary mode: the one that covers most of the text. You may add one secondary mode. If two modes cover the text equally, take the one listed first in this table.

| Code | Definition |
|---|---|
| ARGUE | Gives a reason, an analysis or an interpretation, about anything. There must be a "because", an explanation, or a comparison that is spelled out. |
| EMO | Reports an emotional effect or personal meaning: crying, healing, memories, dedications, what the song got them through. |
| BODY | Reports a physical response: dancing, cannot sit still, gym, driving with it loud. |
| SOCIAL | Roll-calls ("who's here in 2026"), greetings from a country or generation, fandom identity, calls to stream or vote, counting views. |
| FAN | Devotion to, or defence of, the artist as a person ("she deserves the world", "leave him alone"). |
| RESEMBLE | Says the song sounds like, reminds them of, or was heard in something else, without further analysis. |
| QUOTE | Quotes a lyric or gives a timestamp, with no comment beyond emphasis. |
| REACT | An evaluation with no reason given, including stock praise or blame ("timeless", "real music", "underrated", "breath of fresh air", "trash", "mid"). |
| JOKE | A joke, meme or parody. |
| TALK | Conversation between users: questions, answers, banter, thanks. |
| OTHER | Promotion, spam, unintelligible. |

## C. MUSIC: how specifically the comment talks about the music

| Level | Definition |
|---|---|
| 0 | Nothing about the music beyond a global evaluation or reaction. |
| 1 | Names an element of the music (voice, beat, chorus, production, a particular line) but only evaluates it. Also: says the song resembles another without saying how. |
| 1L | Paraphrases or interprets what the lyrics mean. |
| 2 | Says something specific and checkable about how an element sounds or is built ("the bass drops out before the last chorus", "she flips into head voice on the hook"), or names what exactly is shared with another song ("same piano riff and the same breathy delivery"). |
| 3 | Relates parts to the whole or follows the song through time: sections and their order, how something develops or returns, what the structure sets up and whether it delivers. |

MUSIC is independent of stance: a hostile comment can be level 3 and a loving one level 0.

A word for sameness or quality on its own ("generic", "formulaic", "masterpiece", "complex") is level 0 or 1. It reaches level 2 only if the comment says what in the sound makes it so.

### ELEMENTS: which parts of the music are mentioned

Whenever MUSIC is 1 or higher, list every element of this song the comment mentions. Leave the list empty when MUSIC is 0.

| Code | Meaning |
|---|---|
| VOICE | The singing or rapping: voice, vocals, notes hit, delivery, flow |
| MELODY | Tune, melody, hook as a tune, "catchy" tied to the tune |
| RHYTHM | Beat, rhythm, groove, tempo, drums as a pattern |
| INSTR | Instruments, production, mix, sound, effects, autotune, samples |
| HARMONY | Chords, key, key change, harmonies as chords or stacked voices |
| FORM | Sections and their order: verse, chorus, bridge, intro, drop, build, length, structure |
| LYRICS | Words, lines, rhymes, meaning |

Mentioning "the chorus" only as a place ("the chorus is so good") counts as FORM only if the comment says something about where it sits or how the song is arranged; otherwise code what is praised about it (MELODY, VOICE, LYRICS), or FORM alone if nothing else can be told.

## D. STANCE toward this song or artist

POS / NEG / MIXED / NONE.

If NEG or MIXED, add FORM (the main ground of the negative part):

| Code | Meaning |
|---|---|
| BARE | Dislike with no ground given |
| COPY | Rip-off, generic, formulaic, all sounds the same |
| DATED | Corny, cringe, childish, old-fashioned |
| INDUSTRY | Industry plant, bought views, cash grab, made for an algorithm |
| CRAFT | A specific fault in the music or lyrics |
| FATIGUE | Overplayed, pushed on me, everywhere |
| MORAL | Objection to the person, their identity or politics, or to vulgarity |

## E. Other commenters

`attacks_person` (true / false), for every item: the comment insults, mocks or polices another commenter or a group of commenters ("haters", "you have no taste", "why are you even here", "stans are delusional"). Disagreeing with a claim is not an attack.

For replies only:

- `parent_stance`: the stance of `parent_text` toward this song or artist (POS / NEG / MIXED / NONE).
- `relation`: how the reply relates to the parent comment.

| Code | Meaning |
|---|---|
| AGREE | Agrees with or extends the parent |
| COUNTER | Disagrees and addresses the claim, giving a reason or counter-example |
| DISMISS | Disagrees by going after the person, not the claim |
| BOTH | Does both |
| OTHER | Neither agrees nor disagrees, or is clearly addressed to someone else in the thread |

## Worked examples

These are invented, modelled on real cases.

| Comment | Coding |
|---|---|
| "Garbage song." | M, REACT, 0, NEG, BARE |
| "Such a generic track honestly" | M, REACT, 0, NEG, COPY. A sameness word with no description stays at level 0. |
| "This is nothing like the cookie-cutter stuff studios put out now" | POS toward the song; the criticism is of other things and is not coded as stance. OBJECT = I if most words are about the studios, otherwise M. |
| "It fits the story and never feels forced." | POS. Code the assertion, not the negated word. |
| "Total copy of [another song]." | M, RESEMBLE, 1, NEG, COPY |
| "Same four-on-the-floor kick and the same whispered delivery as [another song]." | M, ARGUE or RESEMBLE, 2, NEG, COPY |
| "Verse and pre-chorus follow the usual template, but the second verse drops the drums and the chorus comes back a bar early." | M, ARGUE, 3, stance as stated (may be NONE) |
| "Plain drum-machine beat, the most common pattern in pop, apart from one five-bar phrase." | M, ARGUE, 3, NEG, COPY |
| "The song is basically about wishing you had kept more memories of the people you lost." | M, ARGUE, 1L, NONE |
| "Overrated… but I can't stop playing it" / "Unoriginal, familiar, and I love it" | MIXED, with FORM for the negative part |
| "I used to hate his music, now I adore it. Proud to be Latino." | POS; EMO primary, SOCIAL secondary; OBJECT = A or S |
| (reply to a negative comment) "People calling this trash are the trash." | POS, `attacks_person` true, `parent_stance` NEG, `relation` DISMISS |
| (reply to a negative comment) "Having a similar beat to another song doesn't make it boring." | POS, ARGUE, `relation` COUNTER |
| "Now THIS is real music, no twerking." | REACT, 0, POS. The implied criticism of other music is not coded. |
| "The production quality is underrated, deserves more views." | REACT, 1, POS. Do not guess whether it is automated. |
| "Only 40M views? We need to do better." | I, SOCIAL, 0, POS |
| "1:47 that outfit though" | V, QUOTE, 0, stance POS only if clearly approving |
| "0:58 sounds like the menu music from [a video game]" | M, RESEMBLE, 1, NONE |
| "Her last single was better than this one. That one I had on repeat." | Stance toward this song: NEG, BARE. Praise of the other song is not coded. |
| "😭😭😭" | N, REACT, 0, NONE (crying emoji are ambiguous) |
| "❤️🔥" | N, REACT, 0, POS |

## Output format

One JSON object per line, one line per item, in the order given, with exactly these keys:

```json
{"item_id": "0001", "language": "en", "unsure": false, "object": "M", "mode": "REACT", "mode2": null, "music": "0", "elements": [], "stance": "NEG", "form": "BARE", "attacks_person": false, "parent_stance": null, "relation": null}
```

- `language`: ISO 639-1 code of the comment's main language, or `"und"` if there are no words.
- `music`: one of `"0"`, `"1"`, `"1L"`, `"2"`, `"3"`.
- `elements`: a list of ELEMENTS codes, empty when `music` is `"0"`.
- `form`: null unless stance is NEG or MIXED.
- `parent_stance`, `relation`: null unless `is_reply` is true.
- `mode2`: null if there is no clear secondary mode.
