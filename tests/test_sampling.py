"""Tests for the annotation sampling design (sampling.py) on a synthetic corpus."""

import json
import math
import random
import re
from fractions import Fraction

import pandas as pd
import pytest

import sampling

SMALL_ALLOCATION = {
    ("top", "trivial"): 5,
    ("top", "ordinary"): 20,
    ("top", "high_prior"): 10,
    ("reply", "trivial"): 5,
    ("reply", "ordinary"): 25,
    ("reply", "high_prior"): 10,
}
TRIVIAL_TEXTS = ["😍😍", "🔥🔥🔥 !!!", "123 456", "@fan_page.01 😂", "https://example.com/x 👍"]
MUSIC_TEXTS = ["the chorus is amazing", "that bass line", "el coro me encanta", "후렴 너무 좋아"]
ORDINARY_TEXTS = ["love this", "so good", "queen", "amo esta canción", "omg", "사랑해요", "супер"]
CRITICAL_TEXTS = ["this is so generic", "boring and overrated", "es basura", "this song is generic"]


def _synthetic_corpus(seed: int = 0) -> list[dict]:
    rng = random.Random(seed)
    records = []
    for song in range(3):
        for top in range(45):
            cid = f"Ug{song}x{top:03d}"
            records.append(_record(cid, _random_text(rng, CRITICAL_TEXTS), song, reply=False))
            for reply in range(rng.randint(0, 5)):
                text = _random_text(rng, [])
                records.append(_record(f"{cid}.r{reply}", text, song, reply=True))
    return records


def _random_text(rng: random.Random, extra: list[str]) -> str:
    pool = TRIVIAL_TEXTS + MUSIC_TEXTS + ORDINARY_TEXTS * 3 + extra
    text = rng.choice(pool)
    if rng.random() < 0.2:
        text += " and also " + " ".join(["really"] * rng.randint(5, 30))
    return text


def _record(cid: str, text: str, song: int, reply: bool) -> dict:
    return {
        "cid": cid,
        "text": text,
        "time": "1 day ago",
        "author": f"@author{cid}",
        "channel": f"channel{cid}",
        "votes": "3",
        "replies": "0",
        "heart": False,
        "reply": reply,
        "time_parsed": 1_700_000_000.0,
        "song_title": f"Song {song}",
        "artists": f"Artist {song}",
        "youtube_url": f"https://www.youtube.com/watch?v=song{song}",
    }


def _read_tree(root) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _rater_rows(output) -> dict[str, list[dict]]:
    rows = {}
    for name in ("pass_a", "pass_b"):
        files = sorted((output / "batches" / name).glob("batch_*.jsonl"))
        rows[name] = [json.loads(line) for path in files for line in path.open()]
    rows["pilot"] = [json.loads(line) for line in (output / "pilot/pilot.jsonl").open()]
    return rows


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    records = _synthetic_corpus()
    dataset = tmp_path_factory.mktemp("data") / "comments.json"
    dataset.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    return records, dataset


@pytest.fixture(scope="module")
def runs(corpus, tmp_path_factory):
    """Three full runs: seed 1 twice and seed 2 once."""
    _, dataset = corpus
    outputs = {}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sampling, "ALLOCATION", SMALL_ALLOCATION)
        for name, seed in [("first", 1), ("repeat", 1), ("other_seed", 2)]:
            output = tmp_path_factory.mktemp(name)
            sampling.main(
                ["--dataset", str(dataset), "--output", str(output), "--seed", str(seed)]
            )
            outputs[name] = output
    return outputs


def test_weights_sum_to_population_size(corpus, runs):
    records, _ = corpus
    strata = json.loads((runs["first"] / "strata.json").read_text())
    frame = pd.read_csv(runs["first"] / "sample_frame.csv", dtype={"item_id": str})
    exact = {s["stratum"]: Fraction(s["weight_exact"]) for s in strata["strata"]}
    assert sum(exact[stratum] for stratum in frame.stratum) == len(records)
    assert math.isclose(frame.weight.sum(), len(records))
    assert strata["weight_total"] == len(records)
    sampled_strata = [s for s in strata["strata"] if not s["census"]]
    assert sampled_strata, "the small allocation should force real sampling"


def test_every_population_row_falls_in_exactly_one_stratum(corpus, runs):
    records, _ = corpus
    lexicons = sampling.load_lexicons(sampling.ROOT / "annotation/strata_lexicons.yaml")
    population, _ = sampling.classify_population(records, {"Ug0x000": ["X"]}, lexicons)
    valid = {sampling.REGEX_STRATUM} | {f"{lv}_{bd}" for lv, bd in sampling.ALLOCATION}
    assert sorted(population.cid) == sorted(r["cid"] for r in records)
    assert population.cid.is_unique
    assert set(population.stratum) <= valid
    strata = json.loads((runs["first"] / "strata.json").read_text())["strata"]
    assert sum(s["N_h"] for s in strata) == len(records)


def test_sample_has_no_duplicate_cids_and_pilot_is_disjoint(runs):
    frame = pd.read_csv(runs["first"] / "sample_frame.csv")
    pilot = pd.read_csv(runs["first"] / "pilot/pilot_frame.csv")
    assert frame.cid.is_unique
    assert pilot.cid.is_unique
    assert not set(frame.cid) & set(pilot.cid)
    assert (pilot.cell != sampling.REGEX_STRATUM).all()


def test_same_seed_is_byte_identical_and_other_seed_differs(runs):
    first, repeat = _read_tree(runs["first"]), _read_tree(runs["repeat"])
    assert first == repeat
    sampled = pd.read_csv(runs["first"] / "sample_frame.csv")
    resampled = pd.read_csv(runs["other_seed"] / "sample_frame.csv")
    assert set(sampled.cid) != set(resampled.cid)


def test_rater_files_contain_only_allowed_keys(runs):
    frame = pd.read_csv(runs["first"] / "sample_frame.csv", dtype={"item_id": str})
    rows = _rater_rows(runs["first"])
    for records in rows.values():
        for record in records:
            assert tuple(record) == sampling.RATER_KEYS
            assert (record["parent_text"] is None) == (not record["is_reply"])
    for name in ("pass_a", "pass_b"):
        assert sorted(r["item_id"] for r in rows[name]) == sorted(frame.item_id)
    assert [r["item_id"] for r in rows["pass_a"]] != [r["item_id"] for r in rows["pass_b"]]
    assert all(re.fullmatch(r"I\d{4}", item_id) for item_id in frame.item_id)
    assert all(re.fullmatch(r"P\d{2}", r["item_id"]) for r in rows["pilot"])
    assert len(rows["pilot"]) == 6 * sampling.PILOT_PER_CELL


def test_band_assignment_for_hand_written_cases():
    filler_top = [_record(f"T{i}", "a fairly ordinary comment " * 3, 0, False) for i in range(40)]
    filler_reply = [_record(f"T0.f{i}", "a fairly ordinary reply " * 3, 0, True) for i in range(40)]
    cases = [
        _record("emoji", "😍🔥🔥 !!! 123", 0, False),
        _record("mention", "@some.handle 😂😂", 0, False),
        _record("chorus", "this chorus though", 0, False),
        _record("love", "love this", 0, False),
        _record("critic", "this is so generic", 0, False),
        _record("critic.r1", "ok", 0, True),
        _record("love.r1", "ok", 0, True),
    ]
    lexicons = sampling.load_lexicons(sampling.ROOT / "annotation/strata_lexicons.yaml")
    population, _ = sampling.classify_population(filler_top + filler_reply + cases, {}, lexicons)
    band = dict(zip(population.cid, population.band))
    assert band["emoji"] == "trivial"
    assert band["mention"] == "trivial"
    assert band["chorus"] == "high_prior"
    assert band["love"] == "ordinary"
    assert band["critic.r1"] == "high_prior"
    assert band["love.r1"] == "ordinary"


class _FixedStart:
    """Stands in for a generator so every possible random start can be enumerated."""

    def __init__(self, start: int):
        self.start = start

    def integers(self, high: int) -> int:
        assert 0 <= self.start < high
        return self.start


@pytest.mark.parametrize("size, n", [(10, 3), (17, 5), (100, 7), (9, 9), (12, 1)])
def test_systematic_sampling_has_exact_inclusion_probability(size, n):
    members = pd.DataFrame(
        {"cid": [f"c{i:03d}" for i in range(size)], "song_title": "s", "script_group": "latin"}
    )
    hits = dict.fromkeys(members.cid, 0)
    for start in range(size):
        drawn = sampling._systematic_sample(members, n, _FixedStart(start))
        assert len(drawn) == n and drawn.cid.is_unique
        for cid in drawn.cid:
            hits[cid] += 1
    # Over all equally likely starts each row is drawn n times: probability n / N.
    assert set(hits.values()) == {n}
