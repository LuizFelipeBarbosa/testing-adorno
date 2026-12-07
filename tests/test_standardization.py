"""Standardization measures on a small synthetic corpus."""

import json

import pytest

from standardization import (
    SCOPES,
    annotate,
    by_scope,
    exact_duplicate_summary,
    labelled_shares,
    load_comments,
    mask_slots,
    near_duplicate_summary,
    normalize_text,
    pooled_groups,
    pooled_summary,
    template_summary,
    top_clusters,
    wordless_summary,
)

CHILLS = "the bridge of this song gives me chills every single time i hear it"
SAVED = "this song saved my life last summer honestly"
PROMO = "check out my new channel for daily lofi mixes"


def _record(cid, author, text, video="v1", song="Song A"):
    return {
        "cid": cid,
        "text": text,
        "author": f"@{author}",
        "channel": f"UC{author}",
        "reply": "." in cid,
        "song_title": song,
        "youtube_url": f"https://www.youtube.com/watch?v={video}",
    }


RECORDS = [
    _record("p1", "alice", "Who's here in 2025?"),
    _record("p2", "bob", "who’s here in 2026!!"),
    _record("p1.r1", "carol", "@Hanai-eu7gf  me"),
    _record("p1.r2", "dave", "​@牛牛EGGY me"),
    _record("p3", "erin", PROMO),
    _record("p4", "erin", PROMO.upper()),
    _record("p5", "frank", SAVED),
    _record("p6", "grace", SAVED, video="v2", song="Song B"),
    _record("p7", "heidi", CHILLS, video="v2", song="Song B"),
    _record("p7.r1", "ivan", "@heidi " + CHILLS + "!!", video="v2", song="Song B"),
    _record("p8", "judy", "completely different words about nothing at all"),
    _record("p8.r1", "ken", "🔥 🔥🔥"),
]


@pytest.fixture(scope="module")
def frame(tmp_path_factory):
    path = tmp_path_factory.mktemp("corpus") / "comments.json"
    path.write_text(json.dumps(RECORDS, ensure_ascii=False), encoding="utf-8")
    return annotate(load_comments(path))


def _row(frame, cid):
    return frame.set_index("cid").loc[cid]


def test_leading_reply_mention_is_stripped():
    assert normalize_text("@Hanai-eu7gf  and she proved em wrong", True) == (
        "and she proved em wrong"
    )
    assert normalize_text("​@牛牛EGGY  Hi  there", True) == "hi there"
    assert normalize_text("@sarascialdoni. ok", True) == "ok"
    assert normalize_text("@TaylorSwift I love You", False) == "@taylorswift i love you"


def test_same_author_repeats_are_separated_from_cross_author(frame):
    assert _row(frame, "p3").repeat_kind == "same_author_only"
    assert _row(frame, "p4").repeat_kind == "same_author_only"
    assert _row(frame, "p1.r1").repeat_kind == "other_author_same_video"
    assert _row(frame, "p5").repeat_kind == "other_author_other_video_only"
    assert _row(frame, "p8").repeat_kind == "unique"


def test_roll_call_years_share_a_skeleton(frame):
    assert mask_slots("who's here in 2025?") == mask_slots("who’s here in 2026!!")
    assert mask_slots("anyone here on 24 february 2026") == "anyone here on <date>"
    assert mask_slots("sooooo good 😍😍 😍") == "soo good <emoji>"
    assert mask_slots("1:23 gives me chills") == "<time> gives me chills"
    first, second = _row(frame, "p1"), _row(frame, "p2")
    assert first.skeleton == second.skeleton
    assert first.skeleton_eligible and first.skeleton_authors == 2


def test_near_duplicates_cluster_and_unrelated_texts_do_not(frame):
    chills, chills_reply = _row(frame, "p7"), _row(frame, "p7.r1")
    assert chills.norm != chills_reply.norm
    assert chills.near_cluster == chills_reply.near_cluster >= 0
    assert chills.near_size == 2 and chills.near_authors == 2
    unrelated = _row(frame, "p8")
    assert unrelated.near_cluster not in {chills.near_cluster, _row(frame, "p5").near_cluster}
    assert unrelated.near_size == 1


def _assert_splits_add_up(result):
    """Every share in the top-level and reply splits sums to the all-rows share."""

    def walk(total, top, replies):
        if isinstance(total, dict) and {"rows", "denominator"} <= total.keys():
            assert top["rows"] + replies["rows"] == total["rows"]
            assert top["denominator"] + replies["denominator"] == total["denominator"]
        elif isinstance(total, dict):
            for key in total:
                walk(total[key], top[key], replies[key])

    walk(result["all"], result["top_level"], result["replies"])


def test_top_level_and_reply_denominators_add_up_to_total(frame):
    for summarise in (
        exact_duplicate_summary,
        near_duplicate_summary,
        template_summary,
        wordless_summary,
    ):
        result = by_scope(frame, summarise, per_song=True)
        _assert_splits_add_up(result)
        for song_result in result["per_song"].values():
            _assert_splits_add_up(song_result)
    assert by_scope(frame, wordless_summary)["all"]["emoji_only"]["rows"] == 1


def test_cluster_labels_partition_all_rows(frame):
    groups = pooled_groups(frame)
    clusters = top_clusters(frame, groups)
    assert len({cluster["cluster_id"] for cluster in clusters}) == len(clusters)
    assert sum(cluster["rows"] for cluster in clusters) <= len(frame)
    _assert_splits_add_up(pooled_summary(frame, groups, clusters)["in_exported_clusters"])

    labels = {clusters[0]["cluster_id"]: "greeting_or_rollcall", "missing": "meme"}
    result = labelled_shares(frame, groups, clusters, labels)
    assert result["unknown_cluster_ids"] == ["missing"]
    for scope in SCOPES:
        assert sum(
            shares[scope]["rows"] for shares in result["by_label"].values()
        ) == len(frame if scope == "all" else frame[frame.reply == (scope == "replies")])
