"""Tests for critic_census.py on a small synthetic corpus with generated labels."""

import json

import pandas as pd
import pytest
from scipy.stats import beta

import critic_census
from annotation_data import UNRESOLVED

SONGS = ("Song A", "Song B", "Song C")
# Stored replies of the 16 top-level comments of each song (zeros have no thread).
REPLY_COUNTS = (0, 1, 2, 3, 5, 8, 0, 4, 2, 6, 1, 0, 3, 7, 2, 9)
# Pass A codes for top-level position t (all of these have replies): stance, form.
PASS_A_CRITICAL = {3: ("NEG", "COPY"), 5: ("NEG", "INDUSTRY"), 9: ("NEG", "BARE"),
                   13: ("NEG", "COPY"), 15: ("MIXED", "INDUSTRY")}
# Pass B departs from pass A on these (song index, position): coded POS instead.
PASS_B_REJECTS = {(0, 9), (2, 13)}
MAIN_SAMPLE_PARENTS = ("Ug0top03", "Ug1top05", "Ug2top08")
SEED = 7


@pytest.fixture(autouse=True)
def small_constants(monkeypatch):
    monkeypatch.setattr(critic_census, "PARENT_BATCH_SIZE", 7)
    monkeypatch.setattr(critic_census, "REPLY_BATCH_TARGET", 6)
    monkeypatch.setattr(critic_census, "RANDOM_SECOND_PASS", 5)


# --- Synthetic corpus and labels -----------------------------------------------


def _corpus() -> list[dict]:
    """Top-level comments first, then replies interleaved across threads.

    Within a thread the stored order (r9, r8, ...) is the reverse of cid order,
    so anything that sorts by cid instead of keeping file order is caught.
    """
    tops, threads = [], []
    for s, song in enumerate(SONGS):
        for t, count in enumerate(REPLY_COUNTS):
            cid = f"Ug{s}top{t:02d}"
            tops.append(_comment(cid, song, reply=False))
            threads.append([_comment(f"{cid}.r{9 - k}", song, reply=True) for k in range(count)])
    replies = [thread[k] for k in range(max(REPLY_COUNTS)) for thread in threads if k < len(thread)]
    return tops + replies


def _comment(cid: str, song: str, reply: bool) -> dict:
    return {"cid": cid, "text": f"text of {cid}", "author": "a", "channel": "c", "votes": "1",
            "replies": "0", "reply": reply, "time_parsed": 0.0, "song_title": song,
            "artists": f"Artist of {song}", "youtube_url": "u"}


def _position(cid: str) -> tuple[int, int]:
    return int(cid[2]), int(cid[6:8])


def _pass_a_code(cid: str) -> tuple[str, str | None]:
    _, t = _position(cid)
    return PASS_A_CRITICAL.get(t, ("POS" if t % 2 == 0 else "NONE", None))


def _parent_label(item_id: str, stance: str, form: str | None) -> dict:
    return {"item_id": item_id, "unsure": False, "object": "M", "stance": stance, "form": form}


def _reply_label(item_id: str, **codes) -> dict:
    label = {"item_id": item_id, "unsure": False, "stance": "POS", "form": None,
             "attacks_person": False, "parent_stance": "NEG", "relation": "AGREE",
             "addressee": "PARENT", "side": "NEITHER"}
    return {**label, **codes}


def _write_jsonl(path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _jsonl(path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _batches(directory) -> list[list[dict]]:
    return [_jsonl(path) for path in sorted(directory.glob("batch_*.jsonl"))]


def _run(root, *stage_args) -> None:
    critic_census.main(["--dataset", str(root / "corpus.json"), "--census-dir",
                        str(root / "census"), "--seed", str(SEED), *stage_args])


def _stage_parents(root) -> pd.DataFrame:
    root.mkdir(parents=True, exist_ok=True)
    (root / "corpus.json").write_text(json.dumps(_corpus()), encoding="utf-8")
    pd.DataFrame({"cid": list(MAIN_SAMPLE_PARENTS) + ["Ug0top04.r9"]}).to_csv(
        root / "sample_frame.csv", index=False)
    _run(root, "parents", "--sample-frame", str(root / "sample_frame.csv"))
    return pd.read_csv(root / "census/parents_frame.csv")


def _stage_second_pass(root, parents: pd.DataFrame) -> pd.DataFrame:
    labels = [_parent_label(row.item_id, *_pass_a_code(row.cid)) for row in parents.itertuples()]
    _write_jsonl(root / "census/labels/parents_a/batch_01.jsonl", labels)
    _run(root, "replies", "--second-pass-batches")
    return pd.read_csv(root / "census/parents_b_frame.csv")


def _pass_b_labels(parents: pd.DataFrame, second: pd.DataFrame) -> list[dict]:
    """Pass B agrees with A except PASS_B_REJECTS and the first random parent (coded NEG)."""
    cid_of = dict(zip(parents.item_id, parents.cid))
    first_random = sorted(second[second.selection == "random_non_critical"].item_id)[0]
    labels = []
    for item_id in second.item_id:
        stance, form = _pass_a_code(cid_of[item_id])
        if _position(cid_of[item_id]) in PASS_B_REJECTS:
            stance, form = "POS", None
        if item_id == first_random:
            stance, form = "NEG", "BARE"
        labels.append(_parent_label(item_id, stance, form))
    return labels


def _build(root, cap: int | None = None) -> dict:
    """Run the pipeline up to the reply batches; return the frames."""
    parents = _stage_parents(root)
    second = _stage_second_pass(root, parents)
    _write_jsonl(root / "census/labels/parents_b/batch_01.jsonl", _pass_b_labels(parents, second))
    cap_args = [] if cap is None else ["--max-replies-per-thread", str(cap)]
    _run(root, "replies", "--reply-batches", *cap_args)
    return {
        "parents": parents,
        "second": second,
        "replies": pd.read_csv(root / "census/replies_frame.csv", keep_default_na=False),
        "selection": json.loads((root / "census/replies_selection.json").read_text()),
    }


def _reply_labels_by_rule(replies: pd.DataFrame) -> list[dict]:
    """Critical threads: reply 1 DISMISS + attack, reply 2 COUNTER, rest AGREE.
    Control threads: reply 1 attacks, all AGREE."""
    labels = []
    for row in replies.itertuples():
        if row.role in critic_census.CRITICAL_ROLES:
            relation = {1: "DISMISS", 2: "COUNTER"}.get(row.position_in_thread, "AGREE")
            labels.append(_reply_label(row.item_id, relation=relation, side="DEFENDS",
                                       attacks_person=row.position_in_thread == 1))
        else:
            labels.append(_reply_label(row.item_id, parent_stance="POS",
                                       attacks_person=row.position_in_thread == 1))
    return labels


def _analyze(root, *extra) -> dict:
    output = root / "census_results.json"
    _run(root, "analyze", "--output", str(output), "--bootstrap", "200", *extra)
    return json.loads(output.read_text())


# --- Stage: parents ----------------------------------------------------------------


def test_parent_population_is_the_reply_bearing_top_level_comments(tmp_path):
    parents = _stage_parents(tmp_path)
    corpus = _corpus()
    with_replies = {r["cid"].split(".")[0] for r in corpus if r["reply"]}
    expected = {r["cid"] for r in corpus if not r["reply"] and r["cid"] in with_replies}
    assert set(parents.cid) == expected
    assert len(parents) == len(SONGS) * sum(count > 0 for count in REPLY_COUNTS)
    assert list(parents.item_id) == [f"C{n:05d}" for n in range(1, len(parents) + 1)]
    for row in parents.itertuples():
        assert row.stored_replies == REPLY_COUNTS[_position(row.cid)[1]]
    assert set(parents[parents.in_main_sample].cid) == set(MAIN_SAMPLE_PARENTS)
    assert list(parents.cid) != sorted(parents.cid)  # IDs follow a shuffle


def test_parent_rater_records_have_exactly_the_allowed_keys(tmp_path):
    parents = _stage_parents(tmp_path)
    batches = _batches(tmp_path / "census/batches/parents_a")
    assert [len(b) for b in batches[:-1]] == [7] * (len(batches) - 1)
    records = [record for batch in batches for record in batch]
    assert [r["item_id"] for r in records] == list(parents.item_id)
    for record in records:
        assert list(record) == ["item_id", "song_title", "artists", "text", "is_reply",
                                "parent_text"]
        assert record["is_reply"] is False and record["parent_text"] is None


# --- Stage: replies ----------------------------------------------------------------


def test_second_pass_has_every_pass_a_critical_parent_and_the_random_others(tmp_path):
    parents = _stage_parents(tmp_path)
    second = _stage_second_pass(tmp_path, parents)
    cid_of = dict(zip(parents.item_id, parents.cid))
    critical_a = {i for i, cid in cid_of.items() if _pass_a_code(cid)[0] in ("NEG", "MIXED")}
    chosen = second.groupby("selection").item_id.apply(set)
    assert chosen["pass_a_critical"] == critical_a
    assert len(chosen["random_non_critical"]) == 5
    assert not chosen["random_non_critical"] & critical_a
    assert second.item_id.is_unique
    batch_ids = [r["item_id"] for b in _batches(tmp_path / "census/batches/parents_b") for r in b]
    assert batch_ids == list(second.item_id)
    assert batch_ids != sorted(batch_ids)


def test_critical_needs_both_passes_and_controls_are_eligible_same_song_unique(tmp_path):
    frames = _build(tmp_path)
    parents, replies, selection = frames["parents"], frames["replies"], frames["selection"]
    info = parents.set_index("item_id")
    threads = replies.drop_duplicates("thread_id")
    roles = dict(zip(threads.parent_item_id, threads.role))

    critical = {i for i, role in roles.items() if role in critic_census.CRITICAL_ROLES}
    expected = {
        row.item_id for row in parents.itertuples()
        if _pass_a_code(row.cid)[0] in ("NEG", "MIXED")
        and _position(row.cid) not in PASS_B_REJECTS
    }
    assert critical == expected
    assert selection["set_aside_critical_in_a_only"] == len(PASS_B_REJECTS)
    strict = {i for i, role in roles.items() if role == "strict_critical"}
    assert strict == {i for i in critical if _pass_a_code(info.at[i, "cid"])[1] != "BARE"}

    first_random = sorted(frames["second"].query("selection == 'random_non_critical'").item_id)[0]
    controls = threads[threads.role == "control"]
    assert controls.parent_item_id.is_unique
    for row in controls.itertuples():
        assert _pass_a_code(info.at[row.parent_item_id, "cid"])[0] in ("POS", "NONE")
        assert row.parent_item_id != first_random  # pass B coded it critical
        assert info.at[row.parent_item_id, "song_title"] == info.at[row.matched_to, "song_title"]
    per_critical = controls.matched_to.value_counts()
    assert set(per_critical.index) <= critical
    shortfalls = {s["critical"]: s["controls_found"] for s in selection["control_shortfalls"]}
    for item in critical:
        assert per_critical.get(item, 0) == shortfalls.get(item, 2)
    assert shortfalls  # Song B has five critical parents and too few eligible controls


def test_controls_are_nearest_in_stored_replies_on_a_hand_checked_case():
    parents = pd.DataFrame(
        [("X", "S", 5), ("Y", "S", 100), ("a", "S", 5), ("b", "S", 7), ("c", "S", 2),
         ("d", "S", 101), ("f", "S", 98), ("g", "S", 50), ("e", "T", 5),
         ("Z", "U", 10), ("p", "U", 8), ("q", "U", 12), ("r", "U", 10),
         ("W", "V", 3), ("w", "V", 1)],
        columns=["item_id", "song_title", "stored_replies"],
    )
    eligible = {"a", "b", "c", "d", "f", "g", "e", "p", "q", "r", "w"}
    pairs, shortfalls = critic_census._match_controls(parents, ["W", "X", "Y", "Z"], eligible, SEED)
    matched = {}
    for control, critical in pairs:
        matched.setdefault(critical, set()).add(control)
    assert matched["X"] == {"a", "b"}
    assert matched["Y"] == {"d", "f"}
    assert "r" in matched["Z"] and len(matched["Z"] & {"p", "q"}) == 1  # tie broken by seed
    assert matched["W"] == {"w"}
    assert shortfalls == [{"critical": "W", "song_title": "V", "controls_found": 1}]
    assert critic_census._match_controls(parents, ["W", "X", "Y", "Z"], eligible, SEED) == (
        pairs, shortfalls)


def test_threads_are_never_split_and_keep_stored_order(tmp_path):
    frames = _build(tmp_path)
    replies = frames["replies"]
    stored_position = {r["cid"]: k for k, r in enumerate(_corpus())}
    cid_of = dict(zip(replies.item_id, replies.cid))
    for name in ("replies_a", "replies_b"):
        batches = _batches(tmp_path / "census/batches" / name)
        assert len(batches) > 1
        batch_of_thread = {}
        for number, batch in enumerate(batches):
            for record in batch:
                assert batch_of_thread.setdefault(record["thread_id"], number) == number
            assert len(batch) <= 6 or len({r["thread_id"] for r in batch}) == 1
            for thread_id in {r["thread_id"] for r in batch}:
                positions = [k for k, r in enumerate(batch) if r["thread_id"] == thread_id]
                assert positions == list(range(positions[0], positions[-1] + 1))
                cids = [cid_of[batch[k]["item_id"]] for k in positions]
                assert cids == sorted(cids, key=stored_position.get)
    for _, thread in replies.groupby("thread_id"):
        assert list(thread.position_in_thread) == list(range(1, len(thread) + 1))
        assert list(thread.cid) == sorted(thread.cid, key=stored_position.get)


def test_reply_rater_records_hide_the_role(tmp_path):
    frames = _build(tmp_path)
    parents_text = {f"text of {cid}" for cid in frames["parents"].cid}
    for batch in _batches(tmp_path / "census/batches/replies_a"):
        for record in batch:
            assert list(record) == list(critic_census.REPLY_RATER_KEYS)
            assert record["is_reply"] is True and record["parent_text"] in parents_text
    thread_ids = frames["replies"].drop_duplicates("thread_id")
    assert list(thread_ids.thread_id) == sorted(thread_ids.thread_id)
    assert list(thread_ids.parent_item_id) != sorted(thread_ids.parent_item_id)


def test_passes_a_and_b_cover_the_same_items_in_different_thread_orders(tmp_path):
    frames = _build(tmp_path)
    flat = {name: [r for b in _batches(tmp_path / "census/batches" / name) for r in b]
            for name in ("replies_a", "replies_b")}
    ids = {name: [r["item_id"] for r in records] for name, records in flat.items()}
    assert sorted(ids["replies_a"]) == sorted(ids["replies_b"]) == sorted(frames["replies"].item_id)
    order = {name: list(dict.fromkeys(r["thread_id"] for r in records))
             for name, records in flat.items()}
    assert order["replies_a"] != order["replies_b"]
    for thread_id in order["replies_a"]:
        within = [[r["item_id"] for r in flat[name] if r["thread_id"] == thread_id]
                  for name in flat]
        assert within[0] == within[1]


def test_cap_keeps_the_first_replies_and_is_recorded(tmp_path):
    full = _build(tmp_path / "full")["replies"]
    capped_frames = _build(tmp_path / "capped", cap=2)
    capped, selection = capped_frames["replies"], capped_frames["selection"]
    assert capped.groupby("thread_id").size().max() == 2
    kept = capped.groupby("parent_item_id").cid.apply(list)
    for parent, thread in full.groupby("parent_item_id"):
        assert kept[parent] == list(thread.cid)[:2]
    per_thread = capped.drop_duplicates("thread_id")
    assert (per_thread.thread_capped == (per_thread.thread_stored_replies > 2)).all()
    assert selection["capped_threads"] == int((per_thread.thread_stored_replies > 2).sum())
    assert selection["replies_dropped_by_cap"] == len(full) - len(capped)
    assert selection["max_replies_per_thread"] == 2


# --- Stage: analyze ----------------------------------------------------------------


def _with_reply_labels(root, frames, pass_b_overrides=None) -> None:
    labels = _reply_labels_by_rule(frames["replies"])
    _write_jsonl(root / "census/labels/replies_a/batch_01.jsonl", labels)
    overrides = pass_b_overrides or {}
    _write_jsonl(root / "census/labels/replies_b/batch_01.jsonl",
                 [{**label, **overrides.get(label["item_id"], {})} for label in labels])


def test_analyze_reproduces_hand_computed_rates(tmp_path):
    frames = _build(tmp_path)
    _with_reply_labels(tmp_path, frames)
    report = _analyze(tmp_path)
    replies = frames["replies"]
    size = replies.groupby("thread_id").size()
    role = replies.drop_duplicates("thread_id").set_index("thread_id").role
    critical = size[role.isin(critic_census.CRITICAL_ROLES)]
    control = size[role == "control"]

    estimates = report["reply_stage"]["rule_4a"]["all_critical"]["estimates"]
    dismiss = estimates["dismiss_or_both"]["unresolved_as_false"]
    disagreeing = len(critical) + int((critical >= 2).sum())  # reply 1 DISMISS, reply 2 COUNTER
    assert (dismiss["numerator"], dismiss["denominator"]) == (len(critical), disagreeing)
    attacks = estimates["attacks_critical_parents"]["unresolved_as_true"]
    assert (attacks["numerator"], attacks["denominator"]) == (len(critical), int(critical.sum()))
    baseline = estimates["attacks_control_parents"]["unresolved_as_false"]
    assert (baseline["numerator"], baseline["denominator"]) == (len(control), int(control.sum()))
    assert baseline["estimate"] == pytest.approx(len(control) / control.sum(), abs=1e-6)
    assert report["reply_stage"]["agreement"]["relation"]["raw_agreement"]["estimate"] == 1.0

    side = report["reply_stage"]["descriptive"]["side_by_attacks_person"]["critical"]["DEFENDS"]
    assert side["attacks_true"] == len(critical) and side["replies"] == critical.sum()

    parent = report["parent_stage"]
    miss = parent["pass_b"]["miss_rate"]  # pass B codes exactly one random parent critical
    assert (miss["coded_critical_by_b"], miss["random_non_critical_coded_in_b"]) == (1, 5)
    assert miss["interval"]["lower"] == pytest.approx(beta.ppf(0.025, 1, 5), abs=1e-6)
    non_critical = parent["pass_a"]["by_stance"]["POS"] + parent["pass_a"]["by_stance"]["NONE"]
    assert miss["implied_missed_critical_parents"]["estimate"] == pytest.approx(non_critical / 5)
    assert parent["classification"]["set_aside_critical_in_a_only"] == len(PASS_B_REJECTS)


def test_analyze_counts_unresolved_codes_both_ways(tmp_path):
    frames = _build(tmp_path)
    replies = frames["replies"]
    target = replies[replies.role.isin(critic_census.CRITICAL_ROLES)
                     & (replies.position_in_thread == 3)].item_id.iloc[0]
    _with_reply_labels(tmp_path, frames, {target: {"relation": "OTHER"}})
    estimate = _analyze(tmp_path)["reply_stage"]["rule_4a"]["all_critical"]["estimates"][
        "dismiss_or_both"]
    low, high = estimate["unresolved_as_false"], estimate["unresolved_as_true"]
    assert high["numerator"] == low["numerator"] + 1
    # The unresolved reply can be COUNTER (in the domain, not DISMISS) or DISMISS (in, and DISMISS).
    assert high["denominator"] == low["denominator"] == estimate["denominator_certain"] + 1
    assert estimate["uncertain_items"] == 1


def test_thread_share_on_a_tiny_case():
    items = [_item("t1", "DISMISS"), _item("t1", "COUNTER"), _item("t2", "BOTH"),
             _item("t2", "AGREE"), _item("t3", UNRESOLVED)]
    share = critic_census._thread_share(
        "tiny", items, lambda i: i["relation"] in ("COUNTER", "DISMISS", "BOTH"),
        lambda i: i["relation"] in ("DISMISS", "BOTH"), SEED, 200)
    assert share["unresolved_as_false"]["estimate"] == 0.5  # 2 of 4
    assert share["unresolved_as_true"]["estimate"] == 0.75  # 3 of 4
    assert share["denominator_certain"] == 3 and share["threads"] == 3
    assert share["interval"]["lower"] <= 0.5 and share["interval"]["upper"] >= 0.75


def _item(thread: str, relation, attacks=False) -> dict:
    return {"thread_id": thread, "parent_item_id": thread, "relation": relation,
            "attacks_person": attacks, "is_reply": True}


def _threads(prefix: str, n: int, relations: tuple, attacks: bool) -> list[dict]:
    return [_item(f"{prefix}{k}", relation, attacks) for k in range(n) for relation in relations]


@pytest.mark.parametrize("critical, control, verdict", [
    (_threads("c", 30, ("DISMISS", "BOTH"), True), _threads("k", 30, ("AGREE",) * 2, False),
     "consistent"),
    (_threads("c", 30, ("COUNTER",) * 2, True), _threads("k", 30, ("AGREE",) * 2, False),
     "in tension"),
    (_threads("c", 30, ("DISMISS", "COUNTER"), True), _threads("k", 30, ("AGREE",) * 2, False),
     "not informative"),  # the interval spans 50%
    (_threads("c", 10, ("DISMISS",) * 2, True), _threads("k", 30, ("AGREE",) * 2, False),
     "not informative"),  # fewer than 50 replies in the domain
    (_threads("c", 30, ("DISMISS",) * 2, False), _threads("k", 30, ("AGREE",) * 2, False),
     "not informative"),  # attacks_person does not exceed the baseline
    ([], _threads("k", 30, ("AGREE",) * 2, False), "not computable"),
])
def test_rule_4a_returns_each_verdict(critical, control, verdict):
    assert critic_census._rule_4a("case", critical, control, SEED, 200)["verdict"] == verdict


def test_analyze_stops_on_invalid_labels_unless_allowed(tmp_path):
    frames = _build(tmp_path)
    item = frames["replies"].item_id.iloc[0]
    _with_reply_labels(tmp_path, frames, {item: {"side": "MAYBE"}})
    with pytest.raises(SystemExit):
        _analyze(tmp_path)
    report = _analyze(tmp_path, "--allow-invalid")
    assert report["validation"]["violations"] == 1
    assert "side='MAYBE'" in report["validation"]["messages"][0]


def test_analyze_runs_with_missing_inputs_and_says_so(tmp_path):
    _stage_parents(tmp_path)
    report = _analyze(tmp_path)
    present = report["meta"]["inputs_present"]
    assert present["parents_frame"] and not present["labels_parents_a"]
    assert report["parent_stage"] == {"available": False, "missing": ["labels_parents_a"]}
    assert report["reply_stage"]["available"] is False


def test_reruns_are_byte_identical(tmp_path):
    outputs = []
    for run in ("first", "second"):
        root = tmp_path / run
        frames = _build(root)
        disputed = _thread_with(frames["replies"], 5).item_id.iloc[1]
        _with_reply_labels(root, frames, {disputed: {"side": "CRITICIZES"}})
        _run(root, "replies", "--third-pass-batches")
        _write_third_pass_labels(root, frames)
        _analyze(root)
        outputs.append({path.relative_to(root): path.read_bytes()
                        for path in sorted(root.rglob("*")) if path.is_file()})
    assert outputs[0].keys() == outputs[1].keys()
    assert outputs[0] == outputs[1]


# --- Optional third pass on replies --------------------------------------------------


def _thread_with(replies: pd.DataFrame, min_items: int, max_items: int = 99) -> pd.DataFrame:
    """The first thread (by thread_id) whose item count is in the given range."""
    for _, thread in replies.groupby("thread_id", sort=True):
        if min_items <= len(thread) <= max_items:
            return thread
    raise AssertionError(f"no thread with {min_items}-{max_items} items")


def _write_third_pass_labels(root, frames, overrides=None) -> None:
    """Pass C codes every selected item as pass A did, except ``overrides``."""
    selected = set(pd.read_csv(root / "census/replies_c_frame.csv").item_id)
    by_rule = [label for label in _reply_labels_by_rule(frames["replies"])
               if label["item_id"] in selected]
    overrides = overrides or {}
    _write_jsonl(root / "census/labels/replies_c/batch_01.jsonl",
                 [{**label, **overrides.get(label["item_id"], {})} for label in by_rule])


def test_third_pass_takes_whole_threads_with_a_disputed_item(tmp_path):
    frames = _build(tmp_path)
    replies = frames["replies"]
    long_thread, short_thread = _thread_with(replies, 5), _thread_with(replies, 2, 3)
    disputed = {long_thread.item_id.iloc[1], short_thread.item_id.iloc[0]}
    unsure_only = _thread_with(replies, 1, 1).item_id.iloc[0]
    _with_reply_labels(tmp_path, frames, {
        **{item: {"side": "CRITICIZES"} for item in disputed},
        unsure_only: {"unsure": True},  # not a coded field: no dispute
    })
    _run(tmp_path, "replies", "--third-pass-batches")

    selected = pd.read_csv(tmp_path / "census/replies_c_frame.csv")
    expected = list(long_thread.item_id) + list(short_thread.item_id)
    assert sorted(selected.item_id) == sorted(expected)
    assert set(selected[selected.disputed].item_id) == disputed
    summary = json.loads((tmp_path / "census/replies_c_selection.json").read_text())
    assert summary["inclusion_rule"] == "whole_threads"
    assert summary["disputed_items"] == 2 and summary["third_pass_items"] == len(expected)

    batches = _batches(tmp_path / "census/batches/replies_c")
    assert summary["batch_sizes"] == [len(batch) for batch in batches]
    records = [record for batch in batches for record in batch]
    assert all(list(record) == list(critic_census.REPLY_RATER_KEYS) for record in records)
    for thread in (long_thread, short_thread):
        in_batches = [(k, r["item_id"]) for k, batch in enumerate(batches) for r in batch
                      if r["thread_id"] == thread.thread_id.iloc[0]]
        assert len({k for k, _ in in_batches}) == 1  # never split
        assert [item for _, item in in_batches] == list(thread.item_id)  # stored order


def test_third_pass_falls_back_to_preceding_context_above_the_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(critic_census, "THIRD_PASS_ITEM_LIMIT", 3)
    monkeypatch.setattr(critic_census, "THIRD_PASS_SHORT_THREAD", 4)
    frames = _build(tmp_path)
    replies = frames["replies"]
    long_thread, short_thread = _thread_with(replies, 5), _thread_with(replies, 3, 4)
    long_disputed = [long_thread.item_id.iloc[1], long_thread.item_id.iloc[3]]
    short_disputed = short_thread.item_id.iloc[1]
    _with_reply_labels(tmp_path, frames, {
        item: {"relation": "OTHER"} for item in [*long_disputed, short_disputed]
    })
    _run(tmp_path, "replies", "--third-pass-batches")

    selected = pd.read_csv(tmp_path / "census/replies_c_frame.csv")
    by_thread = selected.groupby("thread_id").item_id.apply(list)
    assert by_thread[long_thread.thread_id.iloc[0]] == long_disputed  # long: disputed only
    assert by_thread[short_thread.thread_id.iloc[0]] == list(short_thread.item_id.iloc[:2])
    summary = json.loads((tmp_path / "census/replies_c_selection.json").read_text())
    assert summary["inclusion_rule"] == "preceding_context"
    assert summary["candidate_totals"] == {
        "whole_threads": len(long_thread) + len(short_thread), "preceding_context": 4}
    assert summary["warning"]  # 4 items still exceed the patched limit of 3


def test_consensus_with_a_third_pass():
    a = _reply_label("T1", relation="DISMISS", side="DEFENDS", stance="POS")
    b = _reply_label("T1", relation="COUNTER", side="NEITHER", stance="POS")
    c = _reply_label("T1", relation="COUNTER", side="CRITICIZES", stance="NONE")
    codes = critic_census._consensus_codes(a, b, c)
    assert codes["relation"] == "COUNTER"  # C sides with B
    assert codes["side"] is UNRESOLVED  # C agrees with neither
    assert codes["stance"] == "POS"  # A = B; C is not consulted
    assert critic_census._consensus_codes(a, b)["relation"] is UNRESOLVED
    assert critic_census._consensus_codes(a, None, a)["relation"] == "DISMISS"


def test_analyze_reports_the_third_pass_alongside_the_unchanged_two_pass_result(tmp_path):
    frames = _build(tmp_path)
    replies = frames["replies"]
    critical = replies[replies.role.isin(critic_census.CRITICAL_ROLES)]
    first_reply = critical[critical.position_in_thread == 1].item_id.iloc[0]  # A: DISMISS
    other = critical[critical.position_in_thread == 1].item_id.iloc[1]
    _with_reply_labels(tmp_path, frames, {first_reply: {"relation": "OTHER"},
                                          other: {"side": "CRITICIZES"}})
    without_c = _analyze(tmp_path)
    assert without_c["reply_stage_with_third_pass"]["available"] is False

    _run(tmp_path, "replies", "--third-pass-batches")
    _write_third_pass_labels(tmp_path, frames, {other: {"side": "NEITHER"}})
    report = _analyze(tmp_path)
    assert json.dumps(report["reply_stage"]) == json.dumps(without_c["reply_stage"])

    third = report["reply_stage_with_third_pass"]
    assert third["note"] == critic_census.THIRD_PASS_NOTE
    assert third["third_pass"]["disputed_items"] == 2
    assert third["consensus"]["relation"] == {
        "agreed": len(replies) - 1, "resolved_by_third_pass": 1, "unresolved": 0}
    assert third["consensus"]["side"]["unresolved"] == 1  # C sided with neither pass
    size = critical.groupby("thread_id").size()
    dismiss = third["rule_4a"]["all_critical"]["estimates"]["dismiss_or_both"]
    for scenario in ("unresolved_as_false", "unresolved_as_true"):
        assert dismiss[scenario]["numerator"] == len(size)
        assert dismiss[scenario]["denominator"] == len(size) + int((size >= 2).sum())
    two_pass = report["reply_stage"]["rule_4a"]["all_critical"]["estimates"]["dismiss_or_both"]
    assert two_pass["uncertain_items"] == 1 and dismiss["uncertain_items"] == 0
