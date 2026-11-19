"""Detectors for concepts 12-17 of docs/concepts.md (commenters voicing his critique
or analysing the music).

Each concept is registered in detectors.composites.REGISTRY under its yardstick key.
Concept 17 is scored one element at a time, so it has one detector per element.
Replace a ``not_written`` stub with a function to write a detector.
"""

from __future__ import annotations

from detectors.composites import ELEMENT_CODES, not_written, register

register("12_voicing_standardization", not_written("12", "retrieve then verify every hit"))
register("13_voicing_pseudo_individualization", not_written("13", "retrieve then verify every hit"))
register("14_voicing_commodity_critique", not_written("14", "retrieve then verify every hit"))
register("15_analysing_music", not_written("15", "retrieve then verify every hit"))
register("16_harmony_or_form_talk", not_written("16", "retrieve then verify every hit"))
for _code in ELEMENT_CODES:
    register(f"17_element_{_code}", not_written(f"17_element_{_code}", "regex, one element"))
