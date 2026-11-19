"""The concept registry and the helpers concept detectors share.

Concept detectors live in two modules that register into REGISTRY:
``detectors/concepts_part1.py`` (concepts 1-11 of docs/concepts.md) and
``detectors/concepts_part2.py`` (concepts 12-17). Importing this module imports
both, so REGISTRY is always complete.

A detector is a plain function::

    detector(comment, hits, parent=None, parent_hits=()) -> bool

``comment`` is the normalised comment and ``hits`` its cue hits (cues.find_hits).
For a reply, ``parent`` and ``parent_hits`` are the same for the top-level comment
that started the thread; for a top-level comment they are None and ().

Keys are exactly the yardstick keys of yardstick.PREDICATES ("4_emotional_release",
"17_element_VOICE"), so the scorer pairs each detector with its yardstick; concept
2 has no yardstick. A detector must return False on an empty comment with no
hits. A concept whose detector is not written yet raises NotWrittenYet, and the
runner skips it.
"""

from __future__ import annotations

from typing import Callable, Sequence

import regex

from detectors.cues import CueHit
from detectors.normalize import Comment

Detector = Callable[[Comment, Sequence[CueHit], "Comment | None", Sequence[CueHit]], bool]
ELEMENT_CODES = ("VOICE", "MELODY", "RHYTHM", "INSTR", "HARMONY", "FORM", "LYRICS")

REGISTRY: dict[str, Detector] = {}


class NotWrittenYet(NotImplementedError):
    """Raised by a concept whose detector has not been written."""


def register(key: str, detector: Detector) -> None:
    """Add a concept detector; a key registered twice is an error."""
    if key in REGISTRY:
        raise ValueError(f"concept key {key!r} is registered twice")
    REGISTRY[key] = detector


def ordered() -> dict[str, Detector]:
    """REGISTRY in concept order (1, 2, ..., 17), whatever order the parts loaded in."""
    return dict(sorted(REGISTRY.items(), key=lambda item: int(item[0].split("_", 1)[0])))


def not_written(key: str, detection: str) -> Detector:
    """A stub for a concept whose detector is not written yet."""

    def detector(comment, hits, parent=None, parent_hits=()):
        raise NotWrittenYet(f"concept {key} ({detection}): detector not written yet")

    return detector


def cue_hits(hits: Sequence[CueHit], name: str) -> list[CueHit]:
    """The hits of one cue."""
    return [hit for hit in hits if hit.cue == name]


PROSE_LINE_SHARE = 0.25  # share of lines ending a sentence from which a block of lines reads as prose
_SENTENCE_END = regex.compile(r"[.!?…]\s*(?:<[a-z_]+>\s*)*$")  # trailing emoji tokens ignored


def reads_as_prose(lines: Sequence[str]) -> bool:
    """Do a quarter or more of the non-empty lines end a sentence (. ! ? …)? Lyric
    lines almost never do; a story or an argument written one sentence per line does,
    so a block of short lines that reads as prose is not a pasted lyric sheet."""
    lines = [line for line in lines if line.strip()]
    ended = sum(bool(_SENTENCE_END.search(line)) for line in lines)
    return bool(lines) and ended >= PROSE_LINE_SHARE * len(lines)


# The parts register their detectors when imported. They import the names above,
# so these imports stay at the bottom.
from detectors import concepts_part1, concepts_part2  # noqa: E402, F401
