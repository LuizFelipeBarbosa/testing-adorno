---
title: "Adorno and the Comment Section"
date: "2026-02-25"
summary: "I defined Adorno's claims about popular-music listeners from his own sentences and looked for them in 84,816 YouTube comments under 15 hits of 2025. The comment sections look much like the listeners he described, and a small minority says what he said about the music. His account expects both, so the resemblance proves less than it seems."
author: "Luiz Felipe Barbosa"
---

*Status.* Every figure below comes from comments coded by a language model. My own checks are now in: a blind coding of 150 comments, which every verdict passed; a hand confirmation of the 823 comments counted as verified examples of the rare kinds, of which I confirmed 707; and a blind check of 132 comments that tests the roll-call detector described below. The quotations from Adorno's 1945 radio essay have still to be compared with the print text. The shorter published article carries the confirmed counts.[^1]

In 1941 Theodor Adorno described how people listen to hit songs. I wanted to know how much of that shows up in what people write under hits today, so I took 84,816 comments posted under the YouTube videos of 15 hit songs of 2025, defined each of his claims about listeners from his own sentences, and counted.

The comment sections look a lot like his account. About half of top-level comments praise the song without naming anything in the music, more than a quarter of all comments are roll-calls and fan talk, and about one top-level comment in two hundred says something specific about how the music sounds. A small minority also says what Adorno said: that the song is samey, that the star's image is manufactured, that marketing made the hit. Replies to critics attack the person far more often than replies to other comments, although the test I set in advance did not reach a verdict. My own hypothesis, that conversations turn critical where single comments do not, found argument but no new critique; where critique does appear, a second commenter adds to it in a minority of exchanges. None of this shows that Adorno was right: his account has room for almost any pattern of comments.

## What Adorno claims, and what he does not

My sources are "On Popular Music", written with George Simpson (1941), and "A Social Critique of Radio Music" (1945). The argument starts with the music. Hits are assembled from interchangeable parts, which he calls standardization: "Every detail is substitutable; it serves its function only as a cog in a machine." (p. 19) Songs are then made to look different from one another, which he calls pseudo-individualization: "By pseudo-individualization we mean endowing cultural mass production with the halo of free choice or open market on the basis of standardization itself." (p. 25) Relentless promotion, which he calls plugging, closes the way out: "Plugging aims to break down the resistance to the musically ever-equal or identical by, as it were, closing the avenues of escape from the ever-equal." (p. 27)

From the music he derives claims about listeners. These are the ones I looked for:

- **Recognition.** "Mass listening habits today gravitate about recognition." (p. 32)
- **The part over the whole.** The listener "becomes prone to evince stronger reactions to the part than to the whole" (p. 18).
- **Belonging.** Recognising a hit, "he feels safety in numbers and follows the crowd of all those who have heard the song before and who are supposed to have made its reputation." (p. 35) More broadly: "Music today is largely a social cement." (p. 39)
- **Music not heard as a language.** "One may go so far as to suggest that most listeners of popular music do not understand music as a language in itself" (p. 39).
- **Emotional release.** "They consume music in order to be allowed to weep." (p. 42)
- **Ambivalence.** "Mass listening habits today are *ambivalent*." (p. 42)
- **Turning on critics.** "Hence, they turn their hatred rather on those who point to their dependence than on those who tie their bonds." (p. 44)
- **What listeners talk about.** "Listeners to popular music speak mainly about melody and rhythm, sometimes about instrumentation, rarely or never about harmony and form." (p. 28 n. 1)
- **Standardized enthusiasm.** Of the fan mail sent to a radio programme, he wrote in 1945: "It is what might be called standardized enthusiasm." "No musical item was mentioned, no specific reference to any particular feature was made", and "no criticism was offered, although the programs were amateurish and planless."

He does not claim that critical listeners are impossible. "This of course does not imply absolute elimination of resistance. But it is driven into deeper and deeper strata of the psychological structure." (p. 44) Listeners can see what they are sold: "Its commodity-character, its domineering standardization, is not so hidden as to be imperceptible altogether." (p. 45) Seeing it changes little: "It is the paradox of the situation that it is almost insuperably difficult to break through this thin veil." (p. 47) Even mockery is absorbed:

> His bad taste, his fury, his hidden resistance, his insincerity, his latent contempt for himself, everything is cloaked by "humor" and therewith neutralized. (p. 46)

So a comment calling a hit formulaic is not counter-evidence. His account expects people who see through the music and keep listening. I count such comments to describe how often his critique is voiced, not to refute him.

## How I read the comments

The corpus is every comment I stored from 20 videos of the 15 songs, collected once and sorted by popularity.

First, I wrote seventeen definitions, one for each kind of comment, each tied to a sentence from Adorno and each saying what counts and what does not. A sample of 1,999 comments, drawn at random within groups, was coded against them by two independent passes of a language model, with a third pass where they disagreed, and weighted back to the whole corpus. Each share has a 95% interval: the range in which the share for the whole corpus probably lies, given that only a sample was coded. When two figures come before the bracket, as in 4.8–5.3% (3.4–7.3%), the first counts comments the coders could not agree on as out and the second counts them as in.

Second, regex patterns for each kind were written in English, Spanish, Portuguese and Korean on one half of the sample and scored once on the other half, which their writers never saw. Scores on these held-out comments show how a pattern does on new text. Precision is the share of flagged comments that really are instances; recall is the share of real instances a pattern finds.

Third, the rare kinds were counted by search and verify. Broad searches pulled 2,779 candidate comments from the whole corpus, and a comment counts only if two model passes both accepted it. These counts are floors: the searches miss an unknown number.

Almost every figure below comes from the first and third steps, so it rests on a model reading comments against a written definition. The patterns of the second step ended up counting one kind only, roll-calls. The appendix lists all seventeen definitions: what counts, what does not, and how each was counted.

By top-level comments I mean comments posted directly under a video, not replies, that contain at least one letter.

## What the comment sections are made of

Most of what people write is the listener behaviour Adorno describes, above all praise without content and belonging.

About half of top-level comments, 49.2% (45.2–53.2%), are positive about the song and name nothing in the music: no voice, beat, instrument, section or lyric. Among positive top-level comments, 88.6% name nothing musical. Before any comment was coded I had set 80% as the bar for calling this consistent with the fan mail Adorno read, and the whole interval (85.3–91.1%) clears it.

Belonging is the main activity of replies. Counting replies, more than a quarter of all comments are roll-calls, greetings and fan-group talk: 27.6–27.7% (25.0–30.7%). A typical prompt is "Someone listening LIKE NOW????", and the answers are short and often identical.

| Kind of comment | Share of top-level comments |
|---|---|
| Enthusiasm that names nothing musical | 49.2% (45.2–53.2%) |
| Belonging and roll-calls | 13.7–14.1% (11.1–17.1%) |
| Reacting to one part: a timestamp, a quoted lyric, a named section | 8.2–8.5% (6.4–10.9%) |
| Emotional release: crying, chills, memories, comfort | 7.4–7.8% (5.7–10.0%) |
| Recognition: the song sounds like something else | 4.8–5.3% (3.4–7.3%) |
| Fans doing the promotion: calls to stream, view counts as targets | 4.7% (3.2–6.7%) |
| Ambivalence: both for and against the song | 1.4% (0.8–2.5%) |
| Asserting that this artist is different from the rest | 1.3% (0.8–2.4%) |
| Bodily response: dancing, working out, driving | 0.69–0.72% (0.29–1.66%) |

Some definitions differ from his concepts. Emotional release includes joy, while for Adorno its content "can only be frustration", and recognition counts only comments saying the song resembles something else. The counts describe what commenters wrote, not why.

When top-level comments name part of the music, it is usually the voice (2.8%) or the lyrics (2.7%), then rhythm (1.0%). Melody is almost never named (0.12%), and harmony in one sampled comment.

Saying anything specific that another listener could check by ear is about one top-level comment in two hundred: 0.52% (0.22–1.33%). This was my pre-set measure for his claim that most listeners do not hear music as a language. Its upper bound lies below the 5% bar I had set, so the verdict is "consistent".

## Commenters who voice his critique

A small minority says what Adorno said about the music, and a few analyse it closely. The counts below are floors from search and verify, beside the range the sample implies for the whole corpus.

| Kind of comment | Verified, at least | Range implied by the sample (comments) |
|---|---|---|
| Voicing standardization: the song or current music is samey or copied | 261 | 175–788 |
| Voicing pseudo-individualization: an artist's distinctiveness is manufactured | 9 | 41–486 |
| Voicing the commodity critique: objecting to labels, marketing, promotion | 72 | 132–746 |
| Analysing the music: something specific and checkable about the sound | 93 | 113–589 |
| Talking about harmony or form | 33 | 42–487 |

Standardization is the critique voiced most. Some put it as a general law: "Every song literally sounds the same." Many verified comments, though, accuse a song of copying one particular other song, which is a plagiarism charge more than his point about a type of music. Others see the formula and enjoy it anyway: "Derivative, not quite original, familiar, comforting, but oh, so good." That is close to the paradox of the thin veil.

Most criticism gives no reason at all. Of the 160 critical top-level comments in the census below, both model passes coded 89 as bare dislike.

Pseudo-individualization is almost never voiced, and its definition was the one the two model passes agreed on least. The clearest case answers a comment praising a singer's original videos: "Her creative input on this music video was minimal to none. Her record label is crafting an image for her."

The commodity critique is rare too: "Solo un producto de marketing, de musica y cantante nada de nada" [Just a marketing product; as music and as a singer, nothing at all]. Some of these comments accuse an artist of buying views. That assumes popularity earned without fraud would be genuine, close to the opposite of Adorno's view, and the counts do not separate it out.

Analysing the music looks like this: "it's that midtempo beat at 100bpm. It's in the pocket, a different groove from the trap sound of 140+ BPM". Or, under a Bad Bunny song: "Es el ritmo típico de Puerto Rico conocido por la Bomba o la plena y se caracteriza por ese tambor" [It's the typical Puerto Rican rhythm known as bomba or plena, and it's marked by that drum].

Talk about harmony or form is the one count here that tests a statement Adorno could have got wrong. It is 0.06% (0.03–0.54%) of top-level comments, 3 of 933 sampled, with at least 33 verified in the corpus, such as "5 bars per phrases instead of typical 4 bar phrases" and "while being in Em, it's actually dorian Em." Rhythm is named in 1.0% (0.7–1.8%), and the upper bound for harmony or form lies below the lower bound for rhythm. So "rarely or never about harmony and form" fits these commenters. "Mainly about melody" does not: melody is almost never named, and voice and lyrics, which he does not list, are named most. This test is post hoc. My first measure counted any named section as talk about form and had to be set aside; I wrote this one after seeing why.

## What happens to critics

Replies to critics attack the person far more often than replies to other comments. The test I fixed in advance still returned "not informative". A typical attack, under a one-line dismissal of a Bad Bunny song: "Too much gaming gave you brainrot."

I had all 3,475 top-level comments that have stored replies coded. A comment counted as critical if two passes agreed it was negative or mixed about the song: 160 did. Each was matched with two top-level comments from the same song with a similar number of replies, and all 1,534 replies under these threads were coded. The rule called the result "consistent" only if two conditions held. Among replies that disagree with a critic, the share attacking the person must have its interval wholly above 50%. And personal attacks must be more common under critics than under the matched comments, with intervals that do not overlap. Here intervals describe variation between threads.

| | Two passes (pre-specified) | With a third pass (added later) |
|---|---|---|
| Replies disagreeing with a critic that attack the person | 55.5–73.5% (47.5–80.1%) | 66.8–68.2% (58.2–75.0%) |
| Personal attacks among replies under critics | 28.9–31.1% (20.6–47.9%) | 29.5% (20.9–46.9%) |
| Personal attacks among replies under matched comments | 4.9–6.4% (1.8–11.0%) | 5.5% (2.0–9.5%) |
| Verdict | Not informative | Consistent |

The second condition holds clearly. The first does not, because replies the two passes could not agree on stretch its interval below 50%.

After seeing that result, I added a third pass on the 386 disputed replies. With it, the first condition clears 50% and the verdict becomes "consistent". That verdict came later and is post hoc; the pre-specified answer stands as "not informative".

Adorno's target is narrower: "those who point to their dependence", critics who call a song samey or industry-made. Only 15 critical comments qualify, too few to test. Nor can a census show that the hostility is hatred turned away from "those who tie their bonds", or that it is particular to music.

## Conversations argue but do not build a critique

My hypothesis was that single comments are mostly not critical, but conversations become critical when read as dialogue. The result does not support it. What conversations add, when they add anything, is argument.

A conversation here is a thread with at least three replies, at least two people, and someone speaking twice; there are 939. I sampled 200, oversampling critical threads, and two passes read each to its first 25 replies. A thread counted as emergent if, read whole, it voices a critique, says something specific about the music, or argues both sides, where no single comment in it does. The rule, fixed before any thread was coded: a lower bound above 10% supports the hypothesis, an upper bound below 2% goes against it, and anything else is indeterminate.

Emergent threads of any kind are 3.4–4.5% (1.8–8.7%): "indeterminate". Leaving argument out, the verdict is also "indeterminate". None of the 200 sampled threads produced a critique that no single comment had already made. The interval method still gives an upper bound of 2.43% for zero in 200, above the 2% bar, which shows how hard "against" was to reach with a sample this size. What does emerge is a case and a counter-case exchanged. Most critical threads are critical only because one comment in them is, most conversations are someone answering a reply once, and their most common topic is the fans themselves, not the song.

So the strong form of my idea fails: in this sample, conversations debate but do not build a critique.

## When critique appears, is it built together?

Where critique of the music or the industry appears, a second commenter adds to it in a minority of cases. Most of it is one voice.

I added this second test after reading the first, so it is post hoc. The first test had two gaps. It counted three critiques, sameness, false difference and promotion, while Adorno's target is also the system the music is made in. And it counted only critique that no single comment contains, which leaves out a critique one commenter starts and others extend.

I searched the whole corpus for exchanges likely to hold critique: every thread containing a comment already verified as critical, plus threads matching a broad search for talk about the industry, music as a product, the treatment of artists and listeners' taste. That gave 359 exchanges in 288 threads, with long threads read in stretches around the comments that were found. Two passes coded each exchange for seven critiques: the earlier three, plus music as a commodity, control by a few companies, listeners' dependence, and the treatment of artists, which is not in Adorno's two texts. They also recorded whether a later speaker adds a ground, an example or a further critique. I call a critique built in dialogue when a second speaker supplies part of it. The rule, set before coding: more than half of critical exchanges built in dialogue supports the idea, and fewer than a fifth goes against it.

Critique of the system is present and rare. At least 211 exchanges voice some critique. At least 70 of them, in 64 threads, criticise the system: promotion (24), commodity (20), control (20), dependence (14) and the treatment of artists (6).

Again, no exchange voiced a critique that a single comment in it had not already stated. That held under either pass, including the exchanges found only by the word search.

A second speaker added to the critique in 46 to 55 exchanges. That is 20.6–31.4% of critical exchanges (15.3–37.6%): "indeterminate", and far from a majority. For critique of the system the share is 27.3–46.2% (16.9–56.8%), also "indeterminate". In at least 148 critical exchanges one speaker voices the critique alone. Those who reject it go after the critic in at least 45 exchanges and answer with reasons alone in at least 16.

Joint critique looks like this. Under a comment that begins "The originality in her videos is astounding.", one reply says "You you think she makes the videos by herself? Major Label decides everything.", others name earlier videos it resembles, and another adds the comment on her record label quoted above. Under a comment glad that a singer's mother was on set, one reply says "The industry was, is and will always be the ones running the show." and three more supply cases of other artists.

Two cautions. The search favours single comments: 191 of the critical exchanges were found through a comment already coded critical on its own. The 145 exchanges found only by the word search held few critical ones. And "built in dialogue" means a second person added something, which need not make the critique better.

## What regex could and could not find

Patterns found one kind of comment reliably: roll-calls. For every other kind they failed.

A detector is a rule built from small patterns, each a list of words and phrases in the four languages. The rule for enthusiasm, for example, fires when a comment has a word of praise aimed at the song, no word for any part of the music, and no negation or "but" that cancels the praise. The roll-call rule fires on a comment that asks who is here or listening, states where the commenter is from, or speaks as a fan group. It also fires on a short reply under such a question, as long as the reply gives no verdict on the song, addresses nobody and negates nothing.

The bar for counting with patterns across the corpus was set in advance: precision of at least 0.80 and recall of at least 0.60, with intervals reaching no lower than 0.70 and 0.45, at least 30 instances among the held-out comments, and similar scores in English and Spanish. The roll-call detector scored 0.82 and 0.90 and passed. It flags 24,164 comments, 28.5% of the corpus, close to the sample's estimate of 27.6–27.7%. Two cautions apply. Short answers such as "me" repeat across the corpus, and when held-out comments whose exact text also appears in the other half are left out, its precision falls to 0.77, below the bar. And in my blind check of it, where the detector and the model codes disagreed, I mostly sided with the model codes, though the detector's indicative precision and recall against my own answers stayed above the bar (with no interval, since agreeing comments were sampled).

The rest failed. Most rare kinds had fewer than ten instances among the 865 held-out comments, so no pattern could pass. Patterns that looked strong on the half their writers saw did worse on new comments: the promotion detector's precision fell from 0.92 to 0.62. For the kinds that bear on Adorno's critique, patterns can pull candidates for a reader to check. They cannot count.

## The earlier version of this essay

The first published version tested the idea that Adorno's theory leaves no room for critical listeners. That idea is not in his texts.

It also measured the wrong things. Six keyword labels named after his concepts matched 269 of the 84,816 comments. The label meant to catch counter-evidence, "formal resistance", matched 166 comments, none of which says anything specific about the music; 138 rested on five praise phrases such as "underrated" and "timeless", as in "This song is underrated, ngl". The five critique labels were right 55% of the time (57 of 104) and found 4.9% of the negative or mixed comments about the songs and artists. Its rules were English-only. The published rate was neither a floor nor a ceiling on anything, and this essay replaces it.

## Why the resemblance proves little

The match with Adorno's picture is cheap.

His claims are hedged. What "most" listeners do, and music that is "largely" social cement, fit a wide range of shares.

His account also explains the opposite patterns. Comments full of criticism would fit his spite, his revenge on songs once their promotion stops, and his humour that neutralises. Fans who defend their taste as their own would fit too: they "passionately defend their own attitude since it allows them to be voluntarily cheated" (p. 45).

Only two of his statements commit him to something comments could contradict. One held and one held only in part. He wrote that "neither the material itself nor observation of the listeners supports the assumption of such unilateral acceptance" (p. 45). Negative or mixed comments are 3.6% (2.5–5.3%) of top-level comments, and at least 164 ambivalent comments were verified, so acceptance here is not unilateral. That holds once I confirm a single such comment by hand, which makes it a low bar. The footnote on harmony and form fits in its "rarely" and fails in its "mainly about melody", in a post hoc test of commenters, not listeners.

## What comments cannot test

Most of Adorno's claims are about how people listen, what they feel and what music does to them. Comments show none of that. They are public text written after the fact by a self-selected minority, the kind of evidence he warned against: "It is this veil which enforces upon us scepticism with regard to any first-hand information from listeners." A low share of analytical comments fits inattentive listening, and fits attentive listeners who do not write analysis under music videos.

His strongest claims are beyond text. Resistance that survives in "deeper and deeper strata" is by definition unstated. That tears reconcile listeners to their lot is a claim about consequences: "One who weeps does not resist any more than one who marches." (p. 42) The cycle in which a pushed hit later becomes "corny" needs years of data, and I have one snapshot. Whether listeners' choices are illusory is, by his own account, a question for analysis of the music.

## Method and limits

The two model passes agree closely: Cohen's κ, a measure of agreement corrected for chance, is 0.88 for what a comment mainly does and 0.95 for stance toward the song. The limits, most important first:

1. **Comments are not listening.** Everything here describes commenters.
2. **The coder is one language model.** Agreement between its passes shows consistency, not correctness, and the patterns were tuned to and scored on its codes. The human check rests on one coder, me, who knows the hypotheses.
3. **The corpus is a truncated scrape.** Each main video stops between 977 and 1,258 top-level comments, deleted comments are missing, and there is one snapshot. The figures describe these 84,816 comments and nothing wider.
4. **There is no comparison corpus.** Nothing here can be attributed to popular music rather than to YouTube comment sections in general.
5. **The definitions came after a first look.** I chose the seventeen definitions and the detector bars after seeing the first round of results. The held-out scoring and the census, conversation and search procedures were fixed before their data were coded. The second conversation test was added after the first had been read.
6. **Floors have unknown recall, and "verified" means two model passes agreed.** Some verified comments would fail a strict reading, such as praise of this song that calls other music a money grab, counted as commodity critique.
7. **The interval method is harsh on rare kinds.** It pushes their upper bounds up. I report verdicts as the rules give them.

## Conclusion

Under these videos, people use the comment box to praise, to belong and to feel. Almost nobody describes how the music works, and a small minority says what Adorno said about it. That is close to the listeners he described and to the fan mail he read in 1945. His account would also have explained most other patterns, so the match confirms little.

The narrower findings say more. These commenters rarely talk about harmony or form, but they do not talk mainly about melody. Replies to critics attack the person, though my pre-set test could not confirm it. Conversations argue without arriving at critique, and the critique that does appear is mostly one commenter's. Testing Adorno rather than illustrating him would take a comparison corpus and evidence about listening, which comments cannot supply.

## Appendix: the seventeen definitions

These are short versions. The full ones are in the repository, each with Adorno's sentences, the codes that identify the kind in the sample, and what a count of it can and cannot show. Examples in code type are invented to show a rule; they are not comments from the corpus.

Four rules apply to every kind. A comment counts for what it asserts, so a cue word that is negated or denied does not count: `It's not the typical cookie-cutter pop` voices no sameness. The cue word must be about this song or artist, not about another commenter or another song. Irony is not inferred. And a comment in any language counts.

"Coded sample" means the first step above, "search and verify" the third.

1. **Enthusiasm that names nothing musical.** Counts: a comment positive about the song or artist that says nothing about any part of the music, meaning voice, melody, beat, instruments, harmony, sections or lyrics. Praise of the video counts. Does not count: praise that evaluates a part of the music (`The beat goes so hard`), praise aimed at another comment or another song, and comments both for and against. Counted by: coded sample.
2. **Repeated formulas.** Counts: a comment whose text is also posted by a different author, exactly or with only numbers, dates and emoji changed. Does not count: one author repeating themselves, very short texts such as `me` that collide by chance, and paraphrase. Counted by: comparing texts across the whole corpus, with no coding. I left these results out of this essay for length; they are in the repository.
3. **Recognition.** Counts: saying the song sounds like, recalls or was heard in something else, such as another song, an older style, a film or an app. Does not count: `This sounds like a hit`, where nothing is compared; a comparison with the artist's own earlier work; and plain familiarity (`I know every word`), which Adorno's recognition includes and my codes do not. Counted by: coded sample.
4. **Emotional release.** Counts: reporting an emotional effect or a personal meaning, such as crying, chills, comfort, a memory or a dedication. Does not count: crying emoji alone, calling the song sad without reporting an effect, and saying what the lyrics mean. Counted by: coded sample.
5. **Bodily response.** Counts: reporting a physical response, such as dancing, working out or driving with the song loud. Does not count: praising the beat, the choreography in the video, a figurative `This song moves me`, and chills, which are emotional release. Counted by: coded sample.
6. **Belonging and roll-calls.** Counts: asking who is here or still listening, answering such a question, stating where the commenter is from or which generation they belong to, and speaking as a member of the fan group. Does not count: a bare `me` under a comment that is not a roll-call, calls to raise the numbers (the next kind), devotion to the artist with no group talk, and conversation with one other commenter. Counted by: coded sample, and by the one pattern detector that passed.
7. **Fans doing the promotion.** Counts: calls to stream, vote or share, and view or chart counts reported as an achievement or a target. Does not count: numbers cited as an accusation (`Only big because of bought views`, which is commodity critique), a commenter promoting themselves, and a ranking such as `Best song of the year`. Counted by: coded sample.
8. **Part over whole.** Counts: a timestamp or a quoted lyric with nothing added beyond emphasis, and naming one section (intro, chorus, bridge, ending) and reacting only to it. Does not count: a section named inside a claim about how parts relate, which is talk about form; a quoted lyric with an interpretation; and quoting another commenter. The figure also counts timestamps that point at the video, which is wider than his claim. Counted by: coded sample.
9. **Asserting that this artist is different.** Counts: claiming, as a merit, that this song or artist stands apart from other music, or is the real thing where others are not. Does not count: stock praise with nothing to contrast with (`Timeless`, `So underrated`), a ranking above one rival, and a comparison with the artist's own work. Counted by: coded sample.
10. **Turning on critics.** Counts: a reply under a comment critical of the song that insults, mocks or dismisses the critic and does not answer the criticism. Does not count: disagreeing and answering the claim, critics attacking fans, and attacks on the artist. Counted by: the census of every thread with stored replies, set against matched threads.
11. **Ambivalence.** Counts: one comment that is both positive and negative about this song or artist. Does not count: being negative about other music and positive about this song, a change of mind that ends positive (`I used to hate it, now I adore it`), and two commenters disagreeing. Counted by: coded sample for the share, search and verify for the floor.
12. **Voicing standardization.** Counts: a negative or mixed comment whose ground is sameness, meaning the song or current music is generic, formulaic, a copy or all the same. Does not count: a sameness word aimed at a commenter, a resemblance stated without complaint (recognition), bare dislike, and the sameness of other music used to praise this song. Counted by: search and verify, with a range from the coded sample.
13. **Voicing pseudo-individualization.** Counts: saying an artist's distinctiveness or persona is manufactured or only apparent, or that supposedly different artists are one product under different surfaces. Does not count: `Industry plant` alone (commodity critique), `Generic` alone (standardization), and a personal insult such as `She's fake`. Counted by: search and verify, with a range from the coded sample.
14. **Voicing the commodity critique.** Counts: objecting to the machinery of success, such as labels, marketing, bought numbers, algorithms or a song being pushed everywhere, for this song or for the industry in general. Does not count: counting views or calling for streams, complaining that the artist gets too little promotion, neutral business talk, and a critique aimed only at another artist. Counted by: search and verify, with a range from the coded sample.
15. **Analysing the music.** Counts: saying something specific about how the song sounds or is built that another listener could check by ear, or following the song through time. Does not count: words of quality with nothing about the sound (`Underrated masterpiece`, `So complex`), naming a part and only evaluating it (`The production is insane`), and saying what the lyrics mean. Counted by: coded sample for the share, search and verify for the floor.
16. **Talking about harmony or form.** Counts: saying how the parts of the song are ordered or relate, or something about chords, key or a key change. Does not count: a section named and reacted to (`That outro though`, which is part over whole), vocal harmonies in the sense of voices singing together, and "structure" used as praise. Counted by: coded sample for the share, search and verify for the floor.
17. **Which parts of the music get named.** Counts: a comment that names the voice, melody, rhythm, instruments or production, harmony, sections or lyrics of this song and says at least something about it. Does not count: "music" or "sound" alone, parts of another song or of the video, and the same words in another sense (`This video beat my expectations`). Counted by: coded sample.

## Works Cited

1. Adorno, T. W., with Simpson, G. (1941). On popular music. *Studies in Philosophy and Social Science*, 9(1), pp. 17–48. https://ctwgwebsite.github.io/assets/pdf/zfs/adorno-simpson-pop-music.pdf
2. Adorno, T. W. (1945). A social critique of radio music. *The Kenyon Review*, 7(2), pp. 208–217. https://kenyonreview.org/kr-online-issue/weekend-reads/t-w-adorno-656342-2/
3. Definitions, codebooks, decision rules, sample, labels, patterns and analysis code: https://github.com/LuizFelipeBarbosa/testing-adorno

[^1]: Code, the seventeen definitions, the rules fixed in advance (with every later change listed), labels and results: https://github.com/LuizFelipeBarbosa/testing-adorno. Quotations from the radio essay were taken from the Kenyon Review's online text and are to be checked against the 1945 print edition.
