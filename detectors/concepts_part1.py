"""Detectors for concepts 1-11 of docs/concepts.md (the listener behaviour Adorno describes).

Each concept is registered in detectors.composites.REGISTRY under its yardstick key.
Replace a ``not_written`` stub with a function to write a detector.
"""

from __future__ import annotations

from typing import Sequence

from detectors.composites import cue_hits, not_written, register
from detectors.context import attribution_spans, inside, is_negated, same_clause
from detectors.cues import CueHit
from detectors.normalize import Comment


def emotional_release(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Concept 4 (worked example): the commenter reports crying (cue ``weeping``) and means it.

    A weeping hit counts unless it is negated ("I didn't cry"), sits inside a frame
    attributing it to other people ("people who say they cried"), or shares its
    clause with laughter ("I'm crying 💀 these comments"), which marks the wrong
    target. Crying emoji alone are not in the weeping cue (codebook: ambiguous).
    """
    weeping = cue_hits(hits, "weeping")
    if not weeping:
        return False
    attributed = attribution_spans(comment)
    laughter = cue_hits(hits, "laughter")
    return any(
        not is_negated(comment, hit)
        and not inside(hit, attributed)
        and not any(same_clause(comment, hit, laugh) for laugh in laughter)
        for hit in weeping
    )


register("1_enthusiasm_no_musical_item", not_written("1", "regex composite"))
register("2_repeated_formulas", not_written("2", "duplicate measures in standardization.py, not a pattern"))
register("3_recognition_resemblance", not_written("3", "regex composite"))
register("4_emotional_release", emotional_release)
register("5_bodily_response", not_written("5", "retrieve then verify every hit"))
register("6_belonging_rollcalls", not_written("6", "thread structure"))
register("7_fans_promoting", not_written("7", "regex"))
register("8_part_over_whole", not_written("8", "regex composite"))
register("9_asserting_difference", not_written("9", "regex composite"))
register("10_turning_on_critics", not_written("10", "thread structure"))
register("11_ambivalence", not_written("11", "retrieve then verify every hit"))
