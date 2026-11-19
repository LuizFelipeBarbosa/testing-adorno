"""Load the cue pattern store (detectors/cues/*.yaml) and find cue hits in comments.

One YAML file per atomic cue. The file name is the cue name::

    description: One line saying what the cue is.
    en:
      - pattern: cr(y|ies|ied|ying)
        match: ["I cried the whole time"]
        no_match: ["crystal clear vocals"]
    ko:
      - pattern: 눈물
        match: ["눈물이 났어요"]
        no_match: ["노래 좋다"]

Rules the loader enforces (any failure raises CueError naming the file and entry):

* Writers never write word boundaries. Every en/es/pt/any pattern, and every ko
  pattern without Hangul, is wrapped in ``normalize.word_bounded``. A ``*`` ending
  a word marks a stem ("llor*" matches lloré, llorando); it is never the regex
  star. A space matches any whitespace.
* Korean patterns with Hangul match as substrings, and must contain at least two
  syllables in every match unless the entry has ``context:`` (a written reason).
* ``no_boundary: <reason>`` is the only way to drop the wrapper; ``opt_outs``
  lists every such entry and every Korean ``context``.
* Patterns run on the ``folded`` view unless the entry says ``view: plain``.
  Accents in a folded-view pattern are folded by the loader.
* Rejected: invalid regex, \\b, inline flags, named groups, backreferences,
  upper-case letters, emoji or ㅋ/ㅠ (use the class tokens), unknown <tokens>,
  three repeated letters in a folded-view pattern, a pattern that can match the
  empty string, a duplicate pattern within one cue and language, a match example
  that does not match, a no_match example that does, and unknown keys.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

import emoji
import regex
import yaml

from detectors.normalize import PLACEHOLDERS, ROOT, VIEWS, Comment, fold_latin, normalize, word_bounded

CUES_DIR = Path(__file__).resolve().parent / "cues"
LANGUAGES = ("en", "es", "pt", "ko", "any")
MIN_STEM_LETTERS = 3
MIN_KOREAN_SYLLABLES = 2

_FILE_KEYS = {"description", "status", *LANGUAGES}
_ENTRY_KEYS = {"pattern", "match", "no_match", "view", "no_boundary", "context", "note"}


class CueError(ValueError):
    """A cue file breaks a rule; the message names the file and the entry."""


@dataclass(frozen=True)
class CuePattern:
    cue: str
    language: str
    index: int
    source: str  # as written in the YAML file
    view: str
    regex: regex.Pattern
    no_boundary: str | None  # the written reason, if the boundary was dropped
    context: str | None  # the written reason, for a short Korean pattern


@dataclass(frozen=True)
class Cue:
    name: str
    description: str
    status: str
    file: str
    patterns: tuple[CuePattern, ...]
    prefilters: dict  # view -> one alternation of all the cue's patterns on that view


@dataclass(frozen=True)
class CueHit:
    cue: str
    language: str
    index: int
    view: str
    start: int  # character offsets in the hit's view
    end: int
    token_start: int  # token indices [token_start, token_end), shared by both views
    token_end: int


def load_cues(directory: Path = CUES_DIR) -> dict[str, Cue]:
    """Load and check every cue file; raises CueError on the first broken rule."""
    paths = sorted(directory.glob("*.yaml"))
    if not paths:
        raise CueError(f"no cue files in {directory}")
    return {path.stem: _load_cue_file(path) for path in paths}


def find_hits(comment: Comment, cues: dict[str, Cue]) -> list[CueHit]:
    """Every match of every cue pattern in the comment, in cue and pattern order."""
    hits = []
    for cue in cues.values():
        for view, prefilter in cue.prefilters.items():
            text = comment.view(view)
            if not prefilter.search(text):
                continue
            for pattern in cue.patterns:
                if pattern.view != view:
                    continue
                for match in pattern.regex.finditer(text):
                    token_start, token_end = comment.token_span(view, *match.span())
                    hits.append(
                        CueHit(
                            cue.name, pattern.language, pattern.index, view,
                            match.start(), match.end(), token_start, token_end,
                        )
                    )
    return hits


def opt_outs(cues: dict[str, Cue]) -> list[dict]:
    """Every entry that dropped the word boundary or declared a Korean context."""
    rows = []
    for cue in cues.values():
        for pattern in cue.patterns:
            for kind, reason in (("no_boundary", pattern.no_boundary), ("context", pattern.context)):
                if reason:
                    rows.append(
                        {
                            "file": cue.file,
                            "language": pattern.language,
                            "index": pattern.index,
                            "pattern": pattern.source,
                            "kind": kind,
                            "reason": reason,
                        }
                    )
    return rows


def compile_pattern(source: str, language: str, view: str = "folded", bounded: bool = True) -> regex.Pattern:
    """Turn a writer's pattern into the regex that runs; ValueError says what rule broke.

    Shared with the context lexicons (idioms, frames), so they follow the same rules.
    """
    if not isinstance(source, str) or not source.strip():
        raise ValueError("a pattern must be a non-empty string (quote no/yes/on/off: YAML reads them as booleans)")
    _check_constructs(source)
    korean = language == "ko" and bool(_HANGUL.search(source))
    pattern = fold_latin(source) if view == "folded" else source
    if view == "folded" and _TRIPLE_LETTER.search(pattern):
        raise ValueError("the folded view squeezes runs to two letters; write at most two (e.g. 'so+')")
    if korean:
        if _STEM.search(pattern):
            raise ValueError("Korean patterns already match as substrings; drop the stem '*'")
    else:
        pattern = _STEM.sub(_expand_stem, pattern)
    pattern = pattern.replace(" ", r"\s")
    if bounded and not korean:
        pattern = word_bounded(pattern)
    try:
        compiled = regex.compile(pattern)
    except regex.error as error:
        raise ValueError(f"invalid regex: {error}") from None
    if compiled.search("") is not None:
        raise ValueError("the pattern can match the empty string")
    return compiled


# --- Loading -------------------------------------------------------------------

_HANGUL = regex.compile(r"\p{Hangul}")
_TRIPLE_LETTER = regex.compile(r"(\p{L})\1{2,}")
_STEM = regex.compile(r"(?<![\\\p{L}])(\p{L}+)\*(?=$|[\s|)])")
_STEM_TAIL = r"[\p{L}\p{M}\p{N}]*"
_FORBIDDEN = [
    (regex.compile(r"\\[bB]"), "word boundaries are added by the loader; do not write \\b"),
    (regex.compile(r"\(\?(?![:=!<>])|\(\?<(?![=!])"), "inline flags and named groups are not allowed"),
    (regex.compile(r"\\[1-9]|\\g<"), "backreferences are not allowed"),
    (regex.compile(r"[ㅋㅎㅠㅜ]"), "ㅋ/ㅎ/ㅠ/ㅜ runs are replaced by <laugh>/<cry>; match those tokens"),
]
_ESCAPES = regex.compile(r"\\[pP]\{[^}]*\}|\\.")


def _check_constructs(source: str) -> None:
    for forbidden, message in _FORBIDDEN:
        if forbidden.search(source):
            raise ValueError(message)
    if regex.search(r"\p{Lu}", _ESCAPES.sub("", source)):
        raise ValueError("text is case-folded; write patterns in lower case")
    if emoji.emoji_count(source):
        raise ValueError("emoji are replaced by class tokens such as <emoji_cry>; match those")
    unknown = set(regex.findall(r"<[a-z_]+>", source)) - PLACEHOLDERS
    if unknown:
        raise ValueError(f"unknown placeholder {sorted(unknown)}; known: {sorted(PLACEHOLDERS)}")


def _expand_stem(match: regex.Match) -> str:
    if len(match.group(1)) < MIN_STEM_LETTERS:
        raise ValueError(f"stem '{match.group()}' is shorter than {MIN_STEM_LETTERS} letters")
    return match.group(1) + _STEM_TAIL


def _load_cue_file(path: Path) -> Cue:
    where = _display(path)
    if not regex.fullmatch(r"[a-z][a-z0-9_]*", path.stem):
        raise CueError(f"{where}: cue file names must be lower_snake_case")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise CueError(f"{where}: not valid YAML: {error}") from None
    if not isinstance(data, dict):
        raise CueError(f"{where}: expected a mapping with 'description' and language keys")
    unknown = set(data) - _FILE_KEYS
    if unknown:
        raise CueError(f"{where}: unknown keys {sorted(unknown)}; allowed: {sorted(_FILE_KEYS)}")
    description = data.get("description")
    if not isinstance(description, str) or not description.strip() or "\n" in description.strip():
        raise CueError(f"{where}: 'description' must be one line of text")
    if not any(language in data for language in LANGUAGES):
        raise CueError(f"{where}: no patterns under any of {LANGUAGES}")

    patterns = []
    for language in LANGUAGES:
        entries = data.get(language) or []
        if not isinstance(entries, list):
            raise CueError(f"{where}: '{language}' must be a list of entries")
        seen = set()
        for index, entry in enumerate(entries):
            label = f"{where}, {language}[{index}]"
            pattern = _load_entry(entry, path.stem, language, index, label)
            if pattern.source.strip() in seen:
                raise CueError(f"{label}: duplicate pattern '{pattern.source}' in this cue and language")
            seen.add(pattern.source.strip())
            patterns.append(pattern)
    return Cue(
        name=path.stem,
        description=description.strip(),
        status=str(data.get("status", "")),
        file=where,
        patterns=tuple(patterns),
        prefilters=_prefilters(patterns),
    )


def _load_entry(entry, cue: str, language: str, index: int, label: str) -> CuePattern:
    if not isinstance(entry, dict) or "pattern" not in entry:
        raise CueError(f"{label}: each entry needs 'pattern', 'match' and 'no_match'")
    label = f"{label} '{entry['pattern']}'"
    unknown = set(entry) - _ENTRY_KEYS
    if unknown:
        raise CueError(f"{label}: unknown keys {sorted(unknown)}; allowed: {sorted(_ENTRY_KEYS)}")
    view = entry.get("view", "folded")
    if view not in VIEWS:
        raise CueError(f"{label}: view must be one of {VIEWS}")
    no_boundary = _reason(entry, "no_boundary", label)
    context = _reason(entry, "context", label)
    if context and language != "ko":
        raise CueError(f"{label}: 'context' only applies to Korean patterns")
    source = entry["pattern"]
    try:
        compiled = compile_pattern(source, language, view, bounded=no_boundary is None)
        if language == "ko" and _HANGUL.search(source) and not context:
            _require_two_syllables(source)
    except ValueError as error:
        raise CueError(f"{label}: {error}") from None
    _check_examples(compiled, view, entry, label)
    return CuePattern(cue, language, index, source, view, compiled, no_boundary, context)


def _reason(entry: dict, key: str, label: str) -> str | None:
    if key not in entry:
        return None
    reason = entry[key]
    if not isinstance(reason, str) or not reason.strip():
        raise CueError(f"{label}: '{key}' must give a written reason")
    return reason.strip()


def _check_examples(compiled: regex.Pattern, view: str, entry: dict, label: str) -> None:
    for key, should_match in (("match", True), ("no_match", False)):
        examples = entry.get(key)
        examples = [examples] if isinstance(examples, str) else examples
        if not examples or not all(isinstance(example, str) for example in examples):
            raise CueError(f"{label}: needs at least one '{key}' example, written as comment text")
        for example in examples:
            found = compiled.search(normalize(example).view(view))
            if should_match and not found:
                raise CueError(f"{label}: match example {example!r} does not match after normalisation")
            if not should_match and found:
                raise CueError(f"{label}: no_match example {example!r} matches ({found.group()!r})")


def _prefilters(patterns: list[CuePattern]) -> dict:
    prefilters = {}
    for view in VIEWS:
        on_view = [pattern.regex.pattern for pattern in patterns if pattern.view == view]
        if on_view:
            prefilters[view] = regex.compile("|".join(f"(?:{p})" for p in on_view))
    return prefilters


def _display(path: Path) -> str:
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


# --- Korean length check ---------------------------------------------------------


def _require_two_syllables(source: str) -> None:
    """Every match of a Korean pattern must contain at least two Hangul syllables."""
    try:
        parsed = re._parser.parse(regex.sub(r"\\[pP]\{[^}]*\}", ".", source))
    except re.error:
        parsed = []
    if _min_syllables(parsed) < MIN_KOREAN_SYLLABLES:
        raise ValueError(
            f"Korean patterns match as substrings, so every match needs at least "
            f"{MIN_KOREAN_SYLLABLES} syllables; lengthen it or add 'context: <reason>'"
        )


def _min_syllables(items) -> int:
    """Fewest Hangul syllables any match of a parsed pattern contains."""
    constants = re._constants
    total = 0
    for op, arg in items:
        if op is constants.LITERAL:
            total += _is_syllable(arg)
        elif op is constants.IN:
            total += all(
                (kind is constants.LITERAL and _is_syllable(value))
                or (kind is constants.RANGE and all(map(_is_syllable, value)))
                for kind, value in arg
            )
        elif op is constants.SUBPATTERN:
            total += _min_syllables(arg[-1])
        elif op is constants.ATOMIC_GROUP:
            total += _min_syllables(arg)
        elif op is constants.BRANCH:
            total += min(_min_syllables(branch) for branch in arg[1])
        elif op in (constants.MAX_REPEAT, constants.MIN_REPEAT, constants.POSSESSIVE_REPEAT):
            low, _high, sub = arg
            total += low * _min_syllables(sub)
    return total


def _is_syllable(code: int) -> bool:
    return 0xAC00 <= code <= 0xD7A3


# --- Command line: run the loader checks ------------------------------------------


def main() -> None:
    """python -m detectors.cues: load every cue file and print a summary."""
    try:
        cues = load_cues()
    except CueError as error:
        sys.exit(f"cue check failed: {error}")
    for cue in cues.values():
        by_language = {}
        for pattern in cue.patterns:
            by_language[pattern.language] = by_language.get(pattern.language, 0) + 1
        status = f" [{cue.status}]" if cue.status else ""
        print(f"{cue.name}{status}: {by_language}")
    rows = opt_outs(cues)
    print(f"{len(rows)} boundary opt-outs / Korean contexts")
    for row in rows:
        print(f"  {row['file']} {row['language']}[{row['index']}] {row['pattern']!r} {row['kind']}: {row['reason']}")
    print("all cue files pass")


if __name__ == "__main__":
    main()
