# Writing detector patterns

How to add cue patterns and concept detectors. The machinery is in `detectors/`:
`normalize.py` (text to views), `language.py` (the comment's language), `cues.py`
(pattern store and loader), `context.py` (negation, frames, address, threads),
`composites.py` (the concept registry),
`concepts_part1.py` and `concepts_part2.py` (the concept detectors). Read
`docs/concepts.md` for what each concept counts and does not count.

## What your patterns see

Patterns never run on the raw comment. They run on its normalised views:

- `folded` (the default): case-folded; accents removed from Latin letters but
  `ñ` and `ç` kept (`canción` → `cancion`, `não` → `nao`); runs of 3+ equal
  characters squeezed to 2 (`sooooo` → `soo`, `!!!!` → `!!`); curly apostrophes
  turned into `'`.
- `plain`: the same without accent folding and squeezing.

Both views replace things with placeholder tokens. Match the token, not the
original:

| Token | Replaces |
|---|---|
| `<laugh>`, `<cry>` | Korean ㅋㅋ / ㅎㅎ and ㅠㅠ / ㅜㅜ runs |
| `<emoji_pos>` | any heart (also ♡ and `<3`), 🔥 😍 🥰 🤩 😘 👏 🙌 💯 👑 (codebook rule 6) |
| `<emoji_neg>` | 🤮 🤢 👎 💩 😴 🗑️ |
| `<emoji_cry>` | 😭 😢 🥹 😿 🥲 |
| `<emoji_laugh>` | 😂 🤣 😹 😆 💀 ☠️ |
| `<emoji_flag>` | flags |
| `<emoji_other>` | every other emoji |
| `<time>` | timestamps such as `1:23`, `01:02:03` |
| `<url>`, `<mention>` | links; an @handle inside the text |
| `<title>`, `<artist>` | this song's own title and artist names (see `title_artist_masks.csv`) |

A reply's leading @handle is removed (and remembered as `comment.addressed`).
Title masking means `golden` in a comment on "Golden" reads `<title>`; on any
other song it stays `golden`. Hangul spellings are masked too (골든, 헌트릭스,
돈세이유럽미); a one-syllable Hangul name is masked only standing alone or with
one particle (진, 진이, not 진짜). A few aliases are masked only in comments not
written in English (see the next section): "Bad" for Bad Bunny ("Bad es el
mejor"), which in English is the adjective.

## The language of the comment

`normalize` decides once which language a comment is written in
(`comment.language`, rule in `detectors/language.py`):

1. `ko` if the comment has Hangul syllables and at least as many of them as Latin
   letters (placeholders not counted);
2. otherwise `en`, `es` or `pt`, whichever has the most function words from short
   lists of words frequent in that language and rare in the other two ("the",
   "is", "you"; "el", "es", "pero"; "o", "não", "muito"), if one has strictly more;
3. otherwise `None` (undetermined: short comments, emoji, names, other languages).

This language, not the language a pattern is filed under, decides the negators
and clause breaks that judge every hit in the comment
(`context.judging_language`): a Korean pattern's hit is always judged as Korean;
any other hit is judged in the comment's language when it is known, else in its
own language. So a Portuguese pattern firing on a Spanish comment ("no es
bonita") meets Spanish negators, and an emoji in a Portuguese comment ("tô no
clima ❤") never meets the Spanish and English "no". A language-independent hit
(an emoji class) in a comment of undetermined language is never negated; in a
Korean comment, Latin-script and emoji hits are never negated. Hits are still
attributed to the language their pattern is filed under.

## The YAML format

One file per atomic cue in `detectors/cues/`, named after the cue
(`sameness_word.yaml`). Under each language key (`en`, `es`, `pt`, `ko`, and
`any` for language-independent cues such as emoji tokens) a list of entries.
Each entry needs a `pattern`, at least one `match` and at least one `no_match`
example, written as raw comment text:

```yaml
description: The commenter reports crying or tears.

en:
  - pattern: cr(y|ies|ied|ying)
    match: ["I cried through the whole thing", "crying rn"]
    no_match: ["crystal clear vocals"]
es:
  - pattern: llor*                 # a * ending a word is a stem: llorar, lloré, llorando
    match: ["Lloré con esta canción"]
    no_match: ["la lluvia no para"]
ko:
  - pattern: 울(었|어|면서|컥|지)   # Korean matches as a substring
    match: ["이 노래 들으면서 펑펑 울었어요"]
    no_match: ["어울려요"]
any:
  - pattern: <emoji_cry>
    view: plain                   # optional: run on the plain view
    match: ["😭"]
    no_match: ["😂"]
    note: optional free text
```

Optional keys: `view` (`folded` or `plain`), `note`, `no_boundary: <reason>`,
`context: <reason>` (Korean only), and `status:` at file level (e.g. `draft`).

### Splitting a cue by language

So that writers of different languages never edit the same file, a cue can be
split. `weeping.yaml` keeps the description (and `status`), and may hold nothing
else. Each `weeping.<lang>.yaml` (lang one of `en`, `es`, `pt`, `ko`, `any`)
holds that language's entries as a **YAML list at top level**, with no language
key and no description:

```yaml
# detectors/cues/weeping.es.yaml
- pattern: llor*
  match: ["Lloré con esta canción"]
  no_match: ["la lluvia no para"]
```

The loader merges the files into one cue; every check below applies unchanged,
and errors name the file the entry is in (`detectors/cues/weeping.es.yaml,
es[0] ...`). It rejects a language file written as a mapping (`es:` on top), a
language file without its `<cue>.yaml`, an unknown language suffix, and the
same language defined both in `<cue>.yaml` and in `<cue>.<lang>.yaml` (the
error names both files). Both forms can be mixed across cues and languages.

## What the loader enforces

`python -m detectors.cues` loads every file and stops at the first broken rule,
naming the file and entry (`detectors/cues/weeping.yaml, en[2] 'tears': ...`).

- **Whole words, always.** Do not write `\b`. Every en/es/pt/any pattern (and any
  ko pattern without Hangul) is wrapped so that no letter, combining mark, digit
  or underscore touches it, and nothing matches inside a placeholder:
  `basic` does not match `basically`, `art` not `artist`, `like` not `likes`.
- **Stems are explicit.** `llor*` means "llor plus any letters". The `*` after a
  letter is never the regex star; a stem needs at least 3 letters. Beware stems
  that cross languages: `chor*` would match English "chorus".
- **A space matches any whitespace**, including the newline that ends a line.
- **Korean** patterns match as substrings (particles attach to words) and must
  contain at least two syllables in every match. A one-syllable pattern needs
  `context: <why it is safe>`.
- **Opting out of the boundary** needs `no_boundary: <reason>`. Every opt-out
  and every Korean `context` is listed by `python -m detectors.cues` and in
  `summary.json`.
- **Examples are tested.** Every `match` example must match and every
  `no_match` example must not, after normalisation.
- **Rejected outright:** invalid regex (the old loader skipped them silently);
  a pattern that can match the empty string; a duplicate pattern within one cue
  and language; upper-case letters (text is case-folded); inline flags such as
  `(?i)`, named groups, backreferences; emoji or ㅋ/ㅠ characters (use the
  tokens); unknown `<placeholders>`; three repeated letters on the folded view
  (write `so+`); unknown keys (a typo like `no_mach` fails); unquoted
  `no`/`yes`/`on` (YAML reads them as booleans).

## Turning cues into a concept

A concept is a plain function in `detectors/concepts_part1.py` (concepts 1-11)
or `detectors/concepts_part2.py` (concepts 12-17), registered with
`register(key, detector)` into `REGISTRY` in `detectors/composites.py`. The keys
are exactly the yardstick keys the scorer matches on (`yardstick.PREDICATES`):
`4_emotional_release`, `9_asserting_difference`, ..., and for concept 17 one
detector per element, `17_element_VOICE`, `17_element_MELODY`,
`17_element_RHYTHM`, `17_element_INSTR`, `17_element_HARMONY`,
`17_element_FORM`, `17_element_LYRICS`. Registering a key twice is an error.
It gets the normalised
comment, its cue hits, and for a reply the parent's comment and hits. Each hit
carries `cue`, `language`, `index`, `view`, character offsets and a token span.
The worked example:

```python
def emotional_release(comment, hits, parent=None, parent_hits=()):
    weeping = cue_hits(hits, "weeping")
    if not weeping:
        return False
    attributed = attribution_spans(comment)
    laughter = cue_hits(hits, "laughter")
    return any(
        not is_negated(comment, hit)                                   # "I didn't cry"
        and not inside(hit, attributed)                                # "people who say they cried"
        and not any(same_clause(comment, hit, l) for l in laughter)    # "I'm crying 💀 these comments"
        for hit in weeping
    )
```

Helpers in `detectors/context.py`:

- `is_negated(comment, hit)`, judged in `judging_language(comment, hit)`:
  - en/es/pt: a negator at most three tokens before the hit in the same clause,
    or a negating preposition directly before it (Spanish `sin`, which negates
    only the noun phrase it governs: "sin autotune", "sin el autotune", not "sin
    palabras, la mejor"; lexicon key `preposition_negators`);
  - Korean: `안` / `못` before the predicate (its own token, or glued to the front
    of the hit's word, also in unspaced text: "이노래안좋아"); `지 않` / `지 못` /
    `아니다` after the stem; and, only after a noun (the hit plus at most a case
    particle, or a bare word not ending like a predicate), a separate `안` / `못`
    or a word of absence (`없다`, lexicon key `absence`): "눈물이 안 나", "감동이
    하나도 없다", "감동없음". After a predicate a following `안` belongs to the
    next verb ("노래 좋은데 안 들어봤어").
  Positive idioms (`never gets old`, `can't stop`, `no me canso de`, `não canso
  de`, `눈물 없이 못`) are masked first.
- `attribution_spans(comment)`, `exemption_spans(comment)` and `inside(hit, spans)`:
  is the cue inside "people who call this …" / "los que dicen …" / "…라는 사람",
  or inside "unlike …" / "a diferencia de …" / "…와 달리"?
- `same_clause(comment, hit, other)`, `clause_bounds(comment, index, language)`: a
  clause ends at `. ! ? ; :`, a newline, or before a contrastive conjunction of
  the language ("but / pero / mas / porém / 하지만"); in Korean also after a word
  ending in `-지만`, or in `-ㄴ데` before a word with a topic particle ("노래는
  좋은데 | 영화는 별로"; "개봉했는데 반응 좋았음" stays one clause). Pass
  `judging_language(comment, hit)` as the language.
- `has_negator(comment)`: any negator of the comment's language in the comment.
- `addresses_second_person(comment)`: you / tú / você / 너…, or a reply's leading mention.
- `parent_cid(cid)`, `is_short_reply(comment)` for thread structure.

The word lists are seeds in `detectors/lexicons/<lang>.yaml`; extend them there.
A detector must return False for an empty comment with no hits. Replace the
`not_written(...)` stub in your concept's `register(...)` line with the
function, keeping the key; the runner skips stubs.

## Running

```
.venv/bin/python -m detectors.cues            # loader checks and opt-out list
.venv/bin/python run_detectors.py             # whole corpus, ~35 s on 10 cores
.venv/bin/python -m pytest nlp_pipeline/tests/test_detectors.py -q
```

`run_detectors.py` spreads the corpus over worker processes (`--jobs`, default
one per CPU; the output does not depend on the number). Each pattern runs on its
own; a pattern whose every match contains a Hangul syllable is skipped on text
without one. It writes `reports/generated/detectors/pattern_counts.csv` (one
row per pattern with its corpus hit count; dead patterns show 0),
`comment_concepts.csv` and `summary.json`. Read your dead patterns: a pattern
that never fires is either wrong or not how people write.

## What the framework prevents, and what it cannot

From `reports/pipeline_defects.md`:

| Old defect | Now |
|---|---|
| Patterns matched inside words (§7, §9: "true art" in "true artist", `likes?` on "like") | Prevented: one boundary wrapper on every pattern |
| "Optional" suffixes still demanded trailing whitespace (§8) | Prevented in the common case: no trailing-space idiom is needed when the boundary is implicit |
| Invalid regexes dropped silently, `(?-i)` documented but invalid (§20) | Prevented: load fails, naming the entry; inline flags rejected |
| 119 of 178 patterns never matched and nobody noticed (§10) | Made loud: per-pattern corpus counts, zeros included |
| Handle fragments and zero-width characters left in the text (§12, §13) | Prevented: handle cut using thread authors; format characters removed |
| Curly apostrophes defeated patterns (§16) | Prevented: apostrophes unified |
| English only (§2) | Each language has its own list, and Korean is normalised safely |
| Comment-wide negation, literal negation strings (§5, §18) | Replaced by clause-scoped negation; the lexicons are still yours to extend |

What it cannot do for you:

- **Meaning.** A cue word that fits a concept but means something else
  ("mid 00s", "crying" meaning laughing) is caught only if you write the
  exclusion. Run your patterns and read the hits.
- **Target.** Whether "generic" is about this song or about a commenter, a city
  or a film is judgement. The frames and second-person helpers are aids, with
  seed lists only; most target errors in the old rules (§6) had no frame word.
- **Negation beyond the window.** "It's not the typical cookie-cutter pop" is
  caught (the negator is three tokens before the hit); "not exactly what I'd call cookie-cutter"
  is not. Concessions and irony are not modelled.
- **Spam and templates** (§1) are counted as what they say; repetition is
  measured separately (concept 2).
- **Language of the comment** decides negation and clause breaks (see above), but
  not which patterns run: every pattern runs on every comment, and Spanish and
  Portuguese share words. A word that means something else in another language
  ("outro", "corpo", "Bad") needs its own exclusion in the pattern or a mask.
