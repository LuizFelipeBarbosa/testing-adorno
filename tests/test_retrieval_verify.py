"""Tests for retrieval_verify.py on a synthetic corpus with a stub detector and generated labels."""

import json
import subprocess

import pandas as pd
import pytest
from scipy.stats import beta

import evaluate_detectors
import retrieval_verify
import run_detectors
from annotation_data import FORM_TALK_CODES, INDUSTRY_TALK_CODES, MODE_CODES, MUSIC_LEVELS
from sampling import RATER_KEYS
from yardstick import PREDICATES

SEED = 11
BODY, MIXED, COPY = "5_bodily_response", "11_ambivalence", "12_voicing_standardization"
PSEUDO, INDUSTRY = "13_voicing_pseudo_individualization", "14_voicing_commodity_critique"
ANALYSIS, FORM = "15_analysing_music", "16_harmony_or_form_talk"
CONCEPTS = retrieval_verify.RETRIEVAL_CONCEPTS

TOPS = [f"t{n:02d}" for n in range(40)]
REPLIES = ["t00.r1", "t05.r1", "t22.r1", "t31.r1"]
# What the stub detector flags. BODY flags 25, above the test cap of 10; PSEUDO flags nothing.
FLAGS = {
    BODY: TOPS[0:25],
    MIXED: TOPS[20:28] + ["t22.r1"],
    COPY: ["t30", "t31", "t31.r1"],
    PSEUDO: [],
    INDUSTRY: ["t28", "t29"],
    ANALYSIS: ["t00", "t32", "t33", "t34"],
    FORM: ["t34", "t35", "t36"],
    "1_enthusiasm_no_musical_item": ["t37"],  # not a retrieval concept: ignored
}
# Codes both passes give (pass B departs as below); every other comment gets BASE_CODES.
BASE_CODES = {"unsure": False, "mode": "REACT", "mode2": None, "music": "0", "stance": "POS",
              "form": None, "industry_talk": "NONE", "form_talk": "NONE", "voices_pseudo": False}
INSTANCE_CODES = {
    "t03": {"mode": "BODY"}, "t08": {"mode2": "BODY"}, "t12": {"mode": "BODY"},
    "t17": {"mode": "BODY"}, "t24": {"mode": "BODY"},
    "t22": {"mode": "BODY", "stance": "MIXED", "form": "BARE"},
    "t21": {"stance": "MIXED", "form": "BARE"},
    "t26": {"stance": "MIXED", "form": "CRAFT"},
    "t27": {"mode": "BODY"},  # flagged only by MIXED: cross-retrieval for BODY
    "t30": {"stance": "NEG", "form": "COPY"},
    "t31": {"voices_pseudo": True},  # flagged only by COPY: cross-retrieval for PSEUDO
    "t28": {"industry_talk": "CRITIQUE_GENERAL"},
    "t32": {"music": "2"},
    "t33": {"music": "3", "form_talk": "HARMONY"},  # flagged only by ANALYSIS: cross for FORM
    "t35": {"form_talk": "STRUCTURE", "unsure": True},
}
BODY_CIDS = {cid for cid, codes in INSTANCE_CODES.items() if "BODY" in codes.values()}
PASS_B_REJECTS = {"t26"}  # pass B codes it POS: an instance by pass A only
MAIN_SAMPLE = ("t21", "t30", "t38")
MAIN_CONSENSUS = {  # stub consensus yardsticks of the main sample
    "t21": {MIXED: True},
    "t30": {COPY: None},
}
CEILING_UPPER = {concept: 0.5 for concept in CONCEPTS if concept != INDUSTRY} | {PSEUDO: 0.01}


@pytest.fixture(autouse=True)
def small_constants(monkeypatch):
    monkeypatch.setattr(retrieval_verify, "SAMPLE_CAP", 10)
    monkeypatch.setattr(retrieval_verify, "BATCH_SIZE", 7)
    monkeypatch.setattr(retrieval_verify, "RANDOM_SECOND_PASS", 5)


@pytest.fixture
def stubs(monkeypatch):
    """Stub detector, fixed git state and stub main-sample consensus."""
    monkeypatch.setattr(run_detectors, "main", _stub_runner)
    monkeypatch.setattr(retrieval_verify, "_git_state", lambda repo: {
        "commit": "0" * 40, "head_tagged": False, "clean_tree": False})
    monkeypatch.setattr(retrieval_verify, "_main_sample_yardsticks", lambda directory, cids: {
        cid: {c: MAIN_CONSENSUS.get(cid, {}).get(c, False) for c in CONCEPTS} for cid in cids})


# --- Synthetic corpus, detector and labels -----------------------------------------


def _corpus() -> list[dict]:
    return [_comment(cid) for cid in TOPS + REPLIES]


def _comment(cid: str) -> dict:
    song = "Song A" if int(cid[1:3]) % 2 else "Song B"
    return {"cid": cid, "text": f"text of {cid}", "author": "a", "channel": "c", "votes": "1",
            "replies": "0", "reply": "." in cid, "time_parsed": 0.0, "song_title": song,
            "artists": f"Artist of {song}", "youtube_url": "u"}


def _stub_runner(argv: list[str]) -> None:
    """Writes what run_detectors.main writes and this module reads, from FLAGS."""
    options = dict(zip(argv[::2], argv[1::2]))
    records = json.loads(open(options["--dataset"], encoding="utf-8").read())
    rows = [{"cid": r["cid"], "song_title": r["song_title"], "is_reply": int(r["reply"]),
             **{concept: int(r["cid"] in cids) for concept, cids in FLAGS.items()}}
            for r in records]
    output = options["--output"]
    pd.DataFrame(rows).to_csv(f"{output}/comment_concepts.csv", index=False)
    with open(f"{output}/summary.json", "w", encoding="utf-8") as handle:
        json.dump({"cue_files_sha256": {"stub.yaml": "f" * 64}}, handle)


def _codes(cid: str, second_pass: bool = False) -> dict:
    codes = {**BASE_CODES, **INSTANCE_CODES.get(cid, {})}
    if second_pass and cid in PASS_B_REJECTS:
        codes.update(stance="POS", form=None)
    return codes


def _write_jsonl(path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _jsonl(path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _batches(directory) -> list[list[dict]]:
    return [_jsonl(path) for path in sorted(directory.glob("batch_*.jsonl"))]


def _run(root, *stage_args) -> None:
    retrieval_verify.main(["--dataset", str(root / "corpus.json"), "--retrieval-dir",
                           str(root / "retrieval"), "--seed", str(SEED), *stage_args])


def _read_frame(root) -> pd.DataFrame:
    return retrieval_verify._read_frame(root / "retrieval/candidates_frame.csv")


def _stage_batches(root) -> pd.DataFrame:
    root.mkdir(parents=True, exist_ok=True)
    (root / "corpus.json").write_text(json.dumps(_corpus()), encoding="utf-8")
    pd.DataFrame({"item_id": ["0001", "0002", "0003"], "cid": list(MAIN_SAMPLE)}).to_csv(
        root / "sample_frame.csv", index=False)
    _run(root, "batches", "--sample-frame", str(root / "sample_frame.csv"), "--allow-untagged")
    return _read_frame(root)


def _stage_second_pass(root, frame: pd.DataFrame) -> pd.DataFrame:
    labels = [{"item_id": row.item_id, **_codes(row.cid)} for row in frame.itertuples()]
    _write_jsonl(root / "retrieval/labels/pass_a/batch_01.jsonl", labels)
    _run(root, "second-pass")
    return pd.read_csv(root / "retrieval/pass_b_frame.csv")


def _write_pass_b(root, frame: pd.DataFrame, second: pd.DataFrame) -> str:
    """Pass B agrees with A except PASS_B_REJECTS; it finds music 2 in the first random item."""
    cid_of = dict(zip(frame.item_id, frame.cid))
    missed = sorted(second.item_id[second.selection == "random_rest"])[0]
    labels = []
    for item in second.item_id:
        codes = _codes(cid_of[item], second_pass=True)
        if item == missed:
            codes["music"] = "2"
        labels.append({"item_id": item, **codes})
    _write_jsonl(root / "retrieval/labels/pass_b/batch_01.jsonl", labels)
    return missed


def _write_results(root) -> None:
    concepts = {concept: {"all_rows": {"interval": {"lower": 0.0, "upper": upper}}}
                for concept, upper in CEILING_UPPER.items()}
    results = {"meta": {"corpus_rows": len(_corpus())},
               "supplement": {"concept_yardsticks": {"concepts": concepts}}}
    (root / "results.json").write_text(json.dumps(results), encoding="utf-8")


def _analyze(root, *extra) -> dict:
    _run(root, "analyze", "--output", str(root / "reports/retrieval_results.json"),
         "--results", str(root / "results.json"), "--bootstrap", "50", *extra)
    return json.loads((root / "reports/retrieval_results.json").read_text(encoding="utf-8"))


def _build(root) -> dict:
    """Every stage, through analyze."""
    frame = _stage_batches(root)
    second = _stage_second_pass(root, frame)
    missed = _write_pass_b(root, frame, second)
    _write_results(root)
    return {"frame": frame, "second": second, "missed": missed, "report": _analyze(root)}


def _item_of(frame: pd.DataFrame, cid: str) -> str:
    return frame.item_id[frame.cid == cid].item()


# --- The yardstick fields ---------------------------------------------------------


def test_retrieval_yardsticks_read_only_fields_the_verification_guide_records():
    for concept in CONCEPTS:
        assert set(evaluate_detectors.YARDSTICK_FIELDS[concept]) <= set(
            retrieval_verify.RECORDED_FIELDS), concept

    class Recording(dict):
        read: set = set()

        def __getitem__(self, name):
            Recording.read.add(name)
            return super().__getitem__(name)

    values = {"mode": MODE_CODES, "mode2": (None, *MODE_CODES), "music": MUSIC_LEVELS,
              "stance": ("POS", "NEG", "MIXED", "NONE"), "form": (None, "COPY", "BARE"),
              "industry_talk": INDUSTRY_TALK_CODES, "form_talk": FORM_TALK_CODES,
              "voices_pseudo": (False, True)}
    for concept in CONCEPTS:
        Recording.read = set()
        for name, options in values.items():
            for value in options:
                PREDICATES[concept](Recording({**BASE_CODES, name: value}))
        assert Recording.read <= set(retrieval_verify.RECORDED_FIELDS), concept


# --- The tag guard ----------------------------------------------------------------


def _git(repo, *arguments) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.com",
         "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", "core.hooksPath=/dev/null",
         *arguments],
        check=True, capture_output=True,
    )


def test_batches_refuse_without_a_clean_tree_tagged_detectors_v1(tmp_path, monkeypatch):
    monkeypatch.setattr(run_detectors, "main", _stub_runner)
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "file.txt").write_text("committed", encoding="utf-8")
    monkeypatch.setattr(retrieval_verify, "REPO", repo)
    work = tmp_path / "work"
    work.mkdir()
    (work / "corpus.json").write_text(json.dumps(_corpus()), encoding="utf-8")
    pd.DataFrame({"cid": list(MAIN_SAMPLE)}).to_csv(work / "sample_frame.csv", index=False)

    def batches(*extra):
        _run(work, "batches", "--sample-frame", str(work / "sample_frame.csv"), *extra)

    with pytest.raises(SystemExit, match="git could not be queried"):
        batches()
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "synthetic")
    with pytest.raises(SystemExit, match="does not carry the tag detectors-v1"):
        batches()
    _git(repo, "tag", "detectors-v1")
    (repo / "stray.txt").write_text("uncommitted", encoding="utf-8")
    with pytest.raises(SystemExit, match="working tree is not clean"):
        batches()
    assert not (work / "retrieval").exists()

    batches("--allow-untagged")
    selection = json.loads((work / "retrieval/selection.json").read_text())
    assert selection["final"] is False and selection["release"]["allow_untagged"] is True

    (repo / "stray.txt").unlink()
    batches()
    selection = json.loads((work / "retrieval/selection.json").read_text())
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    assert selection["final"] is True
    assert selection["release"] == {"commit": head, "head_tagged": True, "clean_tree": True,
                                    "tag": "detectors-v1", "allow_untagged": False, "final": True}


# --- batches ----------------------------------------------------------------------


def test_candidates_are_pooled_once_across_concepts(tmp_path, stubs):
    frame = _stage_batches(tmp_path)
    selection = json.loads((tmp_path / "retrieval/selection.json").read_text())

    sampled = {c: set(frame.cid[frame[f"sampled_{c}"]]) for c in CONCEPTS}
    assert set(frame.cid) == set().union(*sampled.values())
    assert frame.cid.is_unique
    assert list(frame.item_id) == [f"V{n:05d}" for n in range(1, len(frame) + 1)]
    for concept in CONCEPTS:
        assert set(frame.cid[frame[concept]]) == set(FLAGS[concept]) & set(frame.cid)
    # t22.r1 and t34 are retrieved by two searches and are one candidate each.
    row = frame[frame.cid == "t34"].iloc[0]
    assert row[ANALYSIS] and row[FORM]
    assert set(frame.cid[frame.in_main_sample]) == {"t21", "t30"}
    assert "t37" not in set(frame.cid)  # flagged only by a non-retrieval concept
    assert sorted(frame.cid) != list(frame.cid)  # shuffled, not in cid order
    assert selection["final"] is False
    assert selection["pooled_candidates"] == len(frame)
    assert selection["batches_pass_a"] == -(-len(frame) // 7)


def test_a_concept_above_the_cap_is_sampled_and_its_fraction_recorded(tmp_path, stubs):
    frame = _stage_batches(tmp_path)
    selection = json.loads((tmp_path / "retrieval/selection.json").read_text())

    body = selection["searches"][BODY]
    assert body == {"flagged": 25, "sampled": 10, "sampled_at_cap": True, "sampling_fraction": 0.4}
    assert int(frame[f"sampled_{BODY}"].sum()) == 10
    assert set(frame.cid[frame[f"sampled_{BODY}"]]) <= set(FLAGS[BODY])
    # Flagged comments outside the sample enter only through another search.
    outside = frame[frame[BODY] & ~frame[f"sampled_{BODY}"]]
    assert set(outside.cid) <= set(FLAGS[ANALYSIS] + FLAGS[MIXED])
    assert selection["searches"][MIXED] == {"flagged": 9, "sampled": 9, "sampled_at_cap": False,
                                            "sampling_fraction": 1.0}
    assert selection["searches"][PSEUDO]["flagged"] == 0
    assert selection["searches"][PSEUDO]["sampling_fraction"] is None


def test_rater_records_have_exactly_the_allowed_keys_and_hide_the_search(tmp_path, stubs):
    frame = _stage_batches(tmp_path)
    batches = _batches(tmp_path / "retrieval/batches/pass_a")
    items = [item for batch in batches for item in batch]

    assert all(len(batch) <= 7 for batch in batches)
    assert sorted(path.name for path in (tmp_path / "retrieval/batches/pass_a").iterdir())[0] \
        == "batch_01.jsonl"
    assert [item["item_id"] for item in items] == list(frame.item_id)
    assert all(tuple(item) == RATER_KEYS for item in items)
    text = json.dumps(items)
    for concept in [*CONCEPTS, "sampled", "concept", "search", "flag"]:
        assert concept not in text
    by_cid = {record["cid"]: record for record in _corpus()}
    for item, cid in zip(items, frame.cid):
        assert item["text"] == by_cid[cid]["text"]
        assert item["parent_text"] == (by_cid[cid.split(".")[0]]["text"] if "." in cid else None)


def test_batches_stop_when_a_retrieval_concept_has_no_detector(tmp_path, stubs, monkeypatch):
    monkeypatch.setitem(FLAGS, "unused", [])
    monkeypatch.delitem(FLAGS, FORM)
    with pytest.raises(SystemExit, match="16_harmony_or_form_talk"):
        _stage_batches(tmp_path)


# --- second-pass ------------------------------------------------------------------


def test_second_pass_has_every_pass_a_instance_and_a_random_rest(tmp_path, stubs):
    frame = _stage_batches(tmp_path)
    second = _stage_second_pass(tmp_path, frame)
    cid_of = dict(zip(frame.item_id, frame.cid))

    instances = set(second.item_id[second.selection == "pass_a_instance"])
    # Every candidate with instance codes, whichever search retrieved it (t31 is PSEUDO's,
    # which flagged nothing).
    assert {cid_of[i] for i in instances} == set(INSTANCE_CODES) & set(frame.cid)
    assert _item_of(frame, "t31") in instances
    random_rest = set(second.item_id[second.selection == "random_rest"])
    assert len(random_rest) == 5
    assert not {cid_of[i] for i in random_rest} & set(INSTANCE_CODES)
    items = [item for batch in _batches(tmp_path / "retrieval/batches/pass_b") for item in batch]
    assert [item["item_id"] for item in items] == list(second.item_id)
    assert all(tuple(item) == RATER_KEYS for item in items)


def test_second_pass_needs_complete_pass_a_labels(tmp_path, stubs):
    frame = _stage_batches(tmp_path)
    labels = [{"item_id": row.item_id, **_codes(row.cid)} for row in frame.iloc[1:].itertuples()]
    _write_jsonl(tmp_path / "retrieval/labels/pass_a/batch_01.jsonl", labels)
    with pytest.raises(SystemExit, match="complete valid labels"):
        _run(tmp_path, "second-pass")


# --- analyze ----------------------------------------------------------------------


def test_verified_needs_both_passes(tmp_path, stubs):
    built = _build(tmp_path)
    search = built["report"]["searches"][MIXED]
    # t21, t22, t26 are instances by pass A; pass B rejects t26.
    assert search["coded"] == 9
    assert search["instances_pass_a"] == 3
    assert search["verified"] == 2
    assert search["precision"]["estimate"] == pytest.approx(2 / 9, abs=1e-6)
    assert search["precision"]["upper"] == pytest.approx(beta.ppf(0.975, 3, 7), abs=1e-6)
    to_confirm = pd.read_csv(tmp_path / "retrieval/to_confirm.csv", keep_default_na=False)
    mixed = to_confirm[to_confirm.concept == MIXED]
    assert set(mixed.item_id) == {_item_of(built["frame"], "t21"), _item_of(built["frame"], "t22")}
    assert list(to_confirm.columns) == ["item_id", "concept", "song", "text", "parent_text",
                                        "confirmed"]
    assert (to_confirm.confirmed == "").all()
    assert built["report"]["searches"][FORM]["verified_with_unsure_in_a_pass"] == 1


def test_scaled_estimate_on_a_hand_computed_case(tmp_path, stubs):
    estimate = retrieval_verify._scaled_estimate(3, 10, 25)
    assert estimate["estimate"] == 7.5
    assert estimate["lower"] == pytest.approx(25 * beta.ppf(0.025, 3, 8), abs=1e-5)
    assert estimate["upper"] == pytest.approx(25 * beta.ppf(0.975, 4, 7), abs=1e-5)

    built = _build(tmp_path)
    frame = built["frame"]
    in_sample = set(frame.cid[frame[f"sampled_{BODY}"]])
    verified_in_sample = len(in_sample & BODY_CIDS)
    body = built["report"]["searches"][BODY]
    assert body["verified"] == verified_in_sample
    assert body["estimated_verified_total"] == retrieval_verify._scaled_estimate(
        verified_in_sample, 10, 25)
    assert "estimated_verified_total" not in built["report"]["searches"][MIXED]


def test_cross_retrieval_counts_instances_other_searches_found(tmp_path, stubs):
    built = _build(tmp_path)
    frame, report = built["frame"], built["report"]
    cross = report["cross_retrieval"]
    assert cross[BODY]["verified"] == 1  # t27, retrieved by MIXED
    assert cross[BODY]["by_search"][MIXED] == 1
    assert cross[PSEUDO]["verified"] == 1  # t31, retrieved by COPY
    assert cross[FORM]["verified"] == 1  # t33, retrieved by ANALYSIS
    assert cross[MIXED]["verified"] == 0

    bound = report["lower_bounds"][BODY]
    coded_body = BODY_CIDS & set(frame.cid)
    in_sample = set(frame.cid[frame[f"sampled_{BODY}"]])
    assert bound["verified"] == len(coded_body)
    assert bound["own_search"] == len(coded_body & in_sample)
    assert bound["other_searches_only"] == 1
    assert bound["own_search_outside_sample"] == len(coded_body - in_sample - {"t27"})
    assert bound["recall"] == "recall unknown"


def test_ceiling_is_read_converted_and_flagged_when_exceeded(tmp_path, stubs):
    bounds = _build(tmp_path)["report"]["lower_bounds"]
    corpus_rows = len(_corpus())

    pseudo = bounds[PSEUDO]
    assert pseudo["verified"] == 1
    assert pseudo["ceiling"]["ceiling_comments"] == pytest.approx(0.01 * corpus_rows)
    assert pseudo["exceeds_ceiling"] is True
    assert "EXCEEDS THE CEILING" in pseudo["flag"] and "not an error" in pseudo["flag"]
    assert "recall unknown" in pseudo["statement"]

    mixed = bounds[MIXED]
    assert mixed["ceiling"]["count_interval"] == {"lower": 0.0, "upper": 0.5 * corpus_rows}
    assert mixed["exceeds_ceiling"] is False and mixed["flag"] is None
    assert bounds[INDUSTRY]["ceiling"]["available"] is False
    assert bounds[INDUSTRY]["exceeds_ceiling"] is None


def test_pass_a_misses_come_from_the_random_rest(tmp_path, stubs):
    built = _build(tmp_path)
    report, frame = built["report"], built["frame"]
    misses = report["pass_a_misses"]
    assert misses["random_rest_coded_in_b"] == 5
    assert misses["concepts"][ANALYSIS]["found_by_b"] == 1
    assert misses["concepts"][ANALYSIS]["rate"]["estimate"] == 0.2
    assert misses["concepts"][ANALYSIS]["rate"]["lower"] == pytest.approx(
        beta.ppf(0.025, 1, 5), abs=1e-6)
    assert misses["pass_a_rest"] == len(set(frame.cid) - set(INSTANCE_CODES))
    assert misses["concepts"][ANALYSIS]["implied_missed_by_a"]["estimate"] == pytest.approx(
        0.2 * misses["pass_a_rest"])
    assert misses["concepts"][BODY]["found_by_b"] == 0
    # The B-only instance is not verified.
    assert report["searches"][ANALYSIS]["verified"] == len({"t32", "t33"})


def test_agreement_sections(tmp_path, stubs):
    report = _build(tmp_path)["report"]
    between = report["agreement_between_passes"]
    assert between["doubly_coded"] == report["meta"]["counts"]["pass_b_items"]
    assert "enriched" in between["note"]
    assert set(between["fields"]) == set(retrieval_verify.RECORDED_FIELDS)
    assert between["fields"]["voices_pseudo"]["raw_agreement"]["estimate"] == 1.0
    assert between["fields"]["stance"]["raw_agreement"]["estimate"] < 1.0
    assert "cohen_kappa" in between["fields"]["mode"]

    main = report["agreement_with_main_sample"]
    assert main["items"] == 2
    assert main["concepts"][MIXED]["fresh_true_consensus_true"] == 1
    assert main["concepts"][MIXED]["fresh_false_consensus_false"] == 1
    assert main["concepts"][COPY]["fresh_true_consensus_unresolved"] == 1
    assert sum(main["concepts"][COPY].values()) == 2


def test_human_confirmed_restricts_the_verified_counts(tmp_path, stubs):
    built = _build(tmp_path)
    frame = built["frame"]
    assert built["report"]["human_confirmed"] == {"available": False}
    pd.DataFrame([
        {"item_id": _item_of(frame, "t31"), "concept": PSEUDO, "confirmed": "yes"},
        {"item_id": _item_of(frame, "t33"), "concept": FORM, "confirmed": "No"},
        {"item_id": _item_of(frame, "t27"), "concept": BODY, "confirmed": ""},
    ]).to_csv(tmp_path / "retrieval/human_confirmed.csv", index=False)
    human = _analyze(tmp_path)["human_confirmed"]

    assert human["available"] is True and "author" in human["label"]
    assert human["concepts"][PSEUDO] == {
        "verified": 1, "confirmed": 1, "rejected": 0, "not_reviewed": 0,
        "confirmed_own_search": 0, "confirmed_own_search_outside_sample": 0,
        "confirmed_other_searches_only": 1,
    }
    assert human["concepts"][FORM]["confirmed"] == 0 and human["concepts"][FORM]["rejected"] == 1
    body = human["concepts"][BODY]
    assert body["confirmed"] == 0 and body["not_reviewed"] == body["verified"]
    assert body["estimated_confirmed_total"]["estimate"] == 0.0


def test_human_confirmed_rows_must_be_verified_instances(tmp_path, stubs):
    frame = _build(tmp_path)["frame"]
    pd.DataFrame([{"item_id": _item_of(frame, "t30"), "concept": BODY, "confirmed": "yes"}]).to_csv(
        tmp_path / "retrieval/human_confirmed.csv", index=False)
    with pytest.raises(SystemExit, match="violations"):
        _analyze(tmp_path)
    report = _analyze(tmp_path, "--allow-invalid")
    assert report["validation"]["violations"] == 1
    assert report["human_confirmed"]["concepts"][BODY]["confirmed"] == 0


def test_analyze_stops_on_invalid_labels_unless_allowed(tmp_path, stubs):
    built = _build(tmp_path)
    path = tmp_path / "retrieval/labels/pass_b/batch_01.jsonl"
    labels = _jsonl(path)
    positive = [k for k, label in enumerate(labels) if label["stance"] == "POS"]
    labels[positive[0]]["form"] = "COPY"  # with stance POS: form must be null
    labels[positive[1]]["extra"] = 1
    _write_jsonl(path, labels)
    with pytest.raises(SystemExit, match="violations"):
        _analyze(tmp_path)
    report = _analyze(tmp_path, "--allow-invalid")
    messages = report["validation"]["messages"]
    assert any("must be null unless stance is NEG or MIXED" in m for m in messages)
    assert any("keys differ from the codebook" in m for m in messages)
    assert any("not validly coded" in m for m in messages)
    assert report["meta"]["counts"]["coded_pass_b"] == len(built["second"]) - 2


def test_meta_records_provenance(tmp_path, stubs):
    meta = _build(tmp_path)["report"]["meta"]
    assert meta["batches"]["final"] is False
    assert meta["release_tag"] == "detectors-v1"
    assert meta["seed"] == SEED and meta["batches"]["seed"] == SEED
    assert meta["dataset_matches_batches"] is True
    assert meta["sampling_fractions"][BODY] == 0.4
    assert meta["counts"]["candidates"] == meta["counts"]["coded_pass_a"]


def test_reruns_are_byte_identical(tmp_path, stubs):
    outputs = []
    for run in ("first", "second"):
        root = tmp_path / run
        _build(root)
        outputs.append({path.relative_to(root): path.read_bytes()
                        for path in sorted(root.rglob("*")) if path.is_file()})
    assert outputs[0].keys() == outputs[1].keys()
    assert outputs[0] == outputs[1]


# --- Main-sample consensus (real loader, synthetic annotation directory) --------------


def test_main_sample_yardsticks_from_consensus_codes(tmp_path):
    annotation = tmp_path / "annotation"
    annotation.mkdir()
    pd.DataFrame({"item_id": ["0001", "0002", "0003"], "cid": ["m1", "m2", "m3"],
                  "weight": ["1", "1", "1"], "level": ["top_level"] * 3,
                  "script_group": ["latin"] * 3}).to_csv(annotation / "sample_frame.csv",
                                                         index=False)

    def v1(item_id, stance, form=None):
        return {"item_id": item_id, "language": "en", "unsure": False, "object": "M",
                "mode": "REACT", "mode2": None, "music": "0", "elements": [], "stance": stance,
                "form": form, "attacks_person": False, "parent_stance": None, "relation": None}

    def v2(item_id):
        return {"item_id": item_id, "unsure": False, "distinct": False, "social_kind": "NONE",
                "industry_talk": "NONE", "form_talk": "NONE", "voices_pseudo": False}

    _write_jsonl(annotation / "labels/pass_a/batch_01.jsonl",
                 [v1("0001", "MIXED", "BARE"), v1("0002", "MIXED", "BARE"), v1("0003", "POS")])
    _write_jsonl(annotation / "labels/pass_b/batch_01.jsonl",
                 [v1("0001", "MIXED", "BARE"), v1("0002", "POS"), v1("0003", "POS")])
    for name in ("pass_a", "pass_b"):
        _write_jsonl(annotation / f"labels_v2/{name}/batch_01.jsonl",
                     [v2("0001"), v2("0002"), v2("0003")])

    result = retrieval_verify._main_sample_yardsticks(annotation, {"m1", "m2", "m3"})
    assert {cid: codes[MIXED] for cid, codes in result.items()} == {
        "m1": True, "m2": None, "m3": False}
    assert all(codes[BODY] is False for codes in result.values())
