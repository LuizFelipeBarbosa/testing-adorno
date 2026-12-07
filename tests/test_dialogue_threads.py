"""Tests for dialogue_threads.py on small synthetic corpora, census labels and thread labels."""

import json

import pandas as pd
import pytest

import dialogue_threads as dt
from annotation_data import UNRESOLVED
from estimates import _FALSE, _OUT, _TRUE

SEED = 11
SONG = "Song A"


# --- Synthetic corpus ------------------------------------------------------------


def _record(cid: str, person: str, reply: bool, text: str | None = None) -> dict:
    return {"cid": cid, "text": f"text of {cid}" if text is None else text,
            "author": f"@h{person}", "channel": f"UC{person}", "votes": "1", "replies": "0",
            "reply": reply, "time_parsed": 0.0, "song_title": SONG,
            "artists": f"Artist of {SONG}", "youtube_url": "u"}


def _thread(cid: str, parent: str, repliers: list[str], texts: dict | None = None) -> list[dict]:
    """A top-level comment and its replies. Reply cids run backwards (r999, r998, ...), so
    anything that sorts replies by cid instead of keeping stored order is caught."""
    texts = texts or {}
    return [_record(cid, parent, reply=False)] + [
        _record(f"{cid}.r{999 - k}", person, reply=True, text=texts.get(k))
        for k, person in enumerate(repliers)
    ]


def _talk(n: int) -> list[str]:
    """Reply authors for a conversation of n replies: x, then the top-level author p, then
    new people."""
    return ["x", "p"] + [f"u{k}" for k in range(n - 2)]


# Conversation threads by (name, stored replies, critical parent).
CONVERSATIONS = (
    [("crit0", 4, True), ("crit1", 4, True), ("crit2", 12, True), ("crit3", 31, True),
     ("aside", 5, False)]
    + [(f"short{k}", 5, False) for k in range(10)]
    + [(f"mid{k}", 15, False) for k in range(8)]
    + [(f"long{k}", 40, False) for k in range(3)]
)
NOT_CONVERSATIONS = {
    "flat": ["x", "y", "z"],          # nobody speaks twice
    "pair": ["x", "p"],               # fewer than 3 replies
    "solo": ["x", "x", "x"],          # a single reply author
    "critflat": ["x", "y", "z"],      # critical parent, but not a conversation
}
CRITICAL_IN_BOTH = {"crit0", "crit1", "crit2", "crit3", "critflat"}
CRITICAL_IN_A_ONLY = {"aside"}
HANDLE_TEXTS = {"crit0": {2: "​\xa0@hx\xa0 fair point", 3: "@hxreally?"}}


def _corpus() -> list[dict]:
    records = []
    for name, size, _ in CONVERSATIONS:
        records += _thread(name, "p", _talk(size), HANDLE_TEXTS.get(name))
    for name, repliers in NOT_CONVERSATIONS.items():
        records += _thread(name, "p", repliers)
    records.append(_record("lonely", "p", reply=False))
    return records


def _write_census(census_dir, records: list[dict]) -> None:
    """Task P frames and labels: NEG in both passes for CRITICAL_IN_BOTH, NEG in A only for
    CRITICAL_IN_A_ONLY, POS otherwise."""
    with_replies = sorted({r["cid"].split(".")[0] for r in records if r["reply"]})
    item_of = {cid: f"C{k:05d}" for k, cid in enumerate(with_replies, start=1)}
    census_dir.mkdir(parents=True)
    pd.DataFrame({"item_id": list(item_of.values()), "cid": list(item_of),
                  "song_title": SONG, "stored_replies": 1, "in_main_sample": False}).to_csv(
        census_dir / "parents_frame.csv", index=False)
    second = sorted(CRITICAL_IN_BOTH | CRITICAL_IN_A_ONLY)
    pd.DataFrame({"item_id": [item_of[c] for c in second], "selection": "pass_a_critical"}).to_csv(
        census_dir / "parents_b_frame.csv", index=False)

    def label(cid: str, critical: bool) -> dict:
        stance, form = ("NEG", "COPY") if critical else ("POS", None)
        return {"item_id": item_of[cid], "unsure": False, "object": "M", "stance": stance,
                "form": form}

    _write_jsonl(census_dir / "labels/parents_a/batch_01.jsonl",
                 [label(c, c in CRITICAL_IN_BOTH | CRITICAL_IN_A_ONLY) for c in with_replies])
    _write_jsonl(census_dir / "labels/parents_b/batch_01.jsonl",
                 [label(c, c in CRITICAL_IN_BOTH) for c in second])


def _write_jsonl(path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _jsonl(path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _batches(directory) -> list[list[dict]]:
    return [_jsonl(path) for path in sorted(directory.glob("batch_*.jsonl"))]


@pytest.fixture
def small_design(monkeypatch):
    monkeypatch.setattr(dt, "SAMPLE_SIZE", 20)
    monkeypatch.setattr(dt, "CRITICAL_SHARE", 6)
    monkeypatch.setattr(dt, "PILOT_SIZE", 4)
    monkeypatch.setattr(dt, "BATCH_THREADS", 4)
    monkeypatch.setattr(dt, "BATCH_COMMENTS", 60)


def _run_sample(root) -> dict:
    root.mkdir(parents=True, exist_ok=True)
    records = _corpus()
    (root / "corpus.json").write_text(json.dumps(records), encoding="utf-8")
    _write_census(root / "census", records)
    dt.main(["--dataset", str(root / "corpus.json"), "--census-dir", str(root / "census"),
             "--dialogue-dir", str(root / "dialogue"), "--seed", str(SEED), "sample"])
    out = root / "dialogue"
    return {
        "frame": pd.read_csv(out / "threads_frame.csv", keep_default_na=False),
        "pilot": pd.read_csv(out / "pilot/pilot_frame.csv", keep_default_na=False),
        "strata": json.loads((out / "strata.json").read_text()),
        "pass_a": _batches(out / "batches/pass_a"),
        "pass_b": _batches(out / "batches/pass_b"),
        "pilot_items": _jsonl(out / "pilot/pilot.jsonl"),
    }


# --- Population --------------------------------------------------------------------


@pytest.mark.parametrize("repliers, expected", [
    (["x", "y", "p"], True),        # the top-level author replying counts
    (["x", "y", "x"], True),        # a replier speaking twice
    (["x", "p"], False),            # fewer than 3 stored replies
    (["x", "x", "x"], False),       # only one person among the reply authors
    (["x", "y", "z"], False),       # nobody speaks more than once
])
def test_population_membership(repliers, expected):
    thread = dt._threads(_thread("t", "p", repliers))["t"]
    assert dt._is_conversation(thread) is expected


def test_population_and_strata_from_census(tmp_path, small_design):
    out = _run_sample(tmp_path)
    strata = {s["stratum"]: s for s in out["strata"]["strata"]}
    assert out["strata"]["population"] == len(CONVERSATIONS)
    assert {s: (v["N_h"], v["n_h"]) for s, v in strata.items()} == {
        "critical_3-9": (2, 2), "critical_10-29": (1, 1), "critical_30+": (1, 1),
        "other_3-9": (11, 7), "other_10-29": (8, 6), "other_30+": (3, 3),
    }
    frame = out["frame"]
    # critical in census pass A only is not a critical parent; non-conversations never sampled
    assert set(frame.parent_cid) >= {"crit0", "crit1", "crit2", "crit3"}
    assert not set(frame.parent_cid) & (set(NOT_CONVERSATIONS) | {"lonely"})
    assert not frame[frame.parent_cid == "aside"].critical_parent.any()
    assert frame.weight.sum() == pytest.approx(len(CONVERSATIONS))
    for stratum, rows in frame.groupby("stratum"):
        assert rows.weight.unique() == pytest.approx(strata[stratum]["N_h"] / len(rows))
    assert list(frame.thread_id) == [f"D{n:03d}" for n in range(1, 21)]
    assert strata["other_30+"]["census"] and not strata["other_3-9"]["census"]


# --- Allocation ----------------------------------------------------------------------


def _sizes(critical: tuple, other: tuple) -> dict:
    return {**{dt._stratum_name(True, b): n for b, n in zip(dt.BAND_NAMES, critical)},
            **{dt._stratum_name(False, b): n for b, n in zip(dt.BAND_NAMES, other)}}


def test_allocation_takes_every_critical_thread_when_60_or_fewer():
    allocation = dt._allocate(_sizes((15, 0, 3), (281, 297, 343)))
    assert allocation == _sizes((15, 0, 3), (60, 61, 61))
    assert sum(allocation.values()) == 200


def test_allocation_spreads_60_critical_threads_in_proportion():
    allocation = dt._allocate(_sizes((40, 25, 5), (500, 500, 500)))
    assert allocation == _sizes((34, 22, 4), (47, 47, 46))


def test_allocation_takes_a_small_band_whole_and_redistributes():
    allocation = dt._allocate(_sizes((0, 0, 0), (10, 200, 300)))
    assert allocation == _sizes((0, 0, 0), (10, 95, 95))
    assert dt._equal_split({"3-9": 10, "10-29": 50, "30+": 300}, 200) == {
        "3-9": 10, "10-29": 50, "30+": 140}
    assert dt._equal_split({"3-9": 5, "10-29": 6, "30+": 7}, 200) == {
        "3-9": 5, "10-29": 6, "30+": 7}


# --- Rater-facing threads --------------------------------------------------------------


def test_speaker_labels():
    labels = [dt._speaker_label(k) for k in (0, 1, 25, 26, 27, 51, 52, 701, 702)]
    assert labels == ["A", "B", "Z", "AA", "AB", "AZ", "BA", "ZZ", "AAA"]


def test_speakers_lettered_by_first_appearance_and_handles_rewritten():
    records = _thread("t", "p", ["x", "y", "p", "x", "q", "z"], texts={
        1: "​\xa0@hx\xa0 you are wrong",   # invisible characters kept around the letter
        2: "@hyreally?",                         # handle run into the text: a space is added
        3: "@hp, sure",
        4: "hello @hx",                          # not leading: untouched
        5: "@stranger who?",                     # not a participant: untouched
    })
    item, outcomes = dt._rater_thread("D001", dt._threads(records)["t"])
    assert list(item) == ["thread_id", "song_title", "artists", "comments"]
    assert [c["speaker"] for c in item["comments"]] == ["A", "B", "C", "A", "B", "D", "E"]
    texts = [c["text"] for c in item["comments"]]
    assert texts[2:7] == ["​\xa0@B\xa0 you are wrong", "@C really?", "@A, sure",
                          "hello @hx", "@stranger who?"]
    assert outcomes == ["no_leading_handle", "rewritten", "rewritten_space_added", "rewritten",
                        "no_leading_handle", "leading_handle_not_a_shown_speaker"]
    assert all(set(c) == {"speaker", "text"} for c in item["comments"])


def test_longest_matching_handle_wins():
    letters = {"@ab": "B", "@abc": "C"}
    assert dt._address_by_letter("@abc hi", letters) == ("@C hi", "rewritten")
    assert dt._address_by_letter("@ab hi", letters) == ("@B hi", "rewritten")


def test_truncation_at_25_replies():
    repliers = ["x", "p"] + [f"u{k}" for k in range(28)]
    thread = dt._threads(_thread("t", "p", repliers))["t"]
    item, _ = dt._rater_thread("D001", thread)
    assert len(item["comments"]) == 1 + dt.REPLIES_SHOWN
    assert [c["text"] for c in item["comments"][1:]] == [
        f"text of t.r{999 - k}" for k in range(dt.REPLIES_SHOWN)]


def test_late_speaker_handle_not_rewritten():
    repliers = ["x", "p"] + [f"u{k}" for k in range(23)] + ["late", "late"]
    texts = {24: "@hlate hi"}  # reply 25 names someone who first speaks as reply 26
    item, outcomes = dt._rater_thread("D001", dt._threads(_thread("t", "p", repliers, texts))["t"])
    assert item["comments"][-1]["text"] == "@hlate hi"
    assert outcomes[-1] == "leading_handle_not_a_shown_speaker"


def test_batches_frame_and_pilot(tmp_path, small_design):
    out = _run_sample(tmp_path)
    frame = out["frame"].set_index("thread_id")
    for name in ("pass_a", "pass_b"):
        threads = [thread for batch in out[name] for thread in batch]
        ids = [thread["thread_id"] for thread in threads]
        assert sorted(ids) == sorted(frame.index)  # every thread once, never split
        for batch in out[name]:
            assert len(batch) <= dt.BATCH_THREADS
            assert sum(len(t["comments"]) for t in batch) <= dt.BATCH_COMMENTS
        for thread in threads:
            assert len(thread["comments"]) == 1 + frame.loc[thread["thread_id"], "replies_shown"]
    order = {name: [t["thread_id"] for b in out[name] for t in b] for name in ("pass_a", "pass_b")}
    assert order["pass_a"] != order["pass_b"]
    contents = {name: sorted(json.dumps(t) for b in out[name] for t in b)
                for name in ("pass_a", "pass_b")}
    assert contents["pass_a"] == contents["pass_b"]

    long = frame[frame.stored_replies > dt.REPLIES_SHOWN]
    assert long.truncated.all() and (long.replies_shown == dt.REPLIES_SHOWN).all()
    assert out["strata"]["truncation"]["sample_truncated"] == len(long)

    crit0 = frame.index[frame.parent_cid == "crit0"][0]
    thread = next(t for b in out["pass_a"] for t in b if t["thread_id"] == crit0)
    assert [c["text"] for c in thread["comments"][3:5]] == ["​\xa0@B\xa0 fair point",
                                                            "@B really?"]
    text = json.dumps(out["pass_a"])
    assert "UCx" not in text and "@hx" not in text and "critical" not in text

    pilot = out["pilot"]
    assert list(pilot.thread_id) == ["DP01", "DP02", "DP03", "DP04"]
    assert not set(pilot.parent_cid) & set(frame.parent_cid)
    # the critical strata and other_30+ are taken whole: two from each stratum left
    assert pilot.stratum.value_counts().to_dict() == {"other_3-9": 2, "other_10-29": 2}
    assert [t["thread_id"] for t in out["pilot_items"]] == list(pilot.thread_id)


def test_reruns_are_byte_identical(tmp_path, small_design):
    _run_sample(tmp_path / "one")
    _run_sample(tmp_path / "two")
    first = sorted(p.relative_to(tmp_path / "one") for p in (tmp_path / "one/dialogue").rglob("*")
                   if p.is_file())
    second = sorted(p.relative_to(tmp_path / "two") for p in (tmp_path / "two/dialogue").rglob("*")
                    if p.is_file())
    assert first == second
    for path in first:
        assert (tmp_path / "one" / path).read_bytes() == (tmp_path / "two" / path).read_bytes()


# --- Thread labels --------------------------------------------------------------------


def _label(thread_id: str, **codes) -> dict:
    nothing = {"thread_id": thread_id, "unsure": False, "exchange": "PARALLEL", "topic": "FANS",
               "disagreement": False, "manner": "NONE", "thread_reasons": "NONE",
               "thread_music": "0", "thread_critique": [], "single_reasons": "NONE",
               "single_music": "0", "single_critique": []}
    return {**nothing, **codes}


EMERGENT_CRITIQUE = {"thread_critique": ["SAMENESS"]}
EMERGENT_SPECIFICITY = {"thread_music": "2", "single_music": "1L"}
EMERGENT_ARGUMENT = {"thread_reasons": "BOTH_SIDES", "single_reasons": "ONE_SIDE"}


@pytest.mark.parametrize("codes, expected", [
    ({}, set()),
    (EMERGENT_CRITIQUE, {"critical_thread", "emergent_critique", "emergent",
                         "emergent_excluding_argument"}),
    ({"thread_critique": ["SAMENESS", "PROMOTION"], "single_critique": ["SAMENESS"]},
     {"critical_thread", "emergent_critique", "emergent", "emergent_excluding_argument"}),
    ({"thread_critique": ["PROMOTION"], "single_critique": ["PROMOTION"]}, {"critical_thread"}),
    (EMERGENT_SPECIFICITY, {"critical_thread", "emergent_specificity", "emergent",
                            "emergent_excluding_argument"}),
    ({"thread_music": "3", "single_music": "2"}, {"critical_thread"}),
    ({"thread_music": "1L", "single_music": "1"}, set()),
    (EMERGENT_ARGUMENT, {"critical_thread", "emergent_argument", "emergent"}),
    ({"thread_reasons": "BOTH_SIDES", "single_reasons": "BOTH_SIDES"}, {"critical_thread"}),
    ({"thread_reasons": "ONE_SIDE", "single_reasons": "NONE"}, set()),
])
def test_derived_indicators(codes, expected):
    flat = dt._flatten(_label("D001", **codes))
    assert {name for name, (predicate, _) in dt.DERIVED.items() if predicate(flat)} == expected


@pytest.mark.parametrize("codes, message", [
    ({"thread_music": "1", "single_music": "2"}, "thread_music '1' is below single_music '2'"),
    ({"thread_critique": [], "single_critique": ["PROMOTION"]},
     "single_critique has PROMOTION but thread_critique does not"),
    ({"thread_reasons": "ONE_SIDE", "single_reasons": "BOTH_SIDES"},
     "thread_reasons ONE_SIDE is below single_reasons BOTH_SIDES"),
    ({"disagreement": False, "manner": "PERSONAL"}, "manner PERSONAL must be NONE"),
    ({"thread_music": 2}, "thread_music=2 not in"),
    ({"exchange": "DEBATE"}, "exchange='DEBATE' not in"),
    ({"disagreement": "yes"}, "disagreement='yes' is not true/false"),
    ({"thread_critique": "SAMENESS"}, "is not a list of codes"),
    ({"thread_critique": ["COPY"]}, "has codes not in"),
    ({"thread_critique": ["SAMENESS", "SAMENESS"]}, "repeats a code"),
])
def test_validation_rejects(codes, message):
    errors = dt._label_errors(_label("D001", **codes))
    assert any(message in error for error in errors), errors


def test_validation_accepts_equal_levels_and_1_vs_1L():
    assert dt._label_errors(_label("D001", thread_music="1", single_music="1L")) == []
    assert dt._label_errors(_label("D001", thread_music="1L", single_music="1")) == []
    assert dt._label_errors(_label("D001", disagreement=True, manner="NONE")) == []
    assert dt._label_errors(_label("D001", **EMERGENT_CRITIQUE, **EMERGENT_ARGUMENT)) == []


def _thread_codes(first: dict, second: dict | None) -> dict:
    """A thread as analyze builds it: consensus codes and the raters' values where they differ."""
    return {**dt._consensus(first, second), "candidates": dt._candidates(first, second)}


def test_unresolved_field_takes_only_the_raters_two_values():
    # raters gave thread_music 0 and 1: neither value is 2 or 3, so not emergent either way
    thread = _thread_codes(_label("D001", thread_music="0"), _label("D001", thread_music="1"))
    assert thread["thread_music"] is UNRESOLVED
    assert dt._possible_states(thread, dt._everything, dt._emergent_specificity) == {_FALSE}
    thread = _thread_codes(_label("D001", thread_music="1"), _label("D001", thread_music="2"))
    assert dt._possible_states(thread, dt._everything, dt._emergent_specificity) == {_FALSE, _TRUE}
    thread = _thread_codes(_label("D001", exchange="PARALLEL"),
                           _label("D001", exchange="RESPONSIVE"))
    assert dt._possible_states(thread, dt._everything, dt._equals("exchange", "SUSTAINED")) == {
        _FALSE}


def test_unresolved_values_leave_out_combinations_the_codebook_forbids():
    # A: thread 1, single 1; B: thread 3, single 3. Mixing them into (thread 1, single 3)
    # would put the thread below the single comment, so that combination is never considered.
    thread = _thread_codes(_label("D001", thread_music="1", single_music="1"),
                           _label("D001", thread_music="3", single_music="3"))
    states = dt._possible_states(thread, dt._everything,
                                 lambda t: t["thread_music"] == "1" and t["single_music"] == "3")
    assert states == {_FALSE}
    thread = _thread_codes(_label("D001", disagreement=False, manner="NONE"),
                           _label("D001", disagreement=True, manner="REASONS"))
    states = dt._possible_states(thread, dt._everything,
                                 lambda t: not t["disagreement"] and t["manner"] == "REASONS")
    assert states == {_FALSE}


def test_thread_missing_from_a_pass_ranges_over_every_allowed_value():
    resolved = dt._flatten(_label("D001"))
    unresolved_music = {**resolved, "thread_music": UNRESOLVED, "candidates": {}}
    states = dt._possible_states({**unresolved_music, "single_music": "0"}, dt._everything,
                                 dt._emergent_specificity)
    assert states == {_FALSE, _TRUE}
    states = dt._possible_states({**unresolved_music, "single_music": "2"}, dt._everything,
                                 dt._emergent_specificity)
    assert states == {_FALSE}
    # thread_music cannot be below single_music 3, so the thread is certainly critical
    states = dt._possible_states({**unresolved_music, "single_music": "3"}, dt._everything,
                                 dt._critical_thread)
    assert states == {_TRUE}
    unresolved_disagreement = {**resolved, "disagreement": UNRESOLVED, "manner": "REASONS",
                               "candidates": {}}
    states = dt._possible_states(unresolved_disagreement, dt._equals("disagreement", True),
                                 dt._equals("manner", "REASONS"))
    assert states == {_TRUE}
    states = dt._possible_states({**resolved, "disagreement": UNRESOLVED, "candidates": {}},
                                 dt._equals("disagreement", True), dt._equals("manner", "NONE"))
    assert states == {_OUT, _TRUE}


def test_candidates_per_code():
    first = _label("D001", thread_critique=["SAMENESS", "PROMOTION"], thread_music="2")
    second = _label("D001", thread_critique=["SAMENESS"], thread_music="3")
    assert dt._candidates(first, second) == {"thread_music": ("2", "3"),
                                             "thread_critique.PROMOTION": (True, False)}
    assert dt._candidates(first, first) == {}
    assert dt._candidates(first, None) == {}


def test_consensus_per_code():
    first = _label("D001", thread_critique=["SAMENESS", "PROMOTION"], thread_music="2")
    second = _label("D001", thread_critique=["SAMENESS"], thread_music="3")
    codes = dt._consensus(first, second)
    assert codes["thread_critique.SAMENESS"] is True
    assert codes["thread_critique.PROMOTION"] is UNRESOLVED
    assert codes["thread_critique.FALSE_DIFFERENCE"] is False
    assert codes["thread_music"] is UNRESOLVED
    assert all(value is UNRESOLVED for value in dt._consensus(first, None).values())


# --- Analyze ------------------------------------------------------------------------

# (stratum, N_h, n_h, sampled threads that are truncated)
DESIGN = (("critical_3-9", 4, 4, 0), ("other_3-9", 1000, 200, 0), ("other_30+", 20, 10, 10))


def _write_design(root) -> list[str]:
    """threads_frame.csv and strata.json for DESIGN; returns the thread_ids in frame order."""
    rows, strata = [], []
    for stratum, big, small, truncated in DESIGN:
        band = stratum.split("_", 1)[1]
        for k in range(small):
            stored = 40 if k < truncated else 5
            rows.append({"parent_cid": f"{stratum}.{k}", "stratum": stratum, "band": band,
                         "critical_parent": stratum.startswith("critical"),
                         "stored_replies": stored, "replies_shown": min(stored, 25),
                         "truncated": stored > 25, "weight": big / small})
        strata.append({"stratum": stratum, "N_h": big, "n_h": small, "census": big == small,
                       "N_h_untruncated": 0 if truncated == small else big,
                       "n_h_untruncated": small - truncated})
    frame = pd.DataFrame(rows)
    frame.insert(0, "thread_id", [f"D{n:03d}" for n in range(1, len(frame) + 1)])
    out = root / "dialogue"
    out.mkdir(parents=True)
    frame.to_csv(out / "threads_frame.csv", index=False)
    (out / "strata.json").write_text(json.dumps({"strata": strata}))
    (root / "corpus.json").write_text("[]")
    return list(frame.thread_id)


def _analyze(root, pass_a: list[dict] | None, pass_b: list[dict] | None, *extra) -> dict:
    for name, labels in (("pass_a", pass_a), ("pass_b", pass_b)):
        if labels is not None:
            _write_jsonl(root / f"dialogue/labels/{name}/batch_01.jsonl", labels)
    output = root / "results.json"
    dt.main(["--dataset", str(root / "corpus.json"), "--dialogue-dir", str(root / "dialogue"),
             "--seed", str(SEED), "analyze", "--output", str(output), "--bootstrap", "200",
             *extra])
    return json.loads(output.read_text())


def _labels_where(ids: list[str], emergent: set[str], codes: dict) -> list[dict]:
    return [_label(i, **(codes if i in emergent else {})) for i in ids]


def test_verdict_thresholds():
    assert dt._verdict((0.11, 0.30)) == dt.CONSISTENT
    assert dt._verdict((0.0, 0.019)) == dt.AGAINST
    assert dt._verdict((0.10, 0.30)) == dt.INDETERMINATE
    assert dt._verdict((0.0, 0.02)) == dt.INDETERMINATE
    assert dt._verdict((None, None)) == dt.NOT_COMPUTABLE


def test_analyze_consistent(tmp_path):
    ids = _write_design(tmp_path)
    labels = _labels_where(ids, set(ids), EMERGENT_CRITIQUE)
    report = _analyze(tmp_path, labels, labels)
    decision = report["headline"]["decision"]
    assert decision == {"emergent": dt.CONSISTENT, "emergent_excluding_argument": dt.CONSISTENT,
                        "finding": "conversations become critical"}
    assert report["headline"]["estimates"]["emergent"]["unresolved_as_false"]["ht_estimate"] == 1
    assert report["agreement"]["fields"]["thread_critique.SAMENESS"]["raw_agreement"][
        "estimate"] == 1


def test_analyze_against(tmp_path):
    ids = _write_design(tmp_path)
    labels = _labels_where(ids, set(), {})
    report = _analyze(tmp_path, labels, labels)
    assert report["headline"]["estimates"]["emergent"]["interval"]["upper"] < 0.02
    assert report["headline"]["decision"]["emergent"] == dt.AGAINST
    assert report["headline"]["decision"]["finding"] == dt.AGAINST


def test_analyze_indeterminate(tmp_path):
    ids = _write_design(tmp_path)
    labels = _labels_where(ids, set(ids[4:20]), EMERGENT_SPECIFICITY)
    report = _analyze(tmp_path, labels, labels)
    assert report["headline"]["decision"]["emergent"] == dt.INDETERMINATE


def test_analyze_debate_only(tmp_path):
    ids = _write_design(tmp_path)
    labels = _labels_where(ids, set(ids), EMERGENT_ARGUMENT)
    report = _analyze(tmp_path, labels, labels)
    decision = report["headline"]["decision"]
    assert decision["emergent"] == dt.CONSISTENT
    assert decision["emergent_excluding_argument"] == dt.AGAINST
    assert decision["finding"].startswith("conversations debate")


def test_unresolved_widens_the_envelope(tmp_path):
    ids = _write_design(tmp_path / "agreed")
    _write_design(tmp_path / "disputed")
    emergent = set(ids[4:44])
    pass_a = _labels_where(ids, emergent, EMERGENT_CRITIQUE)
    pass_b = _labels_where(ids, emergent - set(ids[4:24]), EMERGENT_CRITIQUE)
    agreed = _analyze(tmp_path / "agreed", pass_a, pass_a)
    disputed = _analyze(tmp_path / "disputed", pass_a, pass_b)

    before = agreed["headline"]["estimates"]["emergent_critique"]
    after = disputed["headline"]["estimates"]["emergent_critique"]
    assert before["uncertain_threads"] == 0 and after["uncertain_threads"] == 20
    assert after["interval"]["lower"] < before["interval"]["lower"]
    assert after["interval"]["upper"] >= before["interval"]["upper"]
    assert after["unresolved_as_false"]["numerator"] == 20
    assert after["unresolved_as_true"]["numerator"] == 40
    assert disputed["consensus"]["thread_critique.SAMENESS"]["unresolved"] == 20
    assert disputed["agreement"]["fields"]["thread_critique.SAMENESS"]["n_items"] == len(ids)


def test_descriptive_and_sensitivity(tmp_path):
    ids = _write_design(tmp_path)
    labels = [_label(i, disagreement=True, manner="PERSONAL", exchange="SUSTAINED",
                     topic="SONG", **EMERGENT_SPECIFICITY) if k % 2 else _label(i)
              for k, i in enumerate(ids)]
    report = _analyze(tmp_path, labels, labels)
    descriptive = report["descriptive"]
    manner = descriptive["manner_among_disagreement"]["PERSONAL"]
    assert manner["unresolved_as_false"]["ht_estimate"] == 1
    assert manner["denominator_certain"] == len(ids) // 2
    exchange = descriptive["exchange"]["SUSTAINED"]["unresolved_as_false"]
    assert exchange["numerator"] == len(ids) // 2 and exchange["denominator"] == len(ids)
    by_parent = descriptive["by_critical_parent"]
    assert by_parent["critical_parent"]["emergent"]["unresolved_as_false"]["denominator"] == 4
    assert by_parent["non_critical_parent"]["emergent"]["unresolved_as_false"][
        "denominator"] == 210
    only_single = descriptive["critical_only_through_single_comment"]["unresolved_as_false"]
    assert only_single["ht_estimate"] == 0
    sensitivity = report["sensitivity_excluding_truncated"]["estimates"]["emergent"]
    assert sensitivity["unresolved_as_false"]["denominator"] == 204


def test_analyze_counts_music_disagreement_by_the_raters_values(tmp_path):
    ids = _write_design(tmp_path)
    pass_a = [_label(i, thread_music="0") for i in ids]
    pass_b = [_label(i, thread_music="1L") for i in ids]
    report = _analyze(tmp_path, pass_a, pass_b)
    assert report["consensus"]["thread_music"]["unresolved"] == len(ids)
    specificity = report["headline"]["estimates"]["emergent_specificity"]
    assert specificity["uncertain_threads"] == 0
    assert specificity["unresolved_as_true"]["numerator"] == 0


def test_analyze_accepts_music_1_against_1L(tmp_path):
    ids = _write_design(tmp_path)
    pass_a = [_label(i, thread_music="1", single_music="1L") for i in ids]
    pass_b = [_label(i, thread_music="1L", single_music="1") for i in ids]
    report = _analyze(tmp_path, pass_a, pass_b)
    assert report["validation"]["violations"] == 0
    assert report["agreement"]["fields"]["thread_music"]["quadratic_weighted_kappa"] is not None


def test_analyze_validation_stops_unless_allowed(tmp_path):
    ids = _write_design(tmp_path)
    labels = _labels_where(ids, set(), {})
    bad = labels[:-1] + [_label(ids[-1], thread_music="1", single_music="3")]
    with pytest.raises(SystemExit, match="1 label violations"):
        _analyze(tmp_path, labels, bad)
    report = _analyze(tmp_path, labels, bad, "--allow-invalid")
    assert report["validation"]["violations"] == 1
    assert report["coverage"]["coded_in_pass_b"] == len(ids) - 1
    assert report["coverage"]["not_coded_in_both"] == [ids[-1]]


def test_analyze_reports_missing_pass(tmp_path):
    ids = _write_design(tmp_path)
    report = _analyze(tmp_path, _labels_where(ids, set(), {}), None)
    assert report["available"] is False
    assert report["missing"] == ["labels/pass_b"]
    assert report["meta"]["inputs_present"]["labels_pass_a"] is True
