---
title: "Adorno and the Comment Section"
date: "2026-02-25"
summary: "I defined Adorno's claims about popular-music listeners from his own sentences and counted them in 84,816 YouTube comments under 15 hits of 2025. The comments look much like the listeners he described, a few voice his own critique, and critique is seldom built in conversation. His account expects most of this, so the match proves less than it seems."
author: "Luiz Felipe Barbosa"
---

In 1941 Theodor Adorno described how people listen to hit songs. I wanted to know how much of that shows up in what people write under hits today. I took 84,816 comments posted under the YouTube videos of 15 hit songs of 2025, defined his claims from his own sentences, and counted.

The comment sections look a lot like his account. About half of top-level comments praise the song without naming anything in the music, and more than a quarter of all comments are roll-calls and fan talk. A small minority says what Adorno said: the song is samey, the star is manufactured, the label made the hit. I also tested an idea of my own, that critique emerges in conversation where single comments lack it. Mostly it does not. None of this shows Adorno was right, because his account has room for almost any pattern of comments.

## What Adorno claims

My sources are "On Popular Music" (1941, with George Simpson) and "A Social Critique of Radio Music" (1945). His argument starts with the music.

- **Standardization.** Hits are built from interchangeable parts: "Every detail is substitutable; it serves its function only as a cog in a machine." (p. 19)
- **Pseudo-individualization.** Songs and stars are made to look different, which gives mass production a "halo of free choice" (p. 25).
- **Plugging.** Relentless promotion wears down resistance by "closing the avenues of escape from the ever-equal" (p. 27).

From the music he derives claims about listeners. These are the ones I counted.

| His claim | In his words | What I counted |
|---|---|---|
| Enthusiasm without content | "No musical item was mentioned" (1945) | Praise that names nothing in the music |
| Recognition | "Mass listening habits today gravitate about recognition." (p. 32) | Saying the song sounds like something else |
| Belonging | "Music today is largely a social cement." (p. 39) | Roll-calls, greetings, fan-group talk |
| Emotional release | "They consume music in order to be allowed to weep." (p. 42) | Reports of crying, chills, memories |
| Little talk about structure | "rarely or never about harmony and form" (p. 28 n. 1) | Which parts of the music get named |
| Turning on critics | "they turn their hatred rather on those who point to their dependence" (p. 44) | Personal attacks in replies to critics |

He does not say critical listeners are impossible. "This of course does not imply absolute elimination of resistance." (p. 44) Listeners can see what they are sold, since the standardization "is not so hidden as to be imperceptible altogether" (p. 45). Seeing it changes little: "it is almost insuperably difficult to break through this thin veil" (p. 47). So a comment calling a hit formulaic does not refute him. I count such comments to describe how often his critique is voiced.

## How I counted

I wrote seventeen definitions, one for each kind of comment, each tied to a sentence of Adorno's and each saying what counts and what does not. "Praise that names nothing musical", for example, is a comment positive about the song that says nothing about its voice, melody, beat, instruments, harmony, sections or lyrics. A language model then read comments against the definitions, in two independent passes.

| Method | What was read | Used for |
|---|---|---|
| Coded sample | 1,999 comments drawn at random, weighted back to the corpus | The shares below, each with a 95% interval in brackets |
| Search and verify | 2,779 candidates pulled from the whole corpus by broad searches | Rare kinds; a comment counts only if both passes accept it and I confirm it, so counts are floors |
| Whole threads | Every thread in scope | Replies to critics, and conversations |

Where two figures come before a bracket, the second counts in the comments the passes disagreed on. I also wrote regex patterns for every kind, in four languages. Only one was accurate enough to count with, so almost nothing here comes from regex.

Then I checked the model myself. I coded 150 comments without seeing its codes. Mine agreed closely with it on stance toward the song and on how specific a comment is about the music: Cohen's κ, a measure of agreement corrected for chance, was 0.84 and 0.87. I also read all 823 comments that search and verify had accepted, and confirmed 707.

## What the comment sections are made of

Mostly praise without content, and belonging. About half of top-level comments, 49.2% (45.2–53.2%), are positive about the song and name nothing in the music.

![Bar chart of what top-level comments do](/articles/adorno-culture-industry-youtube/01_what_comments_do.png "What top-level comments do. Top-level comments are those posted directly under a video.")

Among replies, belonging dominates. Counting them, 27.6–27.7% (25.0–30.7%) of all comments are roll-calls and fan talk. A typical prompt is "Someone listening LIKE NOW????", and the answers are short and often identical.

The music itself is rarely described. Saying something specific that another listener could check by ear is about one top-level comment in two hundred: 0.52% (0.22–1.33%). When commenters do name part of the music, it is the voice or the lyrics.

![Bar chart of which parts of the music commenters name](/articles/adorno-culture-industry-youtube/02_parts_of_the_music.png "Which parts of the music commenters name.")

His remark about harmony and form holds: I confirmed only 28 such comments in the whole corpus. But he expected listeners to speak mainly about melody and rhythm, and these commenters almost never name the melody.

## Commenters who voice his critique

A small minority says what Adorno said. These counts are floors: comments both passes accepted and I confirmed by hand.

| Kind of comment | Confirmed, at least |
|---|---|
| Standardization: the song or current music is samey or copied | 238 |
| Commodity critique: objecting to labels, marketing, promotion | 61 |
| Pseudo-individualization: a star's distinctiveness is manufactured | 9 |
| Analysing the music: something specific and checkable | 83 |

Standardization is the critique voiced most. Some state it as a law: "Every song literally sounds the same." Many, though, accuse one song of copying another, which is a plagiarism charge more than his point. Others see the formula and enjoy it anyway: "Derivative, not quite original, familiar, comforting, but oh, so good." That is close to his thin veil. Critique of the industry is rarer: "Solo un producto de marketing, de musica y cantante nada de nada" [Just a marketing product; as music and as a singer, nothing at all].

Against 84,816 comments these are small numbers. Negative or mixed comments of any kind are 3.6% (2.5–5.3%) of top-level comments.

## What happens to critics

Replies to critics attack the person far more often than replies to other comments. I had all 3,475 top-level comments with stored replies coded, and 160 were critical. A typical reply to one: "Too much gaming gave you brainrot."

![Bar chart of personal attacks in replies under critics and under matched comments](/articles/adorno-culture-industry-youtube/03_replies_to_critics.png "Personal attacks in replies, under critical comments and under matched comments.")

The test I set in advance asked for more. Among replies that disagree with a critic, the share attacking the person had to be clearly above 50%. It was 55.5–73.5% (47.5–80.1%), so the verdict I committed to is "not informative".

## Does critique emerge in conversation?

My own hypothesis was that single comments are mostly not critical, but conversations become critical when read as dialogue. I tested it twice. The second test was added after the first, and it also counts critique of the system the music is made in: music as a commodity, control by a few companies, listeners' dependence, the treatment of artists.

| Test | What was read | Result | Verdict |
|---|---|---|---|
| Strong form: a thread makes a critique that no single comment in it makes | 200 of the 939 threads with a real back-and-forth | None did. Argument emerged in 3.4–4.5% (1.8–8.7%) | Indeterminate |
| Weaker form: a second commenter adds to a critique | 359 exchanges found by searching the whole corpus | 20.6–31.4% of critical exchanges (15.3–37.6%) | Indeterminate |

I had set a majority as support for the weaker form, so it falls well short.

![Bar chart of critical exchanges: how many voice a critique and who voices it](/articles/adorno-culture-industry-youtube/04_critical_exchanges.png "The exchanges of the second test.")

Joint critique looks like this. Under a comment praising a singer's original videos, one reply says "You you think she makes the videos by herself? Major Label decides everything." Others name earlier videos it resembles, and another concludes: "Her creative input on this music video was minimal to none. Her record label is crafting an image for her."

So critique here is mostly one voice, usually in a reply, and more often answered with an insult than with a reason. Conversations argue. They seldom build a critique.

## What regex could and could not do

The roll-call pattern passed. On unseen comments, 0.82 of what it flagged was right and it found 0.90 of the real cases. Against my own reading of 132 of its decisions the figures are about 0.88 and 0.83. It flags 24,164 comments, 28.5% of the corpus, in line with the sample. Every other pattern missed the bar I had set, 0.80 and 0.60.

![Scatter chart of regex detector scores on unseen comments](/articles/adorno-culture-industry-youtube/05_regex_scores.png "Regex detectors scored on comments their writers never saw.")

The promotion pattern fell from 0.92 right on the comments its writer saw to 0.62 on new ones. For the kinds that matter to Adorno's critique, regex can find candidates for a reader. It cannot count.

## Why the match proves little

| Reason | What it means here |
|---|---|
| His account fits almost anything | His claims are hedged, and comments full of criticism would have fit too, as spite or as humour that neutralises. Only where he commits to something checkable, as with harmony and form, can comments contradict him. |
| Comments are not listening | His claims are about how people hear and feel. Comments are public text from a self-selected minority. A lack of analysis fits inattentive listeners, and it fits attentive ones who do not write analysis under music videos. |
| A model did the coding | My blind check supports its codes for stance and for music. It agreed poorly on the stance of the comment a reply answers, and no person has checked the thread and conversation codings. |
| One truncated corpus, no comparison | The comments are one popularity-sorted snapshot, and nothing here separates popular music from YouTube comment sections in general. |
| Some choices came late | The definitions and the second conversation test were chosen after a first look at the data. |

An earlier version of this essay counted 269 keyword matches. Checked against coded comments, its critique labels were right 55% of the time and its rules were English-only. This version replaces it.

## Conclusion

Under these videos people use the comment box to praise, to belong and to feel. Almost nobody describes how the music works. A few say what Adorno said about it, mostly alone and mostly in replies, and they are attacked more than they are answered. That is close to the listeners he described in 1941. His account would have explained most other outcomes as well, so the comments illustrate him more than they test him. A real test would need a comparison corpus and evidence about listening, which comments cannot supply.

## Works Cited

1. Adorno, T. W., with Simpson, G. (1941). On popular music. *Studies in Philosophy and Social Science*, 9(1), pp. 17–48. https://ctwgwebsite.github.io/assets/pdf/zfs/adorno-simpson-pop-music.pdf
2. Adorno, T. W. (1945). A social critique of radio music. *The Kenyon Review*, 7(2), pp. 208–217. https://kenyonreview.org/kr-online-issue/weekend-reads/t-w-adorno-656342-2/
3. Code, the seventeen definitions, the rules set in advance and the full results: https://github.com/LuizFelipeBarbosa/testing-adorno
