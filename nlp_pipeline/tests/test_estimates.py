"""Tests for estimates.py and blind_set.py on synthetic designs and labels with known truth."""

import json
import random
import shutil

import numpy as np
import pandas as pd
import pytest
from scipy.stats import binomtest

import blind_set
import estimates
from annotation_data import (
    ELEMENT_CODES,
    FLAT_FIELDS,
    FORM_CODES,
    MODE_CODES,
    OBJECT_CODES,
    UNRESOLVED,
    consensus,
    load_pass,
)

# stratum: (level, band, N_h, n_h); R holds both levels and is a census.
DESIGN = {
    "R": ("mixed", "", 30, 30),
    "top_trivial": ("top", "trivial", 200, 20),
    "top_ordinary": ("top", "ordinary", 2000, 100),
    "top_high_prior": ("top", "high_prior", 300, 60),
    "reply_trivial": ("reply", "trivial", 400, 20),
    "reply_ordinary": ("reply", "ordinary", 5000, 110),
    "reply_high_prior": ("reply", "high_prior", 600, 60),
}
REGEX_LABELS = list(estimates.REGEX_LABELS)


# --- Synthetic design and labels ---------------------------------------------


def _write_design(root, seed: int = 0) -> pd.DataFrame:
    """sample_frame.csv, strata.json and the rater batch for the DESIGN above."""
    rng = random.Random(seed)
    rows, number = [], 0
    for stratum, (level, band, _, n_h) in DESIGN.items():
        for k in range(n_h):
            number += 1
            row_level = ("top", "reply")[k % 2] if stratum == "R" else level
            rows.append({
                "item_id": f"I{number:04d}",
                "cid": f"c{number}",
                "stratum": stratum,
                "level": row_level,
                "band": band,
                "script_group": "none" if band == "trivial" else "latin",
                "song_title": f"Song {rng.randint(0, 2)}",
                "weight": DESIGN[stratum][2] / n_h,
                "regex_labels": REGEX_LABELS[k % len(REGEX_LABELS)] if stratum == "R" else "",
            })
    frame = pd.DataFrame(rows)
    root.mkdir(parents=True, exist_ok=True)
    frame.to_csv(root / "sample_frame.csv", index=False, lineterminator="\n")
    strata = [
        {"stratum": s, "N_h": N, "n_h": n, "weight": N / n, "census": N == n}
        for s, (_, _, N, n) in DESIGN.items()
    ]
    report = {"dataset": {"sha256": "0" * 64, "rows": sum(s["N_h"] for s in strata)},
              "strata": strata}
    (root / "strata.json").write_text(json.dumps(report), encoding="utf-8")
    items = [
        {"item_id": r["item_id"], "song_title": r["song_title"], "artists": "Artist",
         "text": f"comment {r['item_id']}", "is_reply": r["level"] == "reply",
         "parent_text": "parent" if r["level"] == "reply" else None}
        for r in rows
    ]
    _write_jsonl(root / "batches" / "pass_a" / "batch_01.jsonl", items)
    return frame


def _record(item_id: str, is_reply: bool, **overrides) -> dict:
    record = {
        "item_id": item_id, "language": "en", "unsure": False, "object": "M", "mode": "REACT",
        "mode2": None, "music": "0", "elements": [], "stance": "POS", "form": None,
        "attacks_person": False, "parent_stance": "POS" if is_reply else None,
        "relation": "AGREE" if is_reply else None,
    }
    record.update(overrides)
    return record


def _true_record(row, rng: random.Random) -> dict:
    """A random but codebook-valid coding for one frame row."""
    is_reply = row.level == "reply"
    if row.band == "trivial":
        return _record(row.item_id, is_reply, object="N", language="und")
    music = rng.choices(["0", "1", "1L", "2", "3"], [60, 15, 5, 12, 8])[0]
    stance = rng.choices(["POS", "NEG", "MIXED", "NONE"], [50, 25, 10, 15])[0]
    elements = [] if music == "0" else rng.sample(ELEMENT_CODES, rng.randint(1, 3))
    return _record(
        row.item_id, is_reply,
        object=rng.choice(OBJECT_CODES), mode=rng.choice(MODE_CODES), music=music,
        elements=elements, stance=stance,
        form=rng.choice(FORM_CODES) if stance in ("NEG", "MIXED") else None,
        attacks_person=rng.random() < 0.15,
        parent_stance=rng.choice(["POS", "NEG", "MIXED", "NONE"]) if is_reply else None,
        relation=rng.choice(["AGREE", "COUNTER", "DISMISS", "BOTH", "OTHER"]) if is_reply else None,
        language="ko" if rng.random() < 0.15 else "en",
    )


def _write_passes(root, frame: pd.DataFrame, seed: int = 0, pass_c: bool = True) -> dict:
    """Passes A and B (B disagrees on stance for ~10% of items) and, optionally, pass C."""
    rng = random.Random(seed)
    truth = {row.item_id: _true_record(row, rng) for row in frame.itertuples()}
    pass_b = {}
    for item_id, record in truth.items():
        changed = dict(record)
        if rng.random() < 0.1 and record["stance"] == "POS":
            changed.update(stance="NONE")
        pass_b[item_id] = changed
    _write_pass(root, "pass_a", list(truth.values()))
    _write_pass(root, "pass_b", list(pass_b.values()))
    if pass_c:
        disagreeing = [truth[i] for i in truth if truth[i] != pass_b[i]]
        _write_pass(root, "pass_c", disagreeing)
    return truth


def _write_pass(root, name: str, records: list[dict]) -> None:
    directory = root / "labels" / name
    if directory.exists():
        shutil.rmtree(directory)
    for start in range(0, len(records), 100):
        _write_jsonl(directory / f"batch_{start // 100 + 1:02d}.jsonl", records[start:start + 100])


def _write_jsonl(path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _item(stratum: str, level: str = "top", trivial: bool = False, **labels) -> dict:
    """An item-table row for the estimator, with every label field resolved by default."""
    item = {name: None for name in FLAT_FIELDS}
    item.update({f"el_{code}": False for code in ELEMENT_CODES})
    item.update(object="M", mode="REACT", music="0", stance="POS", attacks_person=False)
    item.update(item_id=f"x{random.random()}", stratum=stratum, level=level,
                is_reply=level == "reply", is_trivial=trivial, regex_labels=frozenset())
    item.update(labels)
    return item


def _design(strata: dict) -> dict:
    """strata.json-like design from {stratum: (N_h, n_h)}."""
    return {"strata": [{"stratum": s, "N_h": N, "n_h": n, "census": N == n}
                       for s, (N, n) in strata.items()]}


def _everything(item):
    return True


def _music_zero(item):
    return item["music"] == "0"


# --- Validation and consensus -------------------------------------------------


def test_validation_rejects_bad_code_and_missing_item(tmp_path):
    frame = _write_design(tmp_path)
    is_reply = dict(zip(frame.item_id, frame.level == "reply"))
    records = [_record(i, is_reply[i]) for i in frame.item_id]
    records[0]["music"] = "4"
    missing = records.pop(1)["item_id"]
    _write_pass(tmp_path, "pass_a", records)
    labels = load_pass(tmp_path / "labels" / "pass_a", is_reply, complete=True)
    assert any("music='4'" in v for v in labels.violations)
    assert any(f"item {missing} not coded" in v for v in labels.violations)
    assert records[0]["item_id"] not in labels.records
    assert len(labels.records) == len(frame) - 2

    _write_pass(tmp_path, "pass_b", [_record(i, is_reply[i]) for i in frame.item_id])
    output = tmp_path / "results.json"
    base = ["--annotation-dir", str(tmp_path), "--output", str(output), "--bootstrap", "50",
            "--standardization", str(tmp_path / "absent.json")]
    with pytest.raises(SystemExit) as stop:
        estimates.main(base)
    assert stop.value.code == 1
    assert not output.exists()
    estimates.main(base + ["--allow-invalid"])
    report = json.loads(output.read_text())["validation"]
    assert report["pass_a"]["violations"] == 2
    assert report["pass_a"]["valid_records"] == len(frame) - 2


def test_validation_rejects_wrong_keys_and_conditional_violations(tmp_path):
    frame = _write_design(tmp_path)
    is_reply = dict(zip(frame.item_id, frame.level == "reply"))
    top = frame[frame.level == "top"].item_id.iloc[0]
    reply = frame[frame.level == "reply"].item_id.iloc[0]
    extra_key = _record(top, False, note="x")
    form_without_neg = _record(frame.item_id.iloc[5], is_reply[frame.item_id.iloc[5]], form="COPY")
    top_with_relation = _record(top, False, relation="AGREE")
    reply_missing_relation = _record(reply, True, relation=None)
    elements_at_zero = _record(top, False, elements=["VOICE"])
    for bad in (extra_key, form_without_neg, top_with_relation, reply_missing_relation,
                elements_at_zero):
        _write_pass(tmp_path, "pass_x", [bad])
        labels = load_pass(tmp_path / "labels" / "pass_x", is_reply, complete=False)
        assert labels.violations and not labels.records, bad


def test_consensus_uses_third_pass_and_resolves_elements_separately():
    a = {"i": _record("i", False, music="2", elements=["MELODY", "VOICE"], stance="POS",
                      mode="EMO")}
    b = {"i": _record("i", False, music="3", elements=["MELODY"], stance="NEG", form="BARE",
                      mode="EMO")}
    c = {"i": _record("i", False, music="3", elements=[], stance="MIXED", form="COPY",
                      mode="BODY")}
    values, sources = consensus(["i"], a, b, c)
    labels, source = values["i"], sources["i"]
    assert (labels["mode"], source["mode"]) == ("EMO", "agreement")
    assert (labels["music"], source["music"]) == ("3", "third_pass")
    assert labels["stance"] is UNRESOLVED and source["stance"] == "unresolved"
    assert labels["form"] is UNRESOLVED  # None, BARE, COPY
    assert (labels["el_MELODY"], source["el_MELODY"]) == (True, "agreement")
    assert (labels["el_VOICE"], source["el_VOICE"]) == (False, "third_pass")
    assert (labels["el_LYRICS"], source["el_LYRICS"]) == (False, "agreement")

    without_c, _ = consensus(["i"], a, b, {})
    assert without_c["i"]["music"] is UNRESOLVED
    assert without_c["i"]["el_VOICE"] is UNRESOLVED
    missing_a, missing_sources = consensus(["i"], {}, b, b)
    assert missing_a["i"]["stance"] == "NEG" and missing_sources["i"]["stance"] == "third_pass"


# --- Weighted prevalence ------------------------------------------------------


def test_census_only_share_is_exact_with_zero_width_interval():
    items = [_item("R", music="0")] * 3 + [_item("R", music="2")] + [_item("S", music="2")] * 4
    estimator = estimates._Estimator(items, _design({"R": (4, 4), "S": (400, 4)}), 1, 20_000)
    in_r = estimator.share("k", "d", lambda item: item["stratum"] == "R", _everything, _music_zero)
    for scenario in ("unresolved_as_false", "unresolved_as_true"):
        assert in_r[scenario]["ht_estimate"] == 0.75
        assert in_r[scenario]["mean_of_draws"] == 0.75
    assert in_r["interval"] == {"lower": 0.75, "upper": 0.75}


def test_identical_share_in_every_stratum_gives_the_plain_proportion():
    strata = {"a": (1000, 40), "b": (5000, 80), "c": (300, 20)}
    items = [
        _item(stratum, music="0" if k % 4 == 0 else "1")
        for stratum, (_, n) in strata.items() for k in range(n)
    ]
    estimator = estimates._Estimator(items, _design(strata), 3, 20_000)
    result = estimator.share("k", "d", _everything, _everything, _music_zero)
    assert result["unresolved_as_false"]["ht_estimate"] == 0.25
    assert abs(result["unresolved_as_false"]["mean_of_draws"] - 0.25) < 0.01
    assert result["interval"]["lower"] < 0.25 < result["interval"]["upper"]


def test_weighted_estimate_matches_hand_computation():
    # Stratum a: N=100, n=4, domain (stance POS) 3, of which 1 MUSIC 0  -> weight 25.
    # Stratum b: N=50, n=5, domain 2, both MUSIC 0                       -> weight 10.
    # Stratum R: census of 2, domain 2, none MUSIC 0                     -> weight 1.
    items = [
        _item("a", music="0"), _item("a", music="1"), _item("a", music="1"),
        _item("a", stance="NEG"),
        _item("b", music="0"), _item("b", music="0"),
        *[_item("b", stance="NONE") for _ in range(3)],
        _item("R", music="2"), _item("R", music="2"),
    ]
    estimator = estimates._Estimator(items, _design({"a": (100, 4), "b": (50, 5), "R": (2, 2)}),
                                     5, 20_000)
    result = estimator.share("k", "d", _everything, lambda item: item["stance"] == "POS",
                             _music_zero)
    expected = (25 * 1 + 10 * 2 + 0) / (25 * 3 + 10 * 2 + 2)
    scenario = result["unresolved_as_false"]
    assert scenario["ht_estimate"] == pytest.approx(expected, abs=1e-6)
    assert (scenario["numerator"], scenario["denominator"]) == (3, 7)
    assert scenario["lower"] < expected < scenario["upper"]


def test_structurally_empty_strata_get_no_posterior_mass():
    items = [_item("top", music="0") for _ in range(10)] + [
        _item("reply", level="reply", music="1") for _ in range(10)
    ]
    estimator = estimates._Estimator(items, _design({"top": (100, 10), "reply": (100000, 10)}),
                                     1, 20_000)
    top_only = estimator.share("k", "d", lambda item: item["level"] == "top", _everything,
                               _music_zero)
    # With the reply stratum included its prior mass would drag the share far below 1.
    assert top_only["unresolved_as_false"]["mean_of_draws"] > 0.9


def test_frame_indicator_puts_no_prior_mass_on_impossible_cells():
    # Recall-style estimate: indicator "in R" can never hold in the big sampled stratum.
    items = [_item("R", music="2") for _ in range(5)] + [_item("S", music="2")] + [
        _item("S", music="0") for _ in range(99)
    ]
    estimator = estimates._Estimator(items, _design({"R": (5, 5), "S": (100000, 100)}), 1, 20_000)
    recall = estimator.share("k", "d", _everything, lambda item: item["music"] == "2",
                             lambda item: item["stratum"] == "R", indicator_is_frame=True)
    scenario = recall["unresolved_as_false"]
    assert scenario["ht_estimate"] == pytest.approx(5 / 1005, abs=1e-6)
    assert scenario["lower"] < scenario["ht_estimate"] < scenario["upper"]


def test_pooled_regex_recall_counts_unmatched_r_comments_in_the_denominator():
    def r_item(label: str, **labels) -> dict:
        coded = {"object": "M", "stance": "NEG", "form": "BARE", **labels}
        return {**_item("R", **coded), "regex_labels": frozenset({label})}

    items = [
        r_item("STANDARDIZATION"), r_item("STANDARDIZATION", stance="POS", form=None),
        r_item("FORMAL_RESISTANCE"),  # meets the critique criterion, matched by no critique label
        r_item("FORMAL_RESISTANCE", music="2"),
        _item("S", object="M", stance="NEG", form="BARE"), *[_item("S") for _ in range(9)],
    ]
    estimator = estimates._Estimator(items, _design({"R": (4, 4), "S": (100, 10)}), 1, 20_000)
    baseline = estimates._regex_baseline(estimator)
    critique = baseline["recall"]["critique_pooled"]["unresolved_as_false"]
    assert critique["ht_estimate"] == pytest.approx(1 / (1 + 2 + 10), abs=1e-6)
    pooled = baseline["precision"]["critique_pooled"]["unresolved_as_false"]
    assert pooled["ht_estimate"] == pytest.approx(0.5)
    formal = baseline["recall"]["FORMAL_RESISTANCE"]["unresolved_as_false"]
    assert formal["ht_estimate"] == pytest.approx(1.0)


def test_intervals_cover_the_truth_at_roughly_the_nominal_rate():
    rng = np.random.default_rng(11)
    sizes = {"a": (4000, 60), "b": (1500, 40), "c": (600, 50)}
    # Population: domain = stance POS, indicator = MUSIC 0, with different rates per stratum.
    population = {}
    for stratum, (N, _), domain_rate, rate in zip(sizes, sizes.values(), (0.6, 0.4, 0.8),
                                                   (0.7, 0.3, 0.5)):
        in_domain = rng.random(N) < domain_rate
        population[stratum] = (in_domain, in_domain & (rng.random(N) < rate))
    truth = (sum(t.sum() for _, t in population.values())
             / sum(d.sum() for d, _ in population.values()))
    covered, replications = 0, 200
    for replication in range(replications):
        items = []
        for stratum, (in_domain, true) in population.items():
            for unit in rng.choice(len(in_domain), size=sizes[stratum][1], replace=False):
                items.append(_item(stratum, stance="POS" if in_domain[unit] else "NONE",
                                   music="0" if true[unit] else "1"))
        estimator = estimates._Estimator(items, _design(sizes), replication, 4_000)
        result = estimator.share("k", "d", _everything, lambda item: item["stance"] == "POS",
                                 _music_zero)
        covered += result["interval"]["lower"] <= truth <= result["interval"]["upper"]
    assert 0.88 <= covered / replications <= 1.0


def test_unresolved_items_widen_the_envelope():
    def items(unresolved: int) -> list[dict]:
        rows = [_item("a", music="0" if k % 2 else "1") for k in range(40)]
        for row in rows[:unresolved]:
            row["music"] = UNRESOLVED
        return rows

    design = _design({"a": (1000, 40)})
    resolved = estimates._Estimator(items(0), design, 2, 20_000).share(
        "k", "d", _everything, _everything, _music_zero)
    widened = estimates._Estimator(items(6), design, 2, 20_000).share(
        "k", "d", _everything, _everything, _music_zero)
    assert widened["interval"]["lower"] < resolved["interval"]["lower"]
    assert widened["interval"]["upper"] > resolved["interval"]["upper"]
    assert widened["uncertain_items"] == 6
    low, high = widened["unresolved_as_false"], widened["unresolved_as_true"]
    assert low["numerator"] < high["numerator"]
    assert low["ht_estimate"] < resolved["unresolved_as_false"]["ht_estimate"] < high["ht_estimate"]


def test_unresolved_domain_takes_only_achievable_states():
    pos = lambda item: item["stance"] == "POS"  # noqa: E731
    # Stance unknown, MUSIC 0: either outside the domain or in it with the indicator true.
    item = _item("a", stance=UNRESOLVED, music="0")
    assert estimates._possible_states(item, _everything, pos, _music_zero) == {0, 2}
    # An unresolved field the estimate never reads does not make it uncertain.
    item = _item("a", object=UNRESOLVED, music="0")
    assert estimates._possible_states(item, _everything, pos, _music_zero) == {2}
    # Only MELODY unresolved, nothing else mentioned: in-and-false is impossible for rule 6.
    item = _item("a", el_MELODY=UNRESOLVED)
    structural = estimates._any_element("MELODY", "RHYTHM", "INSTR", "HARMONY", "FORM")
    melody_rhythm = estimates._any_element("MELODY", "RHYTHM")
    assert estimates._possible_states(item, _everything, structural, melody_rhythm) == {0, 2}


# --- Agreement ----------------------------------------------------------------


def _binary_pairs(table: dict) -> list:
    pairs = []
    for (first, second), count in table.items():
        pairs += [({"attacks_person": first}, {"attacks_person": second})] * count
    return pairs


def test_kappa_and_ac1_match_hand_computation_on_a_2x2_table():
    pairs = _binary_pairs({(False, False): 50, (False, True): 10, (True, False): 5,
                           (True, True): 35})
    entry = estimates._compare(estimates.DIMENSIONS["attacks_person"], pairs,
                               np.ones(len(pairs)), np.zeros(len(pairs), dtype=int),
                               np.random.default_rng(0), 500, human=True)
    # po = 0.85; rater 1 yes = 0.40, rater 2 yes = 0.45; pe = 0.6*0.55 + 0.4*0.45 = 0.51.
    assert entry["raw_agreement"]["estimate"] == pytest.approx(0.85)
    assert entry["cohen_kappa"]["estimate"] == pytest.approx(0.34 / 0.49, abs=1e-6)
    # AC1: pi = (0.575, 0.425); pe = 2 * 0.575 * 0.425 / (2 - 1) = 0.48875.
    assert entry["gwet_ac1"]["estimate"] == pytest.approx(0.36125 / 0.51125, abs=1e-6)
    assert entry["positive_specific_agreement"]["estimate"] == pytest.approx(70 / 85, abs=1e-6)
    assert entry["negative_specific_agreement"]["estimate"] == pytest.approx(100 / 115, abs=1e-6)
    lower, upper = entry["cohen_kappa"]["lower"], entry["cohen_kappa"]["upper"]
    assert lower < entry["cohen_kappa"]["estimate"] < upper
    assert entry["confusion_matrix"]["true"] == {"false": 5, "true": 35}
    exact = binomtest(35, 45).proportion_ci(method="exact")
    assert entry["model_precision"]["lower"] == pytest.approx(exact.low, abs=1e-6)
    assert entry["model_precision"]["upper"] == pytest.approx(exact.high, abs=1e-6)
    assert entry["status"] == "report"


def test_agreement_status_thresholds_and_rarity():
    assert estimates._status(0.6) == "report"
    assert estimates._status(0.45) == "report with caveat"
    assert estimates._status(0.45, family_level=True) == "family level with caveat"
    assert estimates._status(0.39) == "do not report"
    assert estimates._status(None) == "undefined"
    assert estimates._status(0.9, human_positives=9) == "too rare for agreement"
    pairs = _binary_pairs({(False, False): 90, (True, True): 5, (False, True): 5})
    entry = estimates._compare(estimates.DIMENSIONS["attacks_person"], pairs,
                               np.ones(len(pairs)), np.zeros(len(pairs), dtype=int),
                               np.random.default_rng(0), 100, human=True)
    assert entry["status"] == "too rare for agreement"


def test_quadratic_kappa_treats_1l_as_level_1():
    pairs = [({"music": "1"}, {"music": "1L"})] * 10 + [({"music": "0"}, {"music": "0"})] * 10 \
        + [({"music": "3"}, {"music": "3"})] * 5
    entry = estimates._compare(estimates.DIMENSIONS["music"], pairs, np.ones(len(pairs)),
                               np.zeros(len(pairs), dtype=int), np.random.default_rng(0), 100,
                               human=False)
    assert entry["quadratic_weighted_kappa"]["estimate"] == pytest.approx(1.0)
    assert entry["cohen_kappa"]["estimate"] < 1


# --- Decision rules -----------------------------------------------------------


def test_rule_1_verdicts():
    assert estimates._verdict_rule_1((0.01, 0.049)) == "consistent"
    assert estimates._verdict_rule_1((0.21, 0.3)) == "in tension"
    assert estimates._verdict_rule_1((0.03, 0.08)) == "not informative"
    assert estimates._verdict_rule_1((None, None)) == "not computable"


def test_rule_1b_verdicts():
    assert estimates._verdict_rule_1b(1) == "consistent"
    assert estimates._verdict_rule_1b(0) == "not yet verified"


def test_rule_2_verdicts():
    assert estimates._verdict_rule_2((0.4, 0.5), (0.1, 0.2)) == "consistent"
    assert estimates._verdict_rule_2((0.1, 0.2), (0.3, 0.4)) == "in tension"
    assert estimates._verdict_rule_2((0.3, 0.45), (0.1, 0.31)) == "not informative"


def test_rule_4a_verdicts():
    high, critical, baseline = (0.55, 0.8), (0.3, 0.5), (0.05, 0.1)
    assert estimates._verdict_rule_4a(high, 60, critical, baseline) == "consistent"
    assert estimates._verdict_rule_4a((0.1, 0.45), 60, critical, baseline) == "in tension"
    assert estimates._verdict_rule_4a((0.4, 0.6), 60, critical, baseline) == "not informative"
    assert estimates._verdict_rule_4a((0.1, 0.45), 49, critical, baseline) == "not informative"
    overlap = (0.08, 0.2)  # lower bound above 50% but the attacks comparison fails
    assert estimates._verdict_rule_4a(high, 60, overlap, baseline) == "not informative"
    assert estimates._verdict_rule_4a(high, 49, critical, baseline) == "not informative"


def test_rule_4c_verdicts():
    assert estimates._verdict_rule_4c((0.01, 0.05), 3) == "consistent"
    assert estimates._verdict_rule_4c((0.0, 0.004), 0) == "in tension"
    assert estimates._verdict_rule_4c((0.001, 0.004), 1) == "in tension"  # tension checked first
    assert estimates._verdict_rule_4c((0.0, 0.05), 0) == "not informative"
    assert estimates._verdict_rule_4c((None, None), 1) == "not computable"


def _agreement_with(**dimensions) -> dict:
    """An agreement section whose probability set has the given (kappa, human positives)."""

    def entry(kappa, positives):
        estimate = {"estimate": kappa}
        return {"cohen_kappa": estimate, "quadratic_weighted_kappa": estimate,
                "human_positives": positives}

    probability = {name: entry(*values) for name, values in dimensions.items()}
    return {"human_vs_consensus": {"available": True, "probability": probability,
                                   "probability_weighted": probability}}


def test_agreement_gate_outcomes():
    pending = estimates._apply_gate({"human_vs_consensus": {"available": False}}, "consistent",
                                    (("stance", "cohen_kappa"),))
    assert pending["verdict"] == "consistent"
    assert pending["verdict_label"].startswith("provisional")
    gate = lambda verdict, **dims: estimates._apply_gate(  # noqa: E731
        _agreement_with(**dims), verdict, tuple((name, "cohen_kappa") for name in dims))
    plain = gate("in tension", stance=(0.7, None))
    assert (plain["verdict"], plain["verdict_label"]) == ("in tension", None)
    caveat = gate("in tension", stance=(0.5, None))
    assert caveat["verdict"] == "in tension" and caveat["verdict_label"].startswith("caveat")
    low = gate("in tension", stance=(0.3, None))
    assert low["verdict"] == "not reportable: agreement too low"
    assert low["verdict_before_gate"] == "in tension"
    rare = gate("consistent", music_ge2=(0.9, 4))
    assert rare["verdict"] == "consistent"
    assert rare["verdict_label"] == "model-coded; too rare for human agreement"
    worst = gate("consistent", relation=(0.3, None), attacks_person=(0.8, 3))
    assert worst["verdict"] == "not reportable: agreement too low"
    rare_beats_caveat = gate("consistent", relation=(0.5, None), attacks_person=(0.8, 3))
    assert rare_beats_caveat["agreement_gate"]["outcome"] == "too rare"
    quadratic = estimates._apply_gate(_agreement_with(music=(0.65, None)), "consistent",
                                      (("music", "quadratic_weighted_kappa"),))
    assert quadratic["agreement_gate"]["dimensions"]["music"]["statistic"] == \
        "quadratic_weighted_kappa"


def test_rule_5a_and_5b_verdicts():
    assert estimates._verdict_rule_5a((0.8, 0.9)) == "consistent"
    assert estimates._verdict_rule_5a((0.3, 0.5)) == "in tension"
    assert estimates._verdict_rule_5a((0.6, 0.85)) == "not informative"
    assert estimates._verdict_rule_5b((0.001, 0.019)) == "consistent"
    assert estimates._verdict_rule_5b((0.11, 0.2)) == "in tension"
    assert estimates._verdict_rule_5b((0.01, 0.05)) == "not informative"


def test_rule_6_verdicts():
    melody = (0.5, 0.7)
    assert estimates._verdict_rule_6((0.02, 0.08), melody, 80) == "consistent"
    assert estimates._verdict_rule_6((0.3, 0.4), melody, 80) == "in tension"
    assert estimates._verdict_rule_6((0.15, 0.2), (0.05, 0.1), 80) == "in tension"
    assert estimates._verdict_rule_6((0.05, 0.15), melody, 80) == "not informative"
    assert estimates._verdict_rule_6((0.02, 0.08), melody, 49) == "not informative"


# --- blind_set.py and the end-to-end run --------------------------------------


@pytest.fixture()
def annotated(tmp_path):
    root = tmp_path / "annotation"
    frame = _write_design(root)
    truth = _write_passes(root, frame)
    return root, frame, truth


def _blind_outputs(root) -> dict:
    human = root / "human"
    return {name: (human / name).read_bytes() for name in ("blind_sheet.csv", "blind_key.csv")}


def test_blind_set_draws_the_specified_groups(annotated):
    root, frame, truth = annotated
    blind_set.main(["--annotation-dir", str(root), "--languages", "en", "es", "--seed", "7"])
    sheet = pd.read_csv(root / "human/blind_sheet.csv", dtype=str, keep_default_na=False)
    key = pd.read_csv(root / "human/blind_key.csv", dtype=str, keep_default_na=False)

    label_columns = blind_set.LABEL_COLUMNS + blind_set.SUPPLEMENT_COLUMNS
    assert list(sheet.columns) == blind_set.TEXT_COLUMNS + label_columns
    assert (sheet[label_columns] == "").all().all()
    assert len(sheet) == 150 and sheet.item_id.is_unique
    assert set(sheet.item_id) == set(key.item_id)
    strata = dict(zip(frame.item_id, frame.stratum))
    assert "R" not in {strata[i] for i in sheet.item_id}
    assert all(truth[i]["language"] in ("en", "es", "und") for i in sheet.item_id)

    counts = key.groupby("group").size().to_dict()
    assert counts == {"probability": 110, "targeted": 40}
    probability = key[key.group == "probability"]
    by_stratum = probability.stratum.value_counts().to_dict()
    assert by_stratum["top_trivial"] + by_stratum["reply_trivial"] == 15
    assert by_stratum["top_ordinary"] + by_stratum["reply_ordinary"] == 50
    assert (by_stratum["top_ordinary"], by_stratum["reply_ordinary"]) == (24, 26)
    assert by_stratum["top_high_prior"] + by_stratum["reply_high_prior"] == 45
    eligible = {i for i in frame.item_id if truth[i]["language"] in ("en", "und")}
    for stratum, n in by_stratum.items():
        pool = sum(strata[i] == stratum for i in eligible)
        recorded = probability[probability.stratum == stratum].selection_probability.astype(float)
        assert np.allclose(recorded, n / pool)
    assert all(blind_set._is_targeted(truth[i]) for i in key[key.group == "targeted"].item_id)


def test_blind_set_is_reproducible_from_the_seed(annotated, tmp_path):
    root, _, _ = annotated
    copy = tmp_path / "copy"
    shutil.copytree(root, copy)
    blind_set.main(["--annotation-dir", str(root), "--languages", "en", "--seed", "7"])
    blind_set.main(["--annotation-dir", str(copy), "--languages", "en", "--seed", "7"])
    assert _blind_outputs(root) == _blind_outputs(copy)
    with pytest.raises(SystemExit):
        blind_set.main(["--annotation-dir", str(copy), "--languages", "en", "--seed", "8"])
    blind_set.main(["--annotation-dir", str(copy), "--languages", "en", "--seed", "8", "--force"])
    assert _blind_outputs(root) != _blind_outputs(copy)


def test_blind_set_fills_when_too_few_items_qualify(tmp_path):
    root = tmp_path / "annotation"
    frame = _write_design(root)
    records = [_record(row.item_id, row.level == "reply") for row in frame.itertuples()]
    for record in records[40:50]:
        record.update(stance="NEG", form="BARE")
    _write_pass(root, "pass_a", records)
    _write_pass(root, "pass_b", records)
    blind_set.main(["--annotation-dir", str(root), "--languages", "en", "--seed", "1"])
    key = pd.read_csv(root / "human/blind_key.csv", dtype=str)
    groups = key.group.value_counts().to_dict()
    assert groups["probability"] == 110
    assert groups.get("targeted", 0) + groups["fill"] == 40
    assert groups.get("targeted", 0) <= 10


def _fill_human_files(root, truth: dict, consensus_music: dict) -> None:
    sheet = pd.read_csv(root / "human/blind_sheet.csv", dtype=str, keep_default_na=False)
    rng = random.Random(3)
    for column in blind_set.LABEL_COLUMNS:
        values = []
        for item_id in sheet.item_id:
            value = truth[item_id][column]
            if column == "stance" and rng.random() < 0.1 and value == "POS":
                value = "NONE"
            values.append(";".join(value) if column == "elements" else
                          "" if value is None else str(value).lower())
        sheet[column] = values
    sheet.to_csv(root / "human/blind_labels.csv", index=False, lineterminator="\n")
    audit = pd.read_csv(root / "human/music_audit_sheet.csv", dtype=str, keep_default_na=False)
    audit["confirmed"] = ["yes" if k % 3 else "no" for k in range(len(audit))]
    audit[["item_id", "confirmed"]].to_csv(root / "human/music_audit.csv", index=False)


def test_estimates_end_to_end_is_complete_and_byte_identical(annotated, tmp_path):
    root, frame, truth = annotated
    blind_set.main(["--annotation-dir", str(root), "--languages", "en", "--seed", "7"])
    blind_set.main(["--annotation-dir", str(root), "--music-audit"])
    _fill_human_files(root, truth, {})
    outputs = [tmp_path / "first.json", tmp_path / "second.json"]
    for output in outputs:
        estimates.main(["--annotation-dir", str(root), "--output", str(output),
                        "--bootstrap", "200", "--standardization", str(tmp_path / "none.json")])
    assert outputs[0].read_bytes() == outputs[1].read_bytes()

    results = json.loads(outputs[0].read_text())
    assert list(results) == ["meta", "validation", "consensus", "rules", "descriptive",
                             "agreement", "music_audit", "regex_baseline"]
    assert results["meta"]["inputs_present"] == {
        "pass_a": True, "pass_b": True, "pass_c": True, "human_blind_labels": True,
        "music_audit": True, "standardization": False,
    }
    assert "timestamp" not in results["meta"]
    assert set(results["rules"]) == {"rule_1", "rule_1b", "rule_2", "rule_3", "rule_4a",
                                     "rule_4b", "rule_4c", "rule_5a", "rule_5b", "rule_5c",
                                     "rule_6"}
    stance = results["consensus"]["fields"]["stance"]
    assert stance["third_pass"] > 0 and stance["unresolved"] == 0
    human = results["agreement"]["human_vs_consensus"]
    assert human["probability"]["stance"]["n_items"] == 110
    assert human["all"]["stance"]["n_items"] == 150
    assert human["probability"]["object"]["cohen_kappa"]["estimate"] == pytest.approx(1.0)
    rule_1 = results["rules"]["rule_1"]
    assert rule_1["agreement_gate"]["outcome"] == "plain"
    assert rule_1["agreement_gate"]["dimensions"]["music_ge2"]["kappa"] == pytest.approx(1.0)
    assert rule_1["human_check"]["probability_items_human_ge2_model_not"] == 0
    assert rule_1["human_check"]["audit_confirmed_all_rows"] > 0
    assert set(results["rules"]["rule_5a"]["agreement_gate"]["dimensions"]) == {"stance", "music"}
    assert len(results["rules"]["rule_6"]["agreement_gate"]["dimensions"]) == 7
    baseline = results["regex_baseline"]
    precision = baseline["precision"]["FORMAL_RESISTANCE"]
    assert precision["interval"]["lower"] == precision["interval"]["upper"]
    assert set(baseline["precision"]) == set(estimates.REGEX_LABELS) | {"critique_pooled"}
    assert set(baseline["recall"]) == {"critique_pooled", "FORMAL_RESISTANCE"}
    assert "decision_rules_addendum_sha256" in results["meta"]
    assert results["music_audit"]["lower_bound"] is True
    tlnt_audit = results["music_audit"]["top_level_non_trivial"]["unresolved_as_false"]
    model = results["rules"]["rule_1"]["estimates"]["music_ge2"]["unresolved_as_false"]
    assert tlnt_audit["ht_estimate"] < model["ht_estimate"]


def test_estimates_run_with_only_passes_a_and_b(tmp_path):
    root = tmp_path / "annotation"
    frame = _write_design(root)
    _write_passes(root, frame, pass_c=False)
    output = tmp_path / "results.json"
    estimates.main(["--annotation-dir", str(root), "--output", str(output), "--bootstrap", "100",
                    "--timestamp", "2026-11-18T00:00:00Z",
                    "--standardization", str(tmp_path / "none.json")])
    results = json.loads(output.read_text())
    present = results["meta"]["inputs_present"]
    assert not present["pass_c"] and not present["human_blind_labels"]
    assert results["meta"]["timestamp"] == "2026-11-18T00:00:00Z"
    assert results["agreement"]["human_vs_consensus"] == {"available": False}
    rule_1 = results["rules"]["rule_1"]
    assert rule_1["agreement_gate"]["outcome"] == "pending"
    assert rule_1["verdict_label"].startswith("provisional")
    assert rule_1["verdict"] in ("consistent", "in tension", "not informative")
    assert results["rules"]["rule_1b"]["verdict"] == "not yet verified"
    assert results["rules"]["rule_4c"]["verdict_label"].startswith("provisional")
    assert results["music_audit"] == {"available": False}
    stance = results["consensus"]["fields"]["stance"]
    assert stance["unresolved"] > 0 and stance["third_pass"] == 0
    entry = results["rules"]["rule_5b"]["estimates"]["neg_or_mixed"]
    assert entry["interval"]["lower"] <= entry["unresolved_as_false"]["lower"]
    assert entry["interval"]["upper"] >= entry["unresolved_as_true"]["upper"]
