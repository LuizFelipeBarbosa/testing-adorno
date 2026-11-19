"""Detectors for concepts 12-17 of docs/concepts.md (commenters voicing his critique
or analysing the music).

Each concept is registered in detectors.composites.REGISTRY under its yardstick key.
Concept 17 is scored one element at a time, so it has one detector per element.

Concepts 12-16 are retrieval detectors: every comment they return from the corpus is
later coded by raters, so they are written for recall. Their exclusions are only the
errors that dominated the old rules: a cue that is negated, attributed to other people,
set apart from this song ("unlike the generic stuff"), or aimed at a comment ("what a
generic reply").
"""

from __future__ import annotations

from statistics import median
from typing import Sequence

import regex

from detectors.composites import ELEMENT_CODES, cue_hits, reads_as_prose, register
from detectors.context import (
    attribution_spans,
    clause_bounds,
    exemption_spans,
    inside,
    is_negated,
    judging_language,
)
from detectors.cues import CueHit
from detectors.normalize import Comment

COMMENT_TARGET_WINDOW = 3  # tokens on either side of a cue in which a comment word makes it about a comment
SECTION_RELATION_WINDOW = 6  # tokens between a section word and a word relating parts

# --- Shared helpers ------------------------------------------------------------------------

# Pasted lyrics name verses, choruses and words without saying anything about them.
# Section labels as lyric sites write them in English, Spanish, Portuguese and Korean.
_SECTION_LABEL = regex.compile(
    r"\[\s*(verse|chorus|pre.?chorus|post.?chorus|intro|outro|bridge|hook|interlude|refrain"
    r"|coro|pre.?coro|verso|estrofa|estribillo|puente|interludio"
    r"|refrao|pre.?refrao|estrofe|ponte"
    r"|후렴|벌스|브릿지|브리지|인트로|아웃트로|훅|코러스|프리 ?코러스|\d\s*절)"
)
_LYRICS_HEADING = regex.compile(r"^(lyrics|letra|letras|letra de la cancion|가사)\s*[:(\n]")
_PASTED_LYRICS_MIN_LINES = 8
_PASTED_LYRICS_MAX_LINE_LENGTH = 45  # median characters per line; lyric lines are short


def _is_pasted_lyrics(comment: Comment) -> bool:
    """Section labels ("[Verse 1]", "[Refrão]", "[후렴]"), a "Lyrics:" heading, or many
    short lines that do not read as prose."""
    text = comment.folded
    if _SECTION_LABEL.search(text) or _LYRICS_HEADING.match(text):
        return True
    lines = text.split("\n")
    return (
        len(lines) >= _PASTED_LYRICS_MIN_LINES
        and median(len(line) for line in lines) <= _PASTED_LYRICS_MAX_LINE_LENGTH
        and not reads_as_prose(lines)
    )


def _overlaps(hit: CueHit, others: Sequence[CueHit]) -> bool:
    return any(hit.token_start < other.token_end and other.token_start < hit.token_end for other in others)


def _aimed_at_comment(comment: Comment, hit: CueHit, comment_targets: Sequence[CueHit]) -> bool:
    """Is a word for a comment or commenter (cue ``comment_target``) next to the hit in
    its clause, within a few tokens on either side? The noun comes after the
    adjective in English ("a generic comment", "copy-paste replies") and before it in
    Spanish, Portuguese and Korean ("un comentario genérico", "comentário genérico",
    "댓글 진짜 뻔하다")."""
    clause_start, clause_end = clause_bounds(comment, hit.token_start, judging_language(comment, hit))
    after = range(hit.token_end, min(clause_end, hit.token_end + COMMENT_TARGET_WINDOW))
    before = range(max(clause_start, hit.token_start - COMMENT_TARGET_WINDOW), hit.token_start)
    return any(target.token_start in after or target.token_end - 1 in before for target in comment_targets)


def _asserted_hits(
    comment: Comment, hits: Sequence[CueHit], cues: Sequence[str], exempted: bool = True
) -> list[CueHit]:
    """Hits of ``cues`` that the comment asserts about music rather than about a comment:
    not negated, not attributed to other people, not aimed at a comment, and (when
    ``exempted``) not inside an exemption frame."""
    candidates = [hit for hit in hits if hit.cue in cues]
    if not candidates:
        return []
    attributed = attribution_spans(comment)
    set_apart = exemption_spans(comment) if exempted else []
    comment_targets = cue_hits(hits, "comment_target")
    return [
        hit
        for hit in candidates
        if not is_negated(comment, hit)
        and not inside(hit, attributed)
        and not inside(hit, set_apart)
        and not _aimed_at_comment(comment, hit, comment_targets)
    ]


def _praises_difference(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """Does the comment call this song fresh or unlike the rest (cues ``freshness`` and
    ``distinction_claim``, written for concept 9)?"""
    return any(
        not is_negated(comment, hit) for hit in hits if hit.cue in ("freshness", "distinction_claim")
    )


# --- Concept 12: voicing standardization ---------------------------------------------------

_SAMENESS_CUES = ("sameness_verdict", "sounds_the_same", "copy_accusation")


def voicing_standardization(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Concept 12 (retrieval): the comment calls music generic, formulaic, all the same,
    or a copy (copy accusations are in the yardstick, FORM = COPY).

    Excluded: a sameness cue that is negated, attributed, exempted or aimed at a
    comment, and comments that praise this song as fresh or unlike the rest
    ("everything sounds the same, this is different" is concept 9).
    """
    if not _asserted_hits(comment, hits, _SAMENESS_CUES):
        return False
    return not _praises_difference(comment, hits)


# --- Concept 13: voicing pseudo-individualization ------------------------------------------


def voicing_pseudo_individualization(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Concept 13 (retrieval): the comment says an artist's distinctiveness is
    manufactured or only apparent (cue ``pseudo_individuality``), or calls the artist
    or music manufactured (cue ``manufactured``); raters sort out plain promotion talk."""
    return bool(_asserted_hits(comment, hits, ("pseudo_individuality", "manufactured")))


# --- Concept 14: voicing the commodity or promotion critique -------------------------------

_COMMODITY_CUES = ("promotion_machinery", "bought_numbers", "manufactured", "industry_reference")


def voicing_commodity_critique(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Concept 14 (retrieval): the comment talks about the machinery of success:
    critical phrases (``promotion_machinery``, ``manufactured``), fraud accusations
    (``bought_numbers``, which on its own gives the fraud subset), or any mention of the
    industry, labels, marketing or algorithms (``industry_reference``), which raters
    sort into critique and neutral talk.

    Exemption frames are not applied: a critique of the industry made to praise this
    song ("after so many money grabs, this is real") is CRITIQUE_GENERAL, which counts.
    """
    return bool(_asserted_hits(comment, hits, _COMMODITY_CUES, exempted=False))


# --- Concept 16: talking about harmony or form ---------------------------------------------


def _relates_sections(hits: Sequence[CueHit]) -> bool:
    """A section word (cue ``element_form``) near a word relating parts (cue
    ``form_relation``: before, comes back, repeats, never returns, ...). A section merely
    named and praised ("the bridge is everything") has no such word. A relation word
    that is the section word itself ("structure" is both) does not count; one in the
    same token does, which is how Korean writes it ("후렴전에", "브릿지없이")."""
    relations = cue_hits(hits, "form_relation")
    return any(
        not _same_text(relation, section)
        and abs(relation.token_start - section.token_start) <= SECTION_RELATION_WINDOW
        for section in cue_hits(hits, "element_form")
        for relation in relations
    )


def _same_text(hit: CueHit, other: CueHit) -> bool:
    """Do two hits cover the same characters? Offsets are per view, so hits on different
    views are compared by token."""
    if hit.view == other.view:
        return hit.start < other.end and other.start < hit.end
    return hit.token_start < other.token_end and other.token_start < hit.token_end


def harmony_or_form_talk(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Concept 16 (retrieval): the comment talks about chords, key or harmonic movement
    (cue ``harmony_talk``), or relates sections of the song to each other.

    Negation is not excluded: what is missing ("it never goes back to the chorus") is
    structure talk. Pasted lyrics, full of section labels, are excluded.
    """
    if _is_pasted_lyrics(comment):
        return False
    return bool(cue_hits(hits, "harmony_talk")) or _relates_sections(hits)


# --- Concept 15: analysing the music -------------------------------------------------------

_ANALYSIS_CUES = ("music_technical", "moment_description", "shared_feature")
# Elements whose naming often comes with a description of how they sound or sit in the
# song. Voice and lyrics are left out: they are named mostly in praise ("her voice!"),
# and their specific forms (techniques, a line lifted from another song) are in the cues above.
_DESCRIBED_ELEMENTS = ("INSTR", "RHYTHM", "MELODY", "HARMONY", "FORM")


def analysing_music(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Concept 15 (retrieval): candidates for a specific, checkable description of the
    music. Specificity is not vocabulary, so this retrieves what such descriptions are
    made of: technical terms (``music_technical``), what happens at a moment
    (``moment_description``), a comparison naming what is shared (``shared_feature``),
    harmony or structure talk (concept 16), and any naming of the instruments,
    rhythm, melody, harmony or sections (concept 17). Raters decide which are specific."""
    if _is_pasted_lyrics(comment):
        return False
    return (
        any(hit.cue in _ANALYSIS_CUES for hit in hits)
        or harmony_or_form_talk(comment, hits)
        or any(_ELEMENT_DETECTORS[code](comment, hits) for code in _DESCRIBED_ELEMENTS)
    )


# --- Concept 17: which musical elements get named ------------------------------------------


def _element_detector(cue: str):
    """Concept 17, one element: the comment names this element of the song (cue
    ``element_<code>``).

    The yardstick lists elements only when the comment says something about the music
    (MUSIC 1 or more), so a hit does not count when the element is only something to
    look up or join in with (cue ``element_mere_mention``: "I looked up the lyrics", "a
    sing-along"), or when the whole comment is pasted lyrics. Negation is kept: "not
    enough tune" still names the melody.
    """

    def detector(
        comment: Comment,
        hits: Sequence[CueHit],
        parent: Comment | None = None,
        parent_hits: Sequence[CueHit] = (),
    ) -> bool:
        named = cue_hits(hits, cue)
        if not named or _is_pasted_lyrics(comment):
            return False
        mere_mentions = cue_hits(hits, "element_mere_mention")
        return any(not _overlaps(hit, mere_mentions) for hit in named)

    detector.__name__ = f"names_{cue}"
    return detector


_ELEMENT_DETECTORS = {code: _element_detector(f"element_{code.lower()}") for code in ELEMENT_CODES}

register("12_voicing_standardization", voicing_standardization)
register("13_voicing_pseudo_individualization", voicing_pseudo_individualization)
register("14_voicing_commodity_critique", voicing_commodity_critique)
register("15_analysing_music", analysing_music)
register("16_harmony_or_form_talk", harmony_or_form_talk)
for _code, _detector in _ELEMENT_DETECTORS.items():
    register(f"17_element_{_code}", _detector)
