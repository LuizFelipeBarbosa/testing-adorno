"""Tests for the supplement codes: validation, consensus, yardsticks, the blind sheet and results."""

import hashlib
import json
import random
import shutil

import pandas as pd
import pytest

import blind_set
import estimates
import make_pass_c_v2
from annotation_data import (
    ELEMENT_CODES,
    FLAT_FIELDS,
    SUPPLEMENT_FIELDS,
    UNRESOLVED,
    load_supplement_pass,
    supplement_consensus,
)
from nlp_pipeline.tests.test_estimates import (
    _fill_human_files,
    _write_design,
    _write_jsonl,
    _write_passes,
)
from yardstick import NOT_EXPRESSIBLE, PREDICATES, YARDSTICKS

# sha256 of outputs of the code as committed before the supplement (HEAD aed4d0a) on the
# standard fixture below: _write_design + _write_passes (seed 0), blind set with
# --languages en --seed 7, estimates with --bootstrap 200 and no standardization file.
KEY_SHA256_BEFORE = "4809ba8c3ebf2a9fc16c955164b41678de402df4f6996e65f78b177c6a422099"
SHEET_TEXT_SHA256_BEFORE = "958151976904a72f1865951c148e1150bab823c4203026c32c676a4a44e768c3"
RESULTS_SHA256_BEFORE = "303fb3ea78329426f54e06c15922932ddf98e692fe8a9b2fbda34a1705ea11fc"
RESULTS_WITH_HUMAN_SHA256_BEFORE = (
    "4390f33ab1461ecb332fae970a16e37456a7857c670f969eee71943c486247cd"
)


def _supplement(item_id: str, **overrides) -> dict:
    record = {
        "item_id": item_id, "unsure": False, "distinct": False, "social_kind": "NONE",
        "industry_talk": "NONE", "form_talk": "NONE", "voices_pseudo": False,
    }
    record.update(overrides)
    return record


def _true_supplement(row, rng: random.Random) -> dict:
    is_reply = row.level == "reply"
    social = ["ROLLCALL_PROMPT", "ORIGIN", "CAMPAIGN", "FANDOM", "NONE"]
    return _supplement(
        row.item_id,
        distinct=rng.random() < 0.2,
        social_kind=rng.choice(social + ["ROLLCALL_ANSWER"] if is_reply else social),
        industry_talk=rng.choice(["CRITIQUE_THIS", "CRITIQUE_OTHER", "CRITIQUE_GENERAL",
                                  "NEUTRAL", "NONE"]),
        form_talk=rng.choice(["SECTION", "STRUCTURE", "HARMONY", "NONE"]),
        voices_pseudo=rng.random() < 0.03,
    )


def _write_supplement_pass(root, name: str, records: list[dict]) -> None:
    directory = root / "labels_v2" / name
    if directory.exists():
        shutil.rmtree(directory)
    for start in range(0, len(records), 100):
        _write_jsonl(directory / f"batch_{start // 100 + 1:02d}.jsonl", records[start:start + 100])


def _write_supplement_passes(root, frame: pd.DataFrame, pass_c: bool = True) -> dict:
    """Supplement passes A and B (B differs on social_kind for ~15% of items) and pass C."""
    rng = random.Random(11)
    truth = {row.item_id: _true_supplement(row, rng) for row in frame.itertuples()}
    pass_b = {}
    for item_id, record in truth.items():
        changed = dict(record)
        if rng.random() < 0.15:
            changed["social_kind"] = "CAMPAIGN" if record["social_kind"] != "CAMPAIGN" else "NONE"
        pass_b[item_id] = changed
    _write_supplement_pass(root, "pass_a", list(truth.values()))
    _write_supplement_pass(root, "pass_b", list(pass_b.values()))
    if pass_c:
        _write_supplement_pass(root, "pass_c", [truth[i] for i in truth if truth[i] != pass_b[i]])
    return truth


def _fill_human_supplement(root, truth: dict) -> None:
    """Add the human's supplement codes (lower-case, as typed in a spreadsheet) to blind_labels."""
    path = root / "human/blind_labels.csv"
    sheet = pd.read_csv(path, dtype=str, keep_default_na=False)
    for column in SUPPLEMENT_FIELDS:
        sheet[column] = [str(truth[item][column]).lower() for item in sheet.item_id]
    sheet.to_csv(path, index=False, lineterminator="\n")


def _run_estimates(root, output, *extra: str) -> dict:
    estimates.main(["--annotation-dir", str(root), "--output", str(output), "--bootstrap", "200",
                    "--standardization", str(output.parent / "none.json"), *extra])
    return json.loads(output.read_text())


def _sha256(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture()
def annotated(tmp_path):
    root = tmp_path / "annotation"
    frame = _write_design(root)
    truth = _write_passes(root, frame)
    return root, frame, truth


# --- Validation and consensus -------------------------------------------------


def test_supplement_validation_rejects_bad_values_and_wrong_keys(tmp_path):
    frame = _write_design(tmp_path)
    is_reply = dict(zip(frame.item_id, frame.level == "reply"))
    top = frame[frame.level == "top"].item_id.iloc[0]
    reply = frame[frame.level == "reply"].item_id.iloc[0]
    bad_records = [
        _supplement(top, social_kind="ROLLCALL"),
        _supplement(top, industry_talk="critique_this"),
        _supplement(top, form_talk=None),
        _supplement(top, distinct="true"),
        _supplement(top, voices_pseudo=1),
        _supplement(top, unsure="no"),
        _supplement(top, social_kind="ROLLCALL_ANSWER"),  # only a reply can answer a roll-call
        _supplement(top, note="x"),
        {key: value for key, value in _supplement(top).items() if key != "form_talk"},
    ]
    for bad in bad_records:
        _write_supplement_pass(tmp_path, "pass_x", [bad])
        labels = load_supplement_pass(tmp_path / "labels_v2" / "pass_x", is_reply, complete=False)
        assert labels.violations and not labels.records, bad

    good = [_supplement(top, distinct=True, industry_talk="CRITIQUE_GENERAL"),
            _supplement(reply, social_kind="ROLLCALL_ANSWER", form_talk="HARMONY")]
    _write_supplement_pass(tmp_path, "pass_x", good)
    labels = load_supplement_pass(tmp_path / "labels_v2" / "pass_x", is_reply, complete=True)
    assert set(labels.records) == {top, reply}
    assert sum("not coded" in v for v in labels.violations) == len(frame) - 2


def test_supplement_consensus_with_and_without_third_pass():
    a = {"i": _supplement("i", distinct=True, social_kind="ORIGIN", form_talk="SECTION")}
    b = {"i": _supplement("i", distinct=False, social_kind="FANDOM", form_talk="SECTION")}
    c = {"i": _supplement("i", distinct=False, social_kind="CAMPAIGN", form_talk="NONE")}
    values, sources = supplement_consensus(["i"], a, b, c)
    assert (values["i"]["form_talk"], sources["i"]["form_talk"]) == ("SECTION", "agreement")
    assert (values["i"]["distinct"], sources["i"]["distinct"]) == (False, "third_pass")
    assert values["i"]["social_kind"] is UNRESOLVED
    assert sources["i"]["social_kind"] == "unresolved"
    assert set(values["i"]) == set(SUPPLEMENT_FIELDS)  # unsure is not a consensus field

    without_c, sources_without_c = supplement_consensus(["i"], a, b, {})
    assert without_c["i"]["distinct"] is UNRESOLVED
    assert (without_c["i"]["form_talk"], sources_without_c["i"]["form_talk"]) == (
        "SECTION", "agreement")
    missing_b, _ = supplement_consensus(["i"], a, {}, {})
    assert all(value is UNRESOLVED for value in missing_b["i"].values())


# --- Yardsticks ---------------------------------------------------------------


def _codes(is_reply: bool = False, **overrides) -> dict:
    """An item's consensus codes (v1 and supplement), everything resolved and 'nothing'."""
    item = {name: None for name in FLAT_FIELDS}
    item.update({f"el_{code}": False for code in ELEMENT_CODES})
    item.update(object="M", mode="REACT", music="0", stance="NONE", attacks_person=False,
                distinct=False, social_kind="NONE", industry_talk="NONE", form_talk="NONE",
                voices_pseudo=False, is_reply=is_reply, candidates={})
    if is_reply:
        item.update(parent_stance="POS", relation="AGREE")
    item.update(overrides)
    return item


def test_yardsticks_on_hand_built_items():
    def check(concept: str, item: dict):
        return YARDSTICKS[concept](item)

    assert check("1_enthusiasm_no_musical_item", _codes(stance="POS")) is True
    assert check("1_enthusiasm_no_musical_item", _codes(stance="POS", music="1",
                                                        el_VOICE=True)) is False
    assert check("3_recognition_resemblance", _codes(mode="EMO", mode2="RESEMBLE")) is True
    assert check("4_emotional_release", _codes(mode="EMO")) is True
    assert check("5_bodily_response", _codes(mode="EMO")) is False
    # Composite: SOCIAL as either mode AND a roll-call/origin/fandom kind.
    assert check("6_belonging_rollcalls", _codes(mode="SOCIAL", social_kind="ORIGIN")) is True
    assert check("6_belonging_rollcalls", _codes(mode="SOCIAL", social_kind="CAMPAIGN")) is False
    assert check("6_belonging_rollcalls", _codes(mode="FAN", social_kind="FANDOM")) is False
    assert check("7_fans_promoting", _codes(social_kind="CAMPAIGN")) is True
    assert check("8_part_over_whole", _codes(form_talk="SECTION")) is True
    assert check("8_part_over_whole", _codes(mode2="QUOTE")) is True
    assert check("8_part_over_whole", _codes(form_talk="STRUCTURE")) is False
    assert check("9_asserting_difference", _codes(distinct=True)) is True
    # Composite by level: replies use relation and parent stance, top-level attacks_person.
    critic_reply = _codes(True, relation="DISMISS", parent_stance="NEG")
    assert check("10_turning_on_critics", critic_reply) is True
    assert check("10_turning_on_critics", {**critic_reply, "parent_stance": "POS"}) is False
    assert check("10_turning_on_critics", {**critic_reply, "attacks_person": True,
                                           "relation": "AGREE"}) is False
    assert check("10_turning_on_critics", _codes(attacks_person=True)) is True
    assert check("11_ambivalence", _codes(stance="MIXED", form="BARE")) is True
    assert check("12_voicing_standardization", _codes(stance="NEG", form="COPY")) is True
    assert check("12_voicing_standardization", _codes(stance="NEG", form="BARE")) is False
    assert check("13_voicing_pseudo_individualization", _codes(voices_pseudo=True)) is True
    assert check("14_voicing_commodity_critique", _codes(industry_talk="CRITIQUE_THIS")) is True
    assert check("14_voicing_commodity_critique", _codes(industry_talk="CRITIQUE_OTHER")) is False
    assert check("15_analysing_music", _codes(music="3", el_FORM=True)) is True
    assert check("16_harmony_or_form_talk", _codes(form_talk="HARMONY")) is True
    assert check("16_harmony_or_form_talk", _codes(music="1", el_HARMONY=True)) is False
    assert check("17_element_LYRICS", _codes(music="1L", el_LYRICS=True)) is True
    assert "2_repeated_formulas" in NOT_EXPRESSIBLE and "2_repeated_formulas" not in YARDSTICKS
    assert set(YARDSTICKS) == set(PREDICATES)


def test_yardstick_is_unresolved_only_when_the_answer_depends_on_it():
    # STANCE POS with MUSIC unresolved: positive or not depends on MUSIC.
    assert YARDSTICKS["1_enthusiasm_no_musical_item"](
        _codes(stance="POS", music=UNRESOLVED)) is None
    # STANCE NEG settles it whatever MUSIC is.
    assert YARDSTICKS["1_enthusiasm_no_musical_item"](
        _codes(stance="NEG", form="BARE", music=UNRESOLVED)) is False
    # The OR is settled by a resolved part.
    assert YARDSTICKS["8_part_over_whole"](
        _codes(mode="QUOTE", form_talk=UNRESOLVED)) is True
    assert YARDSTICKS["8_part_over_whole"](_codes(form_talk=UNRESOLVED)) is None
    # SOCIAL resolved but the kind unresolved; and the kind resolved NONE with mode unresolved.
    assert YARDSTICKS["6_belonging_rollcalls"](
        _codes(mode="SOCIAL", social_kind=UNRESOLVED)) is None
    assert YARDSTICKS["6_belonging_rollcalls"](_codes(mode=UNRESOLVED, mode2=UNRESOLVED)) is False
    # MUSIC 2 against 3 is unresolved MUSIC, so concept 15 is unresolved (per-field consensus).
    assert YARDSTICKS["15_analysing_music"](_codes(music=UNRESOLVED)) is None
    # A top-level comment is judged on attacks_person alone; a reply on its parent fields.
    assert YARDSTICKS["10_turning_on_critics"](
        _codes(relation=UNRESOLVED, parent_stance=UNRESOLVED)) is False
    assert YARDSTICKS["10_turning_on_critics"](
        _codes(True, relation="BOTH", parent_stance=UNRESOLVED)) is None


# --- blind_set.py -------------------------------------------------------------


def test_blind_sheet_has_fourteen_empty_label_columns_and_the_same_draw(annotated):
    root, frame, _ = annotated
    _write_supplement_passes(root, frame)  # present or not, they must not affect the draw
    blind_set.main(["--annotation-dir", str(root), "--languages", "en", "--seed", "7"])
    sheet = pd.read_csv(root / "human/blind_sheet.csv", dtype=str, keep_default_na=False)
    label_columns = [
        "object", "mode", "music", "elements", "stance", "form", "attacks_person",
        "parent_stance", "relation",
        "distinct", "social_kind", "industry_talk", "form_talk", "voices_pseudo",
    ]
    assert list(sheet.columns) == blind_set.TEXT_COLUMNS + label_columns
    assert (sheet[label_columns] == "").all().all()
    assert len(sheet) == 150
    assert _sha256(root / "human/blind_key.csv") == KEY_SHA256_BEFORE
    text = sheet[blind_set.TEXT_COLUMNS].to_csv(index=False, lineterminator="\n")
    assert hashlib.sha256(text.encode()).hexdigest() == SHEET_TEXT_SHA256_BEFORE


# --- estimates.py ---------------------------------------------------------------


def test_v1_results_are_byte_identical_to_before_the_supplement(annotated, tmp_path):
    root, frame, truth = annotated
    blind_set.main(["--annotation-dir", str(root), "--languages", "en", "--seed", "7"])
    _run_estimates(root, tmp_path / "plain.json")
    assert _sha256(tmp_path / "plain.json") == RESULTS_SHA256_BEFORE

    blind_set.main(["--annotation-dir", str(root), "--music-audit"])
    _fill_human_files(root, truth, {})
    _run_estimates(root, tmp_path / "human.json")
    assert _sha256(tmp_path / "human.json") == RESULTS_WITH_HUMAN_SHA256_BEFORE

    # With supplement labels the v1 keys are unchanged; --skip-supplement gives the old file.
    supplement_truth = _write_supplement_passes(root, frame)
    _fill_human_supplement(root, supplement_truth)
    _run_estimates(root, tmp_path / "skipped.json", "--skip-supplement")
    assert _sha256(tmp_path / "skipped.json") == RESULTS_WITH_HUMAN_SHA256_BEFORE
    results = _run_estimates(root, tmp_path / "with.json")
    results.pop("supplement")
    v1_text = json.dumps(results, indent=2, ensure_ascii=False) + "\n"
    assert v1_text == (tmp_path / "human.json").read_text(encoding="utf-8")


def test_supplement_results_section(annotated, tmp_path):
    root, frame, truth = annotated
    supplement_truth = _write_supplement_passes(root, frame)
    blind_set.main(["--annotation-dir", str(root), "--languages", "en", "--seed", "7"])
    blind_set.main(["--annotation-dir", str(root), "--music-audit"])
    _fill_human_files(root, truth, {})
    _fill_human_supplement(root, supplement_truth)
    results = _run_estimates(root, tmp_path / "results.json")
    supplement = results["supplement"]
    assert list(supplement) == ["inputs", "validation", "consensus", "distributions",
                                "agreement", "concept_yardsticks"]
    assert supplement["inputs"]["batches_absent"] == {"pass_a": [], "pass_b": [], "pass_c": []}
    assert supplement["validation"]["violations_total"] == 0

    social = supplement["consensus"]["fields"]["social_kind"]
    assert social["third_pass"] > 0 and social["unresolved"] == 0
    assert supplement["consensus"]["fields"]["distinct"]["share_agreement"] == 1.0

    for domain in ("top_level_non_trivial", "replies_non_trivial", "all_rows"):
        assert set(supplement["distributions"][domain]) == set(SUPPLEMENT_FIELDS)
        assert list(supplement["distributions"][domain]["distinct"]) == ["true"]
    assert "ROLLCALL_ANSWER" in supplement["distributions"]["all_rows"]["social_kind"]

    a_vs_b = supplement["agreement"]["a_vs_b"]
    assert a_vs_b["distinct"]["cohen_kappa"]["estimate"] == pytest.approx(1.0)
    assert a_vs_b["social_kind"]["raw_agreement"]["estimate"] < 1.0
    assert {"social_kind_CAMPAIGN", "industry_talk_NEUTRAL", "form_talk_HARMONY"} <= set(a_vs_b)
    assert "gwet_ac1" in a_vs_b["social_kind_CAMPAIGN"]

    human = supplement["agreement"]["human_vs_consensus"]
    assert human["available"] is True
    assert human["probability"]["form_talk"]["n_items"] == 110
    assert human["all"]["form_talk"]["n_items"] == 150
    assert human["probability"]["industry_talk"]["cohen_kappa"]["estimate"] == pytest.approx(1.0)
    assert human["probability"]["industry_talk"]["status"] == "report"
    rare = human["probability"]["voices_pseudo"]
    assert rare["human_positives"] < 10 and rare["status"] == "too rare for agreement"

    yardsticks = supplement["concept_yardsticks"]
    assert set(yardsticks["concepts"]) == set(PREDICATES)
    assert "2_repeated_formulas" in yardsticks["not_expressible"]
    entry = yardsticks["concepts"]["9_asserting_difference"]
    assert entry["yardstick"] == "`distinct` = true."
    assert set(entry) == {"yardstick", "top_level_non_trivial", "replies_non_trivial", "all_rows"}
    assert 0 < entry["all_rows"]["unresolved_as_false"]["ht_estimate"] < 1


def test_human_supplement_columns_are_validated(annotated, tmp_path):
    root, frame, truth = annotated
    supplement_truth = _write_supplement_passes(root, frame)
    blind_set.main(["--annotation-dir", str(root), "--languages", "en", "--seed", "7"])
    blind_set.main(["--annotation-dir", str(root), "--music-audit"])
    _fill_human_files(root, truth, {})
    _fill_human_supplement(root, supplement_truth)
    path = root / "human/blind_labels.csv"
    sheet = pd.read_csv(path, dtype=str, keep_default_na=False)
    sheet.loc[0, "social_kind"] = "ROLLCALL"
    sheet.loc[1, "distinct"] = "maybe"
    sheet.loc[2, SUPPLEMENT_FIELDS] = ""  # supplement not coded
    sheet.to_csv(path, index=False, lineterminator="\n")

    output = tmp_path / "results.json"
    with pytest.raises(SystemExit) as stop:
        _run_estimates(root, output)
    assert stop.value.code == 1 and not output.exists()
    results = _run_estimates(root, output, "--allow-invalid")
    assert results["validation"].get("human_blind_labels", {}).get("violations", 0) == 0
    report = results["supplement"]["validation"]["human_blind_labels"]
    assert report["violations"] == 3
    joined = "\n".join(report["examples"])
    assert "social_kind='ROLLCALL'" in joined and "distinct='maybe'" in joined
    assert f"item {sheet.item_id[2]} not coded" in joined
    human = results["supplement"]["agreement"]["human_vs_consensus"]
    assert human["all"]["distinct"]["n_items"] == 147

    sheet.drop(columns=["voices_pseudo"]).to_csv(path, index=False, lineterminator="\n")
    with pytest.raises(SystemExit, match="lacks columns"):
        _run_estimates(root, output, "--allow-invalid")


def test_missing_supplement_batches_are_reported(annotated, tmp_path):
    root, frame, _ = annotated
    _write_supplement_passes(root, frame, pass_c=False)
    (root / "labels_v2/pass_b/batch_01.jsonl").unlink()
    output = tmp_path / "results.json"
    with pytest.raises(SystemExit):
        _run_estimates(root, output)
    supplement = _run_estimates(root, output, "--allow-invalid")["supplement"]
    assert supplement["inputs"]["batches_absent"]["pass_b"] == ["batch_01.jsonl"]
    assert supplement["inputs"]["pass_c"] is False
    assert supplement["validation"]["pass_b"]["violations"] == 100  # items not coded
    assert supplement["consensus"]["fields"]["distinct"]["unresolved"] == 100


# --- make_pass_c_v2.py ----------------------------------------------------------


def test_make_pass_c_v2_writes_the_disagreements_in_rater_format(annotated):
    root, frame, _ = annotated
    truth = _write_supplement_passes(root, frame, pass_c=False)
    pass_b = {}
    for path in sorted((root / "labels_v2/pass_b").glob("*.jsonl")):
        for line in path.read_text().splitlines():
            record = json.loads(line)
            pass_b[record["item_id"]] = record
    disputed = {item for item in truth if truth[item] != pass_b[item]}

    make_pass_c_v2.main(["--annotation-dir", str(root), "--batch-size", "25"])
    output = root / "batches_v2/pass_c"
    batches = [path.read_text().splitlines() for path in sorted(output.glob("*.jsonl"))]
    records = [json.loads(line) for batch in batches for line in batch]
    assert {record["item_id"] for record in records} == disputed
    assert len(records) == len(disputed)
    assert all(len(batch) <= 25 for batch in batches)
    assert max(map(len, batches)) - min(map(len, batches)) <= 1
    assert set(records[0]) == {"item_id", "song_title", "artists", "text", "is_reply",
                               "parent_text"}
    with pytest.raises(SystemExit):
        make_pass_c_v2.main(["--annotation-dir", str(root)])

    (root / "labels_v2/pass_a/batch_02.jsonl").unlink()
    with pytest.raises(SystemExit):
        make_pass_c_v2.main(["--annotation-dir", str(root), "--force"])
