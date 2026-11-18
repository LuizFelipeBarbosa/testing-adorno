"""Measure how standardized (repeated, templated) the frozen comment corpus is.

Every row-level property (is this text repeated, which near-duplicate cluster or
template skeleton does it belong to) is computed over the whole corpus. The
top-level, reply and per-song splits only change which rows are counted, so
their numerators and denominators add up to the all-rows figures.
"""

import argparse
import hashlib
import json
import math
import re
import time
import unicodedata
from pathlib import Path

import emoji
import numpy as np
import pandas as pd
import regex
from datasketch import MinHash, MinHashLSH
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parent

MIN_CHARS = 30
MIN_TOKENS = 5
SHINGLE_SIZE = 5
NUM_PERM = 128
JACCARD_THRESHOLD = 0.8
MIN_SKELETON_WORDS = 3
TOP_TEXTS = 100
TOP_AUTHOR_FRACTION = 0.01
TOP_PARENTS = 20
PROLIFIC_AUTHORS = 10
LARGEST_SKELETONS = 50
TOP_CLUSTERS = 100
CLUSTER_EXAMPLES = 5

LENGTH_FLOOR = (
    f"normalised text has >= {MIN_CHARS} characters or >= {MIN_TOKENS} whitespace "
    f"tokens; texts mostly in scripts written without spaces (CJK, Thai, Lao, "
    f"Khmer, Myanmar) need >= {MIN_CHARS} characters"
)
NEAR_FLOOR = f"normalised text has >= {MIN_CHARS} characters"
SKELETON_FLOOR = (
    f"masked skeleton has >= {MIN_SKELETON_WORDS} word tokens "
    "(tokens containing a letter, placeholders excluded)"
)
REPEAT_KINDS = [
    "same_author_only",
    "other_author_same_video",
    "other_author_other_video_only",
]
SCOPES = ["all", "top_level", "replies"]

NOTES = [
    f"Short texts collide by chance, so the headline exact-duplicate figure only "
    f"counts texts meeting the length floor ({LENGTH_FLOOR}), and every figure "
    f"states its own floor and denominator.",
    "One prolific account can dominate a group, so self-repetition is reported "
    "separately and near-duplicate and template figures are given with and "
    "without single-author groups.",
    "Translated templates (e.g. 'who's here in 2026' vs 'quién está aquí en "
    "2026') are not detected, so cross-language standardisation is undercounted.",
    "There is no comparison corpus, so nothing here says whether the level of "
    "repetition is high or low for YouTube comment sections.",
    "The corpus was collected with popularity sorting and is mostly replies, so "
    "popular prompts and the replies answering them are over-represented "
    "relative to a random sample of comments.",
    "Group membership is computed over the whole corpus; the top-level, reply "
    "and per-song splits only change which rows are counted.",
    "Author identity is the channel ID; the leading @mention is stripped from "
    "replies only (top-level comments starting with @ address the artist), and "
    "replies that consist of nothing but a mention become empty and are "
    "excluded from text-based denominators.",
    "Month names are masked for English, Spanish, Portuguese and Indonesian only, "
    "and 'may' only next to a number.",
    "Replies inherit their prompt: a few heavily answered top-level comments "
    "(roll-calls, 'where are you listening from', condolence threads) hold a "
    "large share of all replies, and short repeated replies such as 'me' mostly "
    "sit under such threads, so they read as answers to one question rather than "
    "as copied text.",
    "The character floor counts emoji, so long emoji runs pass it; near-duplicate "
    "and exact figures at the floor still include some wordless rows.",
    "A multi-author group is not proof of independent convergence: coordinated "
    "accounts and bots also post shared or generated variants.",
    "Masked skeletons also drop punctuation and mask URLs, beyond the numeric, "
    "date, timestamp, emoji and letter-repeat slots.",
]

_ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u00ad]")
# YouTube handles: letters (any script, with combining marks), digits, ".", "_", "-".
_LEADING_MENTION = regex.compile(r"^@+[\p{L}\p{M}\p{N}._\-]*")
_WHITESPACE = re.compile(r"\s+")
_UNSPACED_LETTER = regex.compile(
    r"[\p{Han}\p{Hiragana}\p{Katakana}\p{Thai}\p{Lao}\p{Khmer}\p{Myanmar}]"
)


def normalize_text(text: str, strip_mention: bool) -> str:
    """Normalise a comment for duplicate detection (emoji are kept)."""
    text = _ZERO_WIDTH.sub("", unicodedata.normalize("NFKC", text)).casefold()
    text = text.strip()
    if strip_mention:
        text = _LEADING_MENTION.sub("", text)
    return _WHITESPACE.sub(" ", text).strip()


def meets_length_floor(text: str) -> bool:
    if len(text) >= MIN_CHARS:
        return True
    letters = [char for char in text if char.isalpha()]
    unspaced = sum(bool(_UNSPACED_LETTER.match(char)) for char in letters)
    mostly_unspaced = bool(letters) and 2 * unspaced >= len(letters)
    return not mostly_unspaced and len(text.split()) >= MIN_TOKENS


# --- Slot masking -----------------------------------------------------------

_MONTHS = (
    "january february march april june july august september october november "
    "december enero febrero marzo abril mayo junio julio agosto septiembre "
    "setiembre octubre noviembre diciembre janeiro fevereiro março maio junho "
    "julho setembro outubro novembro dezembro januari februari maret mei juni "
    "juli agustus oktober desember"
).split()
_URL = re.compile(r"(?:https?://|www\.)\S+")
_TIMESTAMP = re.compile(r"(?<!\d)\d{1,2}:\d{2}(?::\d{2})?(?!\d)")
_NUMERIC_DATE = re.compile(r"(?<!\d)\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}(?!\d)")
_MONTH = re.compile(r"\b(?:" + "|".join(sorted(set(_MONTHS))) + r")\b")
_MAY_BEFORE_NUMBER = re.compile(r"\bmay\b(?=[\s,]*<(?:num|date)>)")
_MAY_AFTER_NUMBER = re.compile(r"(<num>\s*(?:of\s+)?)may\b")
_YEAR = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*(?:st|nd|rd|th)?")
_DATE_RUN = re.compile(
    r"<(?:num|date)>(?:[\s,./-]*(?:(?:de|del|of|the)\s+)?<(?:num|date)>)+"
)
_YOUTUBE_SHORTCODE = re.compile(r":[a-z][a-z0-9_-]*:")
_EMOJI_RUN = re.compile(r"<emoji>(?:\s*<emoji>)+")
_APOSTROPHE = re.compile("['\u2018\u2019\u02bc\u00b4`]")
_REPEATED_CHAR = re.compile(r"(.)\1{2,}")
_PLACEHOLDER = re.compile(r"<(?:url|time|date|num|emoji)>")


def mask_slots(text: str) -> str:
    """Reduce a normalised text to a template skeleton with slot placeholders.

    Besides the slots, punctuation is dropped (apostrophes join their word) so
    that "who's here in 2025??" and "who’s here in 2026!" share a skeleton.
    """
    text = _URL.sub(" <url> ", text)
    text = _TIMESTAMP.sub(" <time> ", text)
    text = _NUMERIC_DATE.sub(" <date> ", text)
    text = _MONTH.sub(" <date> ", text)
    text = _YEAR.sub(" <date> ", text)
    text = _NUMBER.sub(" <num> ", text)
    text = _MAY_BEFORE_NUMBER.sub(" <date> ", text)
    text = _MAY_AFTER_NUMBER.sub(r"\1 <date> ", text)
    text = _DATE_RUN.sub(_collapse_date_run, text)
    text = _replace_emoji(text, " <emoji> ")
    text = _EMOJI_RUN.sub("<emoji>", text)
    text = _drop_punctuation(text)
    text = _REPEATED_CHAR.sub(r"\1\1", text)
    return _WHITESPACE.sub(" ", text).strip()


def _drop_punctuation(text: str) -> str:
    text = _APOSTROPHE.sub("", text)
    return "".join(
        " " if unicodedata.category(char).startswith("P") else char for char in text
    )


def _collapse_date_run(match: re.Match) -> str:
    return " <date> " if "<date>" in match.group() else match.group()


def _replace_emoji(text: str, replacement: str) -> str:
    """Replace Unicode emoji and YouTube custom-emoji shortcodes (:name:)."""
    text = emoji.replace_emoji(text, replace=replacement)
    return _YOUTUBE_SHORTCODE.sub(replacement, text).replace("\N{VARIATION SELECTOR-16}", "")


def skeleton_word_count(skeleton: str) -> int:
    tokens = _PLACEHOLDER.sub(" ", skeleton).split()
    return sum(any(char.isalpha() for char in token) for token in tokens)


# --- Loading and row-level annotation ---------------------------------------


def load_comments(path: Path) -> pd.DataFrame:
    records = json.loads(path.read_text(encoding="utf-8"))
    frame = pd.DataFrame.from_records(records).rename(
        columns={
            "channel": "author_id",
            "song_title": "song",
            "youtube_url": "video",
        }
    )
    frame = frame[["cid", "text", "author", "author_id", "reply", "song", "video"]]
    frame["reply"] = frame.reply.astype(bool)
    frame["norm"] = [
        normalize_text(text, strip_mention=reply)
        for text, reply in zip(frame.text, frame.reply)
    ]
    return frame


def annotate(frame: pd.DataFrame) -> pd.DataFrame:
    """Add corpus-wide row properties used by every measure."""
    frame = frame.assign(
        meets_floor=frame.norm.map(meets_length_floor),
        repeat_kind=exact_repeat_kind(frame),
        near_cluster=near_duplicate_clusters(frame.norm),
        skeleton=frame.norm.map(mask_slots),
    )
    frame["skeleton_eligible"] = (
        frame.skeleton.map(skeleton_word_count) >= MIN_SKELETON_WORDS
    )
    frame[["near_size", "near_authors"]] = _group_size_and_authors(
        frame, "near_cluster", frame.near_cluster >= 0
    )
    frame[["skeleton_size", "skeleton_authors"]] = _group_size_and_authors(
        frame, "skeleton", frame.skeleton_eligible
    )
    return frame


def exact_repeat_kind(frame: pd.DataFrame) -> pd.Series:
    """Classify each row by who else wrote the identical normalised text."""

    def count(*keys):
        return frame.groupby(list(keys)).cid.transform("size")

    rows_with_text = count("norm")
    other_author_rows = rows_with_text - count("norm", "author_id")
    other_author_same_video = count("norm", "video") - count(
        "norm", "video", "author_id"
    )
    kind = np.select(
        [
            frame.norm == "",
            rows_with_text == 1,
            other_author_same_video > 0,
            other_author_rows > 0,
        ],
        ["empty", "unique", "other_author_same_video", "other_author_other_video_only"],
        default="same_author_only",
    )
    return pd.Series(kind, index=frame.index)


def near_duplicate_clusters(norms: pd.Series) -> pd.Series:
    """Connected components of texts with character 5-gram Jaccard >= threshold.

    Returns a cluster number per row, or -1 for texts below the length floor.
    Identical texts share a cluster (their Jaccard is 1).
    """
    eligible = norms.str.len() >= MIN_CHARS
    texts = sorted(set(norms[eligible]))
    shingles = [_shingles(text) for text in texts]
    verified = [
        (i, j)
        for i, j in _lsh_candidate_pairs(shingles)
        if _jaccard(shingles[i], shingles[j]) >= JACCARD_THRESHOLD
    ]
    labels = _components(len(texts), verified)
    cluster_of_text = dict(zip(texts, labels))
    return norms.map(lambda text: cluster_of_text.get(text, -1)).astype(int)


def _shingles(text: str) -> set[str]:
    return {text[i : i + SHINGLE_SIZE] for i in range(len(text) - SHINGLE_SIZE + 1)}


def _jaccard(left: set, right: set) -> float:
    return len(left & right) / len(left | right)


def _lsh_candidate_pairs(shingle_sets: list[set[str]]) -> set[tuple[int, int]]:
    hashes = MinHash.bulk(
        ([shingle.encode("utf-8") for shingle in shingles] for shingles in shingle_sets),
        num_perm=NUM_PERM,
        seed=1,
    )
    lsh = MinHashLSH(threshold=JACCARD_THRESHOLD, num_perm=NUM_PERM)
    with lsh.insertion_session() as session:
        for index, minhash in enumerate(hashes):
            session.insert(index, minhash)
    return {
        (index, other)
        for index, minhash in enumerate(hashes)
        for other in lsh.query(minhash)
        if other > index
    }


def _components(size: int, pairs: list[tuple[int, int]]) -> np.ndarray:
    if size == 0:
        return np.array([], dtype=int)
    edges = np.array(pairs, dtype=int).reshape(-1, 2)
    graph = coo_matrix(
        (np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(size, size)
    )
    return connected_components(graph, directed=False)[1]


def _group_size_and_authors(
    frame: pd.DataFrame, key: str, eligible: pd.Series
) -> pd.DataFrame:
    """Corpus-wide rows and distinct authors of each row's group (0 if ineligible)."""
    grouped = frame[eligible].groupby(key)
    stats = pd.DataFrame(
        {
            "size": grouped.cid.transform("size"),
            "authors": grouped.author_id.transform("nunique"),
        }
    )
    return stats.reindex(frame.index, fill_value=0).astype(int)


# --- Summaries ----------------------------------------------------------------


def share(mask: pd.Series) -> dict:
    rows, denominator = int(mask.sum()), len(mask)
    return {
        "rows": rows,
        "denominator": denominator,
        "share": round(rows / denominator, 4) if denominator else None,
    }


def by_scope(frame: pd.DataFrame, summarise, per_song: bool = False) -> dict:
    result = {scope: summarise(_scope(frame, scope)) for scope in SCOPES}
    if per_song:
        result["per_song"] = {
            song: {scope: summarise(_scope(rows, scope)) for scope in SCOPES}
            for song, rows in frame.groupby("song", sort=True)
        }
    return result


def _scope(frame: pd.DataFrame, scope: str) -> pd.DataFrame:
    if scope == "top_level":
        return frame[~frame.reply]
    if scope == "replies":
        return frame[frame.reply]
    return frame


def exact_duplicate_summary(rows: pd.DataFrame) -> dict:
    result = {}
    for name, floor, eligible in [
        ("all_texts", "normalised text is non-empty", rows.norm != ""),
        ("length_floor", LENGTH_FLOOR, rows.meets_floor),
    ]:
        kinds = rows.repeat_kind[eligible]
        result[name] = {
            "floor": floor,
            "repeated": share(kinds.isin(REPEAT_KINDS)),
            "by_kind": {kind: share(kinds == kind) for kind in REPEAT_KINDS},
        }
    non_empty = rows.norm[rows.norm != ""]
    result["all_texts"]["rows_after_first_occurrence_within_scope"] = int(
        non_empty.duplicated().sum()
    )
    return result


def near_duplicate_summary(rows: pd.DataFrame) -> dict:
    eligible = rows[rows.near_cluster >= 0]
    multi_author = eligible.near_authors >= 2
    clustered = eligible[eligible.near_size >= 2]
    authors_per_cluster = clustered.groupby("near_cluster").near_authors.first()
    texts_per_cluster = clustered.groupby("near_cluster").norm.nunique()
    return {
        "floor": NEAR_FLOOR,
        "clusters_of_2_or_more": int(len(authors_per_cluster)),
        "clusters_of_5_or_more": int(
            clustered[clustered.near_size >= 5].near_cluster.nunique()
        ),
        "multi_author_clusters": int((authors_per_cluster >= 2).sum()),
        "clusters_with_more_than_one_distinct_text": int((texts_per_cluster >= 2).sum()),
        "in_cluster_of_2_or_more": share(eligible.near_size >= 2),
        "in_cluster_of_5_or_more": share(eligible.near_size >= 5),
        "in_multi_author_cluster_of_2_or_more": share(
            (eligible.near_size >= 2) & multi_author
        ),
        "in_multi_author_cluster_of_5_or_more": share(
            (eligible.near_size >= 5) & multi_author
        ),
        "distinct_authors_per_cluster": _bucket_counts(authors_per_cluster),
    }


def _bucket_counts(values: pd.Series) -> dict:
    buckets = {"1": (1, 1), "2-4": (2, 4), "5-9": (5, 9), "10-49": (10, 49), "50+": (50, math.inf)}
    return {
        name: int(values.between(low, high).sum()) for name, (low, high) in buckets.items()
    }


def template_summary(rows: pd.DataFrame) -> dict:
    eligible = rows[rows.skeleton_eligible]
    in_group = eligible.skeleton_size >= 2
    multi_author = in_group & (eligible.skeleton_authors >= 2)
    return {
        "floor": SKELETON_FLOOR,
        "in_skeleton_group": share(in_group),
        "in_multi_author_skeleton_group": share(multi_author),
        "in_multi_author_skeleton_group_of_all_rows": share(
            rows.skeleton_eligible
            & (rows.skeleton_size >= 2)
            & (rows.skeleton_authors >= 2)
        ),
    }


def largest_skeletons(frame: pd.DataFrame) -> list[dict]:
    grouped = frame[frame.skeleton_eligible].groupby("skeleton")
    table = pd.DataFrame(
        {
            "rows": grouped.size(),
            "authors": grouped.author_id.nunique(),
            "distinct_texts": grouped.norm.nunique(),
            "reply_rows": grouped.reply.sum(),
            "songs": grouped.song.nunique(),
        }
    ).reset_index()
    table = table.sort_values(["rows", "skeleton"], ascending=[False, True])
    return [
        {key: (value if isinstance(value, str) else int(value)) for key, value in row.items()}
        for row in table.head(LARGEST_SKELETONS).to_dict("records")
    ]


def concentration_summary(rows: pd.DataFrame) -> dict:
    """Concentration within the scope: texts and authors are ranked inside it."""
    non_empty = rows.norm[rows.norm != ""]
    text_counts = non_empty.value_counts()
    author_counts = rows.author_id.value_counts()
    top_author_count = max(1, math.ceil(TOP_AUTHOR_FRACTION * len(author_counts)))
    top_authors = author_counts.head(top_author_count)
    replies = rows.cid[rows.reply]
    parent_counts = _parent_cid(replies).value_counts()
    return {
        "top_100_texts": {
            "definition": f"rows whose normalised text is one of the {TOP_TEXTS} most "
            "frequent normalised texts in this scope; denominator is non-empty rows",
            **share(non_empty.isin(text_counts.head(TOP_TEXTS).index)),
        },
        "top_1_percent_authors": {
            "definition": f"rows written by the {top_author_count} most prolific "
            f"authors (top {TOP_AUTHOR_FRACTION:.0%} of {len(author_counts)} "
            "authors in this scope)",
            **share(rows.author_id.isin(top_authors.index)),
        },
        "authors_with_exactly_one_row": {
            "definition": "distinct authors in this scope with one row; "
            "denominator is distinct authors, not rows",
            **share(author_counts == 1),
        },
        "replies_under_most_replied_parents": {
            "definition": f"reply rows whose parent is one of the {TOP_PARENTS} "
            "top-level comments with most replies in this scope; denominator is "
            "reply rows",
            **share(_parent_cid(replies).isin(parent_counts.head(TOP_PARENTS).index)),
        },
        "most_prolific_authors": [
            _author_profile(rows[rows.author_id == author_id])
            for author_id in author_counts.head(PROLIFIC_AUTHORS).index
        ],
    }


def _parent_cid(reply_cids: pd.Series) -> pd.Series:
    return reply_cids.str.split(".", n=1).str[0]


def _author_profile(rows: pd.DataFrame) -> dict:
    return {
        "author": rows.author.iloc[0],
        "rows": len(rows),
        "distinct_normalised_texts": int(rows.norm.nunique()),
        "songs": int(rows.song.nunique()),
        "reply_rows": int(rows.reply.sum()),
        "self_repeat_rows": int((rows.repeat_kind == "same_author_only").sum()),
    }


def wordless_summary(rows: pd.DataFrame) -> dict:
    norms = rows.norm
    no_letters = (norms != "") & ~norms.map(_has_letter)
    return {
        "denominator_note": "all rows in scope; categories overlap (emoji-only and "
        "timestamp-only rows also have no letters)",
        "empty_after_normalisation": share(norms == ""),
        "emoji_only": share(norms.map(_is_emoji_only)),
        "timestamp_only": share(norms.map(_is_timestamp_only)),
        "no_letters": share(no_letters),
    }


def _has_letter(text: str) -> bool:
    return any(char.isalpha() for char in text)


def _is_emoji_only(text: str) -> bool:
    """Only emoji (Unicode or YouTube :shortcode:) once whitespace is removed."""
    compact = _WHITESPACE.sub("", text)
    return bool(compact) and _replace_emoji(compact, "") == ""


def _is_timestamp_only(text: str) -> bool:
    """At least one timestamp and, apart from emoji, no letters or digits."""
    if not _TIMESTAMP.search(text):
        return False
    rest = _replace_emoji(_TIMESTAMP.sub("", text), "")
    return not any(char.isalnum() for char in rest)


# --- Pooled clusters ------------------------------------------------------------

POOLING_RULE = (
    "Rows are linked when they share a normalised text, a near-duplicate cluster "
    "or an eligible masked skeleton; pooled groups are the connected components "
    "of that graph, so every row belongs to exactly one group and no row is "
    "counted twice."
)


def pooled_groups(frame: pd.DataFrame) -> pd.Series:
    """Pooled group number per row (rows that repeat nothing get their own group)."""
    links = [
        frame.norm.where(frame.norm != ""),
        frame.near_cluster.where(frame.near_cluster >= 0),
        frame.skeleton.where(frame.skeleton_eligible),
    ]
    pairs = []
    for key in links:
        linked = key.dropna()
        first_row = linked.index.to_series().groupby(linked).transform("first")
        pairs.extend(zip(first_row.to_numpy(), linked.index.to_numpy()))
    return pd.Series(_components(len(frame), pairs), index=frame.index)


def _describe_group(rows: pd.DataFrame) -> dict:
    text_counts = rows.norm.value_counts()
    text_counts = text_counts.iloc[
        np.lexsort((text_counts.index.to_numpy(), -text_counts.to_numpy()))
    ]
    representative = text_counts.index[0]
    examples = [
        {
            "normalised_text": text,
            "raw_example": rows.text[rows.norm == text].iloc[0],
            "rows_with_this_normalised_text": int(count),
        }
        for text, count in text_counts.head(CLUSTER_EXAMPLES).items()
    ]
    skeletons = rows.skeleton[rows.skeleton_eligible].value_counts()
    return {
        "cluster_id": "g" + hashlib.sha1(representative.encode("utf-8")).hexdigest()[:10],
        "rows": len(rows),
        "distinct_authors": int(rows.author_id.nunique()),
        "distinct_normalised_texts": int(len(text_counts)),
        "share_top_level": round(float((~rows.reply).mean()), 4),
        "share_reply": round(float(rows.reply.mean()), 4),
        "share_meeting_length_floor": round(float(rows.meets_floor.mean()), 4),
        "rows_in_near_duplicate_clusters": int((rows.near_size >= 2).sum()),
        "most_common_skeleton": skeletons.index[0] if len(skeletons) else None,
        "songs": {song: int(count) for song, count in rows.song.value_counts().items()},
        "examples": examples,
    }


def top_clusters(
    frame: pd.DataFrame,
    groups: pd.Series,
    at_length_floor: bool = False,
    exclude: list[int] = (),
) -> list[dict]:
    """Describe the largest pooled groups; "_group" keeps the internal number.

    With at_length_floor, only groups where most rows meet the length floor are
    eligible, so that longer formulas (lyric quotes, promotion) are not crowded
    out by one-word answers.
    """
    sizes = groups.value_counts()
    eligible = sizes >= 2
    if at_length_floor:
        floor_share = frame.meets_floor.groupby(groups).mean().reindex(sizes.index)
        eligible &= floor_share >= 0.5
    candidates = sizes[eligible].drop(list(exclude), errors="ignore")
    if candidates.empty:
        return []
    # Describe every group tied at the cut so the ID tie-break decides who is in.
    cutoff = candidates.iloc[min(TOP_CLUSTERS, len(candidates)) - 1]
    described = [
        {**_describe_group(frame[groups == group]), "_group": group}
        for group in candidates[candidates >= cutoff].index
    ]
    described.sort(key=lambda group: (-group["rows"], group["cluster_id"]))
    return [
        {"rank": rank, **group} for rank, group in enumerate(described[:TOP_CLUSTERS], 1)
    ]


def pooled_summary(frame: pd.DataFrame, groups: pd.Series, clusters: list[dict]) -> dict:
    sizes = groups.map(groups.value_counts())
    exported = groups.isin([cluster["_group"] for cluster in clusters])
    return {
        "rule": POOLING_RULE,
        "groups_of_2_or_more": int((groups.value_counts() >= 2).sum()),
        "in_group_of_2_or_more": _shares_by_scope(frame, sizes >= 2),
        "in_exported_clusters": {
            "definition": f"rows in the {TOP_CLUSTERS} largest pooled groups plus "
            f"the {TOP_CLUSTERS} largest further groups where most rows meet the "
            "length floor (both lists in top_clusters.json)",
            **_shares_by_scope(frame, exported),
        },
    }


def labelled_shares(
    frame: pd.DataFrame, groups: pd.Series, clusters: list[dict], labels: dict
) -> dict:
    """Share of rows per label; rows of unlabelled exported clusters and rows
    outside the export get their own buckets, so the shares sum to one."""
    exported_ids = {cluster["cluster_id"] for cluster in clusters}
    label_of_group = {
        cluster["_group"]: labels.get(cluster["cluster_id"], "unlabelled")
        for cluster in clusters
    }
    row_label = groups.map(label_of_group).fillna("outside_exported_clusters")
    return {
        "definition": "share of all rows in scope whose pooled group carries each "
        "label; denominators are all rows in the scope",
        "labelled_clusters": len(exported_ids & set(labels)),
        "unknown_cluster_ids": sorted(set(labels) - exported_ids),
        "by_label": {
            label: _shares_by_scope(frame, row_label == label)
            for label in sorted(set(row_label))
        },
    }


def _shares_by_scope(frame: pd.DataFrame, mask: pd.Series) -> dict:
    return {scope: share(mask[_scope(frame, scope).index]) for scope in SCOPES}


# --- Headline -------------------------------------------------------------------


def headline(summary: dict) -> list[dict]:
    """The figures meant for publication, each with definition, floor and denominator."""

    def pick(section, *path):
        return {scope: _dig(summary[section][scope], path) for scope in SCOPES}

    return [
        {
            "name": "exact_repeat_at_length_floor",
            "definition": "share of rows whose normalised text is identical to at "
            "least one other row in the corpus",
            "floor": LENGTH_FLOOR,
            **pick("exact_duplicates", "length_floor", "repeated"),
        },
        {
            "name": "exact_repeat_by_other_author_at_length_floor",
            "definition": "share of rows whose identical normalised text was also "
            "written by a different author (same or other video)",
            "floor": LENGTH_FLOOR,
            **{
                scope: _sum_shares(
                    summary["exact_duplicates"][scope]["length_floor"]["by_kind"],
                    ["other_author_same_video", "other_author_other_video_only"],
                )
                for scope in SCOPES
            },
        },
        {
            "name": "near_duplicate_multi_author",
            "definition": "share of rows in a near-duplicate cluster (character "
            f"5-gram Jaccard >= {JACCARD_THRESHOLD}) of at least 2 rows written by "
            "at least 2 distinct authors",
            "floor": NEAR_FLOOR,
            **pick("near_duplicates", "in_multi_author_cluster_of_2_or_more"),
        },
        {
            "name": "template_multi_author",
            "definition": "share of rows whose slot-masked skeleton (URLs, numbers, "
            "dates, month names, timestamps and emoji runs masked, punctuation "
            "dropped, letter repeats shortened) is shared by at least 2 distinct "
            "authors",
            "floor": SKELETON_FLOOR,
            **pick("templates", "in_multi_author_skeleton_group"),
        },
        {
            "name": "emoji_only",
            "definition": "share of rows consisting only of emoji once whitespace "
            "is removed",
            "floor": "none; denominator is all rows",
            **pick("wordless", "emoji_only"),
        },
        {
            "name": "top_100_texts",
            "definition": f"share of non-empty rows covered by the {TOP_TEXTS} most "
            "frequent normalised texts in the scope",
            "floor": "none; denominator is non-empty rows",
            **{
                scope: {
                    key: summary["concentration"][scope]["top_100_texts"][key]
                    for key in ("rows", "denominator", "share")
                }
                for scope in SCOPES
            },
        },
    ]


def _dig(node: dict, path: tuple) -> dict:
    for key in path:
        node = node[key]
    return node


def _sum_shares(by_kind: dict, kinds: list[str]) -> dict:
    rows = sum(by_kind[kind]["rows"] for kind in kinds)
    denominator = by_kind[kinds[0]]["denominator"]
    return {
        "rows": rows,
        "denominator": denominator,
        "share": round(rows / denominator, 4) if denominator else None,
    }


# --- CLI --------------------------------------------------------------------------


def _dataset_info(frame: pd.DataFrame, dataset: Path) -> dict:
    return {
        "path": str(dataset.relative_to(ROOT) if dataset.is_relative_to(ROOT) else dataset),
        "sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
        "rows": len(frame),
        "top_level_rows": int((~frame.reply).sum()),
        "reply_rows": int(frame.reply.sum()),
        "songs": int(frame.song.nunique()),
        "videos": int(frame.video.nunique()),
        "authors": int(frame.author_id.nunique()),
    }


PARAMETERS = {
    "min_chars": MIN_CHARS,
    "min_tokens": MIN_TOKENS,
    "shingle_size": SHINGLE_SIZE,
    "minhash_permutations": NUM_PERM,
    "jaccard_threshold": JACCARD_THRESHOLD,
    "min_skeleton_words": MIN_SKELETON_WORDS,
    "top_texts": TOP_TEXTS,
    "top_author_fraction": TOP_AUTHOR_FRACTION,
    "top_clusters": TOP_CLUSTERS,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/comments_merged.json")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/generated")
    parser.add_argument(
        "--cluster-labels",
        type=Path,
        help="JSON object mapping cluster_id from top_clusters.json to a label",
    )
    args = parser.parse_args()
    started = time.perf_counter()

    frame = annotate(load_comments(args.dataset))
    groups = pooled_groups(frame)
    clusters = top_clusters(frame, groups)
    floor_clusters = top_clusters(
        frame, groups, at_length_floor=True, exclude=[c["_group"] for c in clusters]
    )
    exported = clusters + floor_clusters
    summary = {
        "dataset": _dataset_info(frame, args.dataset),
        "parameters": PARAMETERS,
        "notes": NOTES,
        "exact_duplicates": by_scope(frame, exact_duplicate_summary, per_song=True),
        "near_duplicates": by_scope(frame, near_duplicate_summary, per_song=True),
        "templates": {
            **by_scope(frame, template_summary, per_song=True),
            "largest_skeletons": largest_skeletons(frame),
        },
        "concentration": by_scope(frame, concentration_summary),
        "wordless": by_scope(frame, wordless_summary, per_song=True),
        "pooled_clusters": pooled_summary(frame, groups, exported),
    }
    if args.cluster_labels:
        labels = json.loads(args.cluster_labels.read_text(encoding="utf-8"))
        summary["cluster_labels"] = {
            "source": str(args.cluster_labels),
            **labelled_shares(frame, groups, exported, labels),
        }
    summary = {"headline": headline(summary), **summary}

    args.output.mkdir(parents=True, exist_ok=True)
    _write_json(args.output / "standardization.json", summary)
    _write_json(
        args.output / "top_clusters.json",
        {
            "rule": POOLING_RULE,
            "clusters": _public(clusters),
            "clusters_at_length_floor": _public(floor_clusters),
        },
    )
    print(json.dumps(summary["headline"], indent=2, ensure_ascii=False))
    print(f"Finished in {time.perf_counter() - started:.1f}s")


def _public(clusters: list[dict]) -> list[dict]:
    return [{key: value for key, value in c.items() if key != "_group"} for c in clusters]


def _write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
