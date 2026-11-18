# Comment coding guide

Version: `codebook-v1`, frozen after a 60-comment pilot. Any later change requires re-coding everything.

You are coding YouTube comments posted under official music videos. Each item gives you:

- `song_title`, `artists`: the video the comment was posted under.
- `text`: the comment, exactly as posted.
- `is_reply`, `parent_text`: for replies, the top-level comment that started the thread.

You are describing what each comment says. You are not judging whether it is good, sincere, or written by a bot.

## General rules

1. Code what the text asserts. Do not infer irony, sincerity or automation.
2. Code the comment in whatever language it is written in. Set `unsure` to true whenever you could not code the comment with confidence, for any reason (language, garbled text, unclear purpose), and code as much as you can.
3. STANCE is always about **this video's song or artist**. That includes this music video, its visuals and the artist's performance in it. It does not include other music, other people, or a film or show the song comes from (unless the comment ties its judgement to the music).
4. For replies, use `parent_text` only to resolve what words like "it", "same", "this" or "you" refer to. A reply that is nothing but agreement ("fr", "same", "exactly") takes the parent's stance, but never its MUSIC level. A reply that agrees and then says more is coded on what it says.
5. When torn between two MUSIC levels, take the lower. When stance is unclear, use NONE.
6. A comment with no words (only emoji, punctuation, digits): OBJECT = N, MUSIC = 0, and:
   - MODE = SOCIAL if it consists of country flags; MODE = QUOTE if it contains a timestamp; otherwise MODE = REACT.
   - Stance from the emoji only. POS: any heart, 🔥, 😍, 🥰, 🤩, 😘, 👏, 🙌, 💯, 👑. NEG: 🤮, 🤢, 👎, 💩, 😴, 🗑️. Every other emoji (including 😭, 😊, 😅, 😮, 🥵, 🎉, 💪, flags) carries no stance. A string with POS emoji and no NEG emoji is POS; with NEG and no POS it is NEG; with both or neither it is NONE.
   - In a reply, a wordless comment with POS emoji is treated as a bare agreement: it takes the parent's stance (rule 4) and `relation` AGREE. Any other wordless reply has stance NONE and `relation` OTHER.
   - Emoji attached to a word that is not about the music (a city, a person's name) carry stance only if they clearly target the song or artist.
7. A comment that is only a user tag (`@name`): OBJECT = C, MODE = TALK, `language` "und".
8. Questions are coded by what they are about, with TALK as the secondary mode at most.

## A. OBJECT: what most of the words are about

Choose one: what the comment's point is about. A clause that only introduces the speaker before making a point about something else does not count ("I'm a metal guy, but this song is fantastic" is about the song). If two objects are equally the point, take the one mentioned first.

| Code | Meaning |
|---|---|
| M | The song itself: its sound, lyrics, vocal performance |
| V | The video, a film or show it belongs to, visuals, choreography, fashion |
| A | The artist as a person, star or career, including their other songs. Producers, writers and featured musicians of this song count here when the comment is about them as people; what they made is M. |
| S | The commenter's own life, memories, mood, where they are from. Answers to a roll-call ("me", "here", a city name) are S. |
| C | Other commenters, the fandom, the comment section |
| I | The wider world: industry, platform, charts, view counts, streaming or radio campaigns, other artists or genres, countries, politics |
| N | No determinable object; spam; off-topic |

## B. MODE: what the comment is doing

Choose one primary mode: the one that covers most of the text. You may add one secondary mode. If two modes cover the text equally, take the one listed first in this table.

| Code | Definition |
|---|---|
| ARGUE | Gives a reason for a judgement, an analysis, an interpretation, or a description of how the music or lyrics work. There must be a "because", an explanation, a description, or a comparison that is spelled out. A stock phrase ("real music", "no talent") is not a reason. Trading facts about non-musical matters (who owns the film, when the tour starts) is TALK. |
| EMO | Reports an emotional effect or personal meaning: crying, chills, being moved, healing, memories, dedications, what the song got them through, "this song says what I feel". |
| BODY | Reports a physical response: dancing, cannot sit still, gym, driving with it loud. |
| SOCIAL | Roll-calls ("who's here in 2026") and answers to them, greetings from a country or generation, fandom identity, calls to stream, vote or request the song on radio, counting views. |
| FAN | Devotion to, or defence of, the artist as a person ("she deserves the world", "leave him alone", "gotta support him"). A call that names streams, votes or views is SOCIAL. |
| RESEMBLE | Says the song sounds like, reminds them of, or was heard in something else, without further analysis. |
| QUOTE | Quotes a lyric or gives a timestamp, with no comment beyond emphasis. |
| REACT | An evaluation with no reason given, including stock praise or blame ("timeless", "real music", "underrated", "breath of fresh air", "trash", "mid"). |
| JOKE | A joke, meme or parody. |
| TALK | Conversation between users: questions, answers, banter, thanks. |
| OTHER | Promotion (including pleas to support or subscribe to the commenter), spam, bare lists, unintelligible. |

## C. MUSIC: how specifically the comment talks about the music

| Level | Definition |
|---|---|
| 0 | Nothing about the music beyond a global evaluation or reaction. Also: an element named with nothing said about it, and the bare words "music" or "sound". |
| 1 | Names an element of the music (voice, beat, chorus, production, a particular line) but only evaluates it. Also: says the song resembles another without saying how, or says only which element is alike ("similar vocals to X"). |
| 1L | Paraphrases or interprets what the lyrics mean. |
| 2 | Says something specific about how an element sounds or is built, which another listener could check by listening: a named technique, pattern, rhythm type or instrument role, or what happens at a particular moment ("the bass drops out before the last chorus", "she flips into head voice on the hook", "that's a plena rhythm on the hand drum"). Also: names what exactly is shared with another song ("same piano riff and the same breathy delivery", "that line is lifted from X's chorus"). |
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

Further stance rules:

- Reporting that the song moved you (tears, chills, comfort) is POS unless the comment says otherwise.
- Calls to stream, vote or request the song are POS.
- A blanket negative claim about current music or artists, posted under this video, is NEG toward this song unless the comment exempts it.

If NEG or MIXED, add FORM (the ground of the negative part; if several grounds are given, the first one stated):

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

`attacks_person` (true / false), for every item: the comment insults, mocks or polices another commenter or a group of commenters or listeners ("haters", "you have no taste", "why are you even here", "stans are delusional"). Disagreeing with a claim is not an attack. Mocking people outside the audience (politicians, a company) is not coded here.

For replies only:

- `parent_stance`: the stance of `parent_text` toward this song or artist (POS / NEG / MIXED / NONE).
- `relation`: how the reply relates to the parent comment.

| Code | Meaning |
|---|---|
| AGREE | Endorses a claim or evaluation the parent makes, or adds to it in the same direction |
| COUNTER | Disagrees and addresses the claim, giving a reason or counter-example |
| DISMISS | Disagrees by going after the person, not the claim |
| BOTH | Does both |
| OTHER | Neither agrees nor disagrees: answers a question or roll-call, complies with a request, thanks, echoes without evaluating, changes the subject, or is clearly addressed to someone else in the thread |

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
| "🇧🇷🇧🇷" | N, SOCIAL, 0, NONE |
| "2:14 🔥" | N, QUOTE, 0, POS |
| (reply to "who's listening in 2026?") "me" | S, SOCIAL, 0, NONE, `relation` OTHER |
| "This song made me cry, it says everything I couldn't." | M, EMO, 0, POS |
| "I'm a metalhead but this is fantastic." | M, REACT, 0, POS |
| "You can hear [producer]'s touch all over this." | M, REACT, 1, POS, elements INSTR |
| "Everyone sings the same now, zero talent." | I, REACT, 0, NEG, COPY |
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
