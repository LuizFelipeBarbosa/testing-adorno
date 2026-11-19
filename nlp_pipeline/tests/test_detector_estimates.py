"""Tests for detector_estimates.py: the difference estimator, Tier A tables and census scoring.

The estimator is checked on its own (exact unbiasedness by enumerating every
stratified sample, the census stratum, the unresolved envelope, the bootstrap
variance); the whole script runs on a small synthetic repository with toy
detectors.
"""

import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.stats import beta

import detector_estimates
import evaluate_detectors
import run_detectors
from nlp_pipeline.tests.test_evaluate_detectors import _write_jsonl, _write_passes

SEED = 11


def _estimate(census_truths, hits_outside, held_out, population, replicates=50):
    return detector_estimates.difference_estimate(
        census_truths, hits_outside, held_out, population, "test", SEED, replicates)


# --- The difference estimator ------------------------------------------------------------

# A population outside the census stratum: per stratum, each comment's yardstick value.
POPULATION_TRUTHS = {
    "a": [True, False, False, True, False],
    "b": [False, False, True, False],
}
SAMPLE_SIZES = {"a": 2, "b": 3}
CENSUS_TRUTHS = [True, False, True]
DETECTORS = {
    "fires on everything": lambda stratum, k, truth: True,
    "never fires": lambda stratum, k, truth: False,
    "inverted": lambda stratum, k, truth: not truth,
    "arbitrary": lambda stratum, k, truth: (k + len(stratum)) % 3 == 0,
}


@pytest.mark.parametrize("name", DETECTORS)
def test_difference_estimate_is_exactly_unbiased_whatever_the_detector(name):
    detector = DETECTORS[name]
    hits = {stratum: [detector(stratum, k, truth) for k, truth in enumerate(truths)]
            for stratum, truths in POPULATION_TRUTHS.items()}
    hits_outside = sum(sum(values) for values in hits.values())
    population = {stratum: len(truths) for stratum, truths in POPULATION_TRUTHS.items()}
    true_total = sum(CENSUS_TRUTHS) + sum(sum(truths) for truths in POPULATION_TRUTHS.values())

    # Every stratified simple random sample is equally likely: average over all of them.
    per_stratum = [
        list(itertools.combinations(range(population[stratum]), SAMPLE_SIZES[stratum]))
        for stratum in POPULATION_TRUTHS
    ]
    totals = []
    for chosen in itertools.product(*per_stratum):
        held_out = [
            (stratum, POPULATION_TRUTHS[stratum][k], hits[stratum][k])
            for stratum, positions in zip(POPULATION_TRUTHS, chosen) for k in positions
        ]
        result = _estimate(CENSUS_TRUTHS, hits_outside, held_out, population, replicates=2)
        totals.append(result["unresolved_as_false"]["total"])
    assert len(totals) == 10 * 4
    assert np.mean(totals) == pytest.approx(true_total, abs=1e-5)
    if name != "never fires":  # a detector that differs from the yardstick varies by sample
        assert np.std(totals) > 0


def test_census_stratum_values_enter_directly_and_held_out_corrects_the_hits():
    held_out = [("a", True, True), ("a", False, True), ("b", True, False), ("b", False, False)]
    population = {"a": 10, "b": 20}
    result = _estimate([True, False], 30, held_out, population)
    scenario = result["unresolved_as_false"]
    # 1 census positive + 30 hits + 10 * mean(0, -1) + 20 * mean(1, 0) = 1 + 30 - 5 + 10.
    assert scenario["total"] == pytest.approx(36)
    assert scenario["census_stratum_positives"] == 1
    assert scenario["detector_hits_outside_census_stratum"] == 30
    assert scenario["held_out_correction"] == pytest.approx(5)
    # One more census positive adds exactly one, with no sampling error attached.
    more = _estimate([True, True], 30, held_out, population)["unresolved_as_false"]
    assert more["total"] == pytest.approx(37)
    assert more["upper"] - more["lower"] == pytest.approx(scenario["upper"] - scenario["lower"])


def test_unresolved_values_are_carried_as_an_envelope():
    held_out = [("a", None, False), ("a", True, True), ("b", False, False), ("b", True, False)]
    population = {"a": 10, "b": 20}
    result = _estimate([None, True], 7, held_out, population, replicates=2_000)
    low, high = result["unresolved_as_false"], result["unresolved_as_true"]
    # The unresolved census item moves the total by 1, the held-out one by its weight 10 / 2.
    assert high["total"] - low["total"] == pytest.approx(1 + 5)
    assert result["interval"] == {"lower": low["lower"], "upper": high["upper"]}
    assert low["lower"] <= low["total"] <= low["upper"]
    assert high["lower"] <= high["total"] <= high["upper"]
    assert result["unresolved_items"] == {"census_stratum": 1, "held_out": 1}


def test_bootstrap_variance_is_the_unbiased_variance_estimate():
    # 40 strata of 4 items, gaps (yardstick - detector) 1, 0, -1, 0: s^2 = 2/3 in each. The
    # sum over strata is close to normal, so half the interval over 1.96 is its standard
    # error. The unbiased variance is sum N^2 s^2 / n; plain n-draw resampling would give
    # (n - 1) / n of it, a standard error 13% smaller.
    pattern = [(True, False), (False, False), (False, True), (True, True)]
    held_out = [(f"s{h:02d}", truth, hit) for h in range(40) for truth, hit in pattern]
    population = {f"s{h:02d}": 100 for h in range(40)}
    result = detector_estimates.difference_estimate(
        [], 0, held_out, population, "variance", SEED, 40_000)
    standard_error = np.sqrt(40 * 100**2 * (2 / 3) / 4)
    scenario = result["unresolved_as_false"]
    half_width = (scenario["upper"] - scenario["lower"]) / 2
    assert half_width / 1.96 == pytest.approx(standard_error, rel=0.05)


def test_an_interval_without_held_out_disagreements_is_flagged_degenerate():
    agreeing = [("a", True, True), ("a", False, False), ("b", False, False), ("b", True, True)]
    result = _estimate([], 12, agreeing, {"a": 10, "b": 20})
    assert result["interval"] == {"lower": 12, "upper": 12}
    assert result["interval_reliability"].startswith(detector_estimates.DEGENERATE)
    assert detector_estimates._width_ratio(result, {"lower": 5, "upper": 25}) is None

    one_miss = agreeing[:3] + [("b", True, False)]
    result = _estimate([], 12, one_miss, {"a": 10, "b": 20})
    assert result["unresolved_as_false"]["held_out_disagreements"] == 1
    assert result["interval_reliability"].startswith("unreliable")
    width = result["interval"]["upper"] - result["interval"]["lower"]
    assert detector_estimates._width_ratio(result, {"lower": 5, "upper": 25}) == (
        pytest.approx(width / 20, abs=1e-6))


def test_every_held_out_stratum_must_be_in_the_population():
    with pytest.raises(ValueError):
        _estimate([], 0, [("a", True, True), ("a", False, False)], {"a": 5, "b": 5})
    with pytest.raises(ValueError):
        _estimate([], 0, [("a", True, True)], {"a": 5})


# --- Census scoring --------------------------------------------------------------------


def _parent(cid, development, a, b=None):
    def label(code):
        stance, form = code
        return {"item_id": cid, "unsure": False, "object": "M", "stance": stance, "form": form}

    return detector_estimates._CensusParent(cid, development, label(a),
                                            None if b is None else label(b))


COPY, INDUSTRY, POSITIVE = ("NEG", "COPY"), ("MIXED", "INDUSTRY"), ("POS", None)


def test_census_scores_match_hand_computation():
    parents = [
        _parent("p1", False, COPY, COPY),           # hit, positive in both passes
        _parent("p2", False, COPY, ("NEG", "BARE")),  # hit, passes disagree: set aside
        _parent("p3", True, COPY, COPY),            # missed, development half
        _parent("p4", False, POSITIVE),             # hit, negative (pass A only)
        _parent("p5", False, POSITIVE, COPY),       # missed, B alone positive: set aside
        _parent("p6", True, INDUSTRY, INDUSTRY),    # hit, negative for COPY, development
        _parent("p7", False, POSITIVE),             # no hit, negative
    ]
    hits = {"p1": True, "p2": True, "p3": False, "p4": True, "p5": False, "p6": True,
            "p7": False}
    test = detector_estimates.CENSUS_MAPPINGS["12_voicing_standardization"].test
    scores = detector_estimates.census_scores(parents, hits, test)

    pass_a = scores["pass_a"]["all_parents"]
    assert pass_a["counts"] == {"true_positives": 2, "false_positives": 2,
                                "false_negatives": 1, "true_negatives": 2,
                                "set_aside_passes_disagree": 0}
    assert pass_a["precision"]["estimate"] == pytest.approx(0.5)
    assert pass_a["recall"]["estimate"] == pytest.approx(2 / 3, abs=1e-6)
    assert pass_a["precision"]["lower"] == pytest.approx(beta.ppf(0.025, 2, 3), abs=1e-6)
    assert pass_a["precision"]["upper"] == pytest.approx(beta.ppf(0.975, 3, 2), abs=1e-6)

    both = scores["both_passes"]["all_parents"]
    assert both["counts"] == {"true_positives": 1, "false_positives": 2,
                              "false_negatives": 1, "true_negatives": 1,
                              "set_aside_passes_disagree": 2}
    assert both["precision"]["estimate"] == pytest.approx(1 / 3, abs=1e-6)
    assert both["recall"]["estimate"] == pytest.approx(0.5)

    held = scores["both_passes"]["excluding_development_half"]
    assert held["counts"] == {"true_positives": 1, "false_positives": 1,
                              "false_negatives": 0, "true_negatives": 1,
                              "set_aside_passes_disagree": 2}
    assert held["recall"]["estimate"] == pytest.approx(1.0)
    assert held["recall"]["lower"] == pytest.approx(0.025, abs=1e-6)  # one success of one
    assert scores["pass_a"]["excluding_development_half"]["counts"]["false_negatives"] == 0


# --- The whole script on a synthetic repository ------------------------------------------

TIER_A, TIER_C = "4_emotional_release", "12_voicing_standardization"
REPLICATES = 500

# cid, song, text. Threads T1 to T5 are on Alpha, T6 and T7 (no replies) on Beta.
CORPUS = [
    ("T1", "Alpha", "plain one"),
    ("T2", "Alpha", "hit two"),
    ("T3", "Alpha", "copy three"),
    ("T4", "Alpha", "hit four the and is"),
    ("T5", "Alpha", "hit five el los es una"),
    ("T6", "Beta", "hit six"),
    ("T7", "Beta", "plain seven"),
    ("T1.r1", "Alpha", "hit the r one"),
    ("T1.r2", "Alpha", "plain reply"),
    ("T2.r1", "Alpha", "plain reply"),
    ("T2.r2", "Alpha", "plain reply"),
    ("T3.r1", "Alpha", "plain sad"),
    ("T3.r2", "Alpha", "copy copy"),
    ("T4.r1", "Alpha", "hit reply"),
    ("T4.r2", "Alpha", "plain reply"),
    ("T5.r1", "Alpha", "plain reply"),
]
# item_id, cid, stratum, half, yardstick of concept 4 (all concept 12 yardsticks are false).
SAMPLE = [
    ("I1", "T1", "R", "development", True),
    ("I2", "T1.r1", "R", "development", False),
    ("I3", "T2", "top_a", "development", True),
    ("I4", "T3", "top_a", "development", False),
    ("I5", "T4", "top_a", "held_out", True),
    ("I6", "T5", "top_a", "held_out", False),
    ("I7", "T2.r1", "reply_a", "development", False),
    ("I8", "T2.r2", "reply_a", "development", False),
    ("I9", "T3.r1", "reply_a", "held_out", True),
    ("I10", "T3.r2", "reply_a", "held_out", False),
]
STRATA = {"R": (2, 2), "top_a": (6, 4), "reply_a": (8, 4)}  # N_h, n_h
# Census parents (top-level comments with replies): pass A and pass B codes.
CENSUS = {"T1": (POSITIVE, None), "T2": (POSITIVE, None), "T3": (COPY, COPY),
          "T4": (POSITIVE, POSITIVE), "T5": (POSITIVE, None)}


def _toy(word):
    def detector(comment, hits, parent=None, parent_hits=()):
        return word in comment.folded.split()

    return detector


@pytest.fixture
def toy_detectors(monkeypatch):
    monkeypatch.setattr(run_detectors, "_written_concepts", lambda: (
        {TIER_A: _toy("hit"), TIER_C: _toy("copy")},
        {"2_repeated_formulas": "concept 2: detector not written yet"},
    ))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _build_repository(root: Path) -> None:
    annotation, census = root / "annotation", root / "annotation" / "census"
    census.mkdir(parents=True)
    songs = {cid: song for cid, song, _ in CORPUS}
    records = [{"cid": cid, "text": text, "author": f"@{cid}", "reply": "." in cid,
                "song_title": song, "artists": "Ann" if song == "Alpha" else "Bob"}
               for cid, song, text in CORPUS]
    (root / "data").mkdir()
    (root / "data/comments_merged.json").write_text(json.dumps(records), encoding="utf-8")

    halves = pd.Series([(stratum, half) for _, _, stratum, half, _ in SAMPLE]).value_counts()
    frame, split = [], []
    for item_id, cid, stratum, half, _ in SAMPLE:
        frame.append({"item_id": item_id, "cid": cid, "stratum": stratum,
                      "level": "reply" if "." in cid else "top", "band": "x",
                      "script_group": "latin", "song_title": songs[cid],
                      "weight": STRATA[stratum][0] / STRATA[stratum][1], "regex_labels": ""})
        split.append({"item_id": item_id, "stratum": stratum, "script_group": "latin",
                      "half": half, "half_weight": STRATA[stratum][0] / halves[(stratum, half)]})
    pd.DataFrame(frame).to_csv(annotation / "sample_frame.csv", index=False)
    pd.DataFrame(split).to_csv(annotation / "split.csv", index=False)
    strata = [{"stratum": s, "N_h": N, "n_h": n, "census": s == "R"}
              for s, (N, n) in STRATA.items()]
    (annotation / "strata.json").write_text(json.dumps({"strata": strata}), encoding="utf-8")
    _write_passes(annotation, [(item_id, "." in cid, truth, "en")
                               for item_id, cid, _, _, truth in SAMPLE])

    parents = [{"item_id": f"C{k}", "cid": cid, "song_title": songs[cid],
                "stored_replies": sum(c.startswith(cid + ".") for c in songs),
                "in_main_sample": any(cid == s[1] for s in SAMPLE)}
               for k, cid in enumerate(CENSUS, start=1)]
    pd.DataFrame(parents).to_csv(census / "parents_frame.csv", index=False)
    second = [p for p in parents if CENSUS[p["cid"]][1] is not None]
    pd.DataFrame({"item_id": [p["item_id"] for p in second],
                  "selection": "x"}).to_csv(census / "parents_b_frame.csv", index=False)
    for name, rows, which in (("parents_a", parents, 0), ("parents_b", second, 1)):
        _write_jsonl(census / "labels" / name / "batch_01.jsonl", [
            {"item_id": p["item_id"], "unsure": False, "object": "M",
             "stance": CENSUS[p["cid"]][which][0], "form": CENSUS[p["cid"]][which][1]}
            for p in rows
        ])

    reports = root / "reports"
    reports.mkdir()
    score = {"estimate": 0.5, "lower": 0.2, "upper": 0.8, "numerator": 1, "denominator": 2}

    def evaluated(tier, counts):
        group = {"counts": counts, "precision": score, "recall": score,
                 "yardstick_positives": 2, "positives_label": "not estimable"}
        return {"yardstick_gate": {"label": "pending"}, "tier": {"tier": tier},
                "groups": {name: group for name in detector_estimates.SCORE_GROUPS}}

    counts = {"true_positives": 1, "false_positives": 1, "false_negatives": 1,
              "true_negatives": 1, "unresolved_yardstick_left_out": 0}
    evaluation = {
        "meta": {"detector_files_sha256": detector_estimates._detector_file_hashes(),
                 "dataset_sha256": _sha256(root / "data/comments_merged.json")},
        "concepts": {TIER_A: evaluated("A", counts), TIER_C: evaluated("C", counts)},
    }
    (reports / "detector_eval.json").write_text(json.dumps(evaluation), encoding="utf-8")
    (reports / "detector_eval_record.json").write_text(json.dumps(
        {"commit": "x", "output_sha256": _sha256(reports / "detector_eval.json")}))
    share = {"interval": {"lower": 0.1, "upper": 0.5}, "unresolved_as_false": {"ht_estimate": 0.3},
             "unresolved_as_true": {"ht_estimate": 0.3}, "uncertain_items": 0}
    direct = {name: share for name in
              ("all_rows", "top_level_non_trivial", "replies_non_trivial")}
    results = {"supplement": {"concept_yardsticks": {"concepts": {TIER_A: direct,
                                                                  TIER_C: direct}}}}
    (reports / "results.json").write_text(json.dumps(results), encoding="utf-8")


@pytest.fixture
def repository(tmp_path, toy_detectors) -> Path:
    root = tmp_path / "repo"
    _build_repository(root)
    return root


def _run(root: Path) -> dict:
    detector_estimates.main(["--root", str(root), "--replicates", str(REPLICATES),
                             "--jobs", "1", "--seed", str(SEED)])
    return json.loads((root / "reports/detector_results.json").read_text(encoding="utf-8"))


def test_whole_script_on_a_synthetic_repository(repository):
    report = _run(repository)
    meta = report["meta"]
    assert (meta["corpus_rows"], meta["census_stratum_R_items"], meta["held_out_items"]) == (
        16, 2, 4)
    assert meta["held_out_weight_sum"] == 14  # the 6 + 8 comments outside R
    assert meta["code"]["detector_files_match_held_out_scoring"] is True
    assert meta["detector_eval"]["matches_sealed_record"] is True
    assert meta["dataset"]["matches_held_out_scoring"] is True

    concepts = report["concepts"]
    assert list(concepts) == ["2_repeated_formulas", TIER_A, TIER_C]
    assert concepts["2_repeated_formulas"]["detector"] == "not written"

    tier_a = concepts[TIER_A]
    assert tier_a["reportable"] is True and concepts[TIER_C]["reportable"] is False
    assert tier_a["raw_hits"]["all"] == {"comments": 16, "hits": 6, "share": 0.375}
    assert tier_a["held_out_counts_reproduced"]["matches_detector_eval"] is True
    # 1 positive in R + 5 hits outside R (T1.r1's hit is in R and does not count)
    # + 6 * mean(1 - 1, 0 - 1) + 8 * mean(1 - 0, 0 - 0) = 1 + 5 - 3 + 4.
    difference = tier_a["difference_estimate"]
    assert difference["unresolved_as_false"]["total"] == pytest.approx(7)
    assert difference["unresolved_as_false"]["detector_hits_outside_census_stratum"] == 5
    assert "not a count of detector hits" in difference["reading"]
    direct_total = tier_a["direct_estimate"]["as_corpus_total"]
    assert direct_total["interval"] == {"lower": 1.6, "upper": 8.0}
    width = difference["interval"]["upper"] - difference["interval"]["lower"]
    assert tier_a["interval_width_ratio"] == pytest.approx(width / 6.4, abs=1e-6)
    # Concept 12: 2 hits outside R (T3, T3.r2) + 8 * mean(0 - 1, 0 - 0) = -2, untruncated.
    assert concepts[TIER_C]["difference_estimate"]["unresolved_as_false"]["total"] == (
        pytest.approx(-2))
    assert difference["unresolved_as_false"]["held_out_disagreements"] == 2  # T5, T3.r1
    assert difference["interval_reliability"].startswith("unreliable")

    # Per-song and per-language tables for Tier A only.
    assert "tier_a_breakdowns" not in concepts[TIER_C]
    breakdowns = tier_a["tier_a_breakdowns"]
    assert breakdowns["caveat"] == detector_estimates.CONFOUNDING_CAVEAT
    assert breakdowns["by_song"]["Beta"]["top_level"] == {"comments": 2, "hits": 1,
                                                          "share": 0.5}
    assert breakdowns["by_song"]["Alpha"]["replies"] == {"comments": 9, "hits": 2,
                                                         "share": 0.222222}
    assert list(breakdowns["by_language"]) == ["en", "es", "pt", "ko", "undetermined"]
    assert breakdowns["by_language"]["es"]["top_level"] == {"comments": 1, "hits": 1,
                                                            "share": 1.0}
    assert breakdowns["by_language"]["en"]["all"] == {"comments": 2, "hits": 2, "share": 1.0}
    assert breakdowns["by_language"]["pt"]["all"] == {"comments": 0, "hits": 0, "share": None}

    census = report["census_criticism"]
    assert (census["parents"], census["parents_with_second_pass"],
            census["parents_in_development_half"]) == (5, 2, 3)
    copy_scores = census["mappings"][TIER_C]["scores"]
    assert copy_scores["pass_a"]["all_parents"]["counts"]["true_positives"] == 1
    assert copy_scores["pass_a"]["excluding_development_half"]["counts"] == {
        "true_positives": 0, "false_positives": 0, "false_negatives": 0,
        "true_negatives": 2, "set_aside_passes_disagree": 0}
    assert census["mappings"]["14_voicing_commodity_critique"]["flagged"] is True
    assert census["mappings"]["11_ambivalence"]["scores"] is None


def test_reruns_are_byte_identical(repository):
    output = repository / "reports/detector_results.json"
    _run(repository)
    first = output.read_bytes()
    _run(repository)
    assert output.read_bytes() == first


# --- The yardstick gate ---------------------------------------------------------------------


def _write_gate(root: Path, mode_kappa: float) -> None:
    """reports/detector_yardstick_gate.json as evaluate_detectors.py writes it, from agreement
    figures: MODE kappa ``mode_kappa`` for the Tier A concept 4, stance and FORM plain for 12."""
    human = root / "annotation/human"
    human.mkdir(parents=True)
    (human / "blind_labels.csv").write_text("item_id\nI1\n", encoding="utf-8")
    v1 = {"mode": {"cohen_kappa": {"estimate": mode_kappa}},
          "stance": {"cohen_kappa": {"estimate": 0.8}},
          "form": {"cohen_kappa": {"estimate": 0.7}}}
    gates = {concept: evaluate_detectors._gate(concept, v1, {}) for concept in (TIER_A, TIER_C)}
    reports = root / "reports"
    sealed = json.loads((reports / "detector_eval.json").read_text(encoding="utf-8"))
    sealed["concepts"] = {concept: {**entry, "yardstick": "synthetic"}
                          for concept, entry in sealed["concepts"].items()}
    names = ("reports/detector_eval.json", "reports/results.json",
             "annotation/human/blind_labels.csv")
    report = evaluate_detectors.gate_report(sealed, gates, {"commit": "x"},
                                            {name: _sha256(root / name) for name in names})
    evaluate_detectors._write_json(reports / "detector_yardstick_gate.json", report)


def test_without_a_gate_file_the_gate_is_pending(repository, capsys):
    report = _run(repository)
    assert "yardstick_gate" not in report["meta"]
    assert all("yardstick_gate" not in entry for entry in report["concepts"].values())
    assert report["concepts"][TIER_A]["held_out_scores"]["yardstick_gate"] == "pending"
    assert "yardstick gate pending" in capsys.readouterr().out


def test_a_failed_yardstick_gate_withdraws_a_tier_a_concept(repository, capsys):
    _write_gate(repository, mode_kappa=0.2)
    report = _run(repository)
    assert "yardstick gate applied" in capsys.readouterr().out
    gate = report["meta"]["yardstick_gate"]
    assert gate["applied"] is True
    assert gate["by_gate_status"]["failed"] == [TIER_A]
    assert gate["by_gate_status"]["passed"] == [TIER_C]

    tier_a = report["concepts"][TIER_A]
    assert tier_a["tier"] == "A"  # the sealed tier, as scored
    assert tier_a["yardstick_gate"]["status"] == "failed"
    assert tier_a["reportable"] is False
    assert tier_a["what_may_be_reported"] == detector_estimates.GATE_FAILED
    assert tier_a["held_out_scores"]["yardstick_gate"].startswith("not scored")
    assert "tier_a_breakdowns" not in tier_a
    tier_c = report["concepts"][TIER_C]
    assert tier_c["yardstick_gate"]["status"] == "passed" and tier_c["reportable"] is False
    assert tier_c["what_may_be_reported"] == detector_estimates.MAY_REPORT["C"]


def test_a_gate_not_computable_by_the_rule_leaves_tier_a_reportable(repository):
    _write_gate(repository, mode_kappa=0.9)  # MODE2 is not on the blind sheet
    output = repository / "reports/detector_results.json"
    report = _run(repository)
    tier_a = report["concepts"][TIER_A]
    assert tier_a["yardstick_gate"]["status"] == "not computable"
    assert tier_a["reportable"] is True and "tier_a_breakdowns" in tier_a
    assert tier_a["held_out_scores"]["yardstick_gate"] == (
        "yardstick not human-validated (MODE2 is not on the blind sheet)")
    assert report["meta"]["yardstick_gate"]["not_computable_by_the_rule"] == {
        TIER_A: "yardstick not human-validated (MODE2 is not on the blind sheet)"}
    first = output.read_bytes()
    _run(repository)
    assert output.read_bytes() == first


def test_a_gate_file_from_other_inputs_is_refused(repository):
    _write_gate(repository, mode_kappa=0.9)
    results = repository / "reports/results.json"
    results.write_text(results.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(SystemExit, match=r"other versions of reports/results\.json"):
        _run(repository)
