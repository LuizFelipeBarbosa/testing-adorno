"""Tests for critical_exchanges.py on a synthetic corpus, earlier labels and exchange labels."""

import json

import pandas as pd
import pytest

import critical_exchanges as ce
from annotation_data import UNRESOLVED
from estimates import _FALSE, _OUT, _TRUE

SEED = 11
SONG = "Song A"
GIT_STATE = {"commit": "0" * 40, "head_tagged": False, "clean_tree": False}


# --- Synthetic corpus and earlier labels ---------------------------------------------


def _record(cid: str, person: str, reply: bool, text: str | None = None) -> dict:
    return {"cid": cid, "text": f"text of {cid}" if text is None else text,
            "author": f"@h{person}", "channel": f"UC{person}", "votes": "1", "replies": "0",
            "reply": reply, "time_parsed": 0.0, "song_title": SONG,
            "artists": f"Artist of {SONG}", "youtube_url": "u"}


def _reply_cid(parent: str, position: int) -> str:
    """Reply cids run backwards, so anything that sorts replies by cid is caught."""
    return f"{parent}.r{999 - position}"


def _thread(cid: str, size: int, texts: dict | None = None) -> list[dict]:
    """A top-level comment by p and ``size`` replies alternating x, p, then new people;
    ``texts`` maps 1-based reply positions to texts."""
    texts = texts or {}
    people = ["x", "p"] + [f"u{k}" for k in range(size)]
    return [_record(cid, "p", reply=False)] + [
        _record(_reply_cid(cid, k), people[k - 1], reply=True, text=texts.get(k))
        for k in range(1, size + 1)
    ]


VERIFIED = _reply_cid("t2", 50)  # group (a)


def _corpus() -> list[dict]:
    return (
        _thread("t1", 5, {2: "what a CASH GRAB"})                    # (b), whole thread
        + _thread("t2", 100, {90: "the industry plant again"})       # (a) at 50, (b) at 90
        + [_record("t3", "p", reply=False, text="cash grab")]        # (b) but no replies
        + [_record("gone.r1", "q", reply=True, text="cash grab")]    # (b) but parent not stored
        + _thread("t4", 3)                                           # (c)
        + _thread("t5", 45)                                          # (d), top-level window
    )


VERIFY_CODES = {"unsure": False, "mode": "REACT", "mode2": None, "music": "0", "stance": "POS",
                "form": None, "industry_talk": "NONE", "form_talk": "NONE",
                "voices_pseudo": False}
DIALOGUE_CODES = {"unsure": False, "exchange": "PARALLEL", "topic": "SONG",
                  "disagreement": False, "manner": "NONE", "thread_reasons": "NONE",
                  "thread_music": "0", "thread_critique": [], "single_reasons": "NONE",
                  "single_music": "0", "single_critique": []}


def _write_jsonl(path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _jsonl(path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _batches(directory) -> list[list[dict]]:
    return [_jsonl(path) for path in sorted(directory.glob("batch_*.jsonl"))]


def _write_retrieval(directory) -> None:
    """V1 (t2's reply 50) is concept 12 in both passes; V2 (t1) only in pass A."""
    pd.DataFrame({"item_id": ["V1", "V2"], "cid": [VERIFIED, "t1"]}).to_csv(
        directory / "candidates_frame.csv", index=False)
    pd.DataFrame({"item_id": ["V1", "V2"], "selection": "pass_a_instance"}).to_csv(
        directory / "pass_b_frame.csv", index=False)
    copy = {**VERIFY_CODES, "stance": "NEG", "form": "COPY"}
    _write_jsonl(directory / "labels/pass_a/batch_01.jsonl",
                 [{"item_id": "V1", **copy}, {"item_id": "V2", **copy}])
    _write_jsonl(directory / "labels/pass_b/batch_01.jsonl",
                 [{"item_id": "V1", **copy}, {"item_id": "V2", **VERIFY_CODES}])


def _write_census(directory, parents: list[str]) -> None:
    """t4 is NEG with FORM COPY in both passes; t1 is NEG but on a BARE ground."""
    item_of = {cid: f"C{k}" for k, cid in enumerate(parents, start=1)}
    pd.DataFrame({"item_id": list(item_of.values()), "cid": parents, "song_title": SONG,
                  "stored_replies": 1, "in_main_sample": False}).to_csv(
        directory / "parents_frame.csv", index=False)
    pd.DataFrame({"item_id": [item_of["t1"], item_of["t4"]], "selection": "x"}).to_csv(
        directory / "parents_b_frame.csv", index=False)

    def label(cid: str) -> dict:
        stance, form = {"t1": ("NEG", "BARE"), "t4": ("NEG", "COPY")}.get(cid, ("POS", None))
        return {"item_id": item_of[cid], "unsure": False, "object": "M", "stance": stance,
                "form": form}

    _write_jsonl(directory / "labels/parents_a/batch_01.jsonl", [label(c) for c in parents])
    _write_jsonl(directory / "labels/parents_b/batch_01.jsonl", [label("t1"), label("t4")])


def _write_dialogue(directory) -> None:
    """D1 (t5) has topic INDUSTRY in pass B only; D2 (t1) has nothing."""
    pd.DataFrame({"thread_id": ["D1", "D2"], "parent_cid": ["t5", "t1"]}).to_csv(
        directory / "threads_frame.csv", index=False)
    _write_jsonl(directory / "labels/pass_a/batch_01.jsonl",
                 [{"thread_id": t, **DIALOGUE_CODES} for t in ("D1", "D2")])
    _write_jsonl(directory / "labels/pass_b/batch_01.jsonl",
                 [{"thread_id": "D1", **DIALOGUE_CODES, "topic": "INDUSTRY"},
                  {"thread_id": "D2", **DIALOGUE_CODES}])


def _inputs(root) -> None:
    records = _corpus()
    for name in ("retrieval", "census", "dialogue"):
        (root / name).mkdir(parents=True)
    (root / "corpus.json").write_text(json.dumps(records), encoding="utf-8")
    _write_retrieval(root / "retrieval")
    _write_census(root / "census", ["t1", "t2", "t4", "t5"])
    _write_dialogue(root / "dialogue")


def _run_frame(root, *extra) -> None:
    ce.main(["--dataset", str(root / "corpus.json"), "--exchange-dir", str(root / "exchange"),
             "--seed", str(SEED), "frame", "--retrieval-dir", str(root / "retrieval"),
             "--census-dir", str(root / "census"), "--dialogue-dir", str(root / "dialogue"),
             *extra])


@pytest.fixture
def framed(tmp_path, monkeypatch):
    monkeypatch.setattr(ce, "_git_state", lambda repo, tag: GIT_STATE)
    monkeypatch.setattr(ce, "PILOT_SIZE", 2)
    monkeypatch.setattr(ce, "PILOT_WITH_GROUP_A", 1)
    _inputs(tmp_path)
    _run_frame(tmp_path, "--allow-untagged")
    out = tmp_path / "exchange"
    return {
        "root": tmp_path,
        "frame": ce._read_frame(out / "exchanges_frame.csv"),
        "candidates": ce._read_frame(out / "candidates.csv"),
        "selection": json.loads((out / "selection.json").read_text()),
        "pass_a": _batches(out / "batches/pass_a"),
        "pass_b": _batches(out / "batches/pass_b"),
        "pilot": _jsonl(out / "pilot/batch.jsonl"),
    }


# --- Windows -----------------------------------------------------------------------


def test_thread_of_at_most_40_replies_is_one_whole_exchange():
    assert ce._windows(40, [0, 3, 39]) == [(1, 40, False)]
    assert ce._windows(1, [1]) == [(1, 1, False)]


def test_long_thread_window_runs_from_10_before_to_25_after():
    assert ce._windows(100, [50]) == [(40, 75, False)]
    assert ce._windows(100, [5]) == [(1, 30, False)]
    assert ce._windows(100, [90]) == [(80, 100, False)]


def test_top_level_candidate_gets_the_first_25_replies():
    assert ce._windows(100, [0]) == [(1, 25, False)]


def test_overlapping_and_touching_windows_merge_and_gaps_do_not():
    assert ce._windows(200, [50, 70]) == [(40, 95, False)]          # overlap
    assert ce._windows(50, [0, 36]) == [(1, 50, False)]             # 1-25 touches 26-50
    assert ce._windows(50, [0, 37]) == [(1, 25, False), (27, 50, False)]  # gap of one


def test_merged_window_over_60_replies_is_split_into_consecutive_parts():
    assert ce._windows(200, [50, 80]) == [(40, 72, True), (73, 105, True)]  # 66 replies, two equal parts
    assert ce._windows(200, [50, 74]) == [(40, 99, False)]         # exactly 60
    assert ce._windows(300, [20, 50, 80, 110, 140]) == [            # 10-165 is 156 replies
        (10, 61, True), (62, 113, True), (114, 165, True)]


def test_every_candidate_of_a_split_window_has_an_exchange(tmp_path, monkeypatch):
    monkeypatch.setattr(ce, "_git_state", lambda repo, tag: GIT_STATE)
    _inputs(tmp_path)
    corpus = [r for r in _corpus() if not r["cid"].startswith("t2")]
    corpus += _thread("t2", 100, {k: "cash grab" for k in (20, 45, 70, 95)})
    (tmp_path / "corpus.json").write_text(json.dumps(corpus), encoding="utf-8")
    _run_frame(tmp_path, "--allow-untagged")
    frame = ce._read_frame(tmp_path / "exchange/exchanges_frame.csv")
    t2 = frame[frame.parent_cid == "t2"].sort_values("window_start")
    assert t2[["window_start", "window_end", "split"]].values.tolist() == [
        [10, 55, True], [56, 100, True]]
    candidates = ce._read_frame(tmp_path / "exchange/candidates.csv")
    assert (candidates.exchange_id != "").all()


# --- Rater items -----------------------------------------------------------------


def test_rater_item_marks_omitted_replies_and_letters_the_shown_speakers():
    parent = _record("t", "p", reply=False)
    replies = [_record("t.r1", "z", True, "@hp agreed"), _record("t.r2", "p", True, "@hzwhy")]
    item, outcomes = ce._rater_item("X007", parent, replies, omitted=12)
    assert item == {"exchange_id": "X007", "song_title": SONG, "artists": f"Artist of {SONG}",
                    "comments": [{"speaker": "A", "text": "text of t"}, {"omitted": 12},
                                 {"speaker": "B", "text": "@A agreed"},
                                 {"speaker": "A", "text": "@B why"}]}
    assert outcomes == ["rewritten", "rewritten_space_added"]


def test_rater_item_without_skipped_replies_has_no_marker():
    item, _ = ce._rater_item("X001", _record("t", "p", False), [_record("t.r1", "z", True)], 0)
    assert [set(comment) for comment in item["comments"]] == [{"speaker", "text"}] * 2


# --- Search patterns --------------------------------------------------------------


def test_latin_patterns_match_whole_words_case_insensitively(tmp_path):
    path = tmp_path / "patterns.yaml"
    path.write_text("latin:\n  x:\n    - industry plants?|plant\n    - cash\\s?grab\n"
                    "korean:\n  - 소속사\n", encoding="utf-8")
    matchers = ce._search_matchers(path)

    def matched(text: str) -> bool:
        return any(m.search(text) for m in matchers.values())

    assert matched("an INDUSTRY PLANT") and matched("Plant!") and matched("pure cashgrab")
    assert not matched("plants") and not matched("planting trees") and not matched("explant")
    assert matched("우리 소속사가") and not matched("소속")


def test_shipped_patterns_compile_and_match(tmp_path):
    matchers = ce._search_matchers(ce.PATTERNS)
    assert set(matchers) >= {"latin.industry", "korean"}
    assert matchers["latin.industry"].search("Total Sellout")
    assert not matchers["latin.industry"].search("labelled")


# --- Frame stage -----------------------------------------------------------------


def test_candidates_need_a_stored_top_level_comment_with_a_reply(framed):
    candidates = framed["candidates"].set_index("cid")
    assert "t3" not in candidates.index and "gone.r1" not in candidates.index
    assert framed["selection"]["candidates"]["found_before_restriction"]["b"] == 4
    assert candidates.loc[VERIFIED, "group_a"] and candidates.loc[VERIFIED, "position"] == 50
    assert candidates.loc["t4", "group_c"] and candidates.loc["t5", "group_d"]
    assert sorted(candidates.index) == sorted(
        [_reply_cid("t1", 2), VERIFIED, _reply_cid("t2", 90), "t4", "t5"])


def test_exchanges_follow_the_rules(framed):
    frame = framed["frame"].set_index(["parent_cid", "window_start"])
    assert len(frame) == 5
    assert frame.loc[("t1", 1), ["window_end", "whole_thread"]].tolist() == [5, True]
    columns = ["window_end", "whole_thread", "group_a", "group_b", "group_d"]
    assert frame.loc[("t2", 40), columns].tolist() == [75, False, True, False, False]
    assert frame.loc[("t2", 80), columns].tolist() == [100, False, False, True, False]
    assert frame.loc[("t5", 1), columns].tolist() == [25, False, False, False, True]
    assert frame.loc[("t5", 1), "replies_shown"] == 25
    assert framed["frame"].exchange_id.tolist() == [f"X{n:03d}" for n in range(1, 6)]
    candidates = framed["candidates"].set_index("cid")
    t2 = framed["frame"][framed["frame"].parent_cid == "t2"].set_index("window_start")
    assert candidates.loc[VERIFIED, "exchange_id"] == t2.loc[40, "exchange_id"]


def test_passes_read_the_same_exchanges_in_their_own_order_and_hide_the_candidates(framed):
    items = [item for batch in framed["pass_a"] for item in batch]
    items_b = [item for batch in framed["pass_b"] for item in batch]
    by_id_b = {item["exchange_id"]: item for item in items_b}
    assert len(items_b) == len(by_id_b) == len(items)
    assert all(by_id_b[item["exchange_id"]] == item for item in items)
    assert [i["exchange_id"] for i in items] != [i["exchange_id"] for i in items_b]
    assert sorted(item["exchange_id"] for item in items) == sorted(framed["frame"].exchange_id)
    for item in items:
        assert set(item) == {"exchange_id", "song_title", "artists", "comments"}
        assert all(set(c) in ({"speaker", "text"}, {"omitted"}) for c in item["comments"])
        assert item["comments"][0]["speaker"] == "A"
    by_id = {item["exchange_id"]: item for item in items}
    window = framed["frame"].set_index(["parent_cid", "window_start"]).loc[("t2", 40)]
    shown = by_id[window.exchange_id]["comments"]
    assert shown[1] == {"omitted": 39} and len(shown) == 2 + 36
    assert "candidate" not in json.dumps(items) and "group" not in json.dumps(items)


def test_pilot_mixes_group_a_and_stays_in_the_main_batches(framed):
    pilot_ids = [item["exchange_id"] for item in framed["pilot"]]
    assert framed["selection"]["pilot"] == {"exchange_ids": pilot_ids, "with_group_a": 1}
    main = {item["exchange_id"]: item for batch in framed["pass_a"] for item in batch}
    assert all(main[item["exchange_id"]] == item for item in framed["pilot"])


def test_frame_refuses_without_a_clean_tagged_tree(tmp_path, monkeypatch):
    monkeypatch.setattr(ce, "_git_state", lambda repo, tag: GIT_STATE)
    _inputs(tmp_path)
    with pytest.raises(SystemExit, match="exchanges-v1"):
        _run_frame(tmp_path)
    monkeypatch.setattr(ce, "_git_state", lambda repo, tag: {
        "commit": "1" * 40, "head_tagged": True, "clean_tree": True})
    _run_frame(tmp_path)
    assert json.loads((tmp_path / "exchange/selection.json").read_text())["final"] is True


def test_frame_reruns_are_byte_identical(framed):
    out = framed["root"] / "exchange"
    def files() -> dict:
        return {str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()}

    before = files()
    _run_frame(framed["root"], "--allow-untagged")
    assert files() == before


# --- Labels ---------------------------------------------------------------------


def _label(exchange_id: str = "X001", **changes) -> dict:
    return {"exchange_id": exchange_id, "unsure": False, "exchange": "PARALLEL", "critique": [],
            "single_critique": [], "first_in": "NONE", "critics": "0", "development": "NONE",
            "response": "NONE", **changes}


CRITICAL = {"critique": ["SAMENESS"], "single_critique": ["SAMENESS"], "first_in": "TOP",
            "critics": "1"}


@pytest.mark.parametrize("codes, message", [
    ({**CRITICAL, "single_critique": ["PROMOTION"]}, "single_critique has PROMOTION"),
    ({"single_critique": ["SAMENESS"]}, "single_critique has SAMENESS"),
    ({"first_in": "TOP"}, "first_in TOP must be NONE when critique is empty"),
    ({"critics": "1"}, "critics 1 must be 0 when critique is empty"),
    ({"development": "EXTENDED_SAME"}, "development EXTENDED_SAME must be NONE"),
    ({"response": "REASONS"}, "response REASONS must be NONE"),
    ({**CRITICAL, "first_in": "NONE"}, "first_in NONE when critique is not empty"),
    ({**CRITICAL, "critics": "0"}, "critics 0 when critique is not empty"),
    ({**CRITICAL, "development": "REPEATED"}, "REPEATED needs critics of at least 2"),
    ({**CRITICAL, "development": "EXTENDED_OTHER"}, "EXTENDED_OTHER needs critics of at least 2"),
    ({"critics": 0}, "critics=0 not in"),
    ({"critique": ["SNOBBERY"]}, "critique has codes not in"),
    ({**CRITICAL, "critique": ["SAMENESS", "SAMENESS"]}, "repeats a code"),
    ({"unsure": "no"}, "is not true/false"),
])
def test_validation_rejects(codes, message):
    assert any(message in error for error in ce._label_errors(_label(**codes)))


def test_validation_accepts_the_codebook_examples():
    assert ce._label_errors(_label()) == []
    assert ce._label_errors(_label(**CRITICAL)) == []
    assert ce._label_errors(_label(critique=["PROMOTION"], single_critique=[], first_in="REPLY",
                                   critics="2", development="EXTENDED_OTHER")) == []


def test_parse_label_checks_keys_and_ids():
    assert "keys differ" in ce._parse_label(json.dumps({"exchange_id": "X001"}), {"X001"})[0][0]
    assert "not in exchanges_frame" in ce._parse_label(json.dumps(_label("X9")), {"X001"})[0][0]


# --- Both ways ------------------------------------------------------------------


def _exchange(first: dict, second: dict, parent: str = "P1") -> dict:
    flat_a, flat_b = ce._flatten(first), ce._flatten(second)
    return {"exchange_id": first["exchange_id"], "parent_cid": parent, "pass_a": flat_a,
            "pass_b": flat_b, **ce._consensus(flat_a, flat_b)}


def test_unresolved_field_takes_only_the_raters_two_values():
    exchange = _exchange(_label(**CRITICAL), _label(**{**CRITICAL, "critics": "3"}))
    assert exchange["critics"] is UNRESOLVED and exchange["candidates"]["critics"] == ("1", "3")
    assert ce._possible_states(exchange, ce._critical, ce._equals("critics", "2")) == {_FALSE}
    assert ce._possible_states(exchange, ce._critical, ce._equals("critics", "3")) == {
        _FALSE, _TRUE}


def test_unresolved_values_leave_out_combinations_the_codebook_forbids():
    exchange = _exchange(_label(**CRITICAL), _label())
    reversed_subset = lambda e: e["single_critique.SAMENESS"] and not e["critique.SAMENESS"]
    assert ce._possible_states(exchange, lambda e: True, reversed_subset) == {_FALSE}
    assert ce._possible_states(exchange, ce._critical, ce._emergent) == {_OUT, _TRUE, _FALSE}


def _write_analysis_inputs(root, parents: dict[str, str], conversation: set[str]) -> None:
    """exchanges_frame.csv, candidates.csv and selection.json for exchanges -> parent cid."""
    out = root / "exchange"
    out.mkdir(parents=True)
    rows = [{"exchange_id": e, "parent_cid": p, "song_title": SONG, "stored_replies": 3,
             "window_start": 1, "window_end": 3, "replies_shown": 3, "whole_thread": True,
             "split": False, "is_conversation_thread": e in conversation, "group_a": e == "X001",
             "group_b": e != "X001", "group_c": False, "group_d": False, "candidates": 1}
            for e, p in parents.items()]
    pd.DataFrame(rows, columns=ce.FRAME_COLUMNS).to_csv(out / "exchanges_frame.csv", index=False)
    pd.DataFrame({"cid": list(parents.values()), "parent_cid": list(parents.values()),
                  "position": 0, "group_a": True, "group_b": False, "group_c": False,
                  "group_d": False, "exchange_id": list(parents)}).to_csv(
        out / "candidates.csv", index=False)
    (out / "selection.json").write_text(json.dumps({"seed": SEED}))
    (root / "corpus.json").write_text("[]")


def _analyze(root, pass_a, pass_b, *extra) -> dict:
    for name, labels in (("pass_a", pass_a), ("pass_b", pass_b)):
        if labels is not None:
            _write_jsonl(root / f"exchange/labels/{name}/batch_01.jsonl", labels)
    output = root / "results.json"
    ce.main(["--dataset", str(root / "corpus.json"), "--exchange-dir", str(root / "exchange"),
             "--seed", str(SEED), "analyze", "--output", str(output), "--bootstrap", "200",
             *extra])
    return json.loads(output.read_text())


BUILT = {"critique": ["PROMOTION"], "single_critique": [], "first_in": "REPLY", "critics": "2",
         "development": "EXTENDED_OTHER"}
COMMODITY_EXTENDED = {"critique": ["COMMODITY"], "single_critique": ["COMMODITY"],
                      "first_in": "TOP", "critics": "2", "development": "EXTENDED_OTHER"}
PARENTS = {"X001": "P1", "X002": "P1", "X003": "P2", "X004": "P3"}


def _tiny_labels() -> tuple[list[dict], list[dict]]:
    """X001 built in dialogue in both passes; X002 critical, single comment, in both; X003
    critical and built in dialogue in pass A only; X004 nothing."""
    pass_a = [_label("X001", **BUILT), _label("X002", **CRITICAL),
              _label("X003", **COMMODITY_EXTENDED), _label("X004")]
    pass_b = [_label("X001", **BUILT), _label("X002", **CRITICAL), _label("X003"),
              _label("X004")]
    return pass_a, pass_b


def test_counts_and_shares_both_ways(tmp_path):
    _write_analysis_inputs(tmp_path, PARENTS, conversation={"X003"})
    report = _analyze(tmp_path, *_tiny_labels())
    indicators = report["counts"]["indicators"]
    assert indicators["critical_exchange"] == {
        "definition": "critique not empty", "exchanges_both_passes": 2, "threads_both_passes": 1,
        "exchanges_either_pass": 3, "threads_either_pass": 2}
    assert indicators["built_in_dialogue"]["exchanges_both_passes"] == 1
    assert indicators["built_in_dialogue"]["exchanges_either_pass"] == 2
    assert indicators["system_critique"]["exchanges_either_pass"] == 2
    assert indicators["exchange_PARALLEL_among_critical"]["exchanges_both_passes"] == 2

    built = report["shares"]["critical_exchange"]["built_in_dialogue"]
    assert (built["unresolved_as_false"]["numerator"],
            built["unresolved_as_false"]["denominator"]) == (1, 3)
    assert (built["unresolved_as_true"]["numerator"],
            built["unresolved_as_true"]["denominator"]) == (2, 3)
    assert built["interval"]["lower"] <= 1 / 3 and built["interval"]["upper"] >= 2 / 3
    assert built["threads"] == 3 and built["uncertain_exchanges"] == 1

    assert report["examples"]["built_in_dialogue_both_passes"] == [
        {"exchange_id": "X001", "parent_cid": "P1"}]
    assert report["by_candidate_group"]["contains_a_or_c"]["exchanges"] == 1
    assert report["by_candidate_group"]["only_b_or_d"]["critical_exchange"][
        "exchanges_either_pass"] == 2
    conversation = report["conversation_threads_only"]
    assert conversation["counts"]["exchanges"] == 1
    assert conversation["counts"]["indicators"]["critical_exchange"]["exchanges_both_passes"] == 0
    assert report["agreement"]["fields"]["critique.PROMOTION"]["raw_agreement"]["estimate"] == 1
    assert report["validation"]["complete"] is True


def test_decision_consistent_when_every_critique_is_built_in_dialogue(tmp_path):
    parents = {f"X{n:03d}": f"P{n}" for n in range(1, 21)}
    _write_analysis_inputs(tmp_path, parents, conversation=set())
    labels = [_label(e, **BUILT) for e in parents]
    report = _analyze(tmp_path, labels, labels)
    assert report["decision"] == {"built_in_dialogue_among_critical_exchange": ce.CONSISTENT,
                                  "built_in_dialogue_among_system_critique": ce.CONSISTENT}
    assert report["conversation_threads_only"]["decision"][
        "built_in_dialogue_among_critical_exchange"] == ce.NOT_COMPUTABLE


def test_decision_against_when_critique_is_single_comment_work(tmp_path):
    parents = {f"X{n:03d}": f"P{n}" for n in range(1, 21)}
    _write_analysis_inputs(tmp_path, parents, conversation=set())
    labels = [_label(e, **CRITICAL) for e in parents]
    report = _analyze(tmp_path, labels, labels)
    assert report["decision"]["built_in_dialogue_among_critical_exchange"] == ce.AGAINST
    assert report["decision"]["built_in_dialogue_among_system_critique"] == ce.NOT_COMPUTABLE


def test_reading_thresholds():
    assert ce._reading((0.51, 0.9)) == ce.CONSISTENT
    assert ce._reading((0.50, 0.9)) == ce.INDETERMINATE
    assert ce._reading((0.0, 0.19)) == ce.AGAINST
    assert ce._reading((0.0, 0.20)) == ce.INDETERMINATE
    assert ce._reading((None, None)) == ce.NOT_COMPUTABLE


def test_analyze_stops_on_violations_unless_allowed_and_reports_missing(tmp_path):
    _write_analysis_inputs(tmp_path, PARENTS, conversation=set())
    pass_a, pass_b = _tiny_labels()
    broken = pass_b[:2] + [_label("X001", **BUILT), _label("X004", critics="1")]
    with pytest.raises(SystemExit, match="label violations"):
        _analyze(tmp_path, pass_a, broken)
    report = _analyze(tmp_path, pass_a, broken, "--allow-invalid")
    messages = report["validation"]["messages"]
    assert any("X001 coded 2 times" in m for m in messages)
    assert any("critics 1 must be 0" in m for m in messages)
    assert report["validation"]["missing"]["pass_b"] == ["X001", "X003", "X004"]
    assert report["validation"]["complete"] is False
    assert report["coverage"]["analysed_coded_in_both"] == 1


def test_analyze_without_a_pass_reports_what_is_missing(tmp_path):
    _write_analysis_inputs(tmp_path, PARENTS, conversation=set())
    report = _analyze(tmp_path, _tiny_labels()[0], None)
    assert report["available"] is False and report["missing_inputs"] == ["labels/pass_b"]
