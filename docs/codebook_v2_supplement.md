# Comment coding guide: supplement

Version: frozen with tag `concepts-v1`, after a pilot on 60 comments.

This supplement adds five codes to comments posted under official music videos. It stands on its own: you do not need, and should not look at, any earlier codes for these comments.

Each item gives you:

- `song_title`, `artists`: the video the comment was posted under.
- `text`: the comment, exactly as posted.
- `is_reply`, `parent_text`: for replies, the top-level comment that started the thread.

## General rules

1. Code what the text asserts. Do not infer irony, sincerity or automation.
2. Code the comment in whatever language it is written in.
3. For replies, use `parent_text` only to work out what the reply refers to and whether it answers a question the parent asks.
4. Every code has a "nothing" value (`false` or `NONE`). Most comments get it on most codes. When in doubt, use it.
5. Set `unsure` to true whenever you could not code the comment with confidence, for any reason.

## A. `distinct`: says this song or artist is unlike the rest

`true` when the comment claims, as a merit, that this song or artist stands apart from other music, from current music, or from other artists, or that it is the real or authentic thing where others are not.

| true | false |
|---|---|
| "Finally real music, not like the garbage on the radio now." | "Masterpiece." |
| "Nobody sounds like her." | "So underrated." (says others overlook it, not that it differs) |
| "A breath of fresh air." | "Timeless." |
| "Music isn't made like this anymore." | "Best song of the year." (a ranking, not a difference in kind) |
| "She's one of the few true artists left." | "This is nothing like her last album." (compares the artist with herself) |
| "No autotune, no twerking, just talent." | "Not the same genre as that other song." (a neutral statement of difference) |

A comparison counts only if it sets this song or artist apart from a field that the comment names ("everything else", "music today", "other singers"). Ranking it above one named rival does not. "One of the few" counts even if a handful of others are named. An implied contrast with no field named ("made with passion") is `false`, and so is slang that only intensifies ("hits different", "built different").

## B. `social_kind`: what kind of group or belonging talk, if any

Choose one. `NONE` unless the comment is doing one of these.

| Code | Meaning | Examples |
|---|---|---|
| `ROLLCALL_PROMPT` | Asks who is present, listening or still here, or where listeners are from; calls people to gather or show up; or declares own presence with a date or occasion in a way that invites others to do the same | "Who's here in 2026?", "Anyone listening after the Grammys?", "Where is everyone listening from?", "Everybody get in here for the photo", "March 2026 and still here" |
| `ROLLCALL_ANSWER` | A reply under such a prompt that answers it for the replier: declares their own presence, place or membership | (reply to "who's listening in 2026?") "me", "yo", "here", "🙋"; (reply to "where are you from?") "Bogotá 🇨🇴" |
| `ORIGIN` | States, unprompted, where the commenter is from or which generation, age or demographic group they belong to | "Love from Brazil 🇧🇷", "80s kid here", "🇲🇽🇲🇽" |
| `CAMPAIGN` | Works to raise the song's numbers or standing: calls to stream, vote, request it on radio or share; reports of view or chart counts as an achievement or a target. It needs a concrete action or a number. | "Let's get this to 1 billion", "Stream harder, we're behind", "500M views!! well deserved", "Vote for her at the awards", "Play this on the radio!" |
| `FANDOM` | Speaks as a member of the fan group or names the fandom | "Swifties rise", "ARMY will always be here", "We fans never doubted" |
| `NONE` | Everything else | |

If two apply, take the first in this order: `CAMPAIGN`, `ROLLCALL_PROMPT`, `ROLLCALL_ANSWER`, `FANDOM`, `ORIGIN`.

A reply counts as `ROLLCALL_ANSWER` only if the parent is a roll-call prompt and the reply answers it for the replier. A bare "me" under any other parent is `NONE`. A reply under a roll-call prompt that only tags or chats with another user is `NONE`.

`ORIGIN` covers place, generation, age and demographic groups. A taste identity ("metalhead here", "not usually a pop fan") is `NONE`. A vague call to "support" the artist, with no action or number named, is `NONE`.

## C. `industry_talk`: promotion, money and machinery

Does the comment make a claim about how music is made to succeed or to sell: labels, marketing, promotion, payola, bought or botted views and streams, algorithms, playlists, radio rotation, being "pushed" or "everywhere", industry plants, cash grabs, manufactured stars, fan service and idol marketing?

Mentioning a label, agency or platform in passing, with no claim about how success is produced, is `NONE`. So is asking for the song to be played or streamed.

| Code | Meaning | Examples |
|---|---|---|
| `CRITIQUE_THIS` | Objects to it, and the target is this song or artist | "Industry plant.", "Bought views, obviously.", "It's only big because the label shoved it down our throats.", "Made for TikTok, nothing else." |
| `CRITIQUE_OTHER` | Objects to it, and the target is some other named artist, song, genre or scene | "Unlike [other artist], she didn't need payola.", "No fan service like the other idol groups." |
| `CRITIQUE_GENERAL` | Objects to it as a feature of the industry or of music today, with no particular target | "Everything is made for the algorithm now.", "Labels decide what we like." |
| `NEUTRAL` | Talks about promotion or the business without objecting | "The label should promote this more.", "Who owns the rights to the soundtrack?", "Good marketing honestly." |
| `NONE` | No such talk. Counting views or calling for streams is not industry talk. | "500M views!", "Trash song." |

A critique value needs the comment to say that some music or artist is made, sold or pushed that way. Praise that only says this song is not ("made with passion, not for money"), with nothing said about others, is `NONE`.

If a comment objects on behalf of this artist ("the label is sabotaging her"), that is `NEUTRAL`: the complaint is that there is too little promotion.

If both `CRITIQUE_THIS` and another critique value apply, use `CRITIQUE_THIS`.

## D. `form_talk`: sections, structure, harmony

| Code | Meaning | Examples |
|---|---|---|
| `SECTION` | Names a part of the song (intro, verse, chorus, bridge, drop, outro, "the beginning", "the last minute", a timestamped moment) and reacts to it or describes only that part | "The bridge is everything.", "That intro 🔥", "2:14 gives me chills", "The beat in the last minute is the best part." |
| `STRUCTURE` | Names at least one part and says something about how parts are arranged or relate: order, repetition or return, proportion, what one part sets up for another, a change between parts, what is missing or should have been repeated | "It never returns to the chorus after the bridge.", "Wish the bridge came back at the end.", "Two verses and it's over.", "The beat switch into the outro makes no sense." |
| `HARMONY` | Says something about chords, key, key change, chord progression or harmonic movement | "That key change before the last chorus.", "Same four chords as every pop song." |
| `NONE` | None of these. Naming the voice, lyrics, beat or production with no section is `NONE`. | "Her voice!", "Great lyrics." |

If more than one applies, take the first in this order: `HARMONY`, `STRUCTURE`, `SECTION`.

A remark on the song's length with no part named ("too short", "only two minutes?") is `NONE`. So is a remark about the video cutting into the song. "Harmonies" meaning voices singing together ("love the harmonies") is `NONE`. A change that is only noticed at a moment ("that beat change!") is `SECTION`; it is `STRUCTURE` only if the comment says something about what the change does in the song.

## E. `voices_pseudo`: says the individuality is fake

`true` when the comment says that an artist's distinctiveness, persona or individuality is manufactured, superficial or only apparent, or that supposedly different artists or songs are the same product under different surfaces. The target may be this artist or artists in general.

| true | false |
|---|---|
| "Different face, same product." | "Industry plant." (about promotion: code under C) |
| "Her whole 'quirky outsider' thing was designed in a boardroom." | "Generic." (about sameness of sound, with nothing about a false difference) |
| "They all pretend to be unique and all sound identical." | "She's fake." (a personal insult with no claim about manufactured individuality) |
| "It's the same song with a new haircut every year." | "This is a rip-off of [another song]." |

This is rare. Expect almost every comment to be `false`.

## Output format

One JSON object per line, one line per item, in the order given, with exactly these keys:

```json
{"item_id": "I0001", "unsure": false, "distinct": false, "social_kind": "NONE", "industry_talk": "NONE", "form_talk": "NONE", "voices_pseudo": false}
```
