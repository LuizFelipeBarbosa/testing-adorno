"""Shared judgement helpers for composites: negation, target frames, address, threads.

Every helper works on token indices of a normalised Comment, so a hit found on
either view can be judged. The word lists live in detectors/lexicons/<lang>.yaml.

* ``is_negated(comment, hit)``: en/es/pt look for a negator at most three tokens
  before the hit, inside the same clause; Korean looks after the stem (지 않, 지 못)
  and for 안/못 before the predicate. Positive idioms are masked first.
* ``exemption_spans`` / ``attribution_spans``: token ranges governed by frames
  such as "unlike …" or "people who say …"; test a hit with ``inside``.
* ``same_clause``: whether two hits sit in one clause.
* ``addresses_second_person``: you / tú / você / 너, or a reply's leading mention.
* ``parent_cid`` and ``is_short_reply`` for thread structure.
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


def is_negated(comment: Comment, hit: CueHit) -> bool:
    """Is the hit negated within its clause? ("didn't cry", "no lloré", "울지 않았어")"""
    if hit.language == "ko":
        return _negated_korean(comment, hit)
    languages = LATIN_LANGUAGES if hit.language == "any" else (hit.language,)
    return any(_negated_before(comment, hit, _lexicon(language)) for language in languages)


def _negated_before(comment: Comment, hit: CueHit, lexicon: _Lexicon) -> bool:
    if hit.token_start >= len(comment.tokens):
        return False
    clause_start, _ = clause_bounds(comment, hit.token_start, lexicon.language)
    idiom = _idiom_tokens(comment, lexicon)
    window = range(max(clause_start, hit.token_start - NEGATION_WINDOW), hit.token_start)
    return any(
        index not in idiom and lexicon.negator.fullmatch(comment.tokens[index].text)
        for index in window
    )


def _negated_korean(comment: Comment, hit: CueHit) -> bool:
    lexicon = _lexicon("ko")
    tokens = comment.tokens
    first = hit.token_start
    if first >= len(tokens):
        return False
    clause_start, clause_end = clause_bounds(comment, first, "ko")
    idiom = _idiom_tokens(comment, lexicon)

    # 안 / 못 before the predicate: glued to the front of the hit's token, or the token before it.
    hit_token = comment.tokens_of(hit.view)[first]
    glued = comment.view(hit.view)[hit_token.start : hit.start]
    if first not in idiom and glued in lexicon.negators_before:
        return True
    before = first - 1
    if before >= clause_start and before not in idiom and tokens[before].text in lexicon.negators_before:
        return True

    # A separate 안 / 못 after a noun ("눈물이 안 나"), or 지 않 / 지 못 after the stem,
    # from the hit's token through the next two tokens.
    last = min(clause_end, max(hit.token_end, first + 1) + 2)
    if any(index not in idiom and tokens[index].text in lexicon.negators_before for index in range(first + 1, last)):
        return True
    for match in lexicon.negator_after.finditer(comment.folded, tokens[first].start, tokens[last - 1].end):
        if comment.token_span("folded", *match.span())[0] not in idiom:
            return True
    return False


def _idiom_tokens(comment: Comment, lexicon: _Lexicon) -> set[int]:
    covered = set()
    for pattern in lexicon.idioms:
        for match in pattern.finditer(comment.folded):
            start, end = comment.token_span("folded", *match.span())
            covered.update(range(start, end))
    return covered


# --- Clauses ---------------------------------------------------------------------


def clause_bounds(
    comment: Comment, token_index: int, language: str, commas: bool = False
) -> TokenSpan:
    """Token range of the clause holding ``token_index``.

    A clause breaks at sentence punctuation and newlines (and commas if asked),
    and before a contrastive conjunction of the language ("but", "pero", "mas").
    """
    tokens = comment.tokens
    if not tokens:
        return 0, 0
    token_index = min(token_index, len(tokens) - 1)
    breaks = _FRAME_BREAK if commas else _SENTENCE_BREAK
    conjunctions = _conjunctions(language)

    def broken(left: int) -> bool:
        gap = comment.folded[tokens[left].end : tokens[left + 1].start]
        return bool(breaks.search(gap)) or conjunctions.fullmatch(tokens[left + 1].text) is not None

    start = token_index
    while start > 0 and not broken(start - 1):
        start -= 1
    end = token_index + 1
    while end < len(tokens) and not broken(end - 1):
        end += 1
    return start, end


def same_clause(comment: Comment, hit: CueHit, other: CueHit) -> bool:
    language = "en" if hit.language == "any" else hit.language
    start, end = clause_bounds(comment, hit.token_start, language)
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
    spans = set()
    for language in (*LATIN_LANGUAGES, "ko"):
        for pattern in getattr(_lexicon(language), kind):
            for match in pattern.finditer(comment.folded):
                first, last = comment.token_span("folded", *match.span())
                if language == "ko":
                    start, _ = clause_bounds(comment, first, language, commas=True)
                    spans.add((start, first + 1))
                elif last > first:
                    _, end = clause_bounds(comment, last - 1, language, commas=True)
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
    korean = _lexicon("ko").second_person
    return [
        index
        for index, token in enumerate(comment.tokens)
        if korean.match(token.text)
        or any(_lexicon(lang).second_person.fullmatch(token.text) for lang in LATIN_LANGUAGES)
    ]


def parent_cid(cid: str) -> str | None:
    """A reply's cid is "<parent cid>.<suffix>"; top-level comments have no parent."""
    return cid.split(".", 1)[0] if "." in cid else None


def is_short_reply(comment: Comment, max_words: int = SHORT_REPLY_WORDS) -> bool:
    """A reply of at most ``max_words`` words (placeholders not counted) and no question."""
    words = [token for token in comment.tokens if token.text not in PLACEHOLDERS]
    return comment.is_reply and len(words) <= max_words and not regex.search(r"[?¿]", comment.plain)


# --- Lexicons -------------------------------------------------------------------------

_KEYS = {
    "latin": {"negators", "clause_breaks", "idioms", "exemption", "attribution", "second_person"},
    "ko": {"negators_before", "negators_after", "clause_breaks", "idioms", "exemption", "attribution", "second_person"},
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
    negators_before: frozenset[str] = frozenset()  # ko
    negator_after: regex.Pattern | None = None  # ko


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
            negator_after=_alternation(
                [value.replace(" ", r"\s") for value in entries("negators_after")],
                f"{where}, negators_after",
            ),
        )
    return _Lexicon(**common, negator=tokens("negators"))


def _alternation(values: list[str], where: str) -> regex.Pattern:
    for index, value in enumerate(values):
        try:
            regex.compile(value)
        except regex.error as error:
            raise ValueError(f"{where}[{index}] '{value}': invalid regex: {error}") from None
    return regex.compile("|".join(f"(?:{value})" for value in values))
