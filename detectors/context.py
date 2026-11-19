"""Shared judgement helpers for composites: negation, target frames, address, threads.

Every helper works on token indices of a normalised Comment, so a hit found on
either view can be judged. The word lists live in detectors/lexicons/<lang>.yaml.

* ``judging_language``: the language whose negators and clause breaks judge a hit,
  the comment's language when known (detectors/language.py).
* ``is_negated(comment, hit)``: en/es/pt look for a negator at most three tokens
  before the hit, inside the same clause, or a negating preposition right before
  it ("sin"); Korean looks after the stem (지 않, 지 못), for 안/못 before the
  predicate, and after a noun for 안/못 or absence (없다). Positive idioms are
  masked first.
* ``exemption_spans`` / ``attribution_spans``: token ranges governed by frames
  such as "unlike …" or "people who say …"; test a hit with ``inside``.
* ``same_clause``: whether two hits sit in one clause.
* ``addresses_second_person``: you / tú / você / 너, or a reply's leading mention.
* ``has_negator``: whether the comment negates anything.
* ``parent_cid`` and ``is_short_reply`` for thread structure.

Results are cached per comment (``Comment.memo``): concepts ask the same
questions of the same comment many times.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass
from pathlib import Path

import regex
import yaml

from detectors.cues import CueHit, compile_pattern
from detectors.normalize import PLACEHOLDERS, ROOT, Comment, fold_latin

LEXICON_DIR = Path(__file__).resolve().parent / "lexicons"
NEGATION_WINDOW = 3  # tokens before the hit
SHORT_REPLY_WORDS = 3
LATIN_LANGUAGES = ("en", "es", "pt")

_SENTENCE_BREAK = regex.compile(r"[.!?;:…¿¡\n]")
_FRAME_BREAK = regex.compile(r"[.!?;:…¿¡\n,]")  # a frame also ends at a comma

TokenSpan = tuple[int, int]  # token indices [start, end)


# --- Negation --------------------------------------------------------------------


def judging_language(comment: Comment, hit: CueHit) -> str:
    """The language whose negators and clause breaks judge a hit: Korean for a Korean
    pattern; otherwise the comment's language (``comment.language``, see
    detectors/language.py) when it is known; otherwise the hit's own language, which
    is "any" for a language-independent pattern such as an emoji class."""
    if hit.language == "ko":
        return "ko"
    return comment.language or hit.language


def is_negated(comment: Comment, hit: CueHit) -> bool:
    """Is the hit negated within its clause? ("didn't cry", "no lloré", "울지 않았어")"""
    return _memoized(comment, ("negated", hit), lambda: _negated(comment, hit))


def _negated(comment: Comment, hit: CueHit) -> bool:
    language = judging_language(comment, hit)
    if language == "ko":
        # Korean negation is read off the predicate; a Latin word or an emoji in a
        # Korean comment has none.
        return hit.language == "ko" and _negated_korean(comment, hit)
    if language == "any":
        # A language-independent hit in a comment of undetermined language: no negator
        # list is safe ("no" is Spanish and English "not", Portuguese "in the").
        return False
    return _negated_before(comment, hit, _lexicon(language))


def has_negator(comment: Comment) -> bool:
    """Does the comment contain a negator outside a positive idiom? Its language's
    negators, or those of en, es and pt when its language is undetermined; Korean
    안 / 못 as words, or 지 않 / 지 못 / 아니다."""
    if comment.language == "ko":
        lexicon = _lexicon("ko")
        idiom = _idiom_tokens(comment, lexicon)
        separate = (index for index, token in enumerate(comment.tokens) if token.text in lexicon.negators_before)
        after_stem = (
            comment.token_span("folded", *match.span())[0] for match in lexicon.negator_after.finditer(comment.folded)
        )
        return any(index not in idiom for index in (*separate, *after_stem))
    languages = (comment.language,) if comment.language in LATIN_LANGUAGES else LATIN_LANGUAGES
    for language in languages:
        lexicon = _lexicon(language)
        idiom = _idiom_tokens(comment, lexicon)
        if any(index not in idiom and lexicon.negator.fullmatch(token.text) for index, token in enumerate(comment.tokens)):
            return True
    return False


def _negated_before(comment: Comment, hit: CueHit, lexicon: _Lexicon) -> bool:
    """A negator at most NEGATION_WINDOW tokens before the hit in its clause, or a
    negating preposition directly before it ("sin autotune", "sin el autotune")."""
    if hit.token_start >= len(comment.tokens):
        return False
    clause_start, _ = clause_bounds(comment, hit.token_start, lexicon.language)
    idiom = _idiom_tokens(comment, lexicon)
    window = range(max(clause_start, hit.token_start - NEGATION_WINDOW), hit.token_start)
    if any(index not in idiom and lexicon.negator.fullmatch(comment.tokens[index].text) for index in window):
        return True
    clause_offset = comment.tokens[clause_start].start
    before = comment.folded[clause_offset : comment.tokens[hit.token_start].start]
    for pattern in lexicon.preposition_negators:
        match = pattern.search(before)
        if match and comment.token_span("folded", clause_offset + match.start(), clause_offset + match.end())[0] not in idiom:
            return True
    return False


def _negated_korean(comment: Comment, hit: CueHit) -> bool:
    """안 / 못 before the predicate; 지 않 / 지 못 / 아니다 after the stem; and after a
    noun only, a separate 안 / 못 or a word of absence (없다): "눈물이 안 나", "감동이
    하나도 없다", "감동없음". After a predicate a following 안 belongs to the next verb
    ("노래 좋은데 안 들어봤어")."""
    lexicon = _lexicon("ko")
    tokens = comment.tokens
    first = hit.token_start
    if first >= len(tokens):
        return False
    clause_start, clause_end = clause_bounds(comment, first, "ko")
    idiom = _idiom_tokens(comment, lexicon)
    text = comment.view(hit.view)
    hit_tokens = comment.tokens_of(hit.view)

    # 안 / 못 before the predicate: the token before the hit, or glued to the front of
    # the hit's token, also at the end of unspaced text ("이노래안좋아").
    glued = text[hit_tokens[first].start : hit.start]
    if first not in idiom and glued.endswith(tuple(lexicon.negators_before)):
        return True
    before = first - 1
    if before >= clause_start and before not in idiom and tokens[before].text in lexicon.negators_before:
        return True

    after = max(hit.token_end, first + 1)  # the first token after the hit's word
    last = min(clause_end, after + 2)
    rest = text[hit.end : hit_tokens[after - 1].end]  # the rest of the hit's word
    if first not in idiom:
        if _starts_with_absence(rest, lexicon.absence):  # "감동없음", "감동이없다"
            return True
        if _ends_as_noun(text[hit.start : hit.end], rest):
            for index in range(after, last):
                word = tokens[index].text
                if index not in idiom and (word in lexicon.negators_before or word.startswith(lexicon.absence)):
                    return True
    for match in lexicon.negator_after.finditer(comment.folded, tokens[first].start, tokens[last - 1].end):
        if comment.token_span("folded", *match.span())[0] not in idiom:
            return True
    return False


# A noun may carry a case particle ("눈물이"). A word with nothing after the hit is a
# noun unless it ends like a predicate: a verb ending, a connective, or an adnominal
# ending in ㄴ / ㄹ (좋은, 뻔한, 좋을); a bare noun ending in ㄴ / ㄹ is lost to this rule.
_CASE_PARTICLES = ("이", "가", "은", "는", "을", "를", "도", "만", "조차", "까지", "마저", "이나")
_PREDICATE_FINAL_SYLLABLES = frozenset("다요어아해고지데네음함임서면게죠니야")


def _starts_with_absence(rest: str, absence: tuple[str, ...]) -> bool:
    """Is the rest of the hit's word a word of absence, perhaps after one particle?"""
    return rest.startswith(absence) or (rest[:1] in _CASE_PARTICLES and rest[1:].startswith(absence))


def _ends_as_noun(matched: str, rest: str) -> bool:
    return rest in _CASE_PARTICLES or (rest == "" and not _ends_like_predicate(matched))


def _ends_like_predicate(matched: str) -> bool:
    final = matched[-1:]
    if not "가" <= final <= "힣":
        return False
    final_consonant = (ord(final) - ord("가")) % 28
    return final in _PREDICATE_FINAL_SYLLABLES or final_consonant in (4, 8)  # ㄴ, ㄹ


def _idiom_tokens(comment: Comment, lexicon: _Lexicon) -> set[int]:
    def covered() -> frozenset[int]:
        tokens = set()
        for pattern in lexicon.idioms:
            for match in pattern.finditer(comment.folded):
                start, end = comment.token_span("folded", *match.span())
                tokens.update(range(start, end))
        return frozenset(tokens)

    return _memoized(comment, ("idioms", lexicon.language), covered)


# --- Clauses ---------------------------------------------------------------------


def clause_bounds(
    comment: Comment, token_index: int, language: str, commas: bool = False
) -> TokenSpan:
    """Token range of the clause holding ``token_index``.

    A clause breaks at sentence punctuation and newlines (and commas if asked),
    and before a contrastive conjunction of the language ("but", "pero", "mas");
    in Korean also after a word ending in the contrastive -지만, or in -ㄴ데 before a
    word with a topic particle ("노래는 좋은데 | 영화는 별로"). ``language`` "any" uses the
    conjunctions of en, es and pt together.
    """
    tokens = comment.tokens
    if not tokens:
        return 0, 0
    token_index = min(token_index, len(tokens) - 1)
    broken = _clause_breaks(comment, language, commas)
    start = token_index
    while start > 0 and not broken[start - 1]:
        start -= 1
    end = token_index + 1
    while end < len(tokens) and not broken[end - 1]:
        end += 1
    return start, end


def _clause_breaks(comment: Comment, language: str, commas: bool) -> list[bool]:
    """For each gap between token i and token i + 1: does a clause break there?"""

    def compute() -> list[bool]:
        tokens = comment.tokens
        breaks = _FRAME_BREAK if commas else _SENTENCE_BREAK
        conjunctions = _conjunctions(language)
        return [
            bool(breaks.search(comment.folded[tokens[left].end : tokens[left + 1].start]))
            or conjunctions.fullmatch(tokens[left + 1].text) is not None
            or (language == "ko" and _korean_contrast(tokens[left].text, tokens[left + 1].text))
            for left in range(len(tokens) - 1)
        ]

    return _memoized(comment, ("clause_breaks", language, commas), compute)


# Korean joins contrasting clauses with a verb ending, not a separate word: -지만
# ("but") always contrasts; -ㄴ데 (좋은데, 듣는데, 노래인데) contrasts only in the frame
# "X는 …ㄴ데 Y는 …", with a topic particle on the next word ("노래는 좋은데 | 영화는
# 별로"); otherwise it gives the background to what follows ("개봉했는데 반응 좋았음").
_KOREAN_BUT = regex.compile("지만$")
_KOREAN_WHILE = regex.compile("[" + "".join(chr(ord("가") + 28 * index + 4) for index in range(19 * 21)) + "]데$")
_KOREAN_TOPIC = regex.compile("[은는]$")


def _korean_contrast(word: str, next_word: str) -> bool:
    if _KOREAN_BUT.search(word):
        return True
    return bool(_KOREAN_WHILE.search(word)) and bool(_KOREAN_TOPIC.search(next_word))


def same_clause(comment: Comment, hit: CueHit, other: CueHit) -> bool:
    start, end = clause_bounds(comment, hit.token_start, judging_language(comment, hit))
    return start <= other.token_start < end


@functools.cache
def _conjunctions(language: str) -> regex.Pattern:
    languages = LATIN_LANGUAGES if language == "any" else (language,)
    return regex.compile("|".join(f"(?:{_lexicon(lang).clause_breaks.pattern})" for lang in languages))


# --- Target frames -----------------------------------------------------------------


def exemption_spans(comment: Comment) -> list[TokenSpan]:
    """Spans set apart from this song: "unlike …", "a diferencia de …", "…와 달리"."""
    return _frame_spans(comment, "exemption")


def attribution_spans(comment: Comment) -> list[TokenSpan]:
    """Spans saying what other people say: "people who call this …", "los que dicen …"."""
    return _frame_spans(comment, "attribution")


def inside(hit: CueHit, spans: list[TokenSpan]) -> bool:
    return any(start <= hit.token_start and hit.token_end <= end for start, end in spans)


def _frame_spans(comment: Comment, kind: str) -> list[TokenSpan]:
    """en/es/pt frames govern the rest of their clause after the trigger; Korean
    frames govern the clause before the trigger, including the trigger's first token."""
    return list(_memoized(comment, ("frames", kind), lambda: _find_frame_spans(comment, kind)))


def _find_frame_spans(comment: Comment, kind: str) -> list[TokenSpan]:
    """A Latin frame's clause ends where the comment's language says (the frame's own
    language if the comment's is not en/es/pt)."""
    spans = set()
    for language in (*LATIN_LANGUAGES, "ko"):
        clause_language = comment.language if comment.language in LATIN_LANGUAGES and language != "ko" else language
        for pattern in getattr(_lexicon(language), kind):
            for match in pattern.finditer(comment.folded):
                first, last = comment.token_span("folded", *match.span())
                if language == "ko":
                    start, _ = clause_bounds(comment, first, language, commas=True)
                    spans.add((start, first + 1))
                elif last > first:
                    _, end = clause_bounds(comment, last - 1, clause_language, commas=True)
                    if end > last:
                        spans.add((last, end))
    return sorted(spans)


# --- Address and threads ------------------------------------------------------------


def addresses_second_person(comment: Comment) -> bool:
    """A second-person word in any language, or a reply's leading @mention."""
    return comment.addressed or bool(second_person_tokens(comment))


def second_person_tokens(comment: Comment) -> list[int]:
    """Indices of the second-person words (you / tú / você / 너…), so a concept can
    ask whether one clause addresses someone (``clause_bounds``)."""

    def find() -> list[int]:
        korean = _lexicon("ko").second_person
        return [
            index
            for index, token in enumerate(comment.tokens)
            if korean.match(token.text)
            or any(_lexicon(lang).second_person.fullmatch(token.text) for lang in LATIN_LANGUAGES)
        ]

    return list(_memoized(comment, ("second_person",), find))


def parent_cid(cid: str) -> str | None:
    """A reply's cid is "<parent cid>.<suffix>"; top-level comments have no parent."""
    return cid.split(".", 1)[0] if "." in cid else None


def is_short_reply(comment: Comment, max_words: int = SHORT_REPLY_WORDS) -> bool:
    """A reply of at most ``max_words`` words (placeholders not counted) and no question."""
    words = [token for token in comment.tokens if token.text not in PLACEHOLDERS]
    return comment.is_reply and len(words) <= max_words and not regex.search(r"[?¿]", comment.plain)


# --- Per-comment cache ------------------------------------------------------------------


def _memoized(comment: Comment, key: tuple, compute):
    """``compute()`` once per comment and key; concepts ask the same questions many times."""
    if key not in comment.memo:
        comment.memo[key] = compute()
    return comment.memo[key]


# --- Lexicons -------------------------------------------------------------------------

_KEYS = {
    "latin": {
        "negators", "preposition_negators", "clause_breaks", "idioms", "exemption", "attribution", "second_person",
    },
    "ko": {
        "negators_before", "negators_after", "absence", "clause_breaks", "idioms", "exemption",
        "attribution", "second_person",
    },
}


@dataclass(frozen=True)
class _Lexicon:
    language: str
    clause_breaks: regex.Pattern  # whole token
    idioms: tuple[regex.Pattern, ...]
    exemption: tuple[regex.Pattern, ...]
    attribution: tuple[regex.Pattern, ...]
    second_person: regex.Pattern  # whole token (en/es/pt) or token start (ko)
    negator: regex.Pattern | None = None  # en/es/pt: whole token
    # en/es/pt: each matches a preposition (and determiner) ending right before the hit
    preposition_negators: tuple[regex.Pattern, ...] = ()
    negators_before: frozenset[str] = frozenset()  # ko
    negator_after: regex.Pattern | None = None  # ko
    absence: tuple[str, ...] = ()  # ko: a word beginning with one, after a noun, says it is absent


@functools.cache
def _lexicon(language: str) -> _Lexicon:
    return load_lexicon(language)


def load_lexicon(language: str, directory: Path = LEXICON_DIR) -> _Lexicon:
    """Load and check one language's lexicon; ValueError names the file and entry."""
    path = directory / f"{language}.yaml"
    where = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    expected = _KEYS["ko" if language == "ko" else "latin"]
    if not isinstance(data, dict) or set(data) != expected:
        found = sorted(data) if isinstance(data, dict) else data
        raise ValueError(f"{where}: expected exactly the keys {sorted(expected)}, found {found}")

    def entries(key: str) -> list[str]:
        values = data[key] or []
        for index, value in enumerate(values):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{where}, {key}[{index}]: entries must be quoted strings")
        return [fold_latin(value) for value in values]

    def tokens(key: str) -> regex.Pattern:
        return _alternation(entries(key), f"{where}, {key}")

    def searches(key: str) -> tuple[regex.Pattern, ...]:
        compiled = []
        for index, value in enumerate(entries(key)):
            try:
                compiled.append(compile_pattern(value, language))
            except ValueError as error:
                raise ValueError(f"{where}, {key}[{index}] '{value}': {error}") from None
        return tuple(compiled)

    common = dict(
        language=language,
        clause_breaks=tokens("clause_breaks"),
        idioms=searches("idioms"),
        exemption=searches("exemption"),
        attribution=searches("attribution"),
        second_person=tokens("second_person"),
    )
    if language == "ko":
        return _Lexicon(
            **common,
            negators_before=frozenset(entries("negators_before")),
            absence=tuple(entries("absence")),
            negator_after=_alternation(
                [value.replace(" ", r"\s") for value in entries("negators_after")],
                f"{where}, negators_after",
            ),
        )
    preposition_negators = tuple(
        regex.compile(pattern.pattern + r"\s+$") for pattern in searches("preposition_negators")
    )
    return _Lexicon(**common, negator=tokens("negators"), preposition_negators=preposition_negators)


def _alternation(values: list[str], where: str) -> regex.Pattern:
    for index, value in enumerate(values):
        try:
            regex.compile(value)
        except regex.error as error:
            raise ValueError(f"{where}[{index}] '{value}': invalid regex: {error}") from None
    return regex.compile("|".join(f"(?:{value})" for value in values))
