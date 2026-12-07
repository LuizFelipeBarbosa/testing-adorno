"""Tests for the Portuguese and Korean supplement (supplement_sampling.py) on a synthetic corpus."""

import json
import random

import pandas as pd
import pytest

import sampling
import supplement_sampling as supplement

RULE_FILE = supplement.ROOT / "annotation/supplement/portuguese_frame_rule.yaml"
PORTUGUESE_TEXTS = [
    "não sei o que dizer",
    "muito bom",
    "Você é demais!",
    "Obrigada Jin 💜",
    "eu sou do Brasil",
    "ela é maravilhosa",
]
OTHER_LATIN_TEXTS = ["love this", "me encanta esta canción", "que linda música", "brasil 🇧🇷"]
KOREAN_TEXTS = ["노래 너무 좋아", "최고 https://example.com/a", "@fan_01 사랑해요 진짜 love"]
MIXED_TEXTS = ["Golden is the best song 최고"]
TRIVIAL_TEXTS = ["😍😍", "@user.name 🔥", "https://example.com/x"]


def _synthetic_corpus(seed: int = 0) -> list[dict]:
    rng = random.Random(seed)
    pool = PORTUGUESE_TEXTS * 2 + KOREAN_TEXTS * 2 + OTHER_LATIN_TEXTS + MIXED_TEXTS + TRIVIAL_TEXTS
    records = []
    for song in range(3):
        for top in range(40):
            cid = f"Ug{song}x{top:03d}"
            records.append(_record(cid, rng.choice(pool), song, reply=False))
            for reply in range(rng.randint(0, 4)):
                records.append(_record(f"{cid}.r{reply}", rng.choice(pool), song, reply=True))
    return records


def _record(cid: str, text: str, song: int, reply: bool) -> dict:
    return {
        "cid": cid,
        "text": text,
        "author": f"@author{cid}",
        "reply": reply,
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


def _pass_rows(output, name: str) -> list[dict]:
    files = sorted((output / "batches" / name).glob("batch_*.jsonl"))
    return [json.loads(line) for path in files for line in path.open(encoding="utf-8")]


@pytest.fixture(scope="module")
def rule():
    return supplement.load_portuguese_rule(RULE_FILE)


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    """Synthetic corpus plus main-sample and pilot keys covering some of its cids."""
    records = _synthetic_corpus()
    directory = tmp_path_factory.mktemp("data")
    dataset = directory / "comments.json"
    dataset.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    cids = [record["cid"] for record in records]
    main_sample, pilot = cids[::3], cids[1::7]
    pd.DataFrame({"item_id": range(len(main_sample)), "cid": main_sample}).to_csv(
        directory / "sample_frame.csv", index=False
    )
    pd.DataFrame({"item_id": range(len(pilot)), "cid": pilot}).to_csv(
        directory / "pilot_frame.csv", index=False
    )
    return {
        "records": records,
        "dataset": dataset,
        "sample_frame": directory / "sample_frame.csv",
        "pilot_frame": directory / "pilot_frame.csv",
        "already_sampled": set(main_sample) | set(pilot),
    }


@pytest.fixture(scope="module")
def runs(corpus, tmp_path_factory):
    """Three full runs with a small draw and small batches: seed 1 twice and seed 2 once."""
    outputs = {}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(supplement, "PER_LANGUAGE", 30)
        patch.setattr(supplement, "BATCH_SIZE", 25)
        for name, seed in [("first", 1), ("repeat", 1), ("other_seed", 2)]:
            output = tmp_path_factory.mktemp(name)
            supplement.main(
                [
                    "--dataset", str(corpus["dataset"]),
                    "--sample-frame", str(corpus["sample_frame"]),
                    "--pilot-frame", str(corpus["pilot_frame"]),
                    "--rule", str(RULE_FILE),
                    "--output", str(output),
                    "--seed", str(seed),
                ]
            )
            outputs[name] = output
    return outputs


@pytest.fixture(scope="module")
def key(runs):
    return pd.read_csv(runs["first"] / "supplement_frame.csv", dtype=str)


def test_rule_accepts_strong_tokens_and_supporting_pairs_only(rule):
    assert supplement.looks_portuguese("Não sei", rule)
    assert supplement.looks_portuguese("eu sou do brasil", rule)
    assert supplement.looks_portuguese("https://x.com/voce @fan muito bom", rule)
    assert not supplement.looks_portuguese("brasil 🇧🇷", rule)
    assert not supplement.looks_portuguese("me encanta esta canción", rule)
    assert not supplement.looks_portuguese("@muito_fan love this", rule)


def test_supplement_is_disjoint_from_main_sample_and_pilot(corpus, key, rule):
    assert not set(key.cid) & corpus["already_sampled"]
    frames = supplement.build_frames(corpus["records"], corpus["already_sampled"], rule)
    assert not set(frames.cid) & corpus["already_sampled"]
    assert key.cid.is_unique


def test_frame_rows_meet_their_language_rule(corpus, rule):
    by_cid = {record["cid"]: record for record in corpus["records"]}
    frames = supplement.build_frames(corpus["records"], set(), rule)
    assert set(frames.language_frame) == {"pt", "ko"}
    for row in frames.itertuples():
        cleaned = sampling._strip_urls_and_mentions(by_cid[row.cid]["text"])
        if row.language_frame == "ko":
            assert sampling._dominant_script(cleaned) == "hangul"
        else:
            assert sampling._dominant_script(cleaned) == "latin"
            assert supplement.looks_portuguese(by_cid[row.cid]["text"], rule)
    framed = set(frames.cid)
    for record in corpus["records"]:
        if record["text"] in TRIVIAL_TEXTS + MIXED_TEXTS + OTHER_LATIN_TEXTS:
            assert record["cid"] not in framed


def test_reruns_with_the_same_seed_are_identical(runs):
    first = _read_tree(runs["first"])
    assert first == _read_tree(runs["repeat"])
    assert first != _read_tree(runs["other_seed"])


def test_rater_records_have_exactly_the_allowed_keys_and_raw_text(corpus, runs, key):
    by_cid = {record["cid"]: record for record in corpus["records"]}
    cid_of = dict(zip(key.item_id, key.cid))
    for row in _pass_rows(runs["first"], "pass_a"):
        assert tuple(row) == sampling.RATER_KEYS
        record = by_cid[cid_of[row["item_id"]]]
        assert row["text"] == record["text"]
        assert row["is_reply"] is record["reply"]
        parent = by_cid[record["cid"].split(".", 1)[0]]
        assert row["parent_text"] == (parent["text"] if record["reply"] else None)


def test_each_pass_covers_every_item_once_in_its_own_order(runs, key):
    orders = {}
    for name in ("pass_a", "pass_b"):
        ids = [row["item_id"] for row in _pass_rows(runs["first"], name)]
        assert sorted(ids) == sorted(key.item_id)
        assert len(ids) == len(set(ids))
        orders[name] = ids
    assert orders["pass_a"] != orders["pass_b"]
    batch_files = sorted((runs["first"] / "batches/pass_a").glob("batch_*.jsonl"))
    assert len(batch_files) > 1
    assert all(len(path.read_text().splitlines()) <= 25 for path in batch_files)


def test_item_ids_are_sequential_and_key_has_the_documented_columns(key):
    assert list(key.columns) == supplement.KEY_COLUMNS
    assert sorted(key.item_id) == [f"S{n:04d}" for n in range(1, len(key) + 1)]
    assert set(key.language_frame) <= {"pt", "ko"}


def test_halves_are_balanced_within_each_cell(key):
    assert set(key.half) == {supplement.DEVELOPMENT, supplement.HELD_OUT}
    for _, cell in key.groupby(["language_frame", "level"]):
        counts = cell.half.value_counts()
        difference = counts.get(supplement.DEVELOPMENT, 0) - counts.get(supplement.HELD_OUT, 0)
        assert abs(difference) <= 1


def test_report_matches_the_key(runs, key):
    report = json.loads((runs["first"] / "supplement.json").read_text(encoding="utf-8"))
    assert report["seed"] == 1
    assert report["supplement_size"] == len(key)
    for language, levels in report["draws"].items():
        for level, counts in levels.items():
            cell = key[(key.language_frame == language) & (key.level == level)]
            assert counts["drawn"] == len(cell)
            assert counts["development"] + counts["held_out"] == len(cell)


def _frames(sizes: dict[tuple[str, str], int]) -> pd.DataFrame:
    rows = [
        {
            "cid": f"{language}{level}{number:04d}",
            "language_frame": language,
            "level": level,
            "song_title": f"Song {number % 3}",
            "script_group": "latin" if language == "pt" else "hangul",
        }
        for (language, level), size in sizes.items()
        for number in range(size)
    ]
    return pd.DataFrame(rows)


def test_draw_is_level_balanced_when_possible():
    frames = _frames(
        {("pt", "top"): 200, ("pt", "reply"): 300, ("ko", "top"): 151, ("ko", "reply"): 900}
    )
    drawn, allocation = supplement.draw_supplement(frames, seed=3, per_language=300)
    assert allocation == {"pt": {"top": 150, "reply": 150}, "ko": {"top": 150, "reply": 150}}
    assert (drawn.groupby(["language_frame", "level"]).size() == 150).all()


def test_a_short_level_is_taken_whole_and_the_other_level_fills_the_rest():
    frames = _frames(
        {("pt", "top"): 400, ("pt", "reply"): 60, ("ko", "top"): 100, ("ko", "reply"): 900}
    )
    drawn, allocation = supplement.draw_supplement(frames, seed=3, per_language=300)
    assert allocation == {"pt": {"top": 240, "reply": 60}, "ko": {"top": 100, "reply": 200}}
    counts = drawn.groupby(["language_frame", "level"]).size().to_dict()
    assert counts == {("pt", "top"): 240, ("pt", "reply"): 60, ("ko", "top"): 100, ("ko", "reply"): 200}
    short_levels = frames[frames.level.eq("reply") & frames.language_frame.eq("pt")]
    assert set(short_levels.cid) <= set(drawn.cid)


def test_small_frames_are_taken_whole():
    frames = _frames({("pt", "top"): 40, ("pt", "reply"): 70, ("ko", "top"): 5, ("ko", "reply"): 9})
    drawn, _ = supplement.draw_supplement(frames, seed=3, per_language=300)
    assert sorted(drawn.cid) == sorted(frames.cid)
