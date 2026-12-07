# Critical Conversations in the Corpus

Numbers show how rarely YouTube commenters challenge the music industry; reading the actual exchanges shows what that critique sounds like when it does appear across English, Spanish, and Korean comment sections.

This reading guide curates **14 standout verbatim conversations** drawn directly from the dual-pass coded batches—12 from the post hoc critical-exchanges follow-up (`exchanges-v1`, 211 agreed critical exchanges out of 359 candidate exchanges) and 2 from the pre-specified whole-conversation sample (`dialogue-v1`, 7 agreed emergent two-sided debates out of 200 stratified conversation threads)—followed by the complete index of all **46** built-in-dialogue critical exchanges.

- **Interactive browser (all 211 exchanges + 7 emergent debates):** [`reports/critical_conversations.html`](critical_conversations.html)
- **Machine-readable full archive:** [`reports/critical_conversations.json`](critical_conversations.json)
- **Full quantitative verdicts & methodology:** [`reports/findings.md`](findings.md) · [`article/adorno-culture-industry-youtube.md`](../article/adorno-culture-industry-youtube.md)

> **Methodological Caveat**
> - **Dual-pass LLM coding, no human check:** Both the critical-exchange (`exchanges-v1`) and whole-conversation (`dialogue-v1`) labels were produced by two independent passes of one language-model family (`pass_a`, `pass_b`). Unlike the main sample, MUSIC audit, circularity check, and rare-concept floors, these conversation codings have **not** been audited by a human rater.
> - **Search floor with unknown recall:** The 359 candidate exchanges come from a post hoc targeted search across 84,816 comments (groups a–d), not a probability sample; counts are lower-bound search floors.
> - **Anonymized speakers & bounded windows:** Every speaker is anonymized to a speaker letter (`A`, `B`, `C`, …) in order of first appearance within the coded window, with leading in-window mentions rewritten as `@A`, `@B`, etc. (handles of users who speak only outside the coded window remain untouched inside the quoted text). Every transcript below is printed **verbatim** from the coded batch files without altering spelling, punctuation, or emojis.

---

## Summary Metrics

Exact counts matching [`reports/exchange_results.json`](exchange_results.json) and [`reports/dialogue_results.json`](dialogue_results.json):

| Study & Indicator | Both Passes | Either Pass | Definition |
|---|---:|---:|---|
| **Candidate exchanges coded (`exchanges-v1`)** | 359 | 359 | Targeted candidate exchanges across 288 threads |
| **Critical exchanges** | **211** | 223 | `critique` non-empty |
| — System critique | **70** | 78 | `PROMOTION`, `COMMODITY`, `CONTROL`, `LABOUR`, or `DEPENDENCE` (`66` excluding `LABOUR`) |
| — Built in dialogue | **46** | 55 | Emergent critique (`0`) or `development = EXTENDED_OTHER` (`46` both / `55` either) |
| — Solo critic (`critics = 1`) | **148** | 165 | Exactly one speaker voices critique (`2` critics: 25; `3+` critics: 26) |
| — Arises inside a reply (`first_in = REPLY`) | **196** | 206 | First critique appears in a reply rather than the top-level comment (`TOP`: 15) |
| — Emergent critique | **0** | 0 | Exchange-level code not present in any single comment |
| — Rejected: Personal / Both / Reasons only | **25 / 20 / 16** | 31 / 30 / 25 | ≥ 45 personal or mixed rejections vs. ≥ 16 reasons-only rejections |
| **Conversation threads sampled (`dialogue-v1`)** | 200 | 200 | Stratified sample of 939 conversation threads (≥ 3 replies, ≥ 2 reply authors, ≥ 1 repeat speaker) |
| — Emergent two-sided debates (`BOTH_SIDES`) | **7** | 8 | `thread_reasons = BOTH_SIDES` and `single_reasons != BOTH_SIDES` |

**Critique codes inside the 211 agreed critical exchanges (both passes):** `SAMENESS` (163), `FALSE_DIFFERENCE` (11), `PROMOTION` (24), `COMMODITY` (20), `CONTROL` (20), `LABOUR` (6), `DEPENDENCE` (14).

---

## Curated Showcase (14 Conversations)

### I. Label Control & Manufactured Persona

#### 1. `X156` — *Sports car* — Tate McRae
*Unpacking 'astounding originality' into label direction and pop lineage* — Full verbatim thread, 10 comments

**Codes:** `SAMENESS`, `FALSE_DIFFERENCE`, `CONTROL` · **Development:** `EXTENDED_OTHER` · **First in:** `REPLY` · **Response:** `NONE` · **Critics:** `3` · **Shape:** `RESPONSIVE`

A top-level claim of 'astounding originality' triggers four independent critics who trace the video's imagery to Janet Jackson and Beyoncé while arguing that a major label crafts the star's persona. In Adorno's terms, the exchange directly exposes pseudo-individualization—the packaging of standardized formulas as unique originality.

> **A:** The originality in her videos is astounding.
> No one is doing it like her.
>
> **B:** You you think she makes the videos by herself? Major Label decides everything.
>
> **C:** Jermaine Dupri did a similar video with Janet Jackson years ago.
>
> **D:**  @C also looks very similar like haunted by Beyoncé
>
> **E:** Her team you mean 😂
>
> **F:** 😂😂😂😂😂😂
>
> **G:** Her creative input on this music video was minimal to none. Her record label is crafting an image for her.
>
> **H:** Originality??? This whole song, and everything that happened in this video was already done, grow up 😂😂😂
>
> **I:** Because where is a single sports car 🙄
>
> **J:** ​@I nothing in the song is about a sports car why would they put one in the video that's so cheesy

#### 2. `X045` — *Sports car* — Tate McRae
*Five-code sustained debate: budget, sponsorship, bots, and label takeover* — Verbatim key excerpt: 14 of 34 comments shown; whole thread

**Codes:** `SAMENESS`, `FALSE_DIFFERENCE`, `PROMOTION`, `COMMODITY`, `CONTROL` · **Development:** `EXTENDED_OTHER` · **First in:** `REPLY` · **Response:** `BOTH` · **Critics:** `3 / 2` · **Shape:** `SUSTAINED`

The richest multi-code exchange in the corpus—agreed in both passes on five critique codes at once (COMMODITY, CONTROL, FALSE_DIFFERENCE, PROMOTION, SAMENESS) and coded SUSTAINED. Commenters pivot from debating styling budgets and directorial 'multidimensionality' to accusing the label of steering an authentic young dancer into a 'cliche hollywood sex symbol' purely for money, while fans push back with both arguments and personal jabs.

> **A:** This has to be her most high budget video yet, I don’t think she’s ever done this many different hair colours, styles and outfits for one song
>
> *[… 7 replies skipped in excerpt …]*
>
> **H:** i don’t understand though. is there supposed to be a concept behind her videos or is it just different visuals? cause lately it’s just been diff outfit changes pretty much
>
> **I:**  @H  in the vogue interview, the director said that he wanted to convey the message of how 'multidimensional' tate is, and the watcher (us as an audience) perceives her through her different phases. thats how i kinda interpret it aswell!!!
>
> **J:**  @H from what I can tell it seemed like she was trying to imitate some pop singers to convey some kind of meaning cause the one where she has black hair and is on the horse reminds me of renaissance by Beyoncé and there’s another one where she has white hair in a pool which looks like lady Gagas new album harlequin but I can’t work out the other ones
>
> *[… 1 reply skipped in excerpt …]*
>
> **L:** are you for real!? how old are u? 11? hair color, outfit cost anything, they sponsored it.
>
> **A:** @L Uh yeah? I know? Where does my comment imply otherwise? Are YOU for real? Asking how old I am when you misunderstood my comment is wild, unless you meant to reply to someone else. I never said it was coming out of tates pocket, OBVIOUSLY her label and sponsors pay for it. I said it’s a higher BUDGET. Due to the fact her label hasn’t had her do so many looks before, and more styling costs more money. That implies it’s the labels money. Are you good?
>
> *[… 7 replies skipped in excerpt …]*
>
> **R:** how do you get 28k likes with less than 10k views?
>
> **S:**  @R bots
>
> *[… 2 replies skipped in excerpt …]*
>
> **U:** My achievements are modest, but enough for me, and my family. Without selling my soul. And I didn’t have a wealthy family, Model looks, and a production company behind me.
>
> **V:** @U also how does someone having more advantages make their success less? Plenty of people who are well off don’t succeed. It’s not that easy. She also worked HARD doing dancing first, and she’s great at that alone. She’s great at singing. She’s been doing songwriting since she was younger despite getting bullied at school for it. How much do you actually know about her? You’re content yet you’re so judgy
>
> **V:** @U selling her soul? Don’t be so dramatic bro 😂
>
> *[… 1 reply skipped in excerpt …]*
>
> **U:** She’s a lady gaga, Britney and Christina rip off. Without the talent.
>
> **I:** @U i would LOVE to know what achievements you’ve made in your life compared to everything tate has achieved in hers at 21 years old xxx
>
> **R:** @ Not going to say its this simple to state. Most artist will try to piggy bank of someone plus its not like its all their decision which has been my negativity as of late. We knew the real (I hope we did) Tate back when she was singer songwriter who can dance. She made songs you could connect with and showed her talent their with choreo that highlighted dance skill. APPARENTLY, she has hit it big, sooo big, that now label/manager has taken the direction over to the cliche hollywood sex symbol who doesnt really do shit but look the part. She has plenty of talent (besides live stage imho) but its just about money now.
>
> *[… 2 further replies in coded window; see full transcript in `critical_conversations.html` …]*

#### 3. `X222` — *Sports car* — Tate McRae
*The 'replacement formula': how labels recycle proven star templates* — Verbatim key excerpt: 8 of 34 comments shown; window replies 45–77 of 77

**Codes:** `SAMENESS`, `COMMODITY`, `CONTROL` *(1 pass only: `FALSE_DIFFERENCE`)* · **Development:** `EXTENDED_OTHER` · **First in:** `REPLY` · **Response:** `BOTH` · **Critics:** `3` · **Shape:** `RESPONSIVE`

Sparked by praise that Tate McRae is 'britney coded', speakers debate pop genealogy back to Janet Jackson before Speaker Y articulates an explicit political-economic theory of risk-averse standardization: labels reuse an older star's proven formula on younger acts so they 'don't have to break the bank on trying to bet on an artist with a sound that may or may not pop off.'

> **A:** she is so britney coded and im fucking here for it.
>
> *[… 54 replies skipped in excerpt …]*
>
> **K:** So many Britney fans getting upset at Tate being inspired by Britney makes y‘all 50 year old gays look so insufferable. ShE‘s JuSt cOpyInG HeR. Oh fuxk off. If that’s the case Britney herself has always been a Janet Jackson copycat. Like 1 to 1. Britney didn’t invent any of this. Every pop girl did this in the 2000s bc they were all formed with the Janet Jackson formula. Britney just happened to be the most prominent white solo girl to do it. She was never even the first after Janet so I’m not sure where all the entitlement comes from. Tate probably saw a bunch of 2000s pop girl videos and went with that. It’s obvious she draws inspiration from that era. Britney is a huge part of that and she literally approves Tate. So instead of whining, cope.
>
> *[… 12 replies skipped in excerpt …]*
>
> **W:** She has no style of her own omg.
>
> **X:** So she’s just a tribute act?
>
> **Y:** @X No if you haven’t noticed they have been pushing out the older artists and replacing them with more modern acts. Giving them the old artist formula so they don’t have to break the bank on trying to bet on an artist with a sound that may or may not pop off. Her giving Brittney vibes is what’s making her pop using Brittney’s formula to engage her fan base that miss her music, same thing with tyla as the rhianna replacement they’ve been doing it for awhile now to the point I’m seeing them everywhere I can name them all. Doja cat and nicki Minaj, Chloe Bailey and Beyoncé, Amy winehouse and RAYE, JoJo and Tyler Luis, I meaning how many artists are they using to replace Taylor swift with atp 🤷🏾‍♂️the list can go on. Most of them flop/get sabotaged before they ever get to uproot the older artists, especially if that artist in question is still pushing in the game, but for people like Britney and Rhianna that’s easy because they walked away.
>
> **Z:** @X no obv not.
>
> *[… 3 replies skipped in excerpt …]*
>
> **AD:** No disrespect to Britney but Tate sounds better and can dance better than Britney ever did. But Britney is almost first of her kind so props to her for that
>
> **AE:** @AD you serously need to see alot of Britney performances from 99 to 2009… tate dance just like a tiktoker.
>
> *[… 1 further reply in coded window; see full transcript in `critical_conversations.html` …]*

### II. Artist Labour & Industry Exploitation

#### 4. `X184` — *Sports car* — Tate McRae
*Can a parent on set protect a young pop star from the industry?* — Full verbatim thread, 12 comments

**Codes:** `CONTROL`, `LABOUR` · **Development:** `EXTENDED_OTHER` · **First in:** `REPLY` · **Response:** `REASONS` · **Critics:** `3` · **Shape:** `RESPONSIVE`

When Speaker A hopes a mother's presence on set will keep Tate McRae safe, commenters answer with a miniature history of pop-industry extraction—citing Debbie Gibson, Amy Winehouse, Britney Spears, Disney child stars, and Justin Bieber—while Speaker E counters with Taylor Swift and Miley Cyrus. Labour and exploitation sit outside Adorno's 1941/1945 texts, yet surface repeatedly when commenters examine who actually controls a star's career.

> **A:** I’m so glad her mom was on this set with her. This makes me hopeful that she will be protected in this industry
>
> **B:** Yeah her mom has always been very involved and I hope that kept her and keeps her protected from some of the bad people in the industry
>
> **C:** She’ll eventually be ousted from the industry. The industry was, is and will always be the ones running the show. They’re just ‘ letting’ mom think they’re running the show. Debbie Gibson, who wrote, produced, and performed her own material, had mom by her side every step of the way until the Industry showed them the door.  In a sad attempt to regain fame Gibson, at 40 years of age, no longer with mommy by her side, did theater with the promotion that Gibson appeared  ‘nude’ in one scene.  Tanked!  No one was interested in seeing a 40 year old former teen pop star naked. 
> Debbie Gibson, Brooke Shields, Molly Ringworld—all had mommy on the set.  All three were done and gone by the time they were 30.
>
> **D:**  @C  exactly. Look what it did to Amy Winehouse she had her father with her but he just sold her to the highest bidder. Britney again sold to the highest bidder
>
> **E:** ​@C wrong: Taylor Swift , Miley Cyrus
>
> **F:** Do you people live under a rock? A lot of Disney stars had their parents with them all the time, and yet we hear these creepy stories about how the industry used them. Their parents see them as a money making machine, that's it.
>
> **G:** 💀 I'd never be able to do all this in front of my mom I'd have to kick her out lmao
>
> **H:**  @G I thought I was the only one, LOL. Same here, like mom ily but I’m doing my thing now 😹
>
> **I:** Lol if she wants to protect her daughter, she wouldn't be in the industry from the beginning. Justin Bieber's mom was also "involved", same for Britney Spears.. they just want to get easy money through their kids, even though they know it's a dirty abusive industry.
>
> **J:** Hey so was Britneys dad and look how that turned out.
>
> **K:** She's very talented, but the concept of the video didn't like it at all, it's weird. It's true her mother was on the set?, The song its amazing tho, very catchy.
>
> **L:** Praise God Ive got the strongest men to protect me.

#### 5. `X214` — *La Plena* — W Sound (Beéle Westcol Ovy On The Drums)
*Financier vs. beatmaker and songwriter: who gets credit for the hit?* — Full verbatim thread, 8 comments

**Codes:** `LABOUR` · **Development:** `REPEATED` · **First in:** `REPLY` · **Response:** `BOTH` · **Critics:** `2` · **Shape:** `RESPONSIVE`

In a compact Spanish exchange, praising streamer-promoter Westcol's 'quality' draws an immediate labour critique comparing him to major labels (Sony, Universal) that capture credit for the work of producer Ovy On The Drums and writer-vocalist Beéle—met with defenders arguing the project would not exist without his platform and reach.

> **A:** La calidad de Westcol es impresionante, siempre rompen con todo. ¡Está muy bacano y lleno de buenas ideas!"🎶🔊🇨🇴
>
> **B:** es como darle todo los creditos a sony music, universal y otras disqueras, en vez de darle credito a los que realmente hacen el trabajo... ovy y beele son realmente buenos y westcol solo es el que porto el dinero y quiere llevarse el credito de todo, tarde o temprano se le van a quitar
>
> **A:**  @B yo solo quería el premio del disco Jajaj
>
> **C:** Ovy On The Drums haciendo la pista y Beéle escribiendo la cancion pero Wstcol es el que rompe. Era chuparsela pero no tragarsela.
>
> **D:** ​ @C Pero el proyecto es de el bro deje de joder
>
> **E:** ​ @C calmado niño sin westcol ni conoceríamos a Beéle jajajaj 🤷🏻‍♀️🤷🏻‍♀️  nos metió a ese mundo de la música y por eso es un duro, aceptelo y póngase a trabajar en ud mismo
>
> **F:** Alguien me puede explicar qué fue lo que hizo Westcol?
>
> **G:** Dele cola mani

> **[English gloss]** A praises Westcol's quality and ideas. B replies that this is like giving all credit to Sony Music or Universal instead of the people who actually do the work—Ovy On The Drums and Beéle are the real talent while Westcol only put up the money and wants the credit. A jokes they only wanted the giveaway prize. C echoes B (Ovy makes the beat and Beéle writes the song, yet Westcol gets the praise) with crude mockery. D and E push back personally and with reasons: it is Westcol's project, and without him listeners would not even know Beéle.

### III. Commodity, Promotion & Commercialism

#### 6. `X172` — *Ordinary* — Alex Warren
*Arriving from Rick Beato: overprocessing, TikTok repetition, and E Dorian* — Verbatim key excerpt: 10 of 33 comments shown; window replies 1–32 of 63

**Codes:** `SAMENESS`, `PROMOTION` · **Development:** `EXTENDED_OTHER` · **First in:** `REPLY` · **Response:** `NONE` · **Critics:** `3` · **Shape:** `RESPONSIVE`

Listeners drawn by YouTube music educator Rick Beato simultaneously dissect the song's harmonic structure (Speaker M works out the chords and E-Dorian inflection in real time) and indict its industrial promotion—calling it 'SO processed' and noting how relentlessly pushing clips on TikTok turns an 'ordinary' track into a hit.

> **A:** Just saw this on Rick Beato had to come and listen ☦
>
> **B:** lol yeah i was curious also.  The lyrics are interesting at times, but the music is similar to alot of other music that has been out for the past 10 years or so.  I guess you could say the song is ordinary.
>
> **C:**  @B  The whole song, the music is SO processed....just like all the other music today that I can't stand...like you said the lyrics are interesting, but the music sucks. Already forgot it....next...
>
> **D:**  @B 
> That’s exactly what I thought too.
>
> *[… 4 replies skipped in excerpt …]*
>
> **I:** Same, and the label was right; the song is boring . 😂😂 Somehow, Alex was able to get listeners , regardless. Good for him.
>
> *[… 3 replies skipped in excerpt …]*
>
> **M:** @Alex-Kuzma
> Are you holding your guitar? Do you have the chords yet? Can you play the song? Ear it out, just like Rick taught you. 
> Don't read my chords, until you give it a try, then I'll give them to you (after listening to the song 1 time through and learning it in real time, so there its a basic interpretation, I'm a basic guy)
> Intro: Em, D    (12 fret bar the top 3 strings for Em, then drop down to D major 11, 10,10.  Pick them straight and down in triplets, and to nail the timing quickly, just play the lowest note only right on the quarter note. Once you do that, you'll have it.)
> Chorus: Em, walk up to G major (E, F#, G), then keep walking, (A, Bm, then back down to 'A', then back down 'F#, E'.) It's a really walking part, so just keep walking up to the next chord, then back down, then all the way back down through F# back to Em.   The song is in Em so it's always, Em, G major, A major, Bm. 
> It's also really fun to, on the very first low note introduction to reach down and pluck your open low E string with the piano, and then pluck the open D string when you switch to the D chord. It messed my timing up, but if you nail it, it would be real good.
> That's about all I know, as I only listened to it once.
> Great song, gave me goosebumps after listening to the back story. And the girl was so pretty, the low end was so thick and rich, the singing very syncopated (try playing and singing it, if you do that, you're doing real good.), I really enjoyed it.
>
> *[… 1 reply skipped in excerpt …]*
>
> **M:** @jimmiizzy (replied to myself to add this for more advanced)
> I listened to this song again, as I want to try to learn to play/sing on acoustic. 
> But this song, while being in Em, it's actually dorian Em. 
> That A major is crucial, with the C#, it's so strong here. Try an A minor, or hit the C natural and see how far off it is.
> Once you see this, you can feel how strong the song is centered in the key of D major / E dorian.
>
> *[… 2 replies skipped in excerpt …]*
>
> **Q:** Same. So basically he kept pushing until Ordinary was heard by enough of the ordinaries, and another ordinary overprocessed pile of garbage got a bunch of listens from the mass of braindead ordinaries. Ugh
>
> *[… 13 replies skipped in excerpt …]*
>
> **AD:** Can anyone here explain to me what he was talking about with "posting 134 times to ordinary on tiktok"? What the hell does that mean?
>
> **AE:** Same here. The same old stuff, but people seemed to enjoy this kind of stuff. Ordinary, in my POV

#### 7. `X181` — *The Fate of Ophelia* — Taylor Swift
*'Scratches my brain just right' — Max Martin and data-driven TikTok hits* — Verbatim key excerpt: 8 of 37 comments shown; window replies 157–192 of 236

**Codes:** `SAMENESS`, `COMMODITY` · **Development:** `EXTENDED_OTHER` · **First in:** `REPLY` · **Response:** `NONE` · **Critics:** `3` · **Shape:** `RESPONSIVE`

An ambivalent non-fan marvels at how the track hooks them; replies attribute the hook to Swedish hitmaker Max Martin, compare it to Modern Talking and Lana Del Rey, and summarize the business model in one line: 'Welcome to the era where they use data to make music and improve vizualizations on tiktok.'

> **A:** I'm not a Swiftie, but there's something about this song that scratches my brain just right.
>
> *[… 157 replies skipped in excerpt …]*
>
> **C:** Its written by a Swede.
>
> **D:** Max Martin can do that
>
> *[… 5 replies skipped in excerpt …]*
>
> **J:** Modern talking song Brother Louie?
>
> *[… 1 reply skipped in excerpt …]*
>
> **L:** Bcz she copied other songs
>
> *[… 15 replies skipped in excerpt …]*
>
> **AB:** It's cos it's basically a Lana Del Rey song lmao, Taylor don't have much talent.
>
> *[… 6 replies skipped in excerpt …]*
>
> **AI:** Welcome to the era where they use data to make music and improve vizualizations on tiktok
>
> **AJ:** Frr 💯,  its so truee 😅
>
> *[… 1 further reply in coded window; see full transcript in `critical_conversations.html` …]*

### IV. Cross-Cultural Multilingual Exchanges (Korean & Spanish)

#### 8. `X257` — *like JENNIE* — JENNIE
*Breaking out of YG's agency mold—or riding its corporate brand? (Korean)* — Full verbatim thread, 18 comments

**Codes:** `PROMOTION`, `CONTROL` *(1 pass only: `DEPENDENCE`)* · **Development:** `EXTENDED_OTHER` · **First in:** `TOP` · **Response:** `BOTH` · **Critics:** `3` · **Shape:** `RESPONSIVE`

One of the rare critical exchanges that begins in the top-level comment (first_in: TOP). Korean commenters clash over whether Jennie escaped the rigid template of a major K-pop agency (YG) or whether her solo success still rests entirely on YG's training apparatus and corporate branding—intercut with a fan mobilizing physical album sales for the Hanteo chart.

> **A:** 제니를 티피컬한 한국 대형기획사 틀에 가둬두기엔 너무 능력있고 유니크하고 다양한매력이 있음. 기본적인 실력을 닦게해준건 yg란 한국기획사지만. 대형기획사들 다 그렇듯이 너무 지들만이 고집하는 틀같은게 있어서 그게 굉장히 답답했는데 제니가 깨고나와서 이런 다양한 스펙트럼을 볼수있어 다행임
>
> **B:** Hanteo record coming. Please buy her albums dear Koreans !! Let’s hit record with Pure Physical sales of Album giving Jennie Platinum!!
>
> **C:** 한국 yg에서 성공 했는데 뭘 가둔다는거예요 
> 다양성을 찾아 가는거지 가둔다니 해외에서 들으면 한국이 무슨 강압적인 사회인 줄  알겠네요 
> 제니 좋아하는 건 알겠는데 표현을 좀 신중하세요
>
> **D:** 피치포크 앨범평가도 블랙핑크를 넘고 자체 능력치를 yg 에서 펼기기엔 힘들죠 잘 나와서 잘하고 있어여 yg 싸인회 한번 하려고 해도 미치도록 일 진행 안되서 이종석이 몇번이나 디스한거 생각나네요
>
> **E:** Watch again for Jennie.
>
> **F:** 와이쥐에서 어렷을때부터 트레이닝 시켜줌, 재능충들 집합소에서 보고배운게 한둘일까? 
> 제니가 혼자 저렇게 컷을거라 생각해?
>
> **G:** YG가 애들교육을 제일잘시킴. YG가 학교나 마찬가지인데 그걸 티피컬하네 뭐네 하면서 까면안되죠. GD도 테디도 YG가 육아해서 키운건데
>
> **H:** She's really overrated imo, britney spears much better
>
> **G:** ​ @H 😅
>
> **I:** 도대체 왜 자꾸 yg. 언급하는거임?
>
> **J:** 제니가 독보적으로 스타성 있는거 맞는데..ㅋㅋ 당장 3대 기획사에 수많은 걸그룹들 다 실력 좋고 예쁘고 기획사 능력도 쩔어주는데 솔로곡을 이렇게 다양하게 펼쳐내는건 태연이랑 선미말고는 .. 없지않나? 아 화사가 그나마 있군
>
> **K:** 뭔 개소리야 yg였으니까 지금만큼 성공한거지
>
> **L:** Yg에서 쌓아논 이름값때문에 이런노래도 들어주는거지 아무배경없이 이런노래내면 누가들어주나
>
> **M:** 님 오바해서 사대주의 하지 마세요... 제니가 다 스스로 한거지 뭘 뭐만하면 한국 틀에 가둬두기엔 아깝데 블핑 활동때도 그렇고 천재는 나라 상관없이 그냥 성공하는거지 비투비나 마마무같은 실력파들이 한국 회사 틀에 가두기에 아까운거지 제니 한국이나 외국에서 둘다 잘됐는데 어쭙잖은 억까임
>
> **N:** 제니는 yg 아니였으면 아무것도 아님 ㅋㅋㅋㅋ 아이돌의 성공에서 브랜딩이 얼많아 중요한지 모르네
>
> **B:**  @N 2ne1 was also from YG, but they didn’t get big like Blackpink.
>
> **O:**  @N 뭐래냐.. yg덕분에 큰 것도 맞지만 원래 스타성 엄청난 아티스트임 대형기획사인 사람이 얼마나 많은데 그 사람들 다 제니만하지 않잖아 개인능력이 되니까 이정도 큰거임
>
> **P:** 대형회사 까면 지가 뭐라도 되는줄 아나 ㅋㅋㅋㅋㅋ 자국 못까서 안달이네 진짜 ㅋㅋ한국인인척 하는 화짱조인가 ㅋㅋㅋ

> **[English gloss]** A argues Jennie is too versatile to be confined inside a typical Korean major agency's rigid mold, crediting YG for basic training but celebrating her break from its formula. B urges Koreans to buy physical albums for a Hanteo platinum record. C reprimands A for making Korea sound coercive. D agrees with A, citing higher Pitchfork scores and YG's mismanagement. F and G defend YG as the best training school that raised GD and Teddy. K, L, and N invert the critique: Jennie only gets listens because of YG's name value and idol branding—without that corporate backing, nobody would hear this song. B (citing 2NE1) and O counter that many big-agency idols fail without individual star power, while P attacks A personally for criticizing Korean companies.

#### 9. `X081` — *VeLDÁ* — Bad Bunny ft. Omar Courtz & Dei V
*Formula since Un Verano Sin Ti, TikTok trends, and 'when the checks arrive' (Spanish)* — Full verbatim thread, 7 comments

**Codes:** `SAMENESS`, `PROMOTION`, `COMMODITY` · **Development:** `EXTENDED_OTHER` · **First in:** `REPLY` · **Response:** `PERSONAL` · **Critics:** `2` · **Shape:** `RESPONSIVE`

A celebratory 'Hit del año!!!!' meets a sharp Spanish-language critique of recycled post-2022 formulas and TikTok trend-chasing, followed by personal dismissals—and then a second critic who turns Bad Bunny's own candor about commercial checks into an ironic coda on commodification.

> **A:** Hit del año!!!! 🔥🔥🐰🐰🔥🔥🐰🐰
>
> **B:** casi crack
>
> **C:** No
>
> **D:** Por donde?
> Zzzz, pensé que iba a ser un palo pero no, este es benito no bb, enserio Dei V y Omar Courts podían romper con este trio. Tuve expectativas altas de nuevo hacia bad y nada. Sigue con la misma formula desde un verano sin ti. Volverá 2k16? SI DEJAS DE LADO UN POCO EL FANATISMO podrías ver lo que digo. El argumento de que hace arte xd. Por favor, todos sabemos que temas así solo pegan en TikTok por algún trend.
>
> **E:**  @D  jajajajja ya hijito
>
> **F:** ​ @D  descansa en todos lados pusiste el mismo comentario 😂
>
> **G:** ​ @D  trankilo viejo tu quieres puro tema que no es comercial y como dijo el mismo bad bunny que piensa cantar de temas serios pero llegan los chekes y se confunde jajaja 🤪

> **[English gloss]** A cheers 'Hit of the year!!!!'. B and C brush it off. D writes that they had high hopes for the trio, but Bad Bunny is recycling the same formula since Un Verano Sin Ti—if you set fanaticism aside, everyone knows tracks like this only blow up on TikTok via a trend. E and F mock D personally ('rest, you pasted the same comment everywhere'). G adds wryly that D wants non-commercial tracks, whereas as Bad Bunny himself joked, he plans to sing about serious themes until the checks arrive and he gets confused.

#### 10. `X211` — *NUEVAYoL* — Bad Bunny
*Immigrant solidarity or multinational marketing? Four-code Spanish debate* — Verbatim key excerpt: 12 of 58 comments shown; window replies 47–103 of 160

**Codes:** `FALSE_DIFFERENCE`, `PROMOTION`, `COMMODITY`, `CONTROL` · **Development:** `EXTENDED_OTHER` · **First in:** `REPLY` · **Response:** `NONE` · **Critics:** `3` · **Shape:** `SUSTAINED / RESPONSIVE`

A top-level tribute to Bad Bunny's political message for immigrants splits Spanish-speaking commenters along a classic culture-industry fault line: defenders celebrate rare Latin American visibility, while critics point to ticket prices exceeding Mexico's minimum wage, multinational label backing, and a marketing team engineering anti-establishment credibility.

> **A:** Increíble lo que hace Benito alzando la voz por todos, por los inmigrantes  y por todos los latinos que son gente de bien, muy pocos en el género hacen eso.
>
> *[… 56 replies skipped in excerpt …]*
>
> **K:** Ese sujeto es producto del mercadeo mas bestial de la historia de la música, canta mejor un mudo debajo del agua
>
> **L:** ​ @K Si hasta hay otros artistas de la talla de Bad que tienen mucho más talento que el.
>
> **M:** Y luego vende sus boletos en una fortuna, más del salario mínimo en México. Creo que es pura mercadotecnia ése señor.
>
> **N:** Ayy si ahora que hablo el conejo malo…me siento mejor después de la nueva ley fiscal “Big Beautiful Bill” de Trump…por Dios cuando vamos a entender esta señalización de virtud no sirve de nada.
>
> *[… 2 replies skipped in excerpt …]*
>
> **Q:** Tú lo has dicho, pocos en el genero, pero hay mucha música más allá del reggaeton y mucha gente alzando la  voz desde hace años sin tener el respaldo de disqueras multinacionales 😊
>
> *[… 6 replies skipped in excerpt …]*
>
> **X:** Y pa su bolsillo …
>
> **Y:** Él solo hace lo q la élite le ordena, es una marioneta illuminati
>
> *[… 13 replies skipped in excerpt …]*
>
> **AM:** Que ridiculo! Soy boricua y bad bunny lo que da es verguenza ajena🤦🏻‍♂️ acaso eso no es denigrar al que es original de un pais? Uñy mas triste es el que le cree to esta propaganda igual que calle 13, dos independentistas que viven del capitalismo en estados unidos con sus novias gringas😂
>
> *[… 1 reply skipped in excerpt …]*
>
> **AO:** ‘muy pocos en el género’ 🤷🤷
> Corrección: el único en el género (que defiende a su comunidad y no baja la cabeza ante las disqueras en Miami)
>
> **AP:** ​ @AO  JAJAJAJAJAJ CUANTA IGNORANCIA EN ESTAS NUEVAS GENERACIONES...EL EQUIPO DE MARKETINF DE BAD BUNNY BUSCA ESO, QUE SE CREAN TODO LO QUE HACE.
>
> *[… 12 replies skipped in excerpt …]*
>
> **BC:** El solo hace negocio con el dolar, es un hipocrita mas, millonarios hasta la medula, te imaginas hacer algo en su pais para que la gente no emigre, a que no...pues eso mas falso que judas.
>
> *[… 2 further replies in coded window; see full transcript in `critical_conversations.html` …]*

> **[English gloss]** A praises Benito for speaking up for immigrants and Latinos when few in the genre do. K calls him the product of the most ruthless marketing machine in music history; L agrees more talented peers exist. M points out his concert tickets cost more than a minimum wage in Mexico—pure marketing. N dismisses it as empty virtue signaling. Q notes many artists outside reggaeton have spoken out for years without multinational label backing. X and Y invoke profit and elite control; AM mocks 'pro-independence' stars profiting from US capitalism. When AO insists Bad Bunny is the only one who won't bow to Miami labels, AP laughs that making young fans believe that is literally what his marketing team is designed to achieve; BC concludes he only does business for the dollar.

### V. Listener Dependence & Standardization

#### 11. `X246` — *NUEVAYoL* — Bad Bunny
*'Te ganó la masa': converting a former critic and diagnosing herd conformity (Spanish)* — Verbatim key excerpt: 10 of 59 comments shown; window replies 72–129 of 166

**Codes:** `FALSE_DIFFERENCE`, `CONTROL` *(1 pass only: `DEPENDENCE`)* · **Development:** `EXTENDED_OTHER` · **First in:** `REPLY` · **Response:** `NONE` · **Critics:** `3` · **Shape:** `RESPONSIVE`

Speaker A recounts switching from hating Bad Bunny to admiring him after his public speech—a conversion that several commenters diagnose as managed PR and social conformity ('en la vida todo es un negocio deja de ser un borrego', 'Te gano la masa'). The exchange echoes Adorno's claim that mass-mediated consensus absorbs even former skeptics.

> **A:** Yo fuí, de esas personas que aborrecía a Bad Bunny! Pero al escuchar su discurso, al ver todas las formas de cuidar y proteger a los latinos, con el ❤ y mucho 🥚🥚, me saco el sombrero!!! Con este Sr!!! Por qué eso es lo que hace falta, seres humanos, con mucho 🥚🥚, valor 💪🏻 ,compromiso con el ser humano y con la tierra y defender la familia por sobre todas las cosas, todos somos humanos en este bello mundo 🌎 y tenemos que unirnos como un solo ser
>
> *[… 78 replies skipped in excerpt …]*
>
> **H:** Pero ha sido incongruente da discursos de orgullo sobre América Latina ( que ha sufrido la colonización y gentrificación) le da las gracias a Zara marca que invierte en armas del ejército Israel que ya se apropió de tierra ajena Palestina 🤷
>
> *[… 2 replies skipped in excerpt …]*
>
> **K:** Esa era la intención, en la vida todo es un negocio deja de ser un borrego
>
> *[… 9 replies skipped in excerpt …]*
>
> **U:** Buen discurso,pero ellos no son las personas adecuada para eso porque su música no lleva un buen mensaje
>
> **V:** Pues lamento decir que no fue algo preparado por el, más bien de la industria de entretenimiento que lo administra , de ellos fue la idea de lo que se presentó en el súper ball
>
> *[… 7 replies skipped in excerpt …]*
>
> **AD:** Se llama marketing 😢
>
> *[… 2 replies skipped in excerpt …]*
>
> **AG:** Coincido, aunque tampoco le compro eso del discurso salido del corazón: es estrategia comercial al fin y al cabo
>
> **AH:** Claro me imagino que con toda la plata que tiene cuando ve un latino en apuros y pasando hambre se baja de sus carros a ayudarlo y a darle comida y bebida jaja por Dios eso lo hace para quedar como una gran persona pero las grandes personas en realidad ayudan de verdad no con palabras si no con actos no te dejes engañar el es parte de la élite que nos quiere llevar a extinción
>
> *[… 8 replies skipped in excerpt …]*
>
> **AQ:** Te gano la masa
>
> *[… 14 replies skipped in excerpt …]*
>
> **BE:** Nunca lo aborresistes con tu propio criterio solo hiciste lo que la malloria asé seguir lo que los demás critican sin poner tu propio criterio

> **[English gloss]** A confesses they used to despise Bad Bunny, but after hearing his speech defending Latinos, they take their hat off to him. H flags inconsistency (Latin American anti-colonial pride alongside thanking Zara). K retorts: 'That was the intention; in life everything is a business, stop being a sheep.' V argues the Super Bowl presentation was devised by the entertainment industry managing him, not spontaneously by him. AD ('It's called marketing') and AG ('commercial strategy at the end of the day') reinforce the diagnosis, while AQ ('The crowd won you over') and BE ('You never hated him on your own judgment, you only followed what the majority said') turn the critique onto listener conformity itself.

#### 12. `X301` — *Golden* — HUNTR/X
*Corporate K-pop hype, FOMO, and moving on to the next trend* — Verbatim key excerpt: 7 of 49 comments shown; window replies 89–136 of 145

**Codes:** `SAMENESS`, `DEPENDENCE` · **Development:** `EXTENDED_OTHER` · **First in:** `REPLY` · **Response:** `NONE` · **Critics:** `2` · **Shape:** `RESPONSIVE`

Under an effusive awards-sweep top comment ('Debut of the year / Artist of the year'), critics call the soundtrack 'generic pop bs', note 'it's all a corporation', compare it to NewJeans and IVE, and—in Speaker AT's punchline—describe trend-driven listener dependence almost verbatim as FOMO chasing the next disposable hit.

> **A:** Debut of the year
> Artist of the year 
> Rookie of the year
>
> *[… 98 replies skipped in excerpt …]*
>
> **K:** How? Its generic pop bs. Looks like IA
>
> *[… 11 replies skipped in excerpt …]*
>
> **W:** And it's all a corporation
>
> *[… 18 replies skipped in excerpt …]*
>
> **AO:** Sounds like Newjeans and IVE
>
> *[… 2 replies skipped in excerpt …]*
>
> **AR:** You guys exaggerate with this show and music, whats so special and good about it, this a piece of nothing
>
> **AS:** ​ @AR yeah bro it's just a kids movie and u know the hate that's getting twords real life idols BC of this song and the movie
>
> **AT:** you normies will literally meatride anything subpar and when it dies you gonna move on to the next trend. FOMO is incredibly a dumb mindset
>
> *[… 1 further reply in coded window; see full transcript in `critical_conversations.html` …]*

### VI. Emergent Debates from the Whole-Conversation Sample

#### 13. `D124` — *Golden* — HUNTR/X
*Are the vocals real or synthetic? Reasoned two-sided debate with musical detail* — Full verbatim thread, 8 comments

**Emergent debate (`BOTH_SIDES`):** `single_reasons = ONE_SIDE` · **Topic:** `SONG` · **Manner:** `REASONS` · **Music:** `2` · **Critique:** `NONE` · **Shape:** `RESPONSIVE`

One of the 7 agreed emergent BOTH_SIDES debates in the 200-thread stratified random sample (dialogue-v1)—and one of the rare threads reaching MUSIC = 2. Neither side holds both positions alone, yet together speakers weigh claims of auto-tuned synthetic K-pop production against concrete facts about trained vocalists and songwriter EJAE's training history.

> **A:** The vocals are honestly insane
>
> **B:** And it's insane that this song is number one popular on the channel in one month
>
> **C:** Yea fr
>
> **D:** Welcome to kpop lmfao
>
> **E:** The vocals are honestly artificial
>
> **F:** ​ @E  
> It's basically K-Pop's signature = Auto-tune manipulation & synthetic vocals from beginning to end = https://youtu.be/9s5zKz-56-c?si=vYUXWg9rkfW1x1m3
>
> **A:**  @E they are real voices, believe it or not, even if they have auto tune
>
> **D:**  @E it’s all real lol they’re trained singers, esp rumi who named EJAE who wrote this song and was a kpop trainee who never debuted for like 20 years of her life so

#### 14. `D186` — *Sports car* — Tate McRae
*'Unique persona' vs. 'everyday 2000s pop': emergent debate in a fan thread* — Full verbatim thread, 18 comments

**Emergent debate (`BOTH_SIDES`):** `single_reasons = ONE_SIDE` · **Topic:** `ARTIST` · **Manner:** `REASONS / BOTH` · **Music:** `1` · **Critique:** `SAMENESS` · **Shape:** `RESPONSIVE`

Also drawn from the 200-thread random conversation sample (agreed emergent BOTH_SIDES debate + SAMENESS critique). Comparing Tate McRae's 'Sports car' to Sabrina Carpenter's 'Espresso', Speaker P claims Espresso is 'over generalized pop' while Sports car has a 'unique persona'—only for Speaker Q to deflate that distinction calmly from inside fandom: 'sports car is literally just your everyday 2000s inspired pop song. I love both...'

> **A:** THIS IS GOING TO BE HER ESPRESSO ☕️💖
>
> **B:** She already had her espresso (greedy)
>
> **C:** She had greedy
>
> **D:** Tate doesn't need an espresso, she got a sports car
>
> **E:** @ I just love your comment🫶🏼😍
>
> **F:** Frrrr
>
> **G:** You Broke Me First? Greedy? Exes?
>
> **H:** 10.35 you forgot ? Greedy..
> She needs deals with more producers !
> Overcome Canada, be more 2025 !
>
> **I:** Yes it is
>
> **E:** OMG YASSS SLAYY❤❤My mom already said that it’s so freaking PERFECT!!!So she loved the song(she’s not a fan of Tate)But i am😂❤❤
>
> **J:** YALL BETTER RUN THIS UP!!! PLEASE!!!
>
> **K:** More like 2 hands
>
> **L:** She’s not in that league. She’ll be a bad memory in a year.
>
> **M:** Nah
>
> **N:** GOD I HOPE SO
>
> **O:** Stop comparing Tate to Sabrina, they came from different backgrounds
>
> **P:** sports car beats the shit out of espresso. espresso is the definition of over generalized pop. sports car has a unique persona to it yet keeping a balance of pop
>
> **Q:** ​ @P  sports car is literally just your everyday 2000s inspired pop song. I love both but yall act like sports car song is this completely unique masterpiece or something

---

## All 7 Agreed Emergent Debates (`dialogue-v1`)

In the 200-thread stratified conversation sample, **0** threads showed emergent critique, **0** agreed threads showed emergent musical specificity, and **7** agreed threads reached two-sided reasoned debate (`thread_reasons = BOTH_SIDES` while no single comment argued both sides):

| Thread ID | Song | Topic | Manner | Thread Music | Thread Critique | Shape | Comments |
|---|---|---|---|---|---|---|---:|
| `D094` | The Fate of Ophelia | `SONG` | `BOTH` | `1L` | — | `SUSTAINED / RESPONSIVE` | 18 |
| `D111` | DtMF | `FANS` | `BOTH` | `1` | — | `RESPONSIVE` | 26 |
| `D124` | Golden | `SONG` | `REASONS` | `2` | — | `RESPONSIVE` | 8 |
| `D158` | BAILE INoLVIDABLE | `ARTIST / FANS` | `REASONS` | `1` | — | `RESPONSIVE` | 26 |
| `D183` | DtMF | `SONG` | `PERSONAL` | `1L` | — | `RESPONSIVE` | 17 |
| `D186` | Sports car | `ARTIST` | `REASONS / BOTH` | `1` | `SAMENESS` | `RESPONSIVE` | 18 |
| `D190` | Man I Need | `SONG` | `REASONS` | `1` | `SAMENESS` | `RESPONSIVE` | 26 |

---

## Complete Index of All 46 Built-in-Dialogue Critical Exchanges

Every exchange where both coding passes agreed that a second speaker developed or extended an earlier critique (`development = EXTENDED_OTHER` in both passes). Full speaker-lettered transcripts for all 46—and all 211 critical exchanges—are searchable in [`critical_conversations.html`](critical_conversations.html) and [`critical_conversations.json`](critical_conversations.json).

| ID | Song | Critique Codes (Both Passes) | Response | Scope | First In | Critics |
|---|---|---|---|---|---|---|
| `X010` | Man I Need | `SAMENESS` | `NONE` | Whole | `REPLY` | `2` |
| `X033` | like JENNIE | `SAMENESS` | `BOTH` | Whole | `REPLY` | `3` |
| `X045` | Sports car | `SAMENESS`, `FALSE_DIFFERENCE`, `PROMOTION`, `COMMODITY`, `CONTROL` | `BOTH` | Whole | `REPLY` | `3 / 2` |
| `X051` | like JENNIE | `SAMENESS` | `BOTH` | Window (856–886/886) | `REPLY` | `3` |
| `X075` | like JENNIE | `SAMENESS` | `NONE` | Window (294–343/393) | `REPLY` | `3` |
| `X078` | BAILE INoLVIDABLE | `SAMENESS` | `NONE` | Window (118–156/390) | `REPLY` | `2` |
| `X081` | VeLDÁ | `SAMENESS`, `PROMOTION`, `COMMODITY` | `PERSONAL` | Whole | `REPLY` | `2` |
| `X083` | Sports car | `SAMENESS` | `REASONS` | Window (119–173/256) | `REPLY` | `3` |
| `X086` | Man I Need | `SAMENESS`, `CONTROL`, `DEPENDENCE` | `NONE` | Window (13–54/54) | `REPLY` | `3` |
| `X088` | like JENNIE | `SAMENESS` | `PERSONAL` | Window (659–701/886) | `REPLY` | `2` |
| `X093` | Man I Need | `SAMENESS` | `NONE` | Window (41–79/79) | `REPLY` | `3` |
| `X095` | The Fate of Ophelia | `SAMENESS`, `COMMODITY` | `NONE` | Window (19–53/53) | `REPLY` | `3` |
| `X109` | like JENNIE | `SAMENESS` | `REASONS / BOTH` | Whole | `REPLY` | `3 / 2` |
| `X110` | like JENNIE | `CONTROL` *(+`LABOUR` 1p)* | `NONE` | Window (46–94/138) | `REPLY` | `2` |
| `X117` | VeLDÁ | `SAMENESS`, `DEPENDENCE` | `PERSONAL` | Whole | `REPLY` | `2` |
| `X122` | EoO | `SAMENESS` | `BOTH` | Whole | `REPLY` | `2` |
| `X132` | like JENNIE | `SAMENESS` | `BOTH / REASONS` | Whole | `REPLY` | `3` |
| `X134` | The Fate of Ophelia | `SAMENESS` | `PERSONAL / NONE` | Window (206–236/236) | `REPLY` | `2` |
| `X137` | Sports car | `SAMENESS` *(+`PROMOTION` 1p)* | `REASONS` | Window (154–191/191) | `REPLY` | `3` |
| `X156` | Sports car | `SAMENESS`, `FALSE_DIFFERENCE`, `CONTROL` | `NONE` | Whole | `REPLY` | `3` |
| `X165` | The Fate of Ophelia | `SAMENESS` | `NONE` | Whole | `REPLY` | `2` |
| `X172` | Ordinary | `SAMENESS`, `PROMOTION` | `NONE` | Window (1–32/63) | `REPLY` | `3` |
| `X181` | The Fate of Ophelia | `SAMENESS`, `COMMODITY` | `NONE` | Window (157–192/236) | `REPLY` | `3` |
| `X184` | Sports car | `CONTROL`, `LABOUR` | `REASONS` | Whole | `REPLY` | `3` |
| `X189` | BAILE INoLVIDABLE | `SAMENESS`, `PROMOTION`, `COMMODITY` | `PERSONAL` | Window (1–53/53) | `REPLY` | `3` |
| `X193` | BAILE INoLVIDABLE | `PROMOTION`, `COMMODITY` | `NONE` | Window (197–232/390) | `REPLY` | `2` |
| `X197` | The Fate of Ophelia | `SAMENESS`, `PROMOTION` | `NONE` | Window (316–374/421) | `REPLY` | `2` |
| `X201` | EoO | `SAMENESS` | `NONE` | Window (65–102/147) | `REPLY` | `3` |
| `X211` | NUEVAYoL | `FALSE_DIFFERENCE`, `PROMOTION`, `COMMODITY`, `CONTROL` | `NONE` | Window (47–103/160) | `REPLY` | `3` |
| `X218` | The Fate of Ophelia | `SAMENESS` | `NONE` | Whole | `REPLY` | `2` |
| `X222` | Sports car | `SAMENESS`, `COMMODITY`, `CONTROL` *(+`FALSE_DIFFERENCE` 1p)* | `BOTH` | Window (45–77/77) | `REPLY` | `3` |
| `X233` | like JENNIE | `SAMENESS`, `DEPENDENCE` *(+`PROMOTION` 1p)* | `PERSONAL` | Window (69–115/115) | `REPLY` | `3` |
| `X246` | NUEVAYoL | `FALSE_DIFFERENCE`, `CONTROL` *(+`DEPENDENCE` 1p)* | `NONE` | Window (72–129/166) | `REPLY` | `3` |
| `X252` | NUEVAYoL | `COMMODITY` *(+`CONTROL` 1p)* | `NONE` | Window (104–160/160) | `REPLY` | `2 / 3` |
| `X257` | like JENNIE | `PROMOTION`, `CONTROL` *(+`DEPENDENCE` 1p)* | `BOTH` | Whole | `TOP` | `3` |
| `X279` | like JENNIE | `SAMENESS` | `PERSONAL / BOTH` | Whole | `REPLY` | `3` |
| `X295` | like JENNIE | `SAMENESS` | `BOTH` | Window (16–64/64) | `REPLY` | `3` |
| `X296` | The Fate of Ophelia | `SAMENESS` | `NONE` | Window (282–299/299) | `REPLY` | `2` |
| `X301` | Golden | `SAMENESS`, `DEPENDENCE` | `NONE` | Window (89–136/145) | `REPLY` | `2` |
| `X309` | like JENNIE | `SAMENESS` | `NONE` | Window (344–393/393) | `REPLY` | `3` |
| `X331` | The Fate of Ophelia | `SAMENESS`, `COMMODITY` | `NONE` | Window (248–289/304) | `REPLY` | `2` |
| `X332` | BAILE INoLVIDABLE | `SAMENESS`, `FALSE_DIFFERENCE` | `NONE` | Window (112–154/230) | `REPLY` | `2` |
| `X335` | The Fate of Ophelia | `SAMENESS` | `NONE` | Whole | `TOP` | `2` |
| `X344` | The Fate of Ophelia | `SAMENESS` | `NONE` | Whole | `TOP` | `2` |
| `X347` | Sports car | `SAMENESS` *(+`FALSE_DIFFERENCE` 1p)* | `BOTH` | Window (33–68/256) | `REPLY` | `3 / 2` |
| `X350` | like JENNIE | `SAMENESS` | `PERSONAL` | Whole | `REPLY` | `3` |
