# Coding guide: critical exchanges

Version: frozen with tag `exchanges-v1`, after a pilot on 12 exchanges.

Each item is one **exchange** from under an official music video: a top-level comment and replies stored under it, in order. Speakers are labelled A, B, C… within the exchange (A wrote the top-level comment). A reply that begins `@B` is addressed to speaker B. Some exchanges are a stretch of a longer thread: an entry `{"omitted": 12}` marks 12 replies that are not shown. Code only what is shown, and code the **exchange as a whole**: one record per exchange.

Most exchanges contain no critique at all. Many were picked by a broad word search and are ordinary.

## General rules

1. Read the whole exchange before coding anything.
2. Code what is said. Do not infer irony, sincerity or automation.
3. Exchanges are in many languages, sometimes several at once. Code each in its own language.
4. Every code has a "nothing" value. When in doubt, use the "nothing" value.
5. Set `unsure` to true whenever you could not code the exchange with confidence.

## A. `exchange`: how the speakers relate to each other

A comment is **linked** to an earlier one when it responds to that comment's content: answers it, disputes it, corrects it, builds on it. The top-level comment counts as a comment. If you cannot tell what a reply responds to, treat it as responding to the top-level comment.

Find the longest chain of shown comments in which each is linked to the one before.

| Code | Longest chain | Typical shape |
|---|---|---|
| PARALLEL | 2 or fewer | Replies each answer the top-level comment and nobody answers a reply |
| RESPONSIVE | exactly 3 | Someone answers a reply once |
| SUSTAINED | 4 or more | A back-and-forth: a reply is answered and that answer is answered in turn |

Further rules for linking:

- A reply is linked only if it responds to what the earlier comment says. Agreement ("yes", "true", an approving emoji under a claim) and an answer to a roll-call are responses. Spam, a greeting or a link posted under a comment are not, even when addressed with `@`.
- Two replies in a row by one speaker to the same comment both link to that comment. The second does not lengthen the chain.
- A reply addressed to a handle that is not a shown speaker, or to someone in an omitted stretch, responds to a comment you cannot see. It is not linked to any shown comment.

## B. `critique`: what the exchange, taken together, says against the music or the system behind it

Pool everything the shown comments say, across all speakers and turns, as if it were one text written by several hands. List every code below that this pooled text asserts. The list is empty if none.

| Code | The exchange says that… | Counts | Does not count |
|---|---|---|---|
| SAMENESS | the music is formulaic, generic, a copy, interchangeable with other music | "generic radio pop", "same four chords as everything else", "all songs sound the same now" | "reminds me of an 80s song" (no complaint); "trash" (no ground) |
| FALSE_DIFFERENCE | an artist's distinctiveness, persona or individuality is manufactured or only apparent | "her rebel image was built by a marketing team", "new face, same product" | "she's fake" (an insult) |
| PROMOTION | success is the product of promotion, money, labels, algorithms, bought or botted numbers, or manufactured fame | "industry plant", "only big because the label pushed it", "bought views" | "500M views!"; "the label should promote her more" |
| COMMODITY | the music or the artist is a product made to sell: made for money, for the market or a platform, to a formula or by committee | "cash grab", "made for TikTok", "written by a boardroom to maximise streams", "this is content, not music" | "sold out arena tour"; "I bought the album" |
| CONTROL | a few companies, labels, agencies or platforms decide what gets made or heard, or control the artists and their image | "the labels decide what we listen to", "the agency scripts everything they say", "they're puppets of the company" | "who is her label?" |
| LABOUR | the industry mistreats or exploits the people who make the music | "slave contracts", "trainees are worked to exhaustion", "the writers get nothing" | "she works so hard" (praise) |
| DEPENDENCE | listeners like the music because it is pushed, popular or hyped, or their taste is manufactured or follows the crowd | "people only like this because it's everywhere", "you were told to like it", "fans will stream whatever the company releases" | "fans are dumb", "you have no taste" (insults with no claim about why people like it); "overrated" alone |

Rules for all codes:

- **Target.** The critique must be asserted of this song or artist, of the genre or scene it belongs to, or of music or the music industry today. A critique aimed only at one other named artist or song does not count. A film or show the song belongs to is not the song.
- **Asserted.** A negated, denied or hypothetical critique does not count ("it's not a cash grab", "the label will probably milk a sequel"). A speaker who reports a critique only to reject it ("people call her an industry plant, nonsense") does not assert it.
- **Rejected by others.** An exchange in which one speaker asserts a critique and the rest reject it still voices it.
- **Several codes.** List each code that is asserted. "Industry plant with the same song as everyone else" is PROMOTION and SAMENESS.
- **Praise by contrast.** Praise of this song that asserts a critique of other music today counts for the code asserted ("finally something that isn't made by a committee for TikTok": COMMODITY).
- **A specific claim.** A code needs its claim to be stated. Hints that something is wrong ("we all know how this industry works", "same pattern again", "what goes on behind the curtain") state no code.
- **One-word labels.** A label counts when the word itself states a code's claim: "generic", "formulaic", "cash grab", "sellout", "industry plant". "Trash", "fake" and "overrated" state none. "Manufactured" or "fabricated" alone is FALSE_DIFFERENCE when said of an artist's image or persona, PROMOTION when said of fame or success, and COMMODITY when said of the music. If you cannot tell which, code nothing.
- **Sound and technique.** A complaint about how the music is produced or sung (autotune, lip-syncing, artificial or machine-like vocals) is not a critique here unless it is tied to a code's claim. "So much autotune" is nothing; "AI slop churned out for streams" is COMMODITY.
- **Resemblance.** SAMENESS needs the likeness to be a fault: "copied", "stolen", "rip-off", "plagiarised", "just [other song] again", or likeness given as the reason the song is bad or unoriginal. Likeness stated neutrally or as an explanation ("it's catchy because it's so close to [other song]") does not count, whatever other speakers make of it. "This song copies [other song]" is a claim about this song, so the target rule is met.
- **The video.** The official video is part of the song. A claim that the video copies other videos is SAMENESS.
- **Questions.** A question that takes the critique for granted asserts it ("isn't this just copied from [other song]?", "how is it amazing when it's stolen?"). A real question does not ("is this a sample?").
- **Platforms.** A complaint about a platform counts only when it is about how the platform decides which music succeeds or is heard (PROMOTION or CONTROL). General grievances about the site (adverts, comment rules, "the algorithm ruined everything" with no link to music) are nothing.
- **DEPENDENCE or insult.** DEPENDENCE needs a claim about why people like or support the music: "her fans support anything she puts out" counts, because it says their support does not depend on the music. "Fans are blind" and "you have no taste" do not.
- **Pooling is not inferring.** Pool only what the comments state. Two remarks that only hint at a claim when put side by side (a metaphor from one speaker, a fact from another) count only if a reader needs no outside knowledge and no guess to see the claim stated.

## C. `single_critique`: what one comment says on its own

Now look at the comments one at a time. Read each with the earlier comments used **only to work out what its words refer to** ("it", "that", "you mean…"), never to add content to it. List every code from section B that some one comment asserts in that way.

Every code in `single_critique` must also be in `critique`. A code is in `critique` but not in `single_critique` only when the claim needs two or more comments to be made at all.

Example: A: "why is this everywhere" B: "@A guess who owns the playlists" C: "@B the label, same as her last three". No comment alone says success comes from promotion; together they do. `critique` is [PROMOTION]; `single_critique` is [].

## D. `first_in`: where a critique first appears

| Code | Meaning |
|---|---|
| NONE | `critique` is empty |
| TOP | The top-level comment asserts a critique |
| REPLY | The top-level comment asserts none; a critique first appears in a reply or is made only across comments |

## E. `critics`: how many speakers take part in the critique

The number of different speakers who assert a critique code or add to one (section F): `0`, `1`, `2`, or `3` for three or more. A speaker who only agrees ("true", "exactly", "💯") is not counted.

## F. `development`: what happens to the critique after it is first stated

A later comment **adds** to the critique when it gives something that no earlier critical comment in the exchange gave:

- a ground or mechanism: why or how ("because the same three writers did all of them");
- a concrete case or example ("her last single used the same drop");
- a further critique code from section B;
- an answer to an objection that brings a new reason.

Restating the critique in other words, agreeing, intensifying it ("exactly, pure garbage") and insults add nothing. A broader or vaguer version of the same claim adds nothing either ("sounds like [two named songs]", then "sounds like every radio song"); a new named case does. A speaker who repeats the same examples about the song after giving them about the video restates.

| Code | Meaning |
|---|---|
| NONE | No critique; or one speaker states it and neither that speaker nor anyone else adds to it |
| REPEATED | Two or more speakers assert a critique and nobody adds to it |
| EXTENDED_SAME | Something is added, and only by the speaker who first stated the critique |
| EXTENDED_OTHER | At least one other speaker adds to the critique |

## G. `response`: how speakers who reject the critique answer it

| Code | Meaning |
|---|---|
| NONE | No critique; nobody rejects it; or it is only denied ("no it isn't") |
| REASONS | At least one speaker gives a reason that addresses the critique, and nobody goes after a person |
| PERSONAL | Someone goes after the critic, or after "haters", and nobody gives a reason that addresses the critique |
| BOTH | Both happen. One aside aimed at a person is enough. |

A **reason** is any stated ground that addresses the critique, including what the speaker heard ("I played both, the melodies are different") and another explanation of the same facts ("it's a credited sample"). "No it isn't" and "I don't hear it" are denials.

**Going after a person** includes insults, "hater", "nobody asked", "keep your opinions to yourself", "go listen to something else", and remarks on the critic's country, age or taste.

## Worked examples (invented)

| Exchange | Coding |
|---|---|
| A: "who's here in 2026?" B: "me" C: "here from Peru" | PARALLEL; `critique` []; everything else nothing |
| A: "this is so generic" B: "you have no taste" A: "cry about it" | RESPONSIVE; `critique` [SAMENESS]; `single_critique` [SAMENESS]; `first_in` TOP; `critics` 1; `development` NONE; `response` PERSONAL |
| A: "love this song" B: "it's an industry plant" C: "@B fr, the label bought every playlist slot" D: "@C and the 'indie girl' look is straight from their stylists" | SUSTAINED; `critique` [PROMOTION, FALSE_DIFFERENCE]; `single_critique` [PROMOTION, FALSE_DIFFERENCE]; `first_in` REPLY; `critics` 3; `development` EXTENDED_OTHER (C adds a mechanism, D a further code); `response` NONE |
| A: "kpop is the most corporate genre there is" B: "@A how? they train for years" A: "@B that's the point, the agency picks the members, the songs and the image before anyone sings a note" | RESPONSIVE; `critique` [CONTROL, FALSE_DIFFERENCE]; `single_critique` [CONTROL, FALSE_DIFFERENCE]; `first_in` TOP; `critics` 1; `development` EXTENDED_SAME; `response` REASONS |
| A: "cash grab" B: "@A total cash grab" C: "@A yep" | PARALLEL; `critique` [COMMODITY]; `single_critique` [COMMODITY]; `first_in` TOP; `critics` 2; `development` REPEATED; `response` NONE |
| A: "why is this everywhere" B: "@A guess who owns the playlists" C: "@B the label, same as her last three" | SUSTAINED; `critique` [PROMOTION]; `single_critique` []; `first_in` REPLY; `critics` 2; `development` EXTENDED_OTHER; `response` NONE |
| A: "people only stream this because the company tells them to" B: "@A or because it's good? the chorus is the best thing she's written" A: "@B you'd say that about anything with her name on it" | RESPONSIVE; `critique` [DEPENDENCE]; `single_critique` [DEPENDENCE]; `first_in` TOP; `critics` 1; `development` NONE (A's second comment restates); `response` REASONS |
| A: "unlike that other singer she never needed payola" B: "true queen" | PARALLEL; `critique` [] (aimed only at one other named artist) |

## Output format

One JSON object per line, one per exchange, in the order given:

```json
{"exchange_id": "X001", "unsure": false, "exchange": "SUSTAINED", "critique": ["PROMOTION"], "single_critique": [], "first_in": "REPLY", "critics": "2", "development": "EXTENDED_OTHER", "response": "NONE"}
```

Consistency:

- every code in `single_critique` is also in `critique`;
- if `critique` is empty: `single_critique` is empty, `first_in` is NONE, `critics` is `0`, `development` is NONE and `response` is NONE;
- if `critique` is not empty: `first_in` is TOP or REPLY and `critics` is at least `1`;
- `development` REPEATED or EXTENDED_OTHER needs `critics` of at least `2`.
