"""circularity_sheet.py on synthetic data: the draw, the key, the analysis and the tag guard."""

import json
import re
import subprocess
from pathlib import Path

import pandas as pd
import pytest
from scipy.stats import beta

import circularity_sheet
from circularity_sheet import Candidate

CONCEPT = "6_belonging_rollcalls"
ROOT = Path(__file__).resolve().parents[1]


def _candidates(concept=CONCEPT, fp=5, fn=3, tp=20, tn=40, unresolved=2, prefix="I"):
    """Synthetic held-out items: (detector, yardstick) per cell, distinct ids and texts."""
    plan = ([(True, False)] * fp + [(False, True)] * fn + [(True, True)] * tp
            + [(False, False)] * tn + [(True, None)] * unresolved)
    return [
        Candidate(
            item_id=f"{prefix}{number:04d}",
            concept=concept,
            detector=detector,
            yardstick=yardstick,
            half_weight=1.5 + number % 3,
            comment={"song_title": "Song", "artists": "Artist", "is_reply": number % 2 == 0,
                     "parent_text": "parent" if number % 2 == 0 else None,
                     "text": f"comment {prefix}{number}"},
        )
        for number, (detector, yardstick) in enumerate(plan)
    ]


# --- The draw ----------------------------------------------------------------------


def test_sheet_composition_and_balance():
    sheet, key = circularity_sheet.draw_sheet(_candidates(), seed=7)
    on_sheet = key[key.id != ""]
    assert on_sheet.cell.value_counts().to_dict() == {
        "detector_only": 5, "yardstick_only": 3, "both": 3, "neither": 5}
    assert len(sheet) == 16 == 2 * 8  # disagreements plus as many agreements
    assert (on_sheet.detector == "true").sum() == len(sheet) / 2
    sampled = on_sheet[on_sheet.cell.isin(["both", "neither"])]
    assert sampled.groupby("cell").cell_items.first().to_dict() == {"both": 20, "neither": 40}
    assert (sampled.cell_drawn == sampled.cell.map({"both": 3, "neither": 5})).all()


def test_small_agreeing_cell_is_taken_whole(capsys):
    _, key = circularity_sheet.draw_sheet(_candidates(fn=4, tp=2), seed=7)
    both = key[key.cell == "both"]
    assert len(both) == 2 and (both.cell_items == 2).all() and (both.cell_drawn == 2).all()
    assert "fewer than the 4 wanted" in capsys.readouterr().err


def test_sheet_leaks_nothing():
    candidates = _candidates()
    sheet, key = circularity_sheet.draw_sheet(candidates, seed=7)
    assert list(sheet.columns) == circularity_sheet.SHEET_COLUMNS
    assert (sheet.answer == "").all() and (sheet.unsure == "").all()
    assert sheet.id.str.fullmatch(r"C\d{2}").all() and sheet.id.is_unique
    assert list(sheet.id) == sorted(sheet.id)  # ids follow the shuffled order
    assert set(sheet.question) == {circularity_sheet.QUESTIONS[CONCEPT]}
    item_ids = {c.item_id for c in candidates}
    assert not item_ids & set(sheet.astype(str).to_numpy().ravel())
    # The rows are shuffled: cells are not grouped in sheet order.
    cells = key.set_index("id").loc[sheet.id, "cell"].tolist()
    assert cells != sorted(cells, key=["detector_only", "yardstick_only", "both",
                                       "neither"].index)


def test_key_is_complete():
    candidates = _candidates()
    sheet, key = circularity_sheet.draw_sheet(candidates, seed=7)
    on_sheet = key[key.id != ""]
    assert sorted(on_sheet.id) == sorted(sheet.id)
    assert list(key.columns) == circularity_sheet.KEY_COLUMNS
    by_id = {c.item_id: c for c in candidates}
    disagreeing = {c.item_id for c in candidates
                   if c.yardstick is not None and c.detector != c.yardstick}
    assert disagreeing <= set(on_sheet.item_id)
    unresolved = key[key.id == ""]
    assert set(unresolved.item_id) == {c.item_id for c in candidates if c.yardstick is None}
    assert (unresolved.cell == "unresolved_yardstick").all()
    assert (unresolved.yardstick == "unresolved").all()
    for row in on_sheet.itertuples(index=False):
        candidate = by_id[row.item_id]
        assert row.detector == str(candidate.detector).lower()
        assert row.yardstick == str(candidate.yardstick).lower()
        assert row.cell == circularity_sheet.cell_of(candidate.detector, candidate.yardstick)
        assert float(row.half_weight) == candidate.half_weight
        text = sheet.loc[sheet.id == row.id, "text"].item()
        assert text == candidate.comment["text"]


def test_draw_is_deterministic():
    first = circularity_sheet.draw_sheet(_candidates(), seed=7)
    second = circularity_sheet.draw_sheet(list(reversed(_candidates())), seed=7)
    other = circularity_sheet.draw_sheet(_candidates(), seed=8)
    for a, b in zip(first, second):
        pd.testing.assert_frame_equal(a, b)
    assert not first[1].equals(other[1])


def test_several_concepts_share_one_shuffled_sheet(monkeypatch):
    monkeypatch.setitem(circularity_sheet.QUESTIONS, "7_fans_promoting", "Is it a campaign?")
    candidates = _candidates() + _candidates("7_fans_promoting", fp=2, fn=2, prefix="J")
    sheet, key = circularity_sheet.draw_sheet(candidates, seed=7)
    assert key[key.id != ""].groupby("concept").size().to_dict() == {
        CONCEPT: 16, "7_fans_promoting": 8}
    assert sheet.id.is_unique and len(sheet) == 24


def test_concept_without_question_is_refused():
    with pytest.raises(SystemExit, match="has no question"):
        circularity_sheet.draw_sheet(_candidates("3_recognition_resemblance"), seed=7)


def test_covered_concepts_read_the_tier():
    evaluation = {"concepts": {
        "a": {"tier": {"tier": "A"}}, "b": {"tier": {"tier": "B"}}, "c": {"tier": {"tier": "C"}},
        "d": {"yardstick_gate": {"scored": False}},
    }}
    assert circularity_sheet.covered_concepts(evaluation) == ["a", "b"]


def test_readme_section_quotes_the_concept_definition():
    doc = (ROOT / "docs" / "concepts.md").read_text(encoding="utf-8")
    section = circularity_sheet.readme_section([CONCEPT], doc, rows=16)
    assert section.startswith("## Circularity check\n")
    assert "circularity_answers.csv" in section and "circularity_key.csv" in section
    assert "A comment that asks who is present or still listening" in section
    assert "A bare `me` under a parent that is not a roll-call prompt." in section
    assert "Yardstick" not in section and "MODE" not in section


# --- The analysis ------------------------------------------------------------------


def _hand_key() -> pd.DataFrame:
    rows = [
        # id, item, cell, detector, yardstick, cell_items, cell_drawn, half_weight
        ("C1", "D1", "detector_only", "true", "false", 2, 2, "2.0"),
        ("C2", "D2", "detector_only", "true", "false", 2, 2, "1.0"),
        ("C3", "Y1", "yardstick_only", "false", "true", 1, 1, "1.0"),
        ("C4", "B1", "both", "true", "true", 10, 1, "1.0"),
        ("C5", "N1", "neither", "false", "false", 20, 2, "3.0"),
        ("C6", "N2", "neither", "false", "false", 20, 2, "1.0"),
        ("", "U1", "unresolved_yardstick", "true", "unresolved", "", "", "1.0"),
    ]
    return pd.DataFrame(
        [{"id": i, "item_id": item, "concept": CONCEPT, "detector": d, "yardstick": y,
          "cell": cell, "cell_items": str(n), "cell_drawn": str(k), "half_weight": w}
         for i, item, cell, d, y, n, k, w in rows],
        columns=circularity_sheet.KEY_COLUMNS,
    )


_HAND_ANSWERS = {  # id: (answer, unsure)
    "C1": (True, False), "C2": (False, True), "C3": (False, False),
    "C4": (True, False), "C5": (False, False), "C6": (True, False),
}


def _clopper_pearson(k, n):
    lower = beta.ppf(0.025, k, n - k + 1) if k else 0.0
    upper = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return pytest.approx(lower, abs=1e-6), pytest.approx(upper, abs=1e-6)


def test_analysis_on_a_hand_computed_case():
    answers = {i: {"answer": a, "unsure": u} for i, (a, u) in _HAND_ANSWERS.items()}
    report = circularity_sheet.analyze_answers(_hand_key(), answers, {"concepts": {}})
    result = report["concepts"][CONCEPT]
    assert result["sheet_items"] == {"detector_only": 2, "yardstick_only": 1, "both": 1,
                                     "neither": 2}
    assert result["marked_unsure"]["detector_only"] == 1
    assert result["unresolved_yardstick_left_out"] == 1

    sides = result["disagreements"]["sides_with_detector"]
    assert (sides["detector_only"]["numerator"], sides["detector_only"]["denominator"]) == (1, 2)
    assert (sides["yardstick_only"]["numerator"], sides["yardstick_only"]["denominator"]) == (1, 1)
    assert (sides["all"]["numerator"], sides["all"]["denominator"]) == (2, 3)
    assert sides["all"]["estimate"] == pytest.approx(2 / 3, abs=1e-6)
    assert (sides["all"]["lower"], sides["all"]["upper"]) == _clopper_pearson(2, 3)
    certain = result["disagreements"]["sides_with_detector_excluding_unsure"]
    assert (certain["all"]["numerator"], certain["all"]["denominator"]) == (2, 2)

    agree = result["agreements"]["agrees_with_both"]
    assert (agree["both"]["numerator"], agree["both"]["denominator"]) == (1, 1)
    assert (agree["neither"]["numerator"], agree["neither"]["denominator"]) == (1, 2)
    assert (agree["all"]["lower"], agree["all"]["upper"]) == _clopper_pearson(2, 3)

    # Weights: D1 2, D2 1, Y1 1, B1 1*10/1 = 10, N1 3*20/2 = 30, N2 1*20/2 = 10.
    scores = result["precision_recall_indicative"]
    assert scores["with_yardstick_same_items"] == {
        "precision": pytest.approx(10 / 13, abs=1e-6), "recall": pytest.approx(10 / 11, abs=1e-6)}
    assert scores["with_human_answer"] == {  # human yes: D1, B1, N2
        "precision": pytest.approx(12 / 13, abs=1e-6), "recall": pytest.approx(12 / 22, abs=1e-6)}


def _write_answers(path: Path, rows: list[tuple]) -> None:
    pd.DataFrame(rows, columns=["id", "answer", "unsure"]).to_csv(path, index=False)


def test_answers_are_checked(tmp_path):
    path = tmp_path / "answers.csv"
    _write_answers(path, [("C1", "YES ", ""), ("C2", "no", "yes"), ("C3", "0", "x"),
                          ("C3", "1", ""), ("C9", "yes", ""), ("C4", "", "")])
    with pytest.raises(SystemExit) as stop:
        circularity_sheet.read_answers(path, ["C1", "C2", "C3", "C4", "C5"])
    message = str(stop.value)
    assert "unsure 'x' is not yes, no or empty" in message
    assert "C3 appears more than once" in message
    assert "'C9' is not on the sheet" in message
    assert "C4: answer '' is not yes or no" in message
    assert "id C5 has no row" in message
    _write_answers(path, [("C1", "YES ", ""), ("C2", "no", "yes")])
    assert circularity_sheet.read_answers(path, ["C1", "C2"]) == {
        "C1": {"answer": True, "unsure": False}, "C2": {"answer": False, "unsure": True}}


def test_analyze_without_answers_stops_clearly(tmp_path):
    with pytest.raises(SystemExit, match="circularity_answers.csv not found"):
        circularity_sheet.analyze(circularity_sheet._Paths(tmp_path))


# --- The tag guard and the whole command -------------------------------------------


def _git(root: Path, *arguments: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=test", "-c", "user.email=test@example.com",
         "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *arguments],
        check=True, capture_output=True,
    )


@pytest.fixture
def repository(tmp_path):
    """A git repository with detectors/ tagged detectors-v1 and the files the sheet reads."""
    (tmp_path / "detectors").mkdir()
    (tmp_path / "detectors" / "patterns.py").write_text("PATTERN = 'x'\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "concepts.md").write_text(
        "# Concepts\n\n### 6. Belonging and roll-calls\n\n#### Claim\n\nC.\n\n#### Counts\n\n"
        "A comment that asks who is present.\n\n#### Does not count\n\n- A bare `me`.\n\n"
        "#### Yardstick\n\nY.\n\n### 7. Fans\n\n#### Counts\n\nOther.\n", encoding="utf-8")
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "detector_eval.json").write_text(json.dumps({"concepts": {
        CONCEPT: {"tier": {"tier": "A"}, "groups": {"all": {
            "precision": {"estimate": 0.8}, "recall": {"estimate": 0.9}}}},
        "7_fans_promoting": {"tier": {"tier": "C"}},
    }}), encoding="utf-8")
    (tmp_path / "annotation" / "human").mkdir(parents=True)
    (tmp_path / "annotation" / "human" / "README.md").write_text(
        "# Human coding\n\nExisting text.\n", encoding="utf-8")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "synthetic")
    _git(tmp_path, "tag", circularity_sheet.SEAL_TAG)
    return tmp_path


def test_tag_guard(repository):
    circularity_sheet._require_frozen_detectors(repository)
    patterns = repository / "detectors" / "patterns.py"
    patterns.write_text("PATTERN = 'y'\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="detectors/ differs from the tag detectors-v1"):
        circularity_sheet.main(["sheet", "--root", str(repository)])
    with pytest.raises(SystemExit, match="detectors/ differs"):
        circularity_sheet.main(["analyze", "--root", str(repository)])
    _git(repository, "commit", "-qam", "changed after the tag")  # committed changes count too
    with pytest.raises(SystemExit, match="1 changed"):
        circularity_sheet._require_frozen_detectors(repository)
    _git(repository, "revert", "--no-edit", "HEAD")
    circularity_sheet._require_frozen_detectors(repository)
    (repository / "detectors" / "extra.py").write_text("", encoding="utf-8")
    with pytest.raises(SystemExit, match="1 untracked"):
        circularity_sheet._require_frozen_detectors(repository)
    (repository / "detectors" / "extra.py").unlink()
    (repository / "unrelated.txt").write_text("elsewhere", encoding="utf-8")
    circularity_sheet._require_frozen_detectors(repository)  # only detectors/ matters
    _git(repository, "tag", "-d", circularity_sheet.SEAL_TAG)
    with pytest.raises(SystemExit, match="git could not compare"):
        circularity_sheet._require_frozen_detectors(repository)


def test_sheet_then_analyze_end_to_end(repository, monkeypatch):
    seen = []

    def fake_candidates(paths, concepts):
        seen.append(concepts)
        return _candidates()

    monkeypatch.setattr(circularity_sheet, "_held_out_candidates", fake_candidates)
    circularity_sheet.main(["sheet", "--root", str(repository), "--seed", "3"])
    assert seen == [[CONCEPT]]  # Tier A only here; the Tier C concept is not drawn
    human = repository / "annotation" / "human"
    sheet = pd.read_csv(human / "circularity_sheet.csv", dtype=str, keep_default_na=False)
    key_text = (human / "circularity_key.csv").read_text(encoding="utf-8")
    readme = (human / "README.md").read_text(encoding="utf-8")
    assert readme.startswith("# Human coding\n\nExisting text.\n\n## Circularity check\n")
    assert "16 comments" in readme and "A bare `me`." in readme and "Y." not in readme

    with pytest.raises(SystemExit, match="drawn once"):
        circularity_sheet.main(["sheet", "--root", str(repository), "--seed", "3"])
    circularity_sheet.main(["sheet", "--root", str(repository), "--seed", "3", "--force"])
    assert (human / "circularity_key.csv").read_text(encoding="utf-8") == key_text
    assert (human / "README.md").read_text(encoding="utf-8") == readme  # appended once

    key = pd.read_csv(human / "circularity_key.csv", dtype=str, keep_default_na=False)
    cell = dict(zip(key.id, key.cell))
    answers = sheet[["id", "answer", "unsure"]].copy()
    answers["answer"] = [  # always side with the detector; agree on agreements
        "yes" if cell[i] in ("detector_only", "both") else "no" for i in answers.id]
    answers.to_csv(human / "circularity_answers.csv", index=False)
    circularity_sheet.main(["analyze", "--root", str(repository)])
    results = json.loads((repository / "reports" / "circularity_results.json").read_text())
    result = results["concepts"][CONCEPT]
    assert result["disagreements"]["sides_with_detector"]["all"]["estimate"] == 1.0
    assert result["agreements"]["agrees_with_both"]["all"]["estimate"] == 1.0
    assert result["unresolved_yardstick_left_out"] == 2
    assert result["held_out_scores_at_tag"]["precision"] == 0.8
    assert re.search(r"indicative", result["precision_recall_indicative"]["label"])
