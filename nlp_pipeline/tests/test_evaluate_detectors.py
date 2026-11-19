"""Tests for evaluate_detectors.py, the candidate-values yardstick rule and the workspace items.

A small synthetic sample (three strata: R as a census of 4, top_a and reply_a
halved 4/4) is scored with a toy detector that fires on the word "hit".
"""

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest
from scipy.stats import binomtest

import evaluate_detectors
import make_detector_workspace
import run_detectors
from annotation_data import UNRESOLVED, consensus, consensus_candidates
from yardstick import YARDSTICKS

ROOT = Path(__file__).resolve().parents[2]
CONCEPT = "4_emotional_release"
DRAWS = 4_000
SONG, ARTIST = "Zeta", "Qwerty"

# item_id, stratum, level, half, text, yardstick, language. Yardstick for concept 4 (MODE or
# MODE2 = EMO): True / False; "unresolved" = MODE2 EMO against none (the answer depends on
# it); "other_modes" = MODE2 JOKE against TALK (unresolved field, same answer). A language
# pair is a disagreement between the passes.
MAIN = [
    ("I01", "R", "top", "development", "hit one", True, "en"),
    ("I02", "R", "reply", "development", "hit two", False, "en"),
    ("I03", "R", "top", "development", "plain three, I cried", True, "en"),
    ("I04", "R", "reply", "development", "plain four", False, "en"),
    ("I05", "top_a", "top", "development", "hit cinco", True, "es"),
    ("I06", "top_a", "top", "development", "hit same words", True, "en"),
    ("I07", "top_a", "top", "development", "plain seven", "other_modes", "en"),
    ("I08", "top_a", "top", "development", "plain eight", "unresolved", "en"),
    ("I09", "reply_a", "reply", "development", "hit nine", False, "en"),
    ("I10", "reply_a", "reply", "development", "plain diez", False, "es"),
    ("I11", "reply_a", "reply", "development", "plain eleven", False, ("en", "es")),
    ("I12", "reply_a", "reply", "development", "❤❤", False, "und"),
    ("I13", "top_a", "top", "held_out", "hit thirteen", True, "en"),
    ("I14", "top_a", "top", "held_out", "hit same words", True, "en"),  # text of I06
    ("I15", "top_a", "top", "held_out", "plain fifteen", False, "en"),
    ("I16", "top_a", "top", "held_out", "plain sixteen", False, "es"),
    ("I17", "reply_a", "reply", "held_out", "hit seventeen", False, "en"),
    ("I18", "reply_a", "reply", "held_out", "plain eighteen, I cried", True, "en"),
    ("I19", "reply_a", "reply", "held_out", "plain nineteen", False, "en"),
    ("I20", "reply_a", "reply", "held_out", "plain twenty", False, "es"),
]
WORDLESS = {"I12"}
POPULATION = {"R": 4, "top_a": 100, "reply_a": 200}

# item_id, language frame, half, text, yardstick, language
SUPPLEMENT = [
    ("S1", "pt", "development", "hit um", True, "pt"),
    ("S2", "pt", "development", "hit dois", False, "es"),  # not Portuguese: dropped
    ("S3", "pt", "development", "plain tres", True, "pt"),
    ("S4", "ko", "development", "plain 하나", False, "ko"),
    ("S5", "pt", "held_out", "hit cinco", True, "pt"),
    ("S6", "ko", "held_out", "hit 둘", True, "ko"),
]


def _toy_detector(comment, hits, parent=None, parent_hits=()):
    return "hit" in comment.folded.split()


@pytest.fixture
def toy(monkeypatch):
    monkeypatch.setattr(
        evaluate_detectors, "_written_detectors",
        lambda: ({CONCEPT: ("04_toy", _toy_detector)}, {}),
    )


# --- The synthetic repository -----------------------------------------------------------


def _cid(item_id: str, level: str) -> str:
    return f"P{item_id}.r" if level == "reply" else f"C{item_id}"


def _v1(item_id: str, is_reply: bool, yardstick_value, language: str) -> tuple[dict, dict]:
    """Pass A and pass B v1 records giving the item the yardstick value and language(s)."""
    record = {
        "item_id": item_id, "language": language, "unsure": False, "object": "M",
        "mode": "REACT", "mode2": None, "music": "0", "elements": [], "stance": "NONE",
        "form": None, "attacks_person": False,
        "parent_stance": "POS" if is_reply else None, "relation": "AGREE" if is_reply else None,
    }
    a, b = dict(record), dict(record)
    if yardstick_value is True:
        a["mode"] = b["mode"] = "EMO"
    elif yardstick_value == "unresolved":
        a["mode2"] = "EMO"
    elif yardstick_value == "other_modes":
        a["mode2"], b["mode2"] = "JOKE", "TALK"
    if isinstance(language, tuple):
        a["language"], b["language"] = language
    return a, b


def _supplement(item_id: str) -> dict:
    return {"item_id": item_id, "unsure": False, "distinct": False, "social_kind": "NONE",
            "industry_talk": "NONE", "form_talk": "NONE", "voices_pseudo": False}


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                    encoding="utf-8")


def _write_passes(directory: Path, coded: list[tuple[str, bool, object, str]]) -> None:
    pairs = [_v1(*entry) for entry in coded]
    _write_jsonl(directory / "labels" / "pass_a" / "batch_01.jsonl", [a for a, _ in pairs])
    _write_jsonl(directory / "labels" / "pass_b" / "batch_01.jsonl", [b for _, b in pairs])
    supplement = [_supplement(entry[0]) for entry in coded]
    for name in ("pass_a", "pass_b"):
        _write_jsonl(directory / "labels_v2" / name / "batch_01.jsonl", supplement)


def _record(cid: str, text: str, author: str) -> dict:
    return {"cid": cid, "text": text, "author": author, "reply": "." in cid,
            "song_title": SONG, "artists": ARTIST}


def _build_repository(root: Path) -> None:
    annotation = root / "annotation"
    annotation.mkdir(parents=True)
    half_counts = pd.Series([(s, h) for _, s, _, h, *_ in MAIN]).value_counts().to_dict()
    frame, split, records = [], [], []
    for item_id, stratum, level, half, text, _, _ in MAIN:
        cid = _cid(item_id, level)
        script = "none" if item_id in WORDLESS else "latin"
        frame.append({"item_id": item_id, "cid": cid, "stratum": stratum, "level": level,
                      "band": "x", "script_group": script, "song_title": SONG,
                      "weight": POPULATION[stratum] / 8, "regex_labels": ""})
        split.append({"item_id": item_id, "stratum": stratum, "script_group": script,
                      "half": half,
                      "half_weight": POPULATION[stratum] / half_counts[(stratum, half)]})
        if level == "reply":
            records.append(_record(cid.split(".")[0], f"parent of {item_id}", "@op"))
        records.append(_record(cid, text, f"@{item_id.lower()}"))
    pd.DataFrame(frame).to_csv(annotation / "sample_frame.csv", index=False)
    pd.DataFrame(split).to_csv(annotation / "split.csv", index=False)
    strata = [{"stratum": s, "N_h": N, "n_h": 4 if s == "R" else 8, "census": s == "R"}
              for s, N in POPULATION.items()]
    (annotation / "strata.json").write_text(json.dumps({"strata": strata}), encoding="utf-8")
    _write_passes(annotation, [(i, level == "reply", value, language)
                               for i, _, level, _, _, value, language in MAIN])

    supplement_dir = annotation / "supplement"
    supplement_frame = []
    for item_id, frame_code, half, text, _, _ in SUPPLEMENT:
        cid = f"C{item_id}"
        supplement_frame.append({"item_id": item_id, "cid": cid, "language_frame": frame_code,
                                 "level": "top", "song_title": SONG, "half": half})
        records.append(_record(cid, text, f"@{item_id.lower()}"))
    supplement_dir.mkdir()
    pd.DataFrame(supplement_frame).to_csv(supplement_dir / "supplement_frame.csv", index=False)
    _write_passes(supplement_dir, [(i, False, value, language)
                                   for i, _, _, _, value, language in SUPPLEMENT])

    (root / "data").mkdir()
    (root / "data" / "comments_merged.json").write_text(json.dumps(records), encoding="utf-8")


@pytest.fixture
def repository(tmp_path) -> Path:
    root = tmp_path / "repo"
    _build_repository(root)
    return root


def _run(root: Path, *arguments: str) -> None:
    evaluate_detectors.main(["--root", str(root), "--draws", str(DRAWS), *arguments])


def _development(root: Path) -> dict:
    _run(root, "--half", "development")
    path = root / "reports/generated/detector_eval_development.json"
    return json.loads(path.read_text(encoding="utf-8"))


# --- Weighted precision and recall --------------------------------------------------------


def test_development_scores_match_hand_computation(repository, toy):
    report = _development(repository)
    groups = report["concepts"][CONCEPT]["groups"]
    everything = groups["all"]
    # Weights: R 1 (census), top_a 100/4 = 25, reply_a 200/4 = 50 (half_weight).
    # Hits: I01 (true, 1), I02 (false, 1), I05 (true, 25), I06 (true, 25), I09 (false, 50).
    assert everything["precision"]["estimate"] == pytest.approx(51 / 102, abs=1e-6)
    # Yardstick positives: I01 (hit, 1), I03 (missed, 1), I05 (hit, 25), I06 (hit, 25).
    assert everything["recall"]["estimate"] == pytest.approx(51 / 52, abs=1e-6)
    # F1 = 2 TP / (2 TP + FP + FN) with weighted totals TP 51, FP 51, FN 1.
    assert everything["f1"]["estimate"] == pytest.approx(102 / 154, abs=1e-6)
    # Posterior intervals (the Jeffreys prior can pull an extreme estimate such as recall
    # 51/52 just outside the interval in so small a sample).
    for metric in ("precision", "recall", "f1"):
        assert 0 < everything[metric]["lower"] < everything[metric]["upper"] < 1
    assert everything["precision"]["lower"] < 0.5 < everything["precision"]["upper"]
    assert everything["counts"] == {
        "true_positives": 3, "false_positives": 2, "false_negatives": 1, "true_negatives": 5,
        "unresolved_yardstick_left_out": 1,
    }
    assert (everything["yardstick_positives"], everything["positives_label"]) == (
        4, "not estimable")

    # English leaves out Spanish, 'und' and the item whose language is unresolved (I11).
    english = groups["english"]
    assert english["precision"]["estimate"] == pytest.approx(26 / 77, abs=1e-6)
    assert english["recall"]["estimate"] == pytest.approx(26 / 27, abs=1e-6)
    assert groups["spanish"]["counts"]["true_positives"] == 1
    assert groups["top_level"]["precision"]["estimate"] == pytest.approx(1.0)
    replies = groups["replies"]
    assert replies["precision"]["estimate"] == pytest.approx(0.0)
    assert replies["recall"]["estimate"] is None  # no yardstick positives among replies
    assert groups["excluding_wordless"]["counts"]["true_negatives"] == 4
    assert groups["excluding_duplicates_of_development"].startswith("not applicable")
    assert report["concepts"][CONCEPT]["yardstick_gate"]["label"] == (
        "yardstick not yet human-validated")


def test_held_out_scores_and_duplicates_of_development(repository, toy):
    items = evaluate_detectors._load_main_sample(repository / "annotation")
    supplement = evaluate_detectors._load_supplement_sample(repository / "annotation/supplement")
    records = json.loads((repository / "data/comments_merged.json").read_text(encoding="utf-8"))
    detectors, _ = evaluate_detectors._written_detectors()
    detections = evaluate_detectors._run_detectors(
        records, [i.cid for i in items + supplement], detectors, {})
    gates = {CONCEPT: {"outcome": "pending", "label": "x", "scored": True}}
    design = json.loads((repository / "annotation/strata.json").read_text(encoding="utf-8"))
    report = evaluate_detectors.evaluate(
        items, supplement, detections, design, "held_out", gates, 1, DRAWS)
    assert [s["stratum"] for s in report["meta"]["design"]] == ["top_a", "reply_a"]
    groups = report["concepts"][CONCEPT]["groups"]
    # Weights 25 (top_a) and 50 (reply_a). Hits I13, I14 (true), I17 (false); positives
    # I13, I14 (hit) and I18 (missed).
    assert groups["all"]["precision"]["estimate"] == pytest.approx(0.5)
    assert groups["all"]["recall"]["estimate"] == pytest.approx(0.5)
    # I14 repeats I06's text: left out, precision 25 / 75 and recall 25 / 75.
    deduplicated = groups["excluding_duplicates_of_development"]
    assert deduplicated["precision"]["estimate"] == pytest.approx(1 / 3, abs=1e-6)
    assert deduplicated["recall"]["estimate"] == pytest.approx(1 / 3, abs=1e-6)


# --- Unresolved yardsticks and the candidate-values rule ------------------------------------


def test_unresolved_only_when_the_raters_values_give_different_answers():
    a, b = _v1("x", False, "other_modes", "en")  # MODE2 JOKE against TALK
    values, _ = consensus(["x"], {"x": a}, {"x": b}, {})
    candidates = consensus_candidates(["x"], {"x": a}, {"x": b}, {})
    assert values["x"]["mode2"] is UNRESOLVED
    assert candidates["x"] == {"mode2": ("JOKE", "TALK")}
    item = {**values["x"], "is_reply": False, "candidates": candidates["x"]}
    assert YARDSTICKS["4_emotional_release"](item) is False  # neither value is EMO
    assert YARDSTICKS["3_recognition_resemblance"](item) is False
    # The old rule (any allowed value) would have left both unresolved.
    assert YARDSTICKS["4_emotional_release"]({**item, "candidates": {}}) is None

    a, b = _v1("y", False, "unresolved", "en")  # MODE2 EMO against none
    values, _ = consensus(["y"], {"y": a}, {"y": b}, {})
    candidates = consensus_candidates(["y"], {"y": a}, {"y": b}, {})
    item = {**values["y"], "is_reply": False, "candidates": candidates["y"]}
    assert YARDSTICKS["4_emotional_release"](item) is None
    assert YARDSTICKS["5_bodily_response"](item) is False

    # A third pass adds its value to the candidates; a missing pass B records none.
    c = dict(a, mode2="BODY")
    with_c = consensus_candidates(["y"], {"y": a}, {"y": b}, {"y": c})
    assert with_c["y"]["mode2"] == ("EMO", None, "BODY")
    assert consensus_candidates(["y"], {"y": a}, {}, {})["y"] == {}


def test_unresolved_items_are_left_out_and_counted(repository, toy):
    report = _development(repository)
    counts = report["concepts"][CONCEPT]["groups"]["all"]["counts"]
    # I08 (EMO against none) is left out; I07 (JOKE against TALK) is scored as a negative.
    assert counts["unresolved_yardstick_left_out"] == 1
    assert sum(counts.values()) == 12


# --- Tiers -------------------------------------------------------------------------


def _group(precision, precision_lower, recall, recall_lower, positives=40) -> dict:
    return {
        "precision": {"estimate": precision, "lower": precision_lower},
        "recall": {"estimate": recall, "lower": recall_lower},
        "yardstick_positives": positives,
    }


def test_each_tier_is_reachable_and_shows_its_conditions():
    language = _group(0.85, 0.7, 0.65, 0.5)
    tier_a = evaluate_detectors._tier(_group(0.85, 0.75, 0.7, 0.5), language, language)
    assert tier_a["tier"] == "A"
    assert all(condition["met"] for condition in tier_a["conditions"].values())

    tier_b = evaluate_detectors._tier(_group(0.9, 0.8, 0.3, 0.2), language, language)
    assert tier_b["tier"] == "B" and tier_b["recall_fails"]
    assert not tier_b["conditions"]["recall_at_least_0.60"]["met"]
    not_estimable = evaluate_detectors._tier(_group(0.9, 0.8, 0.7, 0.5, positives=6),
                                             language, language)
    assert not_estimable["tier"] == "B" and not_estimable["recall_not_estimable"]

    tier_c = evaluate_detectors._tier(_group(0.7, 0.6, 0.9, 0.8), language, language)
    assert tier_c["tier"] == "C" and not tier_c["precision_condition_holds"]
    # The point estimate alone is not the precision condition: the lower bound must hold too.
    low_bound = evaluate_detectors._tier(_group(0.85, 0.65, 0.9, 0.8), language, language)
    assert low_bound["tier"] == "C"

    # Precision holds and recall holds, but A is missed on parity or on positives: B.
    spanish = _group(0.65, 0.5, 0.65, 0.5)
    parity = evaluate_detectors._tier(_group(0.85, 0.75, 0.7, 0.5), language, spanish)
    assert parity["tier"] == "B" and not parity["recall_fails"]
    assert parity["conditions"]["english_spanish_precision_within_0.10"]["difference"] == 0.2
    few = evaluate_detectors._tier(_group(0.85, 0.75, 0.7, 0.5, positives=20), language, language)
    assert few["tier"] == "B" and not few["recall_not_estimable"]
    assert not few["conditions"]["at_least_30_positives"]["met"]
    # A language with no scored items fails parity rather than passing it.
    empty = _group(None, None, None, None)
    assert not evaluate_detectors._tier(_group(0.85, 0.75, 0.7, 0.5), language, empty)[
        "conditions"]["english_spanish_recall_within_0.10"]["met"]


# --- Yardstick gate ----------------------------------------------------------------


def _agreement(kappa, positives=None) -> dict:
    entry = {"cohen_kappa": {"estimate": kappa}}
    if positives is not None:
        entry["human_positives"] = positives
    return entry


def test_yardstick_gate_worst_field_decides():
    v1 = {"mode": _agreement(0.8), "stance": _agreement(0.5), "music": _agreement(0.3),
          "element_VOICE": _agreement(0.9, positives=4)}
    supplement = {"distinct": _agreement(0.7, positives=25)}
    emo = evaluate_detectors._gate("4_emotional_release", v1, supplement)
    assert emo["outcome"] == "not on the blind sheet" and emo["scored"]
    assert emo["fields"]["mode"]["outcome"] == "plain"
    assert emo["decided_by"] == "the worst of its fields"
    enthusiasm = evaluate_detectors._gate("1_enthusiasm_no_musical_item", v1, supplement)
    assert enthusiasm["outcome"] == "agreement too low" and not enthusiasm["scored"]
    assert evaluate_detectors._gate("11_ambivalence", v1, supplement)["outcome"] == "caveat"
    assert evaluate_detectors._gate("17_element_VOICE", v1, supplement)["outcome"] == "too rare"
    assert evaluate_detectors._gate("9_asserting_difference", v1, supplement)["outcome"] == "plain"


def test_yardstick_gate_pending_without_blind_labels_and_refuses_stale_results(repository):
    paths = evaluate_detectors._Paths(repository)
    gates = evaluate_detectors._yardstick_gates(paths, {CONCEPT: None})
    assert gates[CONCEPT]["label"] == "yardstick not yet human-validated"
    (repository / "annotation/human").mkdir()
    paths.blind_labels.write_text("item_id\nI01\n", encoding="utf-8")
    (repository / "reports").mkdir()
    paths.results.write_text(json.dumps({
        "meta": {"human_rows_read": None},
        "agreement": {"human_vs_consensus": {"available": False}},
    }), encoding="utf-8")
    with pytest.raises(SystemExit, match="rerun estimates.py"):
        evaluate_detectors._yardstick_gates(paths, {CONCEPT: None})


def test_gated_concept_status_and_what_may_be_reported():
    sealed = {"yardstick": "x", "yardstick_gate": {"label": "pending"}, "tier": {"tier": "A"}}
    v1 = {"stance": _agreement(0.5), "music": _agreement(0.8), "mode": _agreement(0.3),
          "element_VOICE": _agreement(0.9, positives=4)}
    supplement = {"distinct": _agreement(0.7, positives=25)}

    def gated(concept: str, tier: str = "A") -> dict:
        entry = {**sealed, "tier": {"tier": tier}}
        return evaluate_detectors._gated_concept(
            entry, evaluate_detectors._gate(concept, v1, supplement))

    passed = gated("9_asserting_difference")
    assert (passed["gate_status"], passed["effective_tier"], passed["reportable"]) == (
        "passed", "A", True)
    caveat = gated("11_ambivalence")
    assert caveat["gate_status"] == "passed with caveat" and caveat["reportable"]
    assert "between kappa 0.4 and 0.6" in caveat["reporting_status"]
    # A Tier A concept whose yardstick fails the gate is not scored and not reportable.
    failed = gated("4_emotional_release")
    assert (failed["gate_status"], failed["sealed_tier"], failed["effective_tier"]) == (
        "failed", "A", None)
    assert not failed["reportable"] and failed["reporting_status"].startswith("Not scored")
    # Not computable by the rule: the scores stand, labelled, and the tier is unchanged.
    rare = gated("17_element_VOICE")
    assert (rare["gate_status"], rare["effective_tier"], rare["reportable"]) == (
        "not computable", "A", True)
    assert rare["yardstick_gate"]["label"] == "yardstick not human-validated"
    assert not gated("9_asserting_difference", tier="B")["reportable"]


# --- The yardstick gate on the sealed scores, end to end -----------------------------------

# Sealed tiers of the synthetic sealed report: concept 16 is Tier A but its yardstick
# (form_talk) is scrambled on the author's sheet, so it fails the gate.
GATED_TIERS = {
    "1_enthusiasm_no_musical_item": "B",
    "4_emotional_release": "C",
    "9_asserting_difference": "A",
    "11_ambivalence": "C",
    "13_voicing_pseudo_individualization": "C",
    "16_harmony_or_form_talk": "A",
}


def _scramble_form_talk(sheet_path: Path) -> None:
    """The author disagrees with the raters on form_talk: each value moved to the next one."""
    sheet = pd.read_csv(sheet_path, dtype=str, keep_default_na=False)
    rotate = {"section": "structure", "structure": "harmony", "harmony": "none",
              "none": "section"}
    sheet["form_talk"] = sheet.form_talk.map(rotate)
    sheet.to_csv(sheet_path, index=False, lineterminator="\n")


def _write_sealed_report(reports: Path) -> None:
    concepts = {
        concept: {"yardstick": evaluate_detectors.yardstick.DEFINITIONS[concept],
                  "yardstick_gate": {"outcome": "pending",
                                     "label": evaluate_detectors.NOT_YET_VALIDATED,
                                     "scored": True},
                  "groups": {}, "tier": {"tier": tier}}
        for concept, tier in GATED_TIERS.items()
    }
    output = reports / "detector_eval.json"
    output.write_text(json.dumps({"meta": {"half": "held_out"}, "concepts": concepts}, indent=2),
                      encoding="utf-8")
    record = {"tag": evaluate_detectors.SEAL_TAG, "commit": "0" * 40,
              "output": "reports/detector_eval.json",
              "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest()}
    (reports / "detector_eval_record.json").write_text(json.dumps(record), encoding="utf-8")


@pytest.fixture(scope="module")
def gated_template(tmp_path_factory) -> Path:
    """A repository with rater passes, a filled blind sheet, results.json from estimates.py and
    a sealed held-out report, built once (estimates.py takes a few seconds)."""
    import blind_set
    import estimates
    from nlp_pipeline.tests.test_estimates import _fill_human_files, _write_design
    from nlp_pipeline.tests.test_estimates import _write_passes as _write_estimates_passes
    from nlp_pipeline.tests.test_supplement_codes import (
        _fill_human_supplement,
        _write_supplement_passes,
    )

    root = tmp_path_factory.mktemp("gated") / "repo"
    annotation = root / "annotation"
    frame = _write_design(annotation)
    truth = _write_estimates_passes(annotation, frame)
    supplement_truth = _write_supplement_passes(annotation, frame)
    blind_set.main(["--annotation-dir", str(annotation), "--languages", "en", "--seed", "7"])
    blind_set.main(["--annotation-dir", str(annotation), "--music-audit"])
    _fill_human_files(annotation, truth, {})
    _fill_human_supplement(annotation, supplement_truth)
    _scramble_form_talk(annotation / "human/blind_labels.csv")
    (root / "reports").mkdir()
    estimates.main(["--annotation-dir", str(annotation),
                    "--output", str(root / "reports/results.json"), "--bootstrap", "50",
                    "--standardization", str(root / "none.json")])
    _write_sealed_report(root / "reports")
    return root


@pytest.fixture
def gated_repository(gated_template, tmp_path) -> Path:
    root = tmp_path / "repo"
    shutil.copytree(gated_template, root)
    return root


def _apply_gate(root: Path) -> dict:
    evaluate_detectors.main(["--root", str(root), "--apply-yardstick-gate"])
    path = root / "reports/detector_yardstick_gate.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _sealed_bytes(root: Path) -> tuple[bytes, bytes]:
    reports = root / "reports"
    return ((reports / "detector_eval.json").read_bytes(),
            (reports / "detector_eval_record.json").read_bytes())


def test_gate_applied_to_sealed_scores_passes_fails_and_not_computable(gated_repository):
    sealed_before = _sealed_bytes(gated_repository)
    report = _apply_gate(gated_repository)
    assert _sealed_bytes(gated_repository) == sealed_before

    concepts = report["concepts"]
    assert list(concepts) == list(GATED_TIERS)
    difference = concepts["9_asserting_difference"]
    assert (difference["gate_status"], difference["sealed_tier"], difference["reportable"]) == (
        "passed", "A", True)
    distinct = difference["yardstick_gate"]["fields"]["distinct"]
    assert distinct["kappa"] == pytest.approx(1.0)
    assert distinct["items_compared"] == 110 and distinct["human_positives"] >= 10
    assert difference["sealed_yardstick_gate"] == evaluate_detectors.NOT_YET_VALIDATED

    form_talk = concepts["16_harmony_or_form_talk"]
    assert form_talk["gate_status"] == "failed"
    assert form_talk["yardstick_gate"]["fields"]["form_talk"]["kappa"] < 0.4
    assert (form_talk["sealed_tier"], form_talk["effective_tier"]) == ("A", None)
    assert form_talk["reportable"] is False

    assert concepts["11_ambivalence"]["gate_status"] == "passed"
    rare = concepts["13_voicing_pseudo_individualization"]
    assert rare["gate_status"] == "not computable"
    assert rare["yardstick_gate"]["outcome"] == "too rare"
    assert concepts["4_emotional_release"]["yardstick_gate"]["outcome"] == "not on the blind sheet"

    summary = report["meta"]["summary"]
    assert summary["reportable"] == ["9_asserting_difference"]
    assert summary["by_gate_status"]["failed"] == ["16_harmony_or_form_talk"]
    assert summary["not_computable_by_the_rule"] == {
        "4_emotional_release": "yardstick not human-validated (MODE2 is not on the blind sheet)",
        "13_voicing_pseudo_individualization": "yardstick not human-validated",
    }
    reports = gated_repository / "reports"
    assert report["meta"]["inputs_sha256"] == {
        "reports/detector_eval.json": hashlib.sha256(
            (reports / "detector_eval.json").read_bytes()).hexdigest(),
        "reports/results.json": hashlib.sha256((reports / "results.json").read_bytes()).hexdigest(),
        "annotation/human/blind_labels.csv": hashlib.sha256(
            (gated_repository / "annotation/human/blind_labels.csv").read_bytes()).hexdigest(),
    }


def test_gate_reruns_are_byte_identical(gated_repository):
    output = gated_repository / "reports/detector_yardstick_gate.json"
    _apply_gate(gated_repository)
    first = output.read_bytes()
    _apply_gate(gated_repository)
    assert output.read_bytes() == first


def test_gate_refuses_sealed_scores_that_do_not_match_their_record(gated_repository):
    sealed = gated_repository / "reports/detector_eval.json"
    sealed.write_text(sealed.read_text(encoding="utf-8").replace('"C"', '"A"'), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"refused: .*detector_eval\.json has sha256"):
        _apply_gate(gated_repository)
    assert not (gated_repository / "reports/detector_yardstick_gate.json").exists()


def test_gate_refuses_results_that_do_not_reflect_the_sheet(gated_repository):
    sheet_path = gated_repository / "annotation/human/blind_labels.csv"
    original = sheet_path.read_text(encoding="utf-8")
    key = pd.read_csv(gated_repository / "annotation/human/blind_key.csv", dtype=str)
    probability = set(key[key.group == "probability"].item_id)

    # One cell changed after estimates.py ran: same number of rows, different agreement.
    sheet = pd.read_csv(sheet_path, dtype=str, keep_default_na=False)
    row = sheet.index[sheet.item_id.isin(probability) & (sheet.stance == "pos")][0]
    sheet.loc[row, "stance"] = "none"
    sheet.to_csv(sheet_path, index=False, lineterminator="\n")
    with pytest.raises(SystemExit, match=r"agreement on stance differs\). Rerun `python estimates"):
        _apply_gate(gated_repository)

    # A row removed: the existing row-count check.
    sheet_path.write_text("".join(original.splitlines(keepends=True)[:-1]), encoding="utf-8")
    with pytest.raises(SystemExit, match="rerun estimates.py"):
        _apply_gate(gated_repository)
    assert not (gated_repository / "reports/detector_yardstick_gate.json").exists()


def test_gate_stays_pending_without_the_blind_sheet(gated_repository, capsys):
    (gated_repository / "annotation/human/blind_labels.csv").unlink()
    evaluate_detectors.main(["--root", str(gated_repository), "--apply-yardstick-gate"])
    assert "stays pending" in capsys.readouterr().out
    assert not (gated_repository / "reports/detector_yardstick_gate.json").exists()


def test_yardstick_fields_match_what_each_yardstick_reads():
    class Recording(dict):
        def __init__(self, base):
            super().__init__(base)
            self.read = set()

        def __getitem__(self, name):
            self.read.add(name)
            return super().__getitem__(name)

    from nlp_pipeline.tests.test_supplement_codes import _codes
    from yardstick import PREDICATES

    for concept, predicate in PREDICATES.items():
        read = set()
        # Read every branch: a reply and a top-level comment, with every OR part false.
        for is_reply in (False, True):
            item = Recording(_codes(is_reply, relation="DISMISS", parent_stance="NEG",
                                    stance="NEG", form="COPY", mode="SOCIAL"))
            predicate(item)
            read |= item.read - {"is_reply"}
        assert read <= set(evaluate_detectors.YARDSTICK_FIELDS[concept]), concept


# --- The seal ----------------------------------------------------------------------


def _git(root: Path, *arguments: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=test", "-c", "user.email=test@example.com",
         "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *arguments],
        check=True, capture_output=True,
    )


def test_held_out_scoring_is_sealed(repository, toy):
    _git(repository, "init", "-q")
    _git(repository, "add", "-A")
    _git(repository, "commit", "-qm", "synthetic")
    with pytest.raises(SystemExit, match="--unseal was not given"):
        _run(repository, "--half", "held_out")
    with pytest.raises(SystemExit, match="does not carry the tag detectors-v1"):
        _run(repository, "--half", "held_out", "--unseal")
    _git(repository, "tag", evaluate_detectors.SEAL_TAG)
    stray = repository / "stray.txt"
    stray.write_text("uncommitted", encoding="utf-8")
    with pytest.raises(SystemExit, match="working tree is not clean"):
        _run(repository, "--half", "held_out", "--unseal")
    stray.unlink()

    _run(repository, "--half", "held_out", "--unseal")
    output = repository / "reports/detector_eval.json"
    record = json.loads((repository / "reports/detector_eval_record.json").read_text())
    head = subprocess.run(["git", "-C", str(repository), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    assert record["commit"] == head and record["tag"] == "detectors-v1"
    assert record["output_sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["meta"]["half"] == "held_out"
    assert report["concepts"][CONCEPT]["groups"]["all"]["precision"]["estimate"] == 0.5
    # Never an error list for held-out items, and no development output either.
    assert not (repository / "reports/generated").exists()
    # Run once: the outputs now make the tree dirty, and the output exists.
    with pytest.raises(SystemExit, match="Held-out scoring refused"):
        _run(repository, "--half", "held_out", "--unseal")


# --- Portuguese and Korean ------------------------------------------------------------


def test_supplement_scored_only_on_matching_language(repository, toy):
    supplement = _development(repository)["supplement"]
    assert supplement["method"].startswith("Unweighted")
    portuguese = supplement["frames"]["pt"]
    assert (portuguese["items_in_frame"], portuguese["items_scored"]) == (3, 2)
    assert portuguese["dropped_language_mismatch"] == 1
    scores = portuguese["concepts"][CONCEPT]
    # S1 hit and positive, S3 missed; S2 (coded Spanish) would have been a false positive.
    assert scores["counts"]["false_positives"] == 0
    assert scores["precision"]["estimate"] == 1.0
    assert scores["recall"]["estimate"] == 0.5
    exact = binomtest(1, 2).proportion_ci(method="exact")
    assert scores["recall"]["lower"] == pytest.approx(exact.low, abs=1e-6)
    assert scores["recall"]["upper"] == pytest.approx(exact.high, abs=1e-6)
    korean = supplement["frames"]["ko"]
    assert (korean["items_scored"], korean["dropped_language_mismatch"]) == (1, 0)
    assert korean["concepts"][CONCEPT]["counts"]["true_negatives"] == 1


# --- Error lists ---------------------------------------------------------------------


def test_error_lists_for_development_items(repository, toy):
    _development(repository)
    path = repository / "reports/generated/detector_errors_development" / f"{CONCEPT}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    errors = {(row["item_id"], row["error"]) for row in rows}
    assert errors == {("I02", "false_positive"), ("I09", "false_positive"),
                      ("I03", "false_negative"), ("S3", "false_negative")}
    reply = next(row for row in rows if row["item_id"] == "I09")
    assert reply["parent_text"] == "parent of I09" and reply["cid"] == "PI09.r"
    assert reply["yardstick_codes"] == {"mode": "REACT", "mode2": None}
    assert {row["sample"] for row in rows} == {"main", "supplement_pt"}
    held_out = {item_id for item_id, _, _, half, *_ in MAIN if half == "held_out"}
    assert not held_out & {row["item_id"] for row in rows}


# --- Detector output equals the runner's -----------------------------------------------


def test_detections_equal_the_runners_output(repository, tmp_path):
    records = json.loads((repository / "data/comments_merged.json").read_text(encoding="utf-8"))
    run_detectors.main(["--dataset", str(repository / "data/comments_merged.json"),
                        "--output", str(tmp_path / "run")])
    runner = pd.read_csv(tmp_path / "run/comment_concepts.csv", dtype={"cid": str})
    runner_hits = dict(zip(runner.cid, runner["4_emotional_release"].astype(bool)))
    detectors, _ = evaluate_detectors._written_detectors()
    cids = [record["cid"] for record in records]
    detections = evaluate_detectors._run_detectors(
        records, cids, detectors, evaluate_detectors.load_cues())
    assert {cid: d.hits[CONCEPT] for cid, d in detections.items()} == runner_hits
    assert sum(runner_hits.values()) == 2  # "I cried" in I03 and I18


# --- The pattern writers' workspace -----------------------------------------------------


def _held_out_leaks(workspace: Path, held_out: set[str]) -> list[str]:
    """Held-out item_ids or cids found in any workspace file but the unlabelled corpus."""
    leaks = []
    for path in sorted(workspace.rglob("*")):
        if path.is_file() and path.name != "corpus.jsonl":
            tokens = set(re.findall(r"[\w.\-]+", path.read_text(encoding="utf-8")))
            leaks += [f"{path.name}: {token}" for token in sorted(tokens & held_out)]
    return leaks


def _synthetic_held_out() -> set[str]:
    main = {(i, _cid(i, level)) for i, _, level, half, *_ in MAIN if half == "held_out"}
    supplement = {(i, f"C{i}") for i, _, half, *_ in SUPPLEMENT if half == "held_out"}
    return {value for pair in main | supplement for value in pair}


def test_workspace_holds_development_items_only(repository, tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    records = json.loads((repository / "data/comments_merged.json").read_text(encoding="utf-8"))
    counts = make_detector_workspace.add_development_items(workspace, records, root=repository)
    assert counts == (12, 4)
    rows = [json.loads(line) for line in
            (workspace / "development_items.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [row["item_id"] for row in rows] == [f"I{n:02d}" for n in range(1, 13)]
    unresolved = next(row for row in rows if row["item_id"] == "I08")
    assert unresolved["codes"]["mode2"] == {"unresolved_between": ["EMO", None]}
    assert unresolved["yardsticks"][CONCEPT] == "unresolved"
    assert next(row for row in rows if row["item_id"] == "I07")["yardsticks"][CONCEPT] is False
    assert next(row for row in rows if row["item_id"] == "I11")["language"] == {
        "unresolved_between": ["en", "es"]}
    supplement = [json.loads(line) for line in (workspace / "supplement_development_items.jsonl")
                  .read_text(encoding="utf-8").splitlines()]
    assert [row["item_id"] for row in supplement] == ["S1", "S2", "S3", "S4"]
    assert supplement[0]["language_frame"] == "pt"

    held_out = _synthetic_held_out()
    assert _held_out_leaks(workspace, held_out) == []
    # The check does find a planted leak (a held-out cid next to codes).
    (workspace / "notes.jsonl").write_text('{"cid": "CI13", "mode": "EMO"}\n', encoding="utf-8")
    assert _held_out_leaks(workspace, held_out) == ["notes.jsonl: CI13"]


def test_built_workspace_has_no_held_out_items():
    workspace = ROOT / "detector_workspace"
    if not (workspace / "development_items.jsonl").exists():
        pytest.skip("detector_workspace/ not built (python make_detector_workspace.py)")
    annotation = ROOT / "annotation"
    split = pd.read_csv(annotation / "split.csv", dtype=str)
    frame = pd.read_csv(annotation / "sample_frame.csv", dtype=str)
    supplement = pd.read_csv(annotation / "supplement/supplement_frame.csv", dtype=str)
    held_out_ids = set(split[split.half == "held_out"].item_id)
    held_out = (
        held_out_ids
        | set(frame[frame.item_id.isin(held_out_ids)].cid)
        | set(supplement[supplement.half == "held_out"].item_id)
        | set(supplement[supplement.half == "held_out"].cid)
    )
    assert held_out
    assert _held_out_leaks(workspace, held_out) == []
