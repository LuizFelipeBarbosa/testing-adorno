"""The yardstick of each concept in docs/concepts.md, as a test on an item's consensus codes.

``YARDSTICKS[concept](item)`` returns True (positive), False (negative) or None
(unresolved). ``item`` is a mapping holding the item's consensus codes, v1
(``annotation_data.consensus``: ``object`` ... ``relation``, ``mode2``,
``el_VOICE`` ...) and supplement (``annotation_data.supplement_consensus``),
plus ``is_reply`` and ``candidates``. A field may be ``UNRESOLVED``;
``candidates`` maps each unresolved field to the values its raters gave
(``annotation_data.consensus_candidates`` and ``supplement_candidates``, merged).

An item is unresolved for a concept only when its answer depends on an
unresolved field: the yardstick is evaluated for every candidate value of the
unresolved fields it reads (the values pass A, pass B and, if present, pass C
gave), and gives None unless all of them agree. A field with no recorded
candidates (a pass did not code the item) may take any allowed value.
``estimates.py`` applies the same rule to the concept-yardstick prevalences (and
only to those; its decision-rule shares still let an unresolved field take any
allowed value), so prevalence and detector scores leave out the same items. See
docs/detector_rules_addendum.md, "Unresolved codes in yardsticks".

``PREDICATES[concept]`` is the same test as a plain True/False function of a
fully resolved item; ``estimates.py`` passes it to its estimator.

Concept 2 (repeated formulas) has no yardstick in the coded sample ("None in
the coded sample. Measured on the full corpus by ``standardization.py``") and
is left out. Concept 17 is one yes/no yardstick per ELEMENTS code.
"""

from typing import Callable, Mapping

from annotation_data import ELEMENT_CODES, UNRESOLVED, allowed_values

Predicate = Callable[[Mapping], bool]

CRITICAL = ("NEG", "MIXED")


def _either_mode(item: Mapping, code: str) -> bool:
    """MODE or MODE2 = code."""
    return item["mode"] == code or item["mode2"] == code


def _enthusiasm_no_musical_item(item: Mapping) -> bool:
    """Concept 1. Yardstick: "STANCE = POS and MUSIC = 0." """
    return item["stance"] == "POS" and item["music"] == "0"


def _recognition_resemblance(item: Mapping) -> bool:
    """Concept 3. Yardstick: "MODE or MODE2 = RESEMBLE." """
    return _either_mode(item, "RESEMBLE")


def _emotional_release(item: Mapping) -> bool:
    """Concept 4. Yardstick: "MODE or MODE2 = EMO." """
    return _either_mode(item, "EMO")


def _bodily_response(item: Mapping) -> bool:
    """Concept 5. Yardstick: "MODE or MODE2 = BODY." """
    return _either_mode(item, "BODY")


def _belonging_rollcalls(item: Mapping) -> bool:
    """Concept 6. Yardstick: "MODE or MODE2 = SOCIAL, and `social_kind` in ROLLCALL_PROMPT,
    ROLLCALL_ANSWER, ORIGIN, FANDOM." """
    return _either_mode(item, "SOCIAL") and item["social_kind"] in (
        "ROLLCALL_PROMPT", "ROLLCALL_ANSWER", "ORIGIN", "FANDOM",
    )


def _fans_promoting(item: Mapping) -> bool:
    """Concept 7. Yardstick: "`social_kind` = CAMPAIGN." """
    return item["social_kind"] == "CAMPAIGN"


def _part_over_whole(item: Mapping) -> bool:
    """Concept 8. Yardstick: "MODE or MODE2 = QUOTE, or `form_talk` = SECTION." """
    return _either_mode(item, "QUOTE") or item["form_talk"] == "SECTION"


def _asserting_difference(item: Mapping) -> bool:
    """Concept 9. Yardstick: "`distinct` = true." """
    return item["distinct"] is True


def _turning_on_critics(item: Mapping) -> bool:
    """Concept 10. Yardstick: "Replies: RELATION in DISMISS, BOTH and PARENT_STANCE in NEG,
    MIXED. Top-level comments: `attacks_person` = true." """
    if item["is_reply"]:
        return item["relation"] in ("DISMISS", "BOTH") and item["parent_stance"] in CRITICAL
    return item["attacks_person"] is True


def _ambivalence(item: Mapping) -> bool:
    """Concept 11. Yardstick: "STANCE = MIXED." """
    return item["stance"] == "MIXED"


def _voicing_standardization(item: Mapping) -> bool:
    """Concept 12. Yardstick: "STANCE in NEG, MIXED and FORM = COPY." """
    return item["stance"] in CRITICAL and item["form"] == "COPY"


def _voicing_pseudo_individualization(item: Mapping) -> bool:
    """Concept 13. Yardstick: "`voices_pseudo` = true." """
    return item["voices_pseudo"] is True


def _voicing_commodity_critique(item: Mapping) -> bool:
    """Concept 14. Yardstick: "`industry_talk` in CRITIQUE_THIS, CRITIQUE_GENERAL.
    CRITIQUE_OTHER is reported separately." """
    return item["industry_talk"] in ("CRITIQUE_THIS", "CRITIQUE_GENERAL")


def _analysing_music(item: Mapping) -> bool:
    """Concept 15. Yardstick: "MUSIC in 2, 3." """
    return item["music"] in ("2", "3")


def _harmony_or_form_talk(item: Mapping) -> bool:
    """Concept 16. Yardstick: "`form_talk` in STRUCTURE, HARMONY. The ELEMENTS codes FORM and
    HARMONY are not used for this concept (see concept 17)." """
    return item["form_talk"] in ("STRUCTURE", "HARMONY")


def _element_named(code: str) -> Predicate:
    """Concept 17. Yardstick: "The ELEMENTS codes (VOICE, MELODY, RHYTHM, INSTR, HARMONY, FORM,
    LYRICS), one yes/no per element." """
    return lambda item: item[f"el_{code}"] is True


PREDICATES: dict[str, Predicate] = {
    "1_enthusiasm_no_musical_item": _enthusiasm_no_musical_item,
    "3_recognition_resemblance": _recognition_resemblance,
    "4_emotional_release": _emotional_release,
    "5_bodily_response": _bodily_response,
    "6_belonging_rollcalls": _belonging_rollcalls,
    "7_fans_promoting": _fans_promoting,
    "8_part_over_whole": _part_over_whole,
    "9_asserting_difference": _asserting_difference,
    "10_turning_on_critics": _turning_on_critics,
    "11_ambivalence": _ambivalence,
    "12_voicing_standardization": _voicing_standardization,
    "13_voicing_pseudo_individualization": _voicing_pseudo_individualization,
    "14_voicing_commodity_critique": _voicing_commodity_critique,
    "15_analysing_music": _analysing_music,
    "16_harmony_or_form_talk": _harmony_or_form_talk,
    **{f"17_element_{code}": _element_named(code) for code in ELEMENT_CODES},
}

# The "Yardstick" line of each concept, as written in docs/concepts.md.
DEFINITIONS: dict[str, str] = {
    "1_enthusiasm_no_musical_item": "STANCE = POS and MUSIC = 0.",
    "3_recognition_resemblance": "MODE or MODE2 = RESEMBLE.",
    "4_emotional_release": "MODE or MODE2 = EMO.",
    "5_bodily_response": "MODE or MODE2 = BODY.",
    "6_belonging_rollcalls": "MODE or MODE2 = SOCIAL, and `social_kind` in ROLLCALL_PROMPT, "
                             "ROLLCALL_ANSWER, ORIGIN, FANDOM.",
    "7_fans_promoting": "`social_kind` = CAMPAIGN.",
    "8_part_over_whole": "MODE or MODE2 = QUOTE, or `form_talk` = SECTION.",
    "9_asserting_difference": "`distinct` = true.",
    "10_turning_on_critics": "Replies: RELATION in DISMISS, BOTH and PARENT_STANCE in NEG, MIXED. "
                             "Top-level comments: `attacks_person` = true.",
    "11_ambivalence": "STANCE = MIXED.",
    "12_voicing_standardization": "STANCE in NEG, MIXED and FORM = COPY.",
    "13_voicing_pseudo_individualization": "`voices_pseudo` = true.",
    "14_voicing_commodity_critique": "`industry_talk` in CRITIQUE_THIS, CRITIQUE_GENERAL. "
                                     "CRITIQUE_OTHER is reported separately.",
    "15_analysing_music": "MUSIC in 2, 3.",
    "16_harmony_or_form_talk": "`form_talk` in STRUCTURE, HARMONY.",
    **{
        f"17_element_{code}": f"The ELEMENTS codes (VOICE, MELODY, RHYTHM, INSTR, HARMONY, FORM, "
                              f"LYRICS), one yes/no per element: {code}."
        for code in ELEMENT_CODES
    },
}

NOT_EXPRESSIBLE: dict[str, str] = {
    "2_repeated_formulas": "docs/concepts.md gives no yardstick in the coded sample (\"None in "
                           "the coded sample. Measured on the full corpus by "
                           "standardization.py.\"): repetition is a relation between comments.",
}


def candidate_values(field: str, item: Mapping) -> tuple:
    """The values an unresolved field of ``item`` may take in a yardstick.

    Those its raters gave, or every allowed value when none were recorded.
    """
    given = item["candidates"].get(field)
    return given if given is not None else allowed_values(field, item["is_reply"])


class _NeedsValue(Exception):
    def __init__(self, field: str):
        self.field = field


class _Filled(dict):
    """An item view that stops at the first unresolved value a yardstick reads."""

    def __getitem__(self, name):
        value = super().__getitem__(name)
        if value is UNRESOLVED:
            raise _NeedsValue(name)
        return value


def _three_valued(predicate: Predicate) -> Callable[[Mapping], bool | None]:
    def yardstick(item: Mapping) -> bool | None:
        outcomes, pending = set(), [{}]
        while pending:
            filled = pending.pop()
            try:
                outcomes.add(bool(predicate(_Filled({**item, **filled}))))
            except _NeedsValue as need:
                values = candidate_values(need.field, item)
                pending += [{**filled, need.field: value} for value in values]
            if len(outcomes) > 1:
                return None
        return outcomes.pop()

    return yardstick


YARDSTICKS: dict[str, Callable[[Mapping], bool | None]] = {
    concept: _three_valued(predicate) for concept, predicate in PREDICATES.items()
}
