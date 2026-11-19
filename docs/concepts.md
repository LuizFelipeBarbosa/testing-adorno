# Concepts

Version: `concepts-v1`. Committed and tagged together with `docs/detector_rules.md`, `docs/codebook_v2_supplement.md` and `annotation/split.csv`, before any detector pattern exists.

This file defines each kind of comment the study counts. Each definition starts from Adorno's text, says what a comment must do to be an instance, and names the codes in the annotated 1,999-comment sample that identify it. Detectors are written from this file and scored against those codes as `docs/detector_rules.md` sets out. The article quotes from it.

## Conventions

- **Quotations.** Every Adorno quotation is copied from `docs/adorno_claims.md` (the ledger) and is set as a block quote, followed by its source and ledger entry: "(OPM p. 39; L5)". OPM is "On Popular Music" (1941), cited by journal page. RADIO is "A Social Critique of Radio Music" (1945), cited by paragraph (¶n), as in the ledger. RADIO quotations still have to be checked against the print text before publication (ledger, "Sources and conventions"). Short phrases quoted in running text are taken from those block quotes or from the ledger entry named next to them.
- **Invented comments** are set in code spans, for example `Masterpiece.` None is a real comment. A comment not in English is followed by a translation in parentheses.
- **Codes** are those of `docs/codebook.md` (OBJECT, MODE, MODE2, MUSIC, ELEMENTS, STANCE, FORM, `attacks_person`, PARENT_STANCE, RELATION) and `docs/codebook_v2_supplement.md` (`distinct`, `social_kind`, `industry_talk`, `form_talk`, `voices_pseudo`). "MODE or MODE2 = X" means the primary or the secondary mode is X.
- **"This song"** means the song or artist of the video the comment is posted under, including the video and the artist's performance in it (codebook, general rule 3).
- **Counts / Does not count** define the concept. **Yardstick** gives the codes a detector is scored against. Where the two differ, the difference is stated under Yardstick. The detector is scored against the yardstick, and the article must name the difference when it reports the count.

## Rules that apply to every concept

1. **Code what the comment asserts.** A cue word that is negated, denied or conceded does not make an instance: `It's not the typical cookie-cutter pop` voices no sameness, and `It doesn't feel forced` reports no engineered emotion. Of the old rules' 272 assignments, 11 asserted the opposite of their label (`reports/pipeline_defects.md`, section 5).
2. **Check what the cue word is about.** A word that fits a concept but is aimed at another commenter, a city, a film, a person or another song does not make an instance: `Underrated comment`, `What a generic reply`, `This sounds like the background music in a video game` (a resemblance, not a verdict on background listening). The old rules made 29 such assignments (section 6).
3. **Match whole words.** `true artist` is not "true art", `basically` is not "basic", `like` is not "likes" (sections 7 and 9).
4. **Every language counts.** The old rules were English-only and found nothing in 12,484 Spanish-coded rows (section 2). Each concept is defined independently of language. Patterns are scored in English and Spanish, and in Portuguese and Korean from the supplement sample.
5. **No inference of irony, sincerity or automation.** A templated or spam comment is an instance of whatever it says. Repetition across accounts is measured separately (concept 2). Because one template posted by 30 accounts made up 18% of an old label (section 1), any count may also be reported with cross-author templates collapsed.
6. **A count describes the stored corpus**, meaning 84,816 comments on 15 songs collected by popularity sort. It does not describe listeners, commenters in general, or popular music (`docs/decision_rules.md`).

## Summary

| # | Concept | Ledger | Yardstick | Detection |
|---|---|---|---|---|
| 1 | Enthusiasm that names no musical item | L15 | STANCE = POS and MUSIC = 0 | regex composite |
| 2 | Repeated formulas | L15 | none; `standardization.py` | duplicate measures |
| 3 | Recognition and resemblance | L1, L2 | MODE or MODE2 = RESEMBLE | regex composite |
| 4 | Emotional release | L7 (L8 not testable) | MODE or MODE2 = EMO | regex |
| 5 | Bodily response | L6 | MODE or MODE2 = BODY | retrieve then verify every hit |
| 6 | Belonging and roll-calls | L2 (L5 secondary) | MODE or MODE2 = SOCIAL and `social_kind` in ROLLCALL_PROMPT, ROLLCALL_ANSWER, ORIGIN, FANDOM | thread structure |
| 7 | Fans doing the promotion | L11; L10 "Related" (p. 31) | `social_kind` = CAMPAIGN | regex |
| 8 | Part over whole | L3; L16 "Related" (RADIO ¶14) | MODE or MODE2 = QUOTE, or `form_talk` = SECTION | regex composite |
| 9 | Asserting that this artist is different | L9, L17 | `distinct` = true | regex composite |
| 10 | Turning on critics | L12 (d), (f); L13 | replies: RELATION in DISMISS, BOTH and PARENT_STANCE in NEG, MIXED; top-level: `attacks_person` = true | thread structure |
| 11 | Ambivalence | L12 (a); ledger §3 item 1 | STANCE = MIXED | retrieve then verify every hit |
| 12 | Voicing standardization | L13 (p. 45); L3 | STANCE in NEG, MIXED and FORM = COPY | retrieve then verify every hit |
| 13 | Voicing pseudo-individualization | L9, L17 | `voices_pseudo` = true | retrieve then verify every hit |
| 14 | Voicing the commodity or promotion critique | L13 (p. 45), L11, L16 | `industry_talk` in CRITIQUE_THIS, CRITIQUE_GENERAL (CRITIQUE_OTHER apart) | retrieve then verify every hit |
| 15 | Analysing the music | L5, L1 | MUSIC in 2, 3 | retrieve then verify every hit |
| 16 | Talking about harmony or form | L14 (OPM p. 28 n. 1); ledger §3 item 3 | `form_talk` in STRUCTURE, HARMONY | retrieve then verify every hit |
| 17 | Which musical elements get named | L14 (OPM p. 28 n. 1) | ELEMENTS codes | regex |

---

## Part 1: the listener behaviour Adorno describes

### 1. Enthusiasm that names no musical item

#### Claim

The fan letters Adorno read were enthusiastic, mentioned no piece and no feature of the music, and offered no criticism. He calls this "standardized enthusiasm".

> But they are enthusiastic in a manner that makes one feel uncomfortable. (RADIO ¶16; L15)

> It is what might be called standardized enthusiasm. (RADIO ¶16; L15)

> no criticism was offered, although the programs were amateurish and planless. (RADIO ¶16; L15)

The ledger gives the start of that last sentence as "No musical item was mentioned, no specific reference to any particular feature was made," (RADIO ¶16; L15). He rejects inarticulacy as the explanation:

> It would do little good to explain these standard responses by reference to the difficulty in verbalizing musical experience (RADIO ¶17; L15, sentence continues)

Strength: a report of one observation. The letters were mail to one station's educational programme of serious music, not public comments on popular songs. The ledger notes that he does not state it as a general law, though his next paragraph, which opens "Another study led to a similar observation" (¶18), treats it as typical.

#### Counts

A comment that is positive about this song or artist and says nothing about any element of the music: no voice, melody, beat, instrument or production, harmony, section or lyric is evaluated or described. Stock superlatives, declarations of love, approving emoji, reports of being moved and calls to stream all count when they name no musical feature.

- `Masterpiece. Nothing more to say ❤️`
- `I'm obsessed with this song, it's been on repeat all week`
- `Que temazo, lo amo 🔥` (What a banger, I love it)
- `The video is stunning, she never misses`

#### Does not count

- Praise that evaluates an element of the music. That is a reference to a particular feature: `The beat on this goes so hard` (MUSIC 1).
- Praise aimed at something other than this song: `Underrated comment` (a reply praising another comment).
- Praise of another song by the artist: `Her last single was perfect, this one not so much` (NEG toward this song).
- Comments that are both positive and negative: `Catchy but overrated` (MIXED, concept 11).
- Comments about listening that give no evaluation: `Listening to this on my way to work` (no stance).
- Roll-calls with no evaluation: `Who's here in 2026?` (no stance; concept 6).

#### Yardstick

STANCE = POS and MUSIC = 0.

Differences from the concept:
- MUSIC = 0 also covers comments that name an element and say nothing about it (codebook, MUSIC level 0), such as `the vocals.` Strictly, that is a mention of a feature.
- STANCE includes the video and the performance in it, so praise of the visuals counts. The concept accepts this, since such praise names no musical item, but the 1945 letters concerned radio programmes and had no visuals.
- STANCE = POS covers reports of emotion and calls to stream (codebook, stance rules), so this concept overlaps concepts 4, 6 and 7. It is a property of a comment, not a type exclusive of others.

#### Detection

regex composite: a positive cue toward this song, AND no element vocabulary, AND no negation or contrast that removes the positive stance. The absence of element words is mechanical, and the positive cue is lexical.

#### What a count of these comments can and cannot show

It shows how often positive comments in this corpus contain no musical specifics, which can be set beside his description of one batch of 1945 letters. It cannot show that the enthusiasm is "standardized" in his sense, that it is uncomfortable, or why it lacks specifics. He explains that by the announcer's authority and a wish to show one's culture, and neither is visible in a comment.

### 2. Repeated formulas

#### Claim

The letter writers repeated the announcer's own phrases, often word for word.

> They took refuge in repeating, often literally, the announcer's speeches in behalf of culture. (RADIO ¶17; L15)

Strength: part of the same single observation as concept 1.

#### Counts

A comment whose text, or whose template, also occurs from a different author. A template is the text with URLs, timestamps, dates, numbers and emoji masked and punctuation dropped. Measured as in `standardization.py`: exact repeats by another author above the length floor (30 characters or 5 tokens); near-duplicates by another author (character 5-shingles, Jaccard similarity at least 0.8); shared templates by another author (at least 3 word tokens besides the placeholders).

- `2026 and this song still hits different` posted by many accounts, with different years.
- `Who's here after the awards show? 🙋` posted by many accounts under different videos.
- `Quem tá ouvindo em 2026? 🇧🇷` and `Quem tá ouvindo em 2027? 🇧🇷` from different accounts (Who's listening in 2026/2027?).
- The same sentence of praise with only the noun changed, from 30 different accounts: `The editing is underrated I will come back again`, `The vocals is underrated I will come back again`.

#### Does not count

- One account posting the same text several times: `Hello from my city ❤️` four times by one author. That is one voice repeating itself. It is reported separately, as `same_author_only`.
- Short texts that collide by chance below the length floor: `me`, `yes`, `❤`. These are mostly answers to roll-calls (concept 6).
- Paraphrase: `This song is so good` and `Such a good song` are the same evaluation in different words.
- Two commenters quoting the same lyric line. The duplicate measures will include such pairs, but the shared source is the song, not a promotional formula (concept 8). The largest clusters are read before they are reported.

#### Yardstick

None in the coded sample. Measured on the full corpus by `standardization.py`.

Difference from the concept: Adorno's formula comes from the announcer, the voice of the broadcaster promoting the programme. The duplicate measures find commenters repeating one another and platform formulas. The promotional text (video descriptions, the artists' and labels' posts) was not collected, so repetition of the industry's own phrasing cannot be measured.

#### Detection

duplicate measures: repetition is a relation between comments, not a property of one comment, so no pattern can find it.

#### What a count of these comments can and cannot show

It shows how much comment text is reused by other authors. Without a comparison corpus it cannot say whether that is a lot for YouTube. It cannot show that the repeated text comes from promotion or that repeating it is "refuge".

### 3. Recognition and resemblance

#### Claim

Mass listening is organised around recognising what is already familiar, and recognising a hit feels like owning it.

> Mass listening habits today gravitate about recognition. (OPM p. 32; L1)

> Recognition becomes an end instead of a means. (OPM p. 33; L1)

> ("Oh, I know it; this belongs to me.") (OPM p. 35; L2)

> The element of "psychological transfer": "Damn it, 'Night and Day' *is* a good one!" (OPM p. 36; L2)

Strength: L1 is a general description with no hedge, but his scheme is about the structure of recognition, not how it feels:

> Our scheme is directed more toward the different objective elements involved in the experience of recognition, than toward the way in which the actual experience feels to a particular individual or individuals (OPM p. 33; L1)

L2 is hedged about consciousness: "It is obvious that these components do not appear in consciousness as they do in analysis" (OPM p. 36; L2).

#### Counts

A comment that says this song sounds like, reminds the commenter of, or was heard in something else (another song, an older style, a film, a game, an app), without saying in what way. Neutral, positive and negative resemblance all count.

- `This sounds exactly like a song from my childhood`
- `Me recuerda a una canción de los 2000` (Reminds me of a song from the 2000s)
- `Heard this in a video and had to come find it`
- `Total copy of another singer's hit` (also concept 12)

A resemblance that names exactly what is shared, such as `Same piano riff and the same breathy delivery as another singer's ballad`, also counts when it is coded RESEMBLE. It is MUSIC 2 as well (concept 15).

#### Does not count

- "Sounds like" as an evaluation or a mood, with nothing compared: `This sounds like a hit`, `This sounds like summer`.
- A memory of where the commenter heard the song: `This was playing the night I met my wife` (EMO, concept 4).
- A comparison with the artist's own earlier work, or a ranking: `Better than her last album`.
- Familiarity with the song itself, with nothing compared: `I know every word of this`. This sits inside L2's description ("Oh, I know it; this belongs to me.") but outside the yardstick (see below).

#### Yardstick

MODE or MODE2 = RESEMBLE.

Difference from the concept: RESEMBLE records resemblance to something else. L2's recognition is recognition of the hit itself and its ownership (`I know this one`, `Damn it, this IS a good one`). The codebook has no code for that: such comments are coded REACT, EMO or SOCIAL. Resemblance connects to L1 only as recognising the familiar in the new. It bears at least as much on standardization being perceptible (concept 12; `docs/decision_rules.md`, rule 1b).

#### Detection

regex composite: comparison phrases are formulaic in each language ("sounds like", "reminds me of", "me recuerda a", "parece", "lembra", "생각나"), but they must be joined to an object that is other music or media, and evaluative uses ("sounds like a hit") excluded.

#### What a count of these comments can and cannot show

It shows how often commenters remark that the song resembles something else. It cannot show that their listening is organised by recognition, or how anyone heard the song. As the ledger notes under L1, comments cannot show how anyone actually listened.

### 4. Emotional release

#### Claim

One of Adorno's two listener types, the "emotional" type, uses music to feel something, and what is felt is frustration.

> They consume music in order to be allowed to weep. (OPM p. 42; L7)

> The so-called releasing element of music is simply the opportunity to feel something. But the actual content of this emotion can only be frustration. (OPM p. 42; L7)

> they dare to confess to themselves what the whole order of contemporary life ordinarily forbids them to admit, namely, that they actually have no part in happiness. (OPM p. 41; L7)

Strength: typological. "can only be frustration" is unhedged, and he rejects the wish-fulfilment reading: "This explanation, however, is only superficially appropriate" (OPM p. 41; L7). His further claim about what the release does (L8, "katharsis which keeps them all the more firmly in line") is not testable; see "Not operationalised".

#### Counts

A comment that reports an emotional effect of the song on the commenter or a personal meaning it has: crying, chills, being moved, comfort or healing, a memory, a dedication, what the song got them through, "this says what I feel".

- `I cried through the whole thing, I needed this tonight`
- `Esta canción me salvó en el peor año de mi vida` (This song saved me in the worst year of my life)
- `이 노래 들으면서 펑펑 울었어요` (I cried my eyes out listening to this song)
- `Dedicating this to my mom, who I lost last spring`

#### Does not count

- Crying emoji alone: `😭😭😭`. The codebook treats them as ambiguous (REACT, no stance).
- "Crying" meaning laughing, or aimed at the comment section: `I'm crying 💀 these comments`.
- Calling the song sad without reporting an effect: `Such a sad song` (an evaluation).
- Saying what the lyrics mean: `It's about losing someone and pretending you're fine` (MUSIC 1L).
- A bodily response: `Can't stop dancing` (concept 5).

#### Yardstick

MODE or MODE2 = EMO.

Difference from the concept: EMO includes joy, memories and dedications. Adorno's emotional type is defined by release whose content "can only be frustration", and the yardstick does not separate sad from happy. No code separates release from reconciliation (L8).

#### Detection

regex: reports of emotional effect are carried by a lexical field (cry, tears, chills, llorar, chorar, 울다, dedications), with exclusions for laughing idioms.

#### What a count of these comments can and cannot show

It shows how often commenters report an emotional effect or personal meaning. It cannot show that they listen in order to weep, that what they feel is frustration, or what the release does to them.

### 5. Bodily response

#### Claim

The other listener type, the "rhythmically obedient" type, experiences music through the beat, and through it expresses a wish to obey. This concept covers only the reported bodily response, not obedience.

> This "adjustment" materializes in two different ways, corresponding to two major socio-psychological types of mass behavior toward music in general and popular music in particular, the "rhythmically obedient" type and the "emotional" type. (OPM p. 40; L6)

> This is the way in which their response to music immediately expresses their desire to obey. (OPM p. 40; L6)

Strength: a typology. The type is "mainly found among the youth" and "is not restricted to any one political attitude" (OPM p. 40; L6). The one empirical test he proposes for this kind of response is film and sound recordings of dancers, to see "how far they respond simply to the ground beats" (OPM pp. 46–47 n. 3; ledger §3 item 2). That is a test of behaviour, not of what people say.

#### Counts

A comment that reports a physical response to the song: dancing, being unable to sit still, working out to it, driving with it loud.

- `Can't stop dancing to this in my kitchen`
- `Hit a new deadlift record with this on`
- `No puedo dejar de bailar 💃` (I can't stop dancing)
- `Blasting this in the car with the windows down`

#### Does not count

- Praising the beat without a bodily response: `The beat is so hard` (MUSIC 1, RHYTHM).
- Dancing in the video: `The choreography is perfect`.
- A figurative "moves me": `This song moves me every time` (EMO).
- Chills and goosebumps, which the codebook counts as emotional effects (EMO, concept 4).
- A roll-call about a dance trend: `Who's here from the dance challenge?` (concept 6).

#### Yardstick

MODE or MODE2 = BODY.

Difference from the concept: none beyond the narrowing already stated. The type, the obedience and the beat-versus-syncopation distinction are not coded.

#### Detection

retrieve then verify every hit: the coded sample has too few positives to score a detector, and the vocabulary (dance, gym, bailar, dançar, 춤) is easy to retrieve broadly.

#### What a count of these comments can and cannot show

It shows how often commenters report moving to the song. It shows nothing about obedience, or about whether the movement follows the ground beat or the syncopations.

### 6. Belonging and roll-calls

#### Claim

Recognising a hit, the listener follows the crowd that is supposed to have made it popular. More broadly, music works as social cement.

> he feels safety in numbers and follows the crowd of all those who have heard the song before and who are supposed to have made its reputation. (OPM p. 35; L2)

> Music today is largely a social cement. (OPM p. 39; L5)

Strength: L2 is a component of an analytic scheme, with the hedge "It is obvious that these components do not appear in consciousness as they do in analysis" (OPM p. 36). L5 says "largely". In the ledger, "social cement" is explained as psychical adjustment, not as group bonding:

> And the meaning listeners attribute to a material, the inherent logic of which is inaccessible to them, is above all a means by which they achieve some psychical adjustment to the mechanisms of present-day life. (OPM pp. 39–40; L5)

So L2 is the anchor for roll-calls. L5 supports belonging only as one of the non-musical uses the ledger lists under L5 (mood, memory, coping, belonging).

#### Counts

A comment that asks who is present or still listening, answers such a question, states where the commenter is from or which generation they belong to, or speaks as a member of the fan group.

- `Who's still listening in 2026? 🙋` (prompt)
- A reply `me` or `aqui 🙋‍♀️` under that prompt (answer)
- `Saludos desde México 🇲🇽` (Greetings from Mexico) (origin)
- `우리 팬들은 항상 여기 있어요` (We fans are always here) (fandom)

#### Does not count

- A bare `me` under a parent that is not a roll-call prompt.
- Calls to raise the numbers: `Let's get this to 1 billion` (concept 7; CAMPAIGN takes precedence in the supplement).
- Devotion to the artist with no group talk: `She deserves the world` (FAN mode).
- A place named as a memory, not an origin: `This reminds me of my trip to Lisbon` (EMO).
- Conversation with one other commenter: `Thanks for the recommendation!` (TALK).

#### Yardstick

MODE or MODE2 = SOCIAL, and `social_kind` in ROLLCALL_PROMPT, ROLLCALL_ANSWER, ORIGIN, FANDOM.

Differences from the concept:
- L2's crowd is "all those who have heard the song before and who are supposed to have made its reputation". Comments citing view counts fit that phrase best, and they are CAMPAIGN (concept 7), not this concept.
- `social_kind` is coded independently of MODE. An item with `social_kind` set but SOCIAL as neither mode falls outside the yardstick. How many items do so is reported.

#### Detection

thread structure: answers are replies whose parent is a detected roll-call prompt, so they are found from the thread, not the text. Prompts, origin and fandom statements are found by patterns.

#### What a count of these comments can and cannot show

It shows how much of the comment section is about presence and membership, not the music. Answers concentrate under a few prompts (20 parent threads hold 23.3% of all replies), so prompts, answers and threads are counted separately. It cannot show "safety in numbers" as a feeling, or the psychical adjustment L5 describes.

### 7. Fans doing the promotion

#### Claim

Being played often is taken as proof of popularity, and audiences do the work of promotion of their own accord.

> Repetition itself is accepted as a sign of its popularity. (OPM p. 37; L11)

> people are compelled to behave voluntarily in ways one expected them to behave in only when they were paid for it (OPM p. 31; L10, "Related")

The ledger adds "And this ideology has become the audience's" (OPM p. 31; L10, "Related"). From the high-school study:

> Further, they identified those songs which they regarded as most popular with those they happened to like themselves. (RADIO ¶18; L11)

Attribution: L11 supports treating counts of plays as merit. L10's own quotation, on fan terminology that flatters fans "by apparently allowing them to peep behind the curtain" (OPM p. 25), does not fit this concept. What fits is the p. 31 passage the ledger lists under L10 as related, where its subject is the fan press. Applying it to commenters is this study's extension.

Strength: unhedged.

#### Counts

A comment that works to raise the song's numbers or standing: calls to stream, vote, request on radio or share, and view or chart counts reported as an achievement or a target.

- `Let's get this to 1 billion before the year ends!`
- `500M views, well deserved 🎉`
- `Vamos fazer essa chegar no topo das paradas!` (Let's get this to the top of the charts!)
- `1억 뷰 가자!!` (Let's go, 100 million views!!)

#### Does not count

- Numbers cited as an accusation: `Only big because of bought views` (concept 14).
- Wanting more promotion from the label: `The label should promote this more` (`industry_talk` NEUTRAL, not a campaign).
- The commenter promoting themselves: `Check out my cover on my channel` (OTHER).
- A ranking: `Best song of the year` (REACT).

#### Yardstick

`social_kind` = CAMPAIGN.

Difference from the concept: CAMPAIGN also covers calls to vote at award shows, which are neither repetition taken as popularity nor plugging. They are a small part and are not removed.

#### Detection

regex: campaign comments use a narrow vocabulary (stream, views, vote, chart, millones, visualizações, 뷰) and numbers with M, B, 억 or "million".

#### What a count of these comments can and cannot show

It shows how often commenters take up promotion. It cannot show that anyone's judgement of the song rests on how often it is played, or that these acts are "compelled". That is a claim about cause.

### 8. Part over whole

#### Claim

Because the song's framework is standard and taken for granted, listeners react more strongly to parts than to the whole.

> The primary effect of this relation between the framework and the detail is that the listener becomes prone to evince stronger reactions to the part than to the whole. (OPM p. 18; L3)

> The whole is pre-given and pre-accepted, even before the actual experience of the music starts; (OPM p. 18; L3)

Related, about serious music on the radio:

> There exists today a tendency to listen to Beethoven's Fifth as if it were a set of quotations from Beethoven's Fifth. (RADIO ¶14; L16, "Related")

Strength: a tendency ("becomes prone to evince"). "The whole" in the p. 18 sentence is the song's formal framework, not the listener's judgement (ledger §4(a)). The ledger's own name for the RADIO tendency, *quotation listening*, does not occur in any quotation it gives, so it must not be put in quotation marks as Adorno's.

#### Counts

A comment that gives a timestamp or quotes a lyric with nothing added beyond emphasis, or that names one part of the song (intro, verse, chorus, bridge, drop, outro, the ending, a timestamped moment) and reacts to or describes only that part.

- `2:14 🔥🔥🔥`
- `"I still keep your jacket by the door" 😭` (an invented lyric)
- `The bridge is everything`
- `El final de la canción es lo mejor` (The end of the song is the best part)
- `후렴 부분 진짜 미쳤다` (The chorus part is really insane)

#### Does not count

- A timestamp pointing at the video, not the music: `1:47 that outfit though`. This differs from the yardstick (see below).
- A section named inside a claim about how parts relate: `It never goes back to the chorus after the bridge` (STRUCTURE, concept 16).
- An element praised with no part named: `Her voice!`
- A quoted lyric with an interpretation: `"I still keep your jacket" is about not letting go of someone who already left` (MUSIC 1L).
- Quoting another commenter: `"this song is mid" ok bro` (TALK).

#### Yardstick

MODE or MODE2 = QUOTE, or `form_talk` = SECTION.

Differences from the concept:
- QUOTE includes timestamps that point at the video (codebook example: `1:47 that outfit though` is OBJECT V, MODE QUOTE). Adorno's part and whole are musical. A stricter version, QUOTE with OBJECT = M, is reported beside it.
- Quoting a lyric singles out words, not a musical detail. It is kept because the codebook does not separate the two, and the lyric is the part of the song commenters most often single out.

#### Detection

regex composite: timestamps and section names are lexical in every language. Lyric quotations can only be retrieved by quotation marks or by matching against the lyrics, which are not in the corpus, so recall on lyric quotes will be lower and is reported separately.

#### What a count of these comments can and cannot show

It shows how often comments single out one moment of a song. It cannot show that the commenter reacted to it more strongly than to the whole, or, as the ledger notes under L3, that the whole went unheard. Timestamping is also a platform habit.

### 9. Asserting that this artist is different

#### Claim

Pseudo-individualization gives standardised products a "halo of free choice", and listeners keep up the illusion that they choose freely. The concept is the listener's side of this: saying that this song or artist is different in kind from the rest.

> By pseudo-individualization we mean endowing cultural mass production with the halo of free choice or open market on the basis of standardization itself. (OPM p. 25; L9)

> Pseudo-individualization, for its part, keeps them in line by making them forget that what they listen to is already listened to for them, or "pre-digested." (OPM p. 25; L9)

> The consumer is unwilling to recognize that he is totally dependent, and he likes to preserve the illusion of private initiative and free choice. (RADIO ¶19; L17)

Strength: definitional and unhedged, but he grants some reality to the differences: "Therefore the illusion and, to a certain extent, even the reality of individual achievement must be maintained." (OPM p. 24; L9). Pseudo-individualization is a property of the product and its promotion. A listener's assertion is a place where the halo shows up in speech, not the thing itself.

#### Counts

A comment that claims, as a merit, that this song or artist stands apart from a field (other music, current music, other artists), or is the real or authentic thing where others are not.

- `Finally real music, not the garbage they play on the radio`
- `Nobody sounds like her, she's one of the few true artists left`
- `Ya no se hace música así` (Music isn't made like this anymore)
- `요즘 노래들은 다 똑같은데 이 노래는 달라` (Songs these days all sound the same, but this one is different)
- `A breath of fresh air in today's music`

#### Does not count

- Stock praise with no field to contrast with: `Timeless`, `So underrated`. Two of the five phrases behind the old FORMAL_RESISTANCE label, `underrated` and `timeless`, belong here as non-instances.
- Praise of a person with no field: `She's a true artist` (and "true art" matched inside "true artist" is a word-boundary error).
- A ranking above one rival: `Better than another singer's new single`.
- The artist compared with herself: `Nothing like her last album`.
- A neutral statement of difference: `Not the same genre as that other song`.
- A negated difference: `Honestly it's not that different from everything else` (if negative, concept 12).

#### Yardstick

`distinct` = true.

Difference from the concept: L9 also describes taste as a forced choice between labels ("it is imperative to favor sweet or swing", OPM p. 26), which artist-against-artist ranking would show. The supplement excludes rankings against one rival, so that part of L9 is not counted.

#### Detection

regex composite: claims of difference follow a few frames ("not like", "anymore", "nowadays", "finally", "unlike", "ya no", "hoy en día", "요즘") that must be joined to this song as the thing set apart, with no negation.

#### What a count of these comments can and cannot show

It shows how often commenters say this song or artist differs in kind from the rest. It cannot show that the difference is only apparent. By his own account that is a question for musical analysis, not for listener testimony (ledger §3 item 10, RADIO ¶20). Nor can it show that the claim works as a halo.

### 10. Turning on critics

#### Claim

Listeners guard their taste against the suggestion that it is manipulated, and they turn their anger on whoever says so instead of on the industry. Their fury may be aimed first at the critics of their idols.

> They shield their preferences from any imputation that they are manipulated. Nothing is more unpleasant than the confession of dependence. (OPM p. 44; L12 (d))

> Hence, they turn their hatred rather on those who point to their dependence than on those who tie their bonds. (OPM p. 44; L12 (d))

> No one who has ever attended a jitterbug jamboree or discussed with jitterbugs current issues of popular music can overlook the affinity of their enthusiasm to fury, which may first be directed against the critics of their idols but which may tilt over against the idols themselves. (OPM p. 45; L12 (f))

How dissent is treated:

> Resistance is regarded as the mark of bad citizenship, as inability to have fun, as highbrow insincerity, for what normal person can set himself against such normal music? (OPM p. 44; L13)

Strength: (d) is a general statement. (f) marks a possibility ("may first be directed", "may tilt over"), and the jitterbug passages are hedged ("It may be assumed that", OPM pp. 45–46).

#### Counts

A comment that insults, mocks or polices people who criticise this song or artist, or who say its fans are manipulated, instead of answering the criticism.

- (reply to `Generic song, all sounds the same`) `Nobody asked, go listen to something else then`
- `Everyone calling this mid is just jealous`
- (reply to a negative comment) `Si no te gusta, ¿qué haces aquí?` (If you don't like it, what are you doing here?)
- (reply to `This is only big because the label pushed it`) `Let people enjoy things, killjoy`

#### Does not count

- Disagreeing and answering the claim: (reply to a copy accusation) `A similar beat doesn't make it a copy, the melody is completely different` (COUNTER).
- Critics attacking fans: `Stans will defend anything`. This differs from the yardstick for top-level comments (see below).
- Mocking people outside the audience: `The label executives are clowns`.
- Attacking the artist: `She can't sing` (NEG stance toward the song).

#### Yardstick

Replies: RELATION in DISMISS, BOTH and PARENT_STANCE in NEG, MIXED. Top-level comments: `attacks_person` = true.

Differences from the concept:
- `attacks_person` does not record whom the attack targets. For top-level comments it includes critics attacking fans and fans attacking one another. A narrower version, `attacks_person` = true and STANCE in POS, NONE, is reported beside it.
- L12 (d) names a narrower target than any critic: "those who point to their dependence", meaning critics who say the taste is manufactured. The closest codes are a parent whose FORM is COPY or INDUSTRY. The critic-thread census in `docs/detector_rules.md` runs the test once for all critical parents and once for those. L12 (f), "the critics of their idols", supports the wider version.

#### Detection

thread structure: the main test is the census of critic threads with matched control parents in `docs/detector_rules.md`. Whether a reply turns on a critic depends on the parent, which a pattern on the reply cannot see.

#### What a count of these comments can and cannot show

It shows how often replies under critical comments attack the critic instead of answering, and, against the control threads, whether that happens more than under other comments. It cannot show that this is hatred turned away from "those who tie their bonds". It also cannot show whether hostility to critics in comment threads is particular to music, since there is no comparison corpus.

### 11. Ambivalence

#### Claim

Mass listening is not simple acceptance. It is ambivalent.

> Mass listening habits today are *ambivalent*. (OPM p. 42; L12 (a))

> What appears to be ready acceptance and unproblematic gratification is actually of a very complex nature, covered by a veil of flimsy rationalizations. (OPM p. 42; L12 (a))

> It is essential to ambivalence that the subject not simply react passively. Complete passivity demands unambiguous acceptance. However, neither the material itself nor observation of the listeners supports the assumption of such unilateral acceptance. (OPM p. 45; ledger §3 item 1)

Strength: a general statement. The ledger counts the p. 45 passage as one of the two places where the text commits to an observable expectation.

#### Counts

A comment that is both positive and negative toward this song or artist.

- `Overrated, but I can't stop playing it`
- `So formulaic and I love it anyway`
- `Odeio o quanto eu gosto dessa música` (I hate how much I like this song)
- `Catchy chorus, lazy verses`

#### Does not count

- Negative about other music, positive about this song: `Unlike the trash on the radio, this is art` (POS; concept 9).
- An opening clause about the speaker, then praise: `I'm not usually into this genre but this is fantastic` (POS).
- A change of mind that ends positive: `I used to hate it, now I adore it` (POS).
- A negated negative: `It doesn't feel forced at all` (POS).
- Two commenters disagreeing in a thread. Ambivalence is coded within one comment.
- Praise that might be sarcastic. Irony is not inferred: code what the comment asserts.

#### Yardstick

STANCE = MIXED.

Differences from the concept:
- His ambivalence is a structure of listening hidden under "a veil of flimsy rationalizations", which by his account can sit beneath plain enthusiasm. MIXED captures only ambivalence a comment states.
- The p. 45 claim that acceptance is not "unilateral" is served by negative comments too. Those are not part of this concept; they are covered by decision rule 4c.

#### Detection

retrieve then verify every hit: the coded sample has too few positives to score a detector. Contrast connectives ("but", "pero", "mas", "그래도", "anyway") joined to an evaluative word retrieve broadly.

#### What a count of these comments can and cannot show

It shows how often a comment states both liking and disliking, and so whether acceptance in this text is uniformly unambiguous, which p. 45 says it is not. It cannot show ambivalence as a psychological structure in commenters whose words are purely positive.

---

## Part 2: commenters voicing his critique or analysing the music

### 12. Voicing standardization

#### Claim

Popular music is standardised. That is Adorno's claim about the music, and comments cannot test it. The claim this concept bears on is that the standardisation is not completely hidden, so listeners can perceive it.

> Its commodity-character, its domineering standardization, is not so hidden as to be imperceptible altogether. It calls for psychological action on the part of the listener. Passivity alone is not enough. (OPM p. 45; L13)

> Every detail is substitutable; it serves its function only as a cog in a machine. (OPM p. 19; L3)

> *Structural standardization aims at standard reactions.* (OPM p. 21; ledger §4(c))

Strength: "not so hidden as to be imperceptible altogether" is a weak claim, meaning perceptible to some degree. He also says the veil is "almost insuperably difficult to break through" (T6):

> It is the paradox of the situation that it is almost insuperably difficult to break through this thin veil. (OPM p. 47; T6)

#### Counts

A negative or mixed comment whose ground is sameness: the song or current music is generic, formulaic, a copy, or all sounds the same.

- `Generic. Could be any song on the radio`
- `Same four chords and the same drop as every other pop song` (also concept 16)
- `Todas las canciones de ahora suenan igual` (All songs these days sound the same). A blanket claim about current music, posted under the video, is NEG toward this song unless it exempts it.
- `Unoriginal, familiar, and I love it` (MIXED)

#### Does not count

- A negated sameness word: `It's not the typical cookie-cutter pop`, `A similar beat doesn't make it boring`.
- A sameness word aimed at a person or a comment: `You all lack originality`, `What a generic comment`.
- Repetition inside the song, praised: `The repetition in the chorus is so addictive` (POS).
- Look-alike words: `stop, this is mid-2000s style` ("mid" as a date), `The song basically is about leaving` ("basic" inside "basically").
- Neutral resemblance: `Reminds me of an 80s song` (concept 3).
- Bare dislike: `Trash` (FORM BARE).
- Sameness of other music, used to praise this song: `Everything on the radio sounds the same, this is different` (POS; concept 9).

#### Yardstick

STANCE in NEG, MIXED and FORM = COPY.

Differences from the concept:
- FORM records only the first ground given. A comment that opens with another complaint and then says "generic" is missed.
- FORM = COPY includes accusations that one song copies another (`Rip-off of another song`). That is a plagiarism claim about one song, not the sameness of a type of music that his standardization means.
- Positive comments that voice the sameness of other music in order to praise this song are excluded, although they voice the perception (they are concept 9).

#### Detection

retrieve then verify every hit: too few positives fall outside the development items to score a detector. The sameness vocabulary is easy to retrieve but needs the negation and target checks above.

#### What a count of these comments can and cannot show

It shows how often commenters say the song or current music sounds the same, which is all p. 45 claims: that the standardisation is not imperceptible. It cannot show whether the music is standardised (a question for musical analysis, ledger §3 item 10), and on his account (T6) voicing the perception need not change anything.

### 13. Voicing pseudo-individualization

#### Claim

The differences between standardised songs and stars are a surface that hides the standardisation.

> The necessary correlate of musical standardization is *pseudo-individualization*. (OPM p. 25; ledger §4(b))

> Concentration and control in our culture hide themselves in their very manifestation. Unhidden they would provoke resistance. (OPM p. 24; L9)

> Thus standardization in radio produces its veil of pseudo-individualism. (RADIO ¶19; L17)

The definition is quoted under concept 9 (OPM p. 25; L9).

Strength: definitional and unhedged. The p. 24 sentence is a counterfactual: if the control were visible, it would provoke resistance.

#### Counts

A comment that says an artist's distinctiveness, persona or individuality is manufactured, superficial or only apparent, or that supposedly different artists or songs are one product under different surfaces. The target may be this artist or artists in general.

- `New singer, new hair colour, same song as last year`
- `Her whole "rebel" image was built by a marketing team`
- `Todos fingem ser únicos e soam exatamente iguais` (They all pretend to be unique and sound exactly the same)
- `They change the outfits and the video, the song underneath never changes`

#### Does not count

- Promotion only: `Industry plant` (concept 14).
- Sameness of sound with no claim about a false difference: `Generic` (concept 12).
- A personal insult: `She's fake`.
- A copying claim: `Carbon copy of another song`. The old PSEUDO_INDIVIDUALIZATION label's only match was of this kind.

#### Yardstick

`voices_pseudo` = true.

Difference from the concept: none.

#### Detection

retrieve then verify every hit: the supplement expects it to be rare, and the old label's 26 patterns produced one match.

#### What a count of these comments can and cannot show

It shows whether, and how often, commenters state the pseudo-individualization claim themselves. It cannot show that they are right. On his account, saying it need not break the veil (T6).

### 14. Voicing the commodity or promotion critique

#### Claim

Popular music's commodity character is perceptible, and plugging (relentless promotion) closes off escape from sameness. What gets plugged follows the publishers' interests, not listeners' response.

> Plugging aims to break down the resistance to the musically ever-equal or identical by, as it were, closing the avenues of escape from the ever-equal. (OPM p. 27; L11)

> Music has become a means instead of an end, a fetish. (RADIO ¶7; L16)

> We know, however, from another section of our study, that the 'plugging' of songs does not follow the response they elicit (RADIO ¶18; L11, fragment)

The p. 45 sentence quoted under concept 12, "Its commodity-character, its domineering standardization, is not so hidden as to be imperceptible altogether" (OPM p. 45; L13), is the claim of perceptibility.

Strength: unhedged. The ledger notes that for him the fan press is part of plugging without any corruption being needed (L10, "Related", p. 31). Ordinary promotion is the mechanism, and fraud is beside the point.

#### Counts

A comment that objects to the machinery of success (labels, marketing, promotion, payola, bought or botted numbers, algorithms, playlists, radio rotation, being "pushed" or "everywhere", industry plants, cash grabs, manufactured stars) as applied to this song or artist, or as a feature of the industry.

- `Only famous because the label shoved it down our throats`
- `Made for TikTok, nothing else`
- `Everything is made for the algorithm now`
- `Las disqueras deciden lo que escuchamos` (The labels decide what we listen to)

#### Does not count

- Counting views or calling for streams: `500M views!` (concept 7).
- A complaint that the artist gets too little promotion: `The label is sabotaging her` (NEUTRAL).
- Neutral business talk: `Who owns the rights to this?` (NEUTRAL).
- Look-alike words: `She's a music bot, hit after hit` (praise), `who would want to be fake like her` ("like", not "likes").
- A denial that the song is commercial: `It doesn't sound radio friendly, it won't chart`.
- A critique aimed at another artist: `Unlike another singer, she never needed payola` (CRITIQUE_OTHER, reported separately).

#### Yardstick

`industry_talk` in CRITIQUE_THIS, CRITIQUE_GENERAL. CRITIQUE_OTHER is reported separately.

Difference from the concept: CRITIQUE_THIS includes accusations of fraud (`Bought views, obviously`). These assume that unbought popularity would be genuine, which is close to the opposite of his view that plugging works without fraud. Fraud accusations are reported as a separate subset, identified by their vocabulary (bought, bots, fake streams, payola).

#### Detection

retrieve then verify every hit: the old label had 14 matches, 3 of them correct, and the coded sample has too few positives to score a detector.

#### What a count of these comments can and cannot show

It shows how often commenters object to the promotion behind a song or behind music in general. It cannot show whether a song's success was in fact plugged. On his account (T5, T6) voicing the critique does not by itself amount to resistance.

### 15. Analysing the music

#### Claim

This concept is the counterpart of Adorno's claim that most listeners do not take music as a language with its own logic and do not follow its course.

> One may go so far as to suggest that most listeners of popular music do not understand music as a language in itself. (OPM p. 39; L5)

> Not only does it not require his effort to follow its concrete stream; it actually gives him models under which anything concrete still remaining may be subsumed. (OPM p. 22; L1)

Strength: "most", with the hedge "One may go so far as to suggest".

#### Counts

A comment that says something specific about how an element of the song sounds or is built, which another listener could check by listening (MUSIC 2), or that relates parts to the whole or follows the song through time (MUSIC 3). Stance does not matter.

- `The bass drops out before the last chorus, so when it comes back it hits twice as hard` (MUSIC 3)
- `She switches to head voice on every "you" in the hook` (MUSIC 2)
- `O baixo fica na mesma nota o tempo todo e só a bateria muda` (The bass stays on the same note the whole time and only the drums change) (MUSIC 2)
- `The verses are half-time and the chorus doubles it, which is why it feels like it takes off` (MUSIC 3)

#### Does not count

- Words of quality or complexity with nothing said about the sound: `Underrated masterpiece`, `So complex`, `Refreshing`, `Real music`. 138 of the 166 old FORMAL_RESISTANCE matches rested only on phrases like these.
- Naming an element and evaluating it: `The production is insane` (MUSIC 1).
- Saying what the lyrics mean: `It's about wishing you'd kept more memories of people you lost` (MUSIC 1L).
- A resemblance that does not say what is shared: `Sounds like an 80s song` (MUSIC 1).
- A sameness word alone: `Formulaic` (MUSIC 0 or 1).

#### Yardstick

MUSIC in 2, 3.

Difference from the concept: understanding music "as a language in itself" is a capacity of listeners. MUSIC 2 and 3 record a written description. The yardstick matches the concept as stated here, a kind of comment, not the claim.

#### Detection

retrieve then verify every hit: the coded sample has very few positives, and specific musical description has no fixed vocabulary, so broad retrieval (technical terms, timestamps with verbs of change, instrument names) is followed by coding every hit.

#### What a count of these comments can and cannot show

It shows how often commenters write checkable descriptions of the music, and so sets a ceiling on analysis in this corpus. It cannot show what listeners understand. A low count fits inattentive listening and fits attentive listeners who do not write analysis under music videos (`reports/findings.md`, limit 1).

### 16. Talking about harmony or form

#### Claim

Listeners talk about melody and rhythm, sometimes about instrumentation, and rarely or never about harmony and form.

> Listeners to popular music speak mainly about melody and rhythm, sometimes about instrumentation, rarely or never about harmony and form. (OPM p. 28 n. 1; L14)

> Technical analysis must add certain reservations to any acceptance of listener reactions at their face value in the case of the concept of melody. (OPM p. 28 n. 1; L14)

Attribution: the ledger puts the footnote under L14 and repeats it as §3 item 3. Confirmed.

Strength: stated outright ("rarely or never"), and about what listeners say, not how they hear. The ledger counts it as one of the two places where the text commits to an observable expectation.

#### Counts

A comment that says how the parts of the song are arranged or relate (order, return, proportion, what one part sets up for another, a change between parts and what it does), or says something about chords, key, key change or harmonic movement.

- `It never goes back to the chorus after the bridge, it just ends`
- `That key change before the last chorus`
- `A ponte vai para o tom menor e o último refrão volta para o maior` (The bridge goes into the minor key and the last chorus comes back in major)
- `브릿지에서 코드 진행이 단조로 바뀌는 게 좋아` (I like how the chord progression turns minor in the bridge)
- `Same four chords as every pop song` (also concept 12)

#### Does not count

- A section named and reacted to: `The intro goes really hard`, `That outro though` (SECTION, concept 8). The earlier measurement failed on exactly this: 21 of the 22 comments behind it named a section and nothing more (`reports/findings.md`, "Caution on rule 6").
- Vocal harmonies, meaning voices singing together: `Love the harmonies in the chorus`.
- A change noticed only at a moment: `That beat switch!!` (SECTION).
- "Structure" as a word of praise with nothing about how parts are arranged: `Perfectly structured song`.

#### Yardstick

`form_talk` in STRUCTURE, HARMONY. The ELEMENTS codes FORM and HARMONY are not used for this concept (see concept 17).

Difference from the concept: none intended. A remark on the song's length with no part named (`Too short`) is `form_talk` = NONE under the coding guide, so STRUCTURE is limited to comments that name a part and say how parts are arranged.

#### Detection

retrieve then verify every hit: harmony was mentioned in one comment of the sample, and section words retrieve far more non-instances than instances.

#### What a count of these comments can and cannot show

It shows what share of comments that discuss the music concern harmony or form. That is a direct check of what he says listeners speak about, but for commenters, not listeners. It cannot show whether anyone hears form.

### 17. Which musical elements get named

#### Claim

The same footnote, read as a ranking of what listeners mention: melody and rhythm mainly, instrumentation sometimes, harmony and form rarely or never. He also leaves open what laymen mean by melody.

> It would be valuable to study exactly what laymen call a melody. (OPM p. 28 n. 1; ledger §3 item 3)

#### Counts

Any mention of an element of this song: voice or delivery, melody or tune, rhythm or beat, instruments or production, harmony, sections, lyrics.

- `Her vocals on the second verse` (VOICE)
- `That beat is crazy` (RHYTHM)
- `La letra es poesía pura` (The lyrics are pure poetry) (LYRICS)
- `The synths in this are so warm` (INSTR)

#### Does not count

- "Music" or "sound" alone: `Good music`.
- Elements of another song or of the video: `Her old songs had better beats`, `The dancers' outfits`.
- Element words used in another sense: `I have no voice left from screaming at the concert`, `This video beat my expectations`.

#### Yardstick

The ELEMENTS codes (VOICE, MELODY, RHYTHM, INSTR, HARMONY, FORM, LYRICS), one yes/no per element.

Differences from the concept:
- ELEMENTS FORM includes a section named as a place when nothing else can be said about it (codebook, ELEMENTS note). That is how the earlier harmony-and-form measurement failed. For his "form", use concept 16.
- ELEMENTS HARMONY includes "stacked voices", meaning vocal harmonies. For his "harmony", use concept 16.
- ELEMENTS is filled only when MUSIC is 1 or higher, so an element named with nothing said about it (MUSIC 0) is not recorded.
- VOICE and LYRICS are not in his list. They are reported descriptively.

#### Detection

regex: element names are a closed vocabulary in each language, so each element can be scored as its own pattern.

#### What a count of these comments can and cannot show

It shows the relative frequency with which commenters name each element, which can be set beside "mainly about melody and rhythm". It cannot show what listeners attend to while listening, or, without reading the comments, what commenters mean by the words they use.

---

## Not operationalised

These claims concern how people listen, what they feel or what effects music has. No comment can show them. Each is reported as not tested.

- **Inattention and distraction (L4; T8).** How attentively people listen is not recorded in what they write later, and writing a comment is itself an act of attention, so commenters are selected for it.
- **The wish to obey (L6).** "their desire to obey" is a motive behind bodily response. Concept 5 counts the reported response only.
- **Catharsis that reconciles (L8; T9).** That the release reconciles listeners to their social dependence (OPM p. 42) is a claim about consequences, and a comment shows at most the release.
- **Forced and over-forced enthusiasm (L12 (e); T7).** Whether enthusiasm required "wilful resolution", or whether the ego "must over-force it", is a fact about the will behind the words, not about the words.
- **Humour that neutralises (L12 (g); T3).** A comment can be ironic, but whether its humour "neutralized" anything is an effect, and the ledger notes that the text gives no rule for telling irony that breaks the spell from irony that seals it.
- **Corniness and revenge after plugging (L12 (b); T4).** These describe a cycle in which a hit is mocked once its promotion stops. The corpus is one snapshot of current hits, so no song is seen after its plugging ends.
- **Latent resistance and spite (L12 (c); L13; T2).** Resistance "driven into deeper and deeper strata of the psychological structure" is by definition not stated.
- **Recognition as identification with the powers that be (L2).** That listeners enjoy recognition "because they thus become identified with the powers that be" is a claim about why they enjoy it.
- **Psychical adjustment (L5).** That the music's logic is "inaccessible" to listeners, and that its meaning is "above all a means" of adjustment, are claims about capacity and function. Concepts 6 and 15 count kinds of comment only.
- **Plugging's effect on resistance and recognition (L11; ledger §3 items 5 and 6).** Whether repetition breaks down resistance, and whether recognition "works only on plugged material", are questions about exposure and the industry, which comments do not record.
- **Commodity listening (L16).** Listening that aims to "dispense as far as possible with any effort" is a way of listening, not a kind of comment.
- **Absence of real choice (L17).** Whether the listener "virtually has no choice" is a fact about production and supply. Concept 9 counts only the assertion of difference.
- **Ideological effect (L18).** That radio music "serves to keep listeners from criticizing social realities" is an effect measured against an unobserved alternative.
- **Unconscious resentment of glamour (T11).** It is placed in the unconscious by the text itself.
- **Whether fan vocabulary flatters (L10).** Insider vocabulary can be counted, but whether its use is flattery or knowledge cannot be read off its presence (L10, "Comment text?").
- **The fictitiousness of frenzy (ledger §3 item 2).** His proposed test compares dancers' gestures with the music on film, which is behaviour, not text.

## Retired labels

The first version of the study used six regex labels (`nlp_pipeline/labels.yaml`). None is kept.

**AFFECTIVE_PREPACKAGING** ("emotion in the music is engineered, prefabricated, or manipulative") and **FORMAL_RESISTANCE** ("genuine complexity, structural tension, anti-formula elements, or resistance to easy consumption") are the project's own coinages. Neither term, nor "prepackaged" or "formal resistance", occurs anywhere in the ledger.

- The nearest passages to AFFECTIVE_PREPACKAGING are about listening done for the listener ("already listened to for them", OPM p. 25; L9) and about standard reactions (OPM p. 21; ledger §4(c)). Neither says that emotion is engineered. Its 3 matches were all wrong, one of them an inversion (`doesn't feel forced`).
- FORMAL_RESISTANCE turns the essay's term around. In "On Popular Music", resistance is the listener's resistance to the music, which pressure pushes down and which survives as spite (L13, T2). It is never a property of a song that resists consumption. The label's 166 matches included none that said anything specific about the music, and 138 rested on five praise phrases.
- What these labels were reaching for is now covered as follows. Specific talk about the music is concept 15, talk about form and harmony is concept 16, and claims that a song is fresh, real or unlike the rest are concept 9. Under concept 9 they count as listener behaviour Adorno describes, not as counter-evidence.

**REGRESSIVE_LISTENING** ("passive, background, low-attention, or non-critical consumption patterns"). The phrase does not occur in the ledger. The idea appears there once, as a sentence listed as related under L16:

> Under the aegis of radio there has set in a retrogression of listening. (RADIO ¶13; L16, "Related")

It is a historical claim about how people listen under radio, alongside "commodity listening" (RADIO ¶7; L16) and the tendency to listen to a symphony "as if it were a set of quotations" (RADIO ¶14). The phrase "regressive listening" is associated with Adorno's 1938 essay on the fetish-character of music, which is not one of this study's two sources. A retrogression of listening is a way of listening, so no comment is an instance of it. A commenter who calls a song `elevator music` or `brain rot` is judging the music or other people, not listening regressively, and a commenter listening regressively would not say so. The old label's 7 matches included 4 that were off-target (a video game's background music, an insult). The underlying claim is listed under "Not operationalised" (L16).

**STANDARDIZATION, PSEUDO_INDIVIDUALIZATION and COMMODIFICATION_MARKET_LOGIC** are replaced by concepts 12, 13 and 14, which are defined above and tied to codes. The old labels were right 64%, 100% (one match) and 21% of the time. Their vocabulary was mostly dead (119 of 178 patterns never matched), and together with the two retired critique labels they found about 5% of the corpus's negative or mixed comments about the song or artist. The new names describe what a commenter does, "voicing" the critique, because standardization, pseudo-individualization and commodity character are Adorno's claims about the music and its production. A comment can state them. It cannot be an instance of them.

## How Part 2 relates to Adorno

Part 2 counts comments in which listeners say, in their own words, part of what Adorno says about popular music, or describe the music closely. It does not test him by counter-example, because his essay already places such comments inside the system it describes. He says standardisation is perceptible ("not so hidden as to be imperceptible altogether", p. 45) and also that it is "almost insuperably difficult to break through this thin veil" (p. 47). The ledger reads this as an expectation of comments like `this is so formulaic but I love it` and an expectation that such awareness changes nothing (T6). He says resistance is destroyed as a conscious stance but survives below it as spite (T2), and that the visible outlet of that spite is hatred of critics, not of the industry (T5). He reads rejection of music as revenge in a fashion cycle with no musical criterion (T4). He counts ambivalence and "scornful humor toward its idols" among the forms acceptance takes, and says self-mocking humour neutralises resistance (T3). He holds open that the will to resist "may be strong enough" to throw off these influences "under certain circumstances", without saying it is happening (T7). He also says first-hand reports from listeners call for "scepticism" (T10). Given all this, a count of commenters voicing standardisation, pseudo-individualization or the commodity critique is a count of kinds of utterance his account already expects. Only two counts bear on statements he could have got wrong. Concept 16 checks his statement that listeners speak "rarely or never" about harmony and form (ledger §3 item 3). Concepts 11 and 12, together with negative comments, bear on his denial of "unilateral acceptance" (§3 item 1). The fan-mail observations (concepts 1 and 2, §3 item 8) carry less weight, because they transfer one 1945 observation onto a different kind of text. Every other result in Part 2 is description.
