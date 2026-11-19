"""Turn one raw comment into the views that cue patterns match against.

``normalize`` runs these steps in this order (the order matters):

1. Replies only: remove the leading @mention (after any invisible characters).
2. Replace Korean laughter and crying runs (ㅋㅋ, ㅎㅎ, ㅠㅠ, ㅜㅜ) with ``<laugh>`` and
   ``<cry>``. This must happen before NFKC, which rewrites these compatibility
   jamo into conjoining jamo that can fuse with each other (ㅇ + ㅠ becomes 유).
3. Replace emoji with class tokens (``<emoji_pos>``, ``<emoji_cry>``, ...). This
   runs before zero-width removal so that ZWJ sequences (❤️‍🔥) stay whole.
4. Remove zero-width and other format characters; unify apostrophes to '.
5. NFKC everywhere except on compatibility jamo, then case-fold.
6. Replace URLs, other @mentions and timestamps with placeholders.
7. Mask the comment's own song title and artist names as ``<title>``/``<artist>``.
   Then decide the comment's language (``detectors.language``); a few aliases are
   masked only outside English ("Bad" for Bad Bunny, an English word otherwise).
8. Collapse whitespace (a run containing a newline becomes one newline, which
   later counts as a clause break). This is the ``plain`` view.
9. The ``folded`` view (the default for patterns) also folds accents on Latin
   letters, keeping ñ and ç, and squeezes runs of 3+ equal characters to 2.

Hangul syllables are never decomposed: accent folding only touches Latin letters.
Both views tokenise into the same number of tokens, so a token index means the
same word in either view.
"""

from __future__ import annotations

import bisect
import csv
import functools
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, NamedTuple

import emoji
import regex

from detectors.language import comment_language

# The duplicate measures (concept 2) use these same URL and timestamp slots.
from standardization import _TIMESTAMP, _URL

ROOT = Path(__file__).resolve().parent.parent
SONGS_CSV = ROOT / "data" / "youtube_urls.csv"
VIEWS = ("folded", "plain")

PLACEHOLDERS = frozenset(
    {
        "<url>",
        "<mention>",
        "<time>",
        "<title>",
        "<artist>",
        "<laugh>",
        "<cry>",
        "<emoji_pos>",
        "<emoji_neg>",
        "<emoji_cry>",
        "<emoji_laugh>",
        "<emoji_flag>",
        "<emoji_other>",
    }
)


class Token(NamedTuple):
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class Comment:
    """One normalised comment. Token i is the same word in both views."""

    raw: str
    is_reply: bool
    addressed: bool  # a leading @mention was removed: the reply is addressed to someone
    plain: str
    folded: str
    plain_tokens: tuple[Token, ...]
    tokens: tuple[Token, ...]  # tokens of the folded view
    masked: tuple[str, ...]  # "title:<term>" / "artist:<term>" for each term masked
    language: str | None  # "en", "es", "pt", "ko" or None (undetermined); see detectors.language
    # Results the context helpers compute once per comment (clause breaks, frame spans,
    # negation of a hit); never compared, so two equal comments stay equal.
    memo: dict = field(default_factory=dict, compare=False, repr=False)

    def view(self, name: str) -> str:
        return {"folded": self.folded, "plain": self.plain}[name]

    def tokens_of(self, view: str) -> tuple[Token, ...]:
        return {"folded": self.tokens, "plain": self.plain_tokens}[view]

    def token_span(self, view: str, start: int, end: int) -> tuple[int, int]:
        """Token indices [first, last) overlapping the character span [start, end).

        A span that covers no token (punctuation only) gives an empty range at
        the next token.
        """
        starts, ends = self._token_offsets(view)
        first = bisect.bisect_right(ends, start)
        last = bisect.bisect_left(starts, end)
        return first, max(first, last)

    def _token_offsets(self, view: str) -> tuple[list[int], list[int]]:
        key = ("token_offsets", view)
        if key not in self.memo:
            tokens = self.tokens_of(view)
            self.memo[key] = ([token.start for token in tokens], [token.end for token in tokens])
        return self.memo[key]


def normalize(
    text: str,
    song_title: str = "",
    artists: str = "",
    is_reply: bool = False,
    known_handles: Iterable[str] = (),
) -> Comment:
    """Normalise a raw comment. ``known_handles`` are the thread's author handles
    (with their @), used to cut a reply's leading mention where it runs into text."""
    raw = text
    addressed = False
    if is_reply:
        text, addressed = _strip_leading_mention(text, known_handles)
    text = _JAMO_LAUGH.sub(" <laugh> ", text)
    text = _JAMO_CRY.sub(" <cry> ", text)
    text = _replace_emoji(text)
    text = _INVISIBLE.sub("", text)
    text = _APOSTROPHES.sub("'", text)
    text = _nfkc_except_jamo(text).casefold()
    text = _URL.sub(" <url> ", text)
    text = _MENTION.sub(" <mention> ", text)
    text = _TIMESTAMP.sub(" <time> ", text)
    text, masked = _mask_song(text, song_title, artists)
    language = comment_language(fold_latin(text))
    if language != "en":
        text, masked_outside_english = _mask_song(text, song_title, artists, outside_english=True)
        masked += masked_outside_english

    plain = _collapse_whitespace(text)
    folded = _squeeze(_LATIN_MARKS.sub("", fold_latin(plain)))
    plain_tokens = _tokenize(plain)
    tokens = _tokenize(folded)
    if len(tokens) != len(plain_tokens):
        raise RuntimeError(f"views tokenise differently for {raw!r}")
    return Comment(raw, is_reply, addressed, plain, folded, plain_tokens, tokens, masked, language)


def word_bounded(pattern: str) -> str:
    """The one boundary wrapper: no letter, combining mark, digit or underscore
    may touch the match on either side ("art" never matches inside "artist"),
    and nothing matches inside a placeholder ("cry" is not found in "<cry>")."""
    return f"(?<![\\p{{L}}\\p{{M}}\\p{{N}}_<])(?:{pattern})(?![\\p{{L}}\\p{{M}}\\p{{N}}_>])"


def fold_latin(text: str) -> str:
    """Remove accents from precomposed Latin letters, keeping ñ and ç.

    One character in, one character out, so offsets are preserved. Non-Latin
    characters (Hangul in particular) are returned untouched.
    """
    return _NON_ASCII.sub(lambda match: _fold_char(match.group()), text)


# --- Step helpers -------------------------------------------------------------

_INVISIBLE = regex.compile(r"[\p{Cf}︎️]")
_LEADING_JUNK = regex.compile(r"^[\s\p{Cf}]*")
_HANDLE = regex.compile(r"@+[\p{L}\p{M}\p{N}._\-]+")
_MENTION = regex.compile(r"(?<!\S)@[\p{L}\p{M}\p{N}._\-]+")
_JAMO_LAUGH = regex.compile(r"[ㅋㅎ]+")
_JAMO_CRY = regex.compile(r"[ㅠㅜ]+")
_NOT_COMPAT_JAMO = regex.compile(r"[^㄰-㆏ﾠ-ￜ]+")
_APOSTROPHES = regex.compile("[‘’ʼ´`′]")
_NON_ASCII = regex.compile(r"[^\x00-\x7f]")
_LATIN_MARKS = regex.compile(r"(?<=\p{Latin})\p{Mn}+")
_RUN = regex.compile(r"(\D)\1{2,}")
_TOKEN = regex.compile(r"<[a-z_]+>|[\p{L}\p{M}\p{N}]+(?:'[\p{L}\p{M}\p{N}]+)*")
_HANGUL = regex.compile(r"\p{Hangul}")
_SHORTCODE = regex.compile(r":[a-z][a-z0-9_-]*:", regex.IGNORECASE)


def _strip_leading_mention(text: str, known_handles: Iterable[str]) -> tuple[str, bool]:
    """Remove a reply's leading @handle; return the rest and whether one was removed.

    Handles may contain letters of any script, digits, ".", "_" and "-", and are
    sometimes glued to the text that follows ("@ann_23me too"). When the greedy
    handle is not a thread author but a thread author's handle is a prefix of it,
    the longest such author handle is cut instead, so the glued text survives.
    """
    body = _LEADING_JUNK.sub("", text)
    match = _HANDLE.match(body)
    if not match:
        return text, False
    greedy = match.group().casefold()
    handles = {handle.casefold() for handle in known_handles}
    if greedy in handles:
        return body[match.end() :], True
    prefixes = [handle for handle in handles if greedy.startswith(handle) and len(handle) > 1]
    if not prefixes:
        return body[match.end() :], True
    longest = max(prefixes, key=len)
    cut = regex.match(regex.escape(longest), body, regex.IGNORECASE | regex.FULLCASE)
    return body[cut.end() :], True


def _nfkc_except_jamo(text: str) -> str:
    """NFKC, leaving compatibility jamo (ㄹㅇ, ㅇㅈ, ...) as they are."""
    return _NOT_COMPAT_JAMO.sub(lambda m: unicodedata.normalize("NFKC", m.group()), text)


def _collapse_whitespace(text: str) -> str:
    text = regex.sub(r"\s*\n\s*", "\n", text.strip())
    return regex.sub(r"[^\S\n]+", " ", text)


def _squeeze(text: str) -> str:
    """Runs of three or more equal non-digit characters become two (sooo -> soo)."""
    return _RUN.sub(r"\1\1", text)


def _tokenize(text: str) -> tuple[Token, ...]:
    return tuple(Token(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(text))


@functools.lru_cache(maxsize=None)
def _fold_char(char: str) -> str:
    if char in "ñç" or not unicodedata.name(char, "").startswith("LATIN"):
        return char
    base = "".join(c for c in unicodedata.normalize("NFD", char) if not unicodedata.combining(c))
    return base if len(base) == 1 else char


# --- Emoji classes -------------------------------------------------------------

# docs/codebook.md, general rule 6: any heart is positive, plus these.
_POSITIVE = set("🔥😍🥰🤩😘👏🙌💯👑")
_NEGATIVE = set("🤮🤢👎💩😴🗑")
# Added classes. The skull is laughter on YouTube ("I'm crying 💀 these comments").
_CRYING = set("😭😢🥹😿🥲")
_LAUGHING = set("😂🤣😹😆💀☠")


# Hearts the emoji package does not know: the suit symbol and the ASCII heart.
_TEXT_HEART = regex.compile(r"♡|(?<![\p{L}\p{N}<])<3+(?!\d)")


def _replace_emoji(text: str) -> str:
    text = emoji.replace_emoji(text, replace=lambda chars, _data: f" {_emoji_class(chars)} ")
    text = _TEXT_HEART.sub(" <emoji_pos> ", text)
    return _SHORTCODE.sub(lambda m: f" {_shortcode_class(m.group())} ", text)


@functools.lru_cache(maxsize=None)
def _emoji_class(chars: str) -> str:
    """Class token for one emoji as found by the emoji package (skin tones ignored)."""
    names = [unicodedata.name(char, "") for char in chars]
    base = "".join(
        char
        for char, name in zip(chars, names)
        if char not in "︎️" and not name.startswith("EMOJI MODIFIER")
    )
    if base in _NEGATIVE:
        return "<emoji_neg>"
    if base in _CRYING:
        return "<emoji_cry>"
    if base in _LAUGHING:
        return "<emoji_laugh>"
    if base in _POSITIVE or "heart" in emoji.demojize(chars):
        return "<emoji_pos>"
    if any("REGIONAL INDICATOR" in name or "FLAG" in name for name in names):
        return "<emoji_flag>"
    return "<emoji_other>"


def _shortcode_class(code: str) -> str:
    """YouTube custom emoji such as :face-red-heart-shape: or :face-purple-crying:."""
    code = code.casefold()
    if "heart" in code:
        return "<emoji_pos>"
    if "cry" in code or "tears" in code:
        return "<emoji_cry>"
    if "laugh" in code:
        return "<emoji_laugh>"
    return "<emoji_other>"


# --- Song title and artist masking ---------------------------------------------

# Variants a song's credit line cannot supply. Every entry is listed in the table
# written by mask_table(); review it there.
_TITLE_ALIASES = {
    "DtMF": ["debí tirar más fotos"],  # the full title the abbreviation stands for
    "NUEVAYoL": ["nueva yol"],
    "The Fate of Ophelia": ["fate of ophelia"],
    "Golden": ["골든"],
    "Don't Say You Love Me": ["돈세이유럽미"],
}
_ARTIST_ALIASES = {
    "bad bunny": ["benito", "bad bo"],
    # the band name spelled out, in Hangul; its singers
    "huntr/x": ["huntrix", "헌트릭스", "ejae", "audrey nuna", "rei ami"],
    "beéle westcol ovy on the drums": ["beéle", "westcol", "ovy on the drums"],
    # 진 alone or with one particle only (see _lone_syllable): it begins 진짜 ("really")
    "jin": ["seokjin", "석진", "진"],
    "jennie": ["제니"],
    "taylor swift": ["taylor"],
    "alex warren": ["alex"],
    "olivia dean": ["olivia"],
    "tate mcrae": ["tate"],
}
# Masked only in comments not written in English, where the word is the name.
_ARTIST_ALIASES_OUTSIDE_ENGLISH = {
    "bad bunny": ["bad"],  # "Bad es el mejor"; in English, "bad" is the adjective
}
# One particle syllable a lone one-syllable Hangul name may carry (진이, 진의, 진아).
_NAME_PARTICLES = "이은을의아님씨형"
_CREDIT_SPLIT = regex.compile(
    r"\s+(?:ft\.?|feat\.?|featuring|with|x)\s+|\s*[&,()]\s*", regex.IGNORECASE
)
_TERM_SEPARATOR = r"[\s\-_./']*"


def listed_songs(songs_csv: Path = SONGS_CSV) -> list[tuple[str, str]]:
    """(song title, artist credit) for every song in data/youtube_urls.csv."""
    with songs_csv.open(encoding="utf-8", newline="") as handle:
        return [(row["Song Title"], row["Artists"]) for row in csv.DictReader(handle)]


def mask_table(songs: Iterable[tuple[str, str]]) -> list[dict]:
    """Every term masked per song, for review (pass ``listed_songs()``)."""
    return [
        {"song_title": title, "artists": artists, "kind": kind, "term": term, "source": source}
        for title, artists in songs
        for outside_english in (False, True)
        for kind, term, source in _mask_terms(title, artists, outside_english)
    ]


def _mask_terms(song_title: str, artists: str, outside_english: bool = False) -> list[tuple[str, str, str]]:
    """(kind, term, source) for a song; titles first, each kind longest term first.
    ``outside_english`` gives instead the aliases masked only outside English."""
    credits = [name for name in _CREDIT_SPLIT.split(artists) if name.strip()]
    if outside_english:
        titles = []
        names = [
            (alias, "alias outside English")
            for name in credits
            for alias in _ARTIST_ALIASES_OUTSIDE_ENGLISH.get(name.strip().casefold(), [])
        ]
    else:
        titles = [(song_title, "title")] + [(alias, "alias") for alias in _TITLE_ALIASES.get(song_title, [])]
        names = [(name, "credit") for name in credits]
        for name in credits:
            names += [(alias, "alias") for alias in _ARTIST_ALIASES.get(name.strip().casefold(), [])]
    terms = []
    for kind, candidates in (("title", titles), ("artist", names)):
        seen = {}
        for term, source in candidates:
            term = fold_latin(unicodedata.normalize("NFKC", term).casefold().strip())
            if _long_enough(term) and term not in seen:
                seen[term] = source
        terms += [(kind, term, seen[term]) for term in sorted(seen, key=lambda t: (-len(t), t))]
    return terms


def _long_enough(term: str) -> bool:
    """Latin terms need three letters; a Hangul term may be one syllable (see _song_masks)."""
    return len(term) >= 3 or bool(_HANGUL.search(term))


@functools.lru_cache(maxsize=None)
def _song_masks(
    song_title: str, artists: str, outside_english: bool = False
) -> tuple[tuple[str, str, regex.Pattern], ...]:
    """Hangul terms match inside words (particles attach to names), except a
    one-syllable name, which must stand alone or carry one particle (진, 진이, not 진짜)."""
    masks = []
    for kind, term, _source in _mask_terms(song_title, artists, outside_english):
        parts = regex.findall(r"[\p{L}\p{M}\p{N}]+", term)
        body = _TERM_SEPARATOR.join(regex.escape(part) for part in parts)
        if not _HANGUL.search(term):
            pattern = word_bounded(body)
        elif len(term) == 1:
            pattern = f"(?<!\\p{{Hangul}})(?:{body})(?=[{_NAME_PARTICLES}]?(?!\\p{{Hangul}}))"
        else:
            pattern = body
        masks.append((kind, term, regex.compile(pattern)))
    return tuple(masks)


def _mask_song(
    text: str, song_title: str, artists: str, outside_english: bool = False
) -> tuple[str, tuple[str, ...]]:
    """Replace the song's own title and artist names; matching ignores accents,
    spacing, hyphens, slashes and apostrophes ("huntrx", "dont say you love me")."""
    masked = []
    for kind, term, pattern in _song_masks(song_title, artists, outside_english):
        spans = [match.span() for match in pattern.finditer(fold_latin(text))]
        if not spans:
            continue
        masked.append(f"{kind}:{term}")
        pieces, position = [], 0
        for start, end in spans:
            pieces += [text[position:start], f" <{kind}> "]
            position = end
        text = "".join(pieces) + text[position:]
    return text, tuple(masked)
