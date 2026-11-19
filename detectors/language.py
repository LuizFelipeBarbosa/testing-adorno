"""Which language a comment is written in, decided once per comment.

The context helpers judge negation and clause breaks with one language's word
lists, and the comment's language is the right one for every hit in it: a
Portuguese pattern firing on a Spanish comment ("no es bonita") must be judged
with Spanish negators, and an emoji in a Portuguese comment ("tô no clima ❤")
must not meet the Spanish and English negator "no".

The rule, in order:

1. Korean if the comment has Hangul syllables and at least as many of them as
   Latin letters (placeholders such as ``<title>`` do not count).
2. Otherwise the language with the most function words below, if one has
   strictly more than each other language.
3. Otherwise undetermined (``None``): short comments, emoji, names, and other
   languages. The helpers then fall back to each hit's own language.

The lists hold only words that are frequent in one of English, Spanish and
Portuguese and rare or absent in the other two (after accent folding). Words the
languages share are left out: "que", "de", "a", "no" (Spanish "no", Portuguese
"in the"), "mas" (Portuguese "but", folded Spanish "más"), "do" and "dos", "so"
and "to" (folded Portuguese "só", "tô"), "da", "na", "ta", "he", "pro".
"""

from __future__ import annotations

import regex

FUNCTION_WORDS: dict[str, frozenset[str]] = {
    "en": frozenset(
        "the and is are was were this that it its it's i i'm im my you your you're of for with "
        "but not just what have has be been will can don't dont didn't doesn't how who why they "
        "we she her his there if on in at from about would when all".split()
    ),
    "es": frozenset(
        "el los las y es un una uno con pero muy mi lo del al yo su sus le les ya cuando tambien "
        "hay estoy soy eres fue hasta donde mucho mucha muchos muchas esto eso ese esa".split()
    ),
    "pt": frozenset(
        "o os e um uma com nao muito mt meu minha das nas essa esse isso isto voce vc eu ele "
        "ela pra tambem tao mais quando onde foi sou estou tem ne ate seu sua".split()
    ),
}

_PLACEHOLDER = regex.compile(r"<[a-z_]+>")
_WORD = regex.compile(r"[\p{L}\p{M}\p{N}]+(?:'[\p{L}\p{M}\p{N}]+)*")
_HANGUL_SYLLABLE = regex.compile(r"[가-힣]")
_LATIN_LETTER = regex.compile(r"\p{Latin}")


def comment_language(text: str) -> str | None:
    """"ko", "en", "es", "pt" or None, for a case-folded and accent-folded text."""
    text = _PLACEHOLDER.sub(" ", text)
    hangul = len(_HANGUL_SYLLABLE.findall(text))
    if hangul and hangul >= len(_LATIN_LETTER.findall(text)):
        return "ko"
    words = _WORD.findall(text)
    counts = {language: sum(word in listed for word in words) for language, listed in FUNCTION_WORDS.items()}
    best = max(counts.values())
    leaders = [language for language, count in counts.items() if count == best]
    return leaders[0] if best > 0 and len(leaders) == 1 else None
