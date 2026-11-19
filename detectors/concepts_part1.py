"""Detectors for concepts 1-11 of docs/concepts.md (the listener behaviour Adorno describes).

Each concept is registered in detectors.composites.REGISTRY under its yardstick key.
Every detector reads cue hits (detectors/cues/*.yaml) and judges them with the
helpers of detectors.context: a cue counts only where the comment asserts it
(not negated, not inside a frame that attributes it to other people) and, where
it matters, only where it is about this song rather than a comment or another
song. Thread structure (a reply and its parent) decides roll-call answers,
replies that only agree with their parent, and replies that turn on a critic.
"""

from __future__ import annotations

from typing import Sequence

import regex

from detectors.composites import ELEMENT_CODES, cue_hits, not_written, reads_as_prose, register
from detectors.context import (
    TokenSpan,
    addresses_second_person,
    attribution_spans,
    clause_bounds,
    exemption_spans,
    has_negator,
    inside,
    is_negated,
    judging_language,
    same_clause,
    second_person_tokens,
)
from detectors.cues import CueHit
from detectors.normalize import PLACEHOLDERS, Comment

ELEMENT_CUES = tuple(f"element_{code.lower()}" for code in ELEMENT_CODES)
EMOTION_CUES = (
    "weeping",
    "chills",
    "emotional_effect",
    "personal_memory",
    "comfort_and_coping",
    "grief_and_dedication",
)
# Effects of the song on the commenter: the codebook's stance rules make these POS.
# Memories, losses and dedications are emotional but carry no stance by themselves.
MOVED_CUES = ("weeping", "chills", "emotional_effect", "comfort_and_coping")
ROLLCALL_ANSWER_MAX_WORDS = 8
FLAG_COMMENT_MAX_WORDS = 4  # words beside the flags in a comment read as an origin statement
DATE_STAMP_MAX_WORDS = 3  # words besides the date in a comment that only stamps the day
LYRIC_SHEET_MIN_LINES = 5
LYRIC_SHEET_MAX_LINE_WORDS = 12
LYRIC_SHEET_SHORT_SHARE = 0.8  # share of lines that must be short for a block of lines to read as lyrics
QUOTED_SHARE = 0.5  # share of the comment's words inside quotation marks for a quote to be the point
# Word limits count a Korean word as 1.5: it carries the particles and endings that
# English, Spanish and Portuguese write as separate words ("여기 있어요", "I am here").
KOREAN_WORD_WEIGHT = 1.5


# --- Concept 1: enthusiasm that names no musical item ------------------------------


def enthusiasm_no_musical_item(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Positive about this song or artist, and no element of the music named.

    A reply that only agrees ("fr", "same") or is only approving emoji takes its
    parent's stance (codebook rules 4 and 6), but never the parent's music level,
    so the element test applies to the reply alone. Answers to a roll-call take no
    stance from it ("yes ❤" under "anyone here in 2026? ❤").
    """
    if _names_musical_element(comment, hits):
        return False
    if comment.is_reply and parent is not None and _takes_parent_stance(comment, hits):
        return not _is_rollcall_prompt(parent, parent_hits) and _positive_stance(parent, parent_hits)
    return _positive_stance(comment, hits)


def _takes_parent_stance(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """A reply that only agrees, or a wordless reply with approving emoji (a
    wordless reply without them has no stance, and no parent changes that)."""
    if not _words(comment):
        return bool(cue_hits(hits, "positive_evaluation"))
    return _only_affirms(comment, hits)


def _positive_stance(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """POS in the codebook's sense: praise, a claim that the song stands apart, a
    report of being moved or a campaign for the song's numbers, with nothing
    negative about the song beside it (that would be MIXED or NEG). "Real music"
    counts as praise on its own only in a top-level comment: in replies it is
    usually said of the other commenter's music ("try Led Zeppelin, real music")."""
    if _criticises_song(comment, hits):
        return False
    return (
        bool(_praise(comment, hits))
        or asserting_difference(comment, hits)
        or (not comment.is_reply and bool(_asserted(comment, hits, "authenticity_claim")))
        or bool(_emotion_hits(comment, hits, MOVED_CUES))
        or fans_promoting(comment, hits)
    )


def _praise(comment: Comment, hits: Sequence[CueHit]) -> list[CueHit]:
    """Positive evaluations the comment asserts about this song or artist, and
    negated blame ("not boring", "zero vulgarity").

    Approving emoji next to words carry stance only when the words could be about
    the song (codebook rule 6): not in a reply, where they usually answer the
    commenter, and not on a roll-call or a greeting from somewhere.
    """
    praise = [
        hit
        for hit in _asserted(comment, hits, "positive_evaluation")
        if not _aimed_elsewhere(comment, hits, hit)
    ]
    words = [hit for hit in praise if not _is_placeholder(comment, hit)]
    emoji = [hit for hit in praise if _is_placeholder(comment, hit)]
    if emoji and not words and not _emoji_can_carry_stance(comment, hits):
        emoji = []
    negated_blame = [hit for hit in cue_hits(hits, "negative_evaluation") if is_negated(comment, hit)]
    return words + emoji + negated_blame


def _emoji_can_carry_stance(comment: Comment, hits: Sequence[CueHit]) -> bool:
    if comment.is_reply:
        return False
    if not _words(comment):
        return True
    return not (_is_rollcall_prompt(comment, hits) or cue_hits(hits, "origin_statement"))


def _criticises_song(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """Blame the comment asserts about this song: a negative evaluation not set apart
    from the song ("unlike the trash on the radio"), not attributed to others ("my
    friends hate it") and not aimed at a comment, a film or a person; negated praise
    ("not good"); or a stock mixed phrase ("guilty pleasure")."""
    set_apart = exemption_spans(comment) + attribution_spans(comment)
    blame = [
        hit
        for hit in _asserted(comment, hits, "negative_evaluation", set_apart)
        if not _aimed_elsewhere(comment, hits, hit)
    ]
    negated_praise = [hit for hit in cue_hits(hits, "positive_evaluation") if is_negated(comment, hit)]
    return bool(blame or negated_praise or _asserted(comment, hits, "ambivalence_phrase"))


def _aimed_elsewhere(comment: Comment, hits: Sequence[CueHit], hit: CueHit) -> bool:
    """Is an evaluation about something other than this song (codebook general rule 3)?

    It is when its clause names a comment ("underrated comment"); when it follows a
    greeting's place in its clause with no word for the song ("hello from Bucharest,
    an underrated city", but not "Muito bom, um salve do Brasil" or "love from Brazil,
    amazing song"); when its clause names another object such as the film the song
    comes from ("great movie") with no word for the song; or, in a reply, when it
    addresses "you" (the other commenter) or offers them a courtesy ("congrats!",
    "happy for you") without naming the song or artist.
    """
    def in_clause(name: str) -> bool:
        return any(same_clause(comment, hit, other) for other in cue_hits(hits, name))

    if in_clause("comment_target"):
        return True
    names_song = in_clause("song_reference")
    if not names_song and any(
        origin.token_start < hit.token_start
        and same_clause(comment, hit, origin)
        and not _is_placeholder(comment, origin)
        for origin in cue_hits(hits, "origin_statement")
    ):
        return True
    if in_clause("non_song_target") and not names_song:
        return True
    if comment.is_reply and not names_song:
        if in_clause("commenter_courtesy"):
            return True
        start, end = clause_bounds(comment, hit.token_start, judging_language(comment, hit))
        return any(start <= index < end for index in second_person_tokens(comment))
    return False


def _names_musical_element(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """An element of the music named (voice, melody, beat, instruments, harmony, a
    section, the lyrics), including a quoted lyric line or a posted lyric sheet.
    An element only looked up or sung along to ("looked up the lyrics") is not one."""
    mere_mentions = cue_hits(hits, "element_mere_mention")
    for name in ELEMENT_CUES:
        for hit in _asserted(comment, hits, name):
            if not any(_overlaps(hit, mention) for mention in mere_mentions):
                return True
    return bool(_quoted_lyric(comment, hits)) or _is_lyric_sheet(comment, hits)


# --- Concept 3: recognition and resemblance ----------------------------------------


def recognition_resemblance(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Says the song sounds like, recalls, copies or was heard in something else.

    "Sounds like a hit" (an evaluation), "reminds me of my dad" (a memory,
    concept 4) and "your comment reminded me of" are not comparisons of the song. A named era counts when it is joined to a
    sound or style in the same clause ("an 80s vibe", "90s pop is back").
    """
    not_comparisons = cue_hits(hits, "likeness_evaluative") + cue_hits(hits, "personal_memory")
    about_comments = cue_hits(hits, "comment_target")
    comparisons = [
        hit
        for hit in _asserted(comment, hits, "resemblance")
        if not any(_overlaps(hit, other) for other in not_comparisons)
        and not any(same_clause(comment, hit, target) for target in about_comments)
    ]
    if comparisons:
        return True
    styles = cue_hits(hits, "era_style")
    return any(
        any(same_clause(comment, era, style) for style in styles)
        for era in _asserted(comment, hits, "era_reference")
    )


# --- Concept 4: emotional release ---------------------------------------------------


def emotional_release(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Reports an emotional effect of the song or a personal meaning it has: tears,
    chills, being moved, comfort, a memory, a loss or a dedication.

    A cue counts unless it is negated ("I didn't cry"), attributed to other people
    ("people who say they cried"), or is crying in a clause with laughter ("I'm
    crying 💀 these comments"). Crying emoji alone are not in any cue (codebook:
    ambiguous).
    """
    return bool(_emotion_hits(comment, hits, EMOTION_CUES))


def _emotion_hits(comment: Comment, hits: Sequence[CueHit], names: Sequence[str]) -> list[CueHit]:
    """Hits of the emotion cues that are asserted and not attributed to others;
    crying counts only outside a clause with laughter ("crying lol" is laughing)."""
    attributed = attribution_spans(comment)
    laughter = cue_hits(hits, "laughter")
    return [
        hit
        for name in names
        for hit in _asserted(comment, hits, name, attributed)
        if name != "weeping" or not any(same_clause(comment, hit, laugh) for laugh in laughter)
    ]


# --- Concept 5: bodily response (retrieval) -------------------------------------------


def bodily_response(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Retrieval for rater verification: a reported physical response to the song
    (dancing, can't sit still, working out, driving with it loud), not negated."""
    return bool(_asserted(comment, hits, "bodily_response", attribution_spans(comment)))


# --- Concept 6: belonging and roll-calls ----------------------------------------------


def belonging_rollcalls(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """A roll-call prompt, an answer to one, an origin statement or fandom talk.

    Prompts, origins and fandom are found by pattern; answers by thread structure:
    a reply that declares presence or place under a parent that is a roll-call
    prompt. A comment working to raise the numbers is a campaign (concept 7), which
    the supplement puts first.
    """
    if fans_promoting(comment, hits):
        return False
    if comment.is_reply and parent is not None and _is_rollcall_prompt(parent, parent_hits):
        if _answers_rollcall(comment, hits):
            return True
    return (
        _is_rollcall_prompt(comment, hits)
        or _states_origin(comment, hits)
        or bool(_asserted(comment, hits, "fandom_identity"))
    )


def _is_rollcall_prompt(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """Asks who is here, or stamps the day with nothing else ("December 9 ❤")."""
    if _asserted(comment, hits, "rollcall_prompt"):
        return True
    return not comment.is_reply and _is_date_stamp(comment, hits)


def _is_date_stamp(comment: Comment, hits: Sequence[CueHit]) -> bool:
    dates = cue_hits(hits, "date_mention")
    if not dates:
        return False
    dated = {index for hit in dates for index in range(hit.token_start, hit.token_end)}
    other_words = [index for index in _words(comment) if index not in dated]
    return _word_count(comment, other_words) <= DATE_STAMP_MAX_WORDS


def _states_origin(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """An origin in words ("love from Finland", "80s kid here"), or flags in a
    comment that is little more than flags (codebook rule 6: flags alone are SOCIAL)."""
    origins = _asserted(comment, hits, "origin_statement")
    if any(not _is_placeholder(comment, hit) for hit in origins):
        return True
    return bool(origins) and _word_count(comment, _words(comment)) <= FLAG_COMMENT_MAX_WORDS


def _answers_rollcall(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """Answers the prompt for the replier, declaring presence, date or place
    (supplement, ROLLCALL_ANSWER): any reply stating an origin, or a short reply ("me",
    "yo", "here", "Bulgaria 🇧🇬", "13 jan") that does none of what an answer does not do:

    * give a verdict on the song, praise or blame ("mid song", "me encanta muchísimo",
      "a versão brasileira ficou melhor"): that is a reaction;
    * address the other commenter ("@ tu madre"): that is chat;
    * deny or negate ("no todos...", "não"): that answers nobody's presence.

    Emoji alone are a reaction, not an answer (codebook rule 6), unless they are flags.
    """
    if cue_hits(hits, "origin_statement"):
        return True
    words = _words(comment)
    if not words or _word_count(comment, words) > ROLLCALL_ANSWER_MAX_WORDS:
        return False
    praise = [hit for hit in _asserted(comment, hits, "positive_evaluation") if not _is_placeholder(comment, hit)]
    blame = _asserted(comment, hits, "negative_evaluation")
    return not (praise or blame or second_person_tokens(comment) or has_negator(comment))


# --- Concept 7: fans doing the promotion -------------------------------------------------


def fans_promoting(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Works to raise the song's numbers: calls to stream, vote or share, and view or
    chart figures given as an achievement or target. A reply that only cheers or
    agrees ("let's go", "yes") under such a parent joins the campaign."""
    if _asserted(comment, hits, "streaming_call"):
        return True
    figures = _asserted(comment, hits, "view_count") + _asserted(comment, hits, "chart_position")
    if figures and not _criticises_song(comment, hits):
        return True
    if comment.is_reply and parent is not None and _only_affirms(comment, hits):
        return fans_promoting(parent, parent_hits)
    return False


# --- Concept 8: part over whole ----------------------------------------------------------


def part_over_whole(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Singles out one moment: a timestamp, a quoted lyric line or a posted lyric
    sheet, or a named section of the song (intro, chorus, bridge, the ending)."""
    if cue_hits(hits, "timestamp"):
        return True
    if _quoted_lyric(comment, hits, parent) or _is_lyric_sheet(comment, hits):
        return True
    return bool(_asserted(comment, hits, "song_section"))


def _quoted_lyric(comment: Comment, hits: Sequence[CueHit], parent: Comment | None = None) -> list[CueHit]:
    """Quoted lines that make up most of the comment (a lyric quoted "with nothing
    added beyond emphasis"), and that do not quote the parent comment back at it.
    A quotation inside a longer argument is usually speech, a title or a comment."""
    quotes = [hit for hit in cue_hits(hits, "quoted_text") if parent is None or _quote_body(comment, hit) not in parent.folded]
    quoted_words = sum(hit.token_end - hit.token_start for hit in quotes)
    if not quotes or quoted_words < QUOTED_SHARE * len(_words(comment)):
        return []
    return quotes


def _quote_body(comment: Comment, hit: CueHit) -> str:
    return comment.view(hit.view)[hit.start + 1 : hit.end - 1].strip()


def _is_lyric_sheet(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """A lyric header ("[Verse 1]", "Lyrics:"), or many short lines in a row that do
    not read as prose (a story told one sentence per line is not a lyric sheet)."""
    if cue_hits(hits, "lyrics_header"):
        return True
    lines = [line for line in comment.plain.split("\n") if line.strip()]
    if len(lines) < LYRIC_SHEET_MIN_LINES or reads_as_prose(lines):
        return False
    short = sum(len(line.split()) <= LYRIC_SHEET_MAX_LINE_WORDS for line in lines)
    return short >= LYRIC_SHEET_SHORT_SHARE * len(lines)


# --- Concept 9: asserting that this artist is different ----------------------------------


def asserting_difference(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Claims, as a merit, that this song or artist stands apart from a field.

    Direct claims ("refreshing", "nobody sounds like her", "they don't make music
    like this anymore", "no twerking, just talent") count unless negated. Praise as
    "real music" or "a true artist" counts only with a field named in the same
    comment ("finally", "anymore", "the radio", "other artists").
    """
    for name in ("freshness", "distinction_claim", "explicitness_absence"):
        if _asserted(comment, hits, name):
            return True
    return bool(_asserted(comment, hits, "authenticity_claim")) and bool(
        _asserted(comment, hits, "field_reference")
    )


# --- Concept 10: turning on critics -------------------------------------------------------


def turning_on_critics(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Replies: goes after the person under a parent that criticises the song.
    Top-level comments: attacks other commenters or listeners as a group (the
    yardstick, attacks_person, does not ask whom the attack targets)."""
    if comment.is_reply:
        return parent is not None and _criticises_song(parent, parent_hits) and _attacks_person(comment, hits)
    return _attacks_commenters(comment, hits)


def _attacks_person(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """A taunt ("nobody asked", "haters"), or an insult aimed at "you"."""
    if _asserted(comment, hits, "critic_taunt"):
        return True
    return bool(_asserted(comment, hits, "insult")) and addresses_second_person(comment)


def _attacks_commenters(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """A taunt, or an insult in the same clause as a group of commenters or fans."""
    if _asserted(comment, hits, "critic_taunt"):
        return True
    audience = cue_hits(hits, "audience_reference")
    return any(
        any(same_clause(comment, insult, group) for group in audience)
        for insult in _asserted(comment, hits, "insult")
    )


# --- Concept 11: ambivalence (retrieval) ---------------------------------------------------


def ambivalence(
    comment: Comment,
    hits: Sequence[CueHit],
    parent: Comment | None = None,
    parent_hits: Sequence[CueHit] = (),
) -> bool:
    """Retrieval for rater verification: positive and negative about the song in one
    comment. A stock mixed phrase ("guilty pleasure", "not bad"), or praise asserted
    beside blame or negated praise ("I don't like her, but this is catchy"), with
    the blame not set apart from the song or attributed to others."""
    if _asserted(comment, hits, "ambivalence_phrase"):
        return True
    set_apart = exemption_spans(comment) + attribution_spans(comment)
    blame = _asserted(comment, hits, "negative_evaluation", set_apart)
    negated_praise = [hit for hit in cue_hits(hits, "positive_evaluation") if is_negated(comment, hit)]
    return bool(blame or negated_praise) and bool(_asserted(comment, hits, "positive_evaluation"))


# --- Shared helpers -----------------------------------------------------------------------


def _asserted(
    comment: Comment, hits: Sequence[CueHit], name: str, set_apart: Sequence[TokenSpan] = ()
) -> list[CueHit]:
    """Hits of one cue that the comment asserts: not negated, and not inside any of
    the given frame spans (attribution, exemption)."""
    return [
        hit
        for hit in cue_hits(hits, name)
        if not is_negated(comment, hit) and not inside(hit, list(set_apart))
    ]


def _overlaps(hit: CueHit, other: CueHit) -> bool:
    return hit.token_start < other.token_end and other.token_start < hit.token_end


def _is_placeholder(comment: Comment, hit: CueHit) -> bool:
    return hit.token_start < len(comment.tokens) and comment.tokens[hit.token_start].text in PLACEHOLDERS


def _words(comment: Comment) -> list[int]:
    """Indices of word tokens (placeholders such as <emoji_pos> are not words)."""
    return [index for index, token in enumerate(comment.tokens) if token.text not in PLACEHOLDERS]


_HANGUL_SYLLABLE = regex.compile(r"[가-힣]")


def _word_count(comment: Comment, indices: Sequence[int]) -> float:
    """The number of words at these token indices, a Korean word counting KOREAN_WORD_WEIGHT."""
    return sum(KOREAN_WORD_WEIGHT if _HANGUL_SYLLABLE.search(comment.tokens[index].text) else 1 for index in indices)


def _only_affirms(comment: Comment, hits: Sequence[CueHit]) -> bool:
    """Every word of the comment is a word of bare agreement or cheering."""
    words = _words(comment)
    covered = {index for hit in cue_hits(hits, "affirmation") for index in range(hit.token_start, hit.token_end)}
    return bool(words) and all(index in covered for index in words)


register("1_enthusiasm_no_musical_item", enthusiasm_no_musical_item)
register("2_repeated_formulas", not_written("2", "duplicate measures in standardization.py, not a pattern"))
register("3_recognition_resemblance", recognition_resemblance)
register("4_emotional_release", emotional_release)
register("5_bodily_response", bodily_response)
register("6_belonging_rollcalls", belonging_rollcalls)
register("7_fans_promoting", fans_promoting)
register("8_part_over_whole", part_over_whole)
register("9_asserting_difference", asserting_difference)
register("10_turning_on_critics", turning_on_critics)
register("11_ambivalence", ambivalence)
