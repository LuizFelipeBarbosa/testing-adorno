"""Concepts assembled from cue hits.

REGISTRY maps a concept key (number and short name from docs/concepts.md) to a
plain function::

    detector(comment, hits, parent=None, parent_hits=()) -> bool

``comment`` is the normalised comment and ``hits`` its cue hits (cues.find_hits).
For a reply, ``parent`` and ``parent_hits`` are the same for the top-level comment
that started the thread; for a top-level comment they are None and ().

A detector must return False on an empty comment with no hits. A concept whose
detector is not written yet raises NotWrittenYet, and the runner skips it.
"""

from __future__ import annotations

from typing import Callable, Sequence

from detectors.context import attribution_spans, inside, is_negated, same_clause
from detectors.cues import CueHit
from detectors.normalize import Comment

Detector = Callable[[Comment, Sequence[CueHit], "Comment | None", Sequence[CueHit]], bool]


class NotWrittenYet(NotImplementedError):
    """Raised by a concept whose detector has not been written."""


def _cue(hits: Sequence[CueHit], name: str) -> list[CueHit]:
    return [hit for hit in hits if hit.cue == name]


# --- Worked example ------------------------------------------------------------------


def emotional_release(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Concept 4: the commenter reports crying (cue ``weeping``) and means it.

    A weeping hit counts unless it is negated ("I didn't cry"), sits inside a frame
    attributing it to other people ("people who say they cried"), or shares its
    clause with laughter ("I'm crying 💀 these comments"), which marks the wrong
    target. Crying emoji alone are not in the weeping cue (codebook: ambiguous).
    """
    weeping = _cue(hits, "weeping")
    if not weeping:
        return False
    attributed = attribution_spans(comment)
    laughter = _cue(hits, "laughter")
    return any(
        not is_negated(comment, hit)
        and not inside(hit, attributed)
        and not any(same_clause(comment, hit, laugh) for laugh in laughter)
        for hit in weeping
    )


# --- Not written yet ---------------------------------------------------------------------


def _not_written(key: str, detection: str) -> Detector:
    def detector(comment, hits, parent=None, parent_hits=()):
        raise NotWrittenYet(f"concept {key} ({detection}): detector not written yet")

    return detector


REGISTRY: dict[str, Detector] = {
    "01_enthusiasm_naming_no_item": _not_written("01", "regex composite"),
    "02_repeated_formulas": _not_written("02", "duplicate measures in standardization.py, not a pattern"),
    "03_recognition_resemblance": _not_written("03", "regex composite"),
    "04_emotional_release": emotional_release,
    "05_bodily_response": _not_written("05", "retrieve then verify every hit"),
    "06_belonging_rollcalls": _not_written("06", "thread structure"),
    "07_fans_promoting": _not_written("07", "regex"),
    "08_part_over_whole": _not_written("08", "regex composite"),
    "09_artist_is_different": _not_written("09", "regex composite"),
    "10_turning_on_critics": _not_written("10", "thread structure"),
    "11_ambivalence": _not_written("11", "retrieve then verify every hit"),
    "12_voicing_standardization": _not_written("12", "retrieve then verify every hit"),
    "13_voicing_pseudo_individualization": _not_written("13", "retrieve then verify every hit"),
    "14_voicing_commodity_critique": _not_written("14", "retrieve then verify every hit"),
    "15_analysing_the_music": _not_written("15", "retrieve then verify every hit"),
    "16_harmony_or_form": _not_written("16", "retrieve then verify every hit"),
    "17_elements_named": _not_written("17", "regex, one detector per element"),
}
