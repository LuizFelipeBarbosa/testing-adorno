"""The circularity check of docs/detector_rules.md: the author judges, blind, where detector and yardstick part.

    python circularity_sheet.py sheet      # draw the sheet once (refuses to overwrite)
    python circularity_sheet.py analyze    # after annotation/human/circularity_answers.csv exists

``sheet`` takes, for each concept whose held-out tier (reports/detector_eval.json)
is A or B, every held-out item of the main sample on which the detector and the
yardstick disagree (yardstick resolved), plus as many agreeing held-out items,
drawn at random with a seed: agreeing-positive items ("both") as many as the
yardstick-only items, agreeing-negative items ("neither") as many as the
detector-only items. Items whose yardstick is unresolved are listed in the key
and left off the sheet. The rows are shuffled and given opaque ids. It writes

* annotation/human/circularity_sheet.csv: id, the question, the comment and its
  context, and empty ``answer`` and ``unsure`` columns (nothing about the codes);
* annotation/human/circularity_key.csv: which item each id is, its detector and
  yardstick values and its cell (not for the author);

and appends a "Circularity check" section to annotation/human/README.md with the
concept's "Counts" and "Does not count" wording from docs/concepts.md.

``analyze`` reads the author's answers and writes reports/circularity_results.json.

Detector output is computed by evaluate_detectors' own loaders, never read from
a file. Both subcommands refuse to run if detectors/ in the working tree differs
from the tag ``detectors-v1`` (the patterns scored on held-out): held-out items are
read here, so the patterns must be the frozen ones. Held-out scoring itself is not
run and reports/detector_eval.json is only read.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

import estimates
import evaluate_detectors
from annotation_data import load_items
from detectors.cues import load_cues
from split import HELD_OUT

ROOT = Path(__file__).resolve().parent
SEAL_TAG = evaluate_detectors.SEAL_TAG

# docs/detector_rules.md, "Circularity check": "for each Tier A or B concept".
COVERED_TIERS = ("A", "B")

# One plain question per concept, reworded from the first paragraph of its "Counts"
# section in docs/concepts.md. A concept that reaches a covered tier needs one here.
QUESTIONS = {
    "6_belonging_rollcalls": (
        "Does this comment ask who is here or still listening, answer such a question, say "
        "where the commenter is from or which generation they belong to, or speak as a member "
        "of the fan group?"
    ),
}

SHEET_COLUMNS = [
    "id", "question", "song_title", "artists", "is_reply", "parent_text", "text", "answer",
    "unsure",
]
KEY_COLUMNS = [
    "id", "item_id", "concept", "detector", "yardstick", "cell", "cell_items", "cell_drawn",
    "half_weight",
]
COMMENT_COLUMNS = ["song_title", "artists", "is_reply", "parent_text", "text"]

DISAGREEING_CELLS = ("detector_only", "yardstick_only")
AGREEING_CELLS = ("both", "neither")
UNRESOLVED_CELL = "unresolved_yardstick"
# An agreeing cell is drawn as large as the disagreeing cell named here.
DRAWN_TO_MATCH = {"both": "yardstick_only", "neither": "detector_only"}

README_HEADING = "## Circularity check"
_YES = {"yes", "y", "true", "1"}
_NO = {"no", "n", "false", "0"}
_STREAMS = {"draw": 0, "shuffle": 1}

INTERPRETATIONS = (
    "Concepts: those whose held-out tier in reports/detector_eval.json is A or B, as "
    "docs/detector_rules.md ('Circularity check') says.",
    "Items: the held-out half of the main sample (annotation/split.csv). The Portuguese and "
    "Korean supplement is left out: docs/detector_rules.md uses it only to score patterns in "
    "those languages.",
    "Unresolved yardstick: listed in the key with cell 'unresolved_yardstick' and left off the "
    "sheet, as in held-out scoring.",
    "Agreeing items: 'equal number' is read per concept. The agreeing-positive cell ('both') is "
    "drawn as large as the yardstick-only cell, the agreeing-negative cell ('neither') as large "
    "as the detector-only cell, each by simple random sampling without replacement (a cell too "
    "small is taken whole). The sheet is then exactly half detector-positive; it is half "
    "yardstick-positive only when the two disagreeing cells are the same size.",
    "Answers: 'yes' means the comment is an instance as docs/concepts.md defines it. A "
    "disagreement is decided for the detector when the answer equals the detector's value. "
    "'unsure' does not remove an answer; the disagreement shares are also given without the "
    "items marked unsure.",
    "Intervals: Clopper-Pearson 95% on unweighted counts of sheet items.",
    "Precision and recall with the human answer: Horvitz-Thompson ratios over the sheet items, "
    "each weighted by half_weight (to the comments outside stratum R, as held-out scoring is) "
    "times cell_items / cell_drawn (the inverse of its sampling fraction within its cell; 1 for "
    "disagreements, which are taken whole). Indicative only: the agreeing cells are a sample, "
    "and items whose yardstick is unresolved are left out. The same estimator with the "
    "yardstick in place of the human is given for comparison on the same items.",
)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    paths = _Paths(args.root)
    _require_frozen_detectors(args.root)
    if args.command == "sheet":
        write_sheet(paths, args.seed, args.force)
    else:
        analyze(paths)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("sheet", "analyze"))
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (for tests)")
    parser.add_argument("--seed", type=int, default=estimates.DEFAULT_SEED)
    parser.add_argument("--force", action="store_true", help="overwrite an existing sheet")
    return parser.parse_args(argv)


@dataclass(frozen=True)
class _Paths:
    root: Path

    @property
    def annotation(self) -> Path:
        return self.root / "annotation"

    @property
    def human(self) -> Path:
        return self.annotation / "human"

    @property
    def sheet(self) -> Path:
        return self.human / "circularity_sheet.csv"

    @property
    def key(self) -> Path:
        return self.human / "circularity_key.csv"

    @property
    def answers(self) -> Path:
        return self.human / "circularity_answers.csv"

    @property
    def readme(self) -> Path:
        return self.human / "README.md"

    @property
    def concepts_doc(self) -> Path:
        return self.root / "docs" / "concepts.md"

    @property
    def evaluation(self) -> Path:
        return self.root / "reports" / "detector_eval.json"

    @property
    def results(self) -> Path:
        return self.root / "reports" / "circularity_results.json"

    @property
    def dataset(self) -> Path:
        return self.root / "data" / "comments_merged.json"


# --- The tag guard -----------------------------------------------------------------


def _require_frozen_detectors(repo: Path) -> None:
    """Stop unless detectors/ in the working tree is exactly as tagged detectors-v1."""
    try:
        changed = evaluate_detectors._git(
            repo, "diff", "--name-only", SEAL_TAG, "--", "detectors").split()
        untracked = evaluate_detectors._git(
            repo, "ls-files", "--others", "--exclude-standard", "--", "detectors").split()
    except (subprocess.CalledProcessError, FileNotFoundError) as error:
        raise SystemExit(f"Refused: git could not compare detectors/ with the tag {SEAL_TAG} in "
                         f"{repo} ({error}).")
    if changed or untracked:
        raise SystemExit(
            f"Refused: detectors/ differs from the tag {SEAL_TAG} "
            f"({len(changed)} changed, {len(untracked)} untracked file(s), e.g. "
            f"{(changed + untracked)[:3]}). Held-out items are read only with the patterns "
            f"scored on them (docs/detector_rules.md, 'Scoring')."
        )


# --- sheet -------------------------------------------------------------------------


@dataclass(frozen=True)
class Candidate:
    """One held-out item for one concept."""

    item_id: str
    concept: str
    detector: bool
    yardstick: bool | None  # None: unresolved
    half_weight: float
    comment: dict  # COMMENT_COLUMNS, as the raters saw them


def write_sheet(paths: _Paths, seed: int, force: bool) -> None:
    _refuse_to_redraw(paths, force)
    concepts = covered_concepts(json.loads(paths.evaluation.read_text(encoding="utf-8")))
    if not concepts:
        raise SystemExit(f"No concept has held-out tier {' or '.join(COVERED_TIERS)}: no sheet.")
    candidates = _held_out_candidates(paths, concepts)
    sheet, key = draw_sheet(candidates, seed)

    paths.human.mkdir(parents=True, exist_ok=True)
    _write_csv(sheet, paths.sheet)
    _write_csv(key, paths.key)
    _append_readme_section(paths, concepts, len(sheet))
    print(f"wrote {paths.sheet} ({len(sheet)} rows), {paths.key}; seed {seed}")
    print(key.groupby(["concept", "cell"]).size().to_string())


def covered_concepts(evaluation: dict) -> list[str]:
    """Concepts whose held-out tier is covered, in the order of the evaluation."""
    return [
        concept for concept, entry in evaluation["concepts"].items()
        if entry.get("tier", {}).get("tier") in COVERED_TIERS
    ]


def _refuse_to_redraw(paths: _Paths, force: bool) -> None:
    existing = [path for path in (paths.sheet, paths.answers) if path.exists()]
    if existing and not force:
        names = ", ".join(str(path) for path in existing)
        raise SystemExit(f"{names} already exists; the circularity sheet is drawn once "
                         "(use --force)")


def _held_out_candidates(paths: _Paths, concepts: list[str]) -> list[Candidate]:
    """Every held-out item of the main sample, once per concept, with detector and yardstick."""
    detectors, _ = evaluate_detectors._written_detectors()
    missing = [concept for concept in concepts if concept not in detectors]
    if missing:
        raise SystemExit(f"no written detector for {missing}")
    items = [item for item in evaluate_detectors._load_main_sample(paths.annotation)
             if item.half == HELD_OUT]
    records = json.loads(paths.dataset.read_text(encoding="utf-8"))
    detections = evaluate_detectors._run_detectors(
        records, [item.cid for item in items], {c: detectors[c] for c in concepts}, load_cues()
    )
    comments = load_items(paths.annotation)
    return [
        Candidate(
            item_id=item.item_id,
            concept=concept,
            detector=detections[item.cid].hits[concept],
            yardstick=item.yardsticks[concept],
            half_weight=item.half_weight,
            comment={column: comments[item.item_id][column] for column in COMMENT_COLUMNS},
        )
        for concept in concepts
        for item in items
    ]


def draw_sheet(candidates: list[Candidate], seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The shuffled sheet and its key, from every candidate of the covered concepts."""
    draw_rng = _rng(seed, "draw")
    drawn, unresolved = [], []
    for concept in sorted({candidate.concept for candidate in candidates}):
        if concept not in QUESTIONS:
            raise SystemExit(f"{concept} has no question: write one in QUESTIONS from its "
                             "'Counts' section in docs/concepts.md")
        members = sorted((c for c in candidates if c.concept == concept), key=lambda c: c.item_id)
        unresolved += [c for c in members if c.yardstick is None]
        drawn += _draw_concept(concept, [c for c in members if c.yardstick is not None], draw_rng)

    order = _rng(seed, "shuffle").permutation(len(drawn))
    width = len(str(len(drawn)))
    shuffled = [{**drawn[index], "id": f"C{number:0{width}d}"}
                for number, index in enumerate(order, start=1)]
    sheet = pd.DataFrame(
        [{"id": row["id"], "question": QUESTIONS[row["candidate"].concept],
          **row["candidate"].comment, "answer": "", "unsure": ""} for row in shuffled],
        columns=SHEET_COLUMNS,
    )
    key = pd.DataFrame(
        [_key_row(row["id"], row["candidate"], row["cell_items"], row["cell_drawn"])
         for row in shuffled]
        + [_key_row("", candidate, "", "") for candidate in unresolved],
        columns=KEY_COLUMNS,
    )
    return sheet, key


def _draw_concept(concept: str, resolved: list[Candidate], rng: np.random.Generator) -> list[dict]:
    """Every disagreeing item, and the matching random draw from each agreeing cell."""
    cells = {name: [c for c in resolved if cell_of(c.detector, c.yardstick) == name]
             for name in DISAGREEING_CELLS + AGREEING_CELLS}
    rows = []
    for name in DISAGREEING_CELLS:
        rows += [{"candidate": c, "cell_items": len(cells[name]), "cell_drawn": len(cells[name])}
                 for c in cells[name]]
    for name in AGREEING_CELLS:
        pool, wanted = cells[name], len(cells[DRAWN_TO_MATCH[name]])
        if wanted > len(pool):
            print(f"warning: {concept}: {name} has {len(pool)} items, fewer than the {wanted} "
                  f"wanted; all were taken", file=sys.stderr)
        take = min(wanted, len(pool))
        chosen = np.sort(rng.choice(len(pool), size=take, replace=False))
        rows += [{"candidate": pool[index], "cell_items": len(pool), "cell_drawn": take}
                 for index in chosen]
    return rows


def cell_of(detector: bool, yardstick: bool | None) -> str:
    if yardstick is None:
        return UNRESOLVED_CELL
    if detector != yardstick:
        return "detector_only" if detector else "yardstick_only"
    return "both" if detector else "neither"


def _key_row(sheet_id: str, candidate: Candidate, cell_items, cell_drawn) -> dict:
    return {
        "id": sheet_id,
        "item_id": candidate.item_id,
        "concept": candidate.concept,
        "detector": _flag(candidate.detector),
        "yardstick": "unresolved" if candidate.yardstick is None else _flag(candidate.yardstick),
        "cell": cell_of(candidate.detector, candidate.yardstick),
        "cell_items": cell_items,
        "cell_drawn": cell_drawn,
        "half_weight": repr(candidate.half_weight),
    }


def _flag(value: bool) -> str:
    return "true" if value else "false"


def _append_readme_section(paths: _Paths, concepts: list[str], rows: int) -> None:
    """Append the author's instructions once; an identical section already there is kept."""
    section = readme_section(concepts, paths.concepts_doc.read_text(encoding="utf-8"), rows)
    readme = paths.readme.read_text(encoding="utf-8") if paths.readme.exists() else ""
    if README_HEADING in readme:
        if readme.endswith(section):
            return
        raise SystemExit(f"{paths.readme} already has a '{README_HEADING}' section that differs "
                         "from this sheet's; it is appended only once")
    paths.readme.write_text(readme + _blank_line_after(readme) + section, encoding="utf-8")


def _blank_line_after(text: str) -> str:
    """What to add so that appended text starts after one blank line (nothing is removed)."""
    if not text or text.endswith("\n\n"):
        return ""
    return "\n" if text.endswith("\n") else "\n\n"


def readme_section(concepts: list[str], concepts_doc: str, rows: int) -> str:
    definitions = "\n".join(_definition(concept, concepts_doc) for concept in concepts)
    return f"""{README_HEADING}

A separate blind task, independent of steps 1 and 2. `circularity_sheet.csv` holds {rows} comments, each with one yes/no question (the `question` column). Answer it for the comment in `text`; for a reply (`is_reply` = True), `parent_text` is the comment it answers. Judge by the definitions below, not by what you think a model or a pattern would say.

1. Copy `circularity_sheet.csv` to **`annotation/human/circularity_answers.csv`**.
2. Fill `answer` with `yes` or `no` for every row. If you are unsure, still choose, and write `yes` in `unsure`; otherwise leave `unsure` empty. Do not change `id`; the other columns are not read.
3. Save it as CSV in UTF-8 with the same columns. Every row must appear exactly once.

Until you have finished, do **not** open `annotation/human/circularity_key.csv` (it says which comments are which), any `annotation/labels*` folder or any `annotation/batches*` folder.

{definitions}
Then run, from the repository root:

```
.venv/bin/python circularity_sheet.py analyze
```

It checks the file, stops with a list of problems if a row is missing, repeated or not answered, and writes `reports/circularity_results.json`.
"""


def _definition(concept: str, concepts_doc: str) -> str:
    """The concept's question and its 'Counts' / 'Does not count' text, from docs/concepts.md."""
    number = concept.split("_", 1)[0]
    match = re.search(rf"^### {number}\. (.+?)$(.*?)(?=^### |\Z)", concepts_doc, re.M | re.S)
    if match is None:
        raise SystemExit(f"docs/concepts.md has no section '### {number}.'")
    title, body = match.group(1).strip(), match.group(2)
    return (
        f"### {number}. {title}\n\n"
        f"Question on the sheet: \"{QUESTIONS[concept]}\"\n\n"
        f"**Counts.** {_subsection(body, 'Counts')}\n\n"
        f"**Does not count.**\n\n{_subsection(body, 'Does not count')}\n"
    )


def _subsection(body: str, name: str) -> str:
    match = re.search(rf"^#### {name}\n(.*?)(?=^#### |\Z)", body, re.M | re.S)
    if match is None:
        raise SystemExit(f"docs/concepts.md: a concept section has no '#### {name}'")
    return match.group(1).strip()


# --- analyze -----------------------------------------------------------------------


def analyze(paths: _Paths) -> None:
    if not paths.answers.exists():
        raise SystemExit(
            f"{paths.answers} not found: copy {paths.sheet.name} to {paths.answers.name}, fill "
            f"`answer` for every row (annotation/human/README.md, '{README_HEADING[3:]}'), then "
            "run this again."
        )
    key = pd.read_csv(paths.key, dtype=str, keep_default_na=False)
    on_sheet = key[key.id != ""]
    answers = read_answers(paths.answers, list(on_sheet.id))
    evaluation = json.loads(paths.evaluation.read_text(encoding="utf-8"))
    report = analyze_answers(key, answers, evaluation)
    evaluate_detectors._write_json(paths.results, report)
    print(f"wrote {paths.results}")


def read_answers(path: Path, sheet_ids: list[str]) -> dict[str, dict]:
    """{id: {"answer": bool, "unsure": bool}}; stops with every problem found."""
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing_columns = {"id", "answer", "unsure"} - set(table.columns)
    if missing_columns:
        raise SystemExit(f"{path}: missing column(s) {sorted(missing_columns)}")
    expected, present = set(sheet_ids), set(table.id.str.strip())
    problems, answers, seen = [], {}, set()
    for line, row in enumerate(table.itertuples(index=False), start=2):
        sheet_id = row.id.strip()
        answer, unsure = _yes_no(row.answer), _yes_no(row.unsure, empty=False)
        repeated = sheet_id in seen
        seen.add(sheet_id)
        if sheet_id not in expected:
            problems.append(f"line {line}: id {sheet_id!r} is not on the sheet")
        elif repeated:
            problems.append(f"line {line}: id {sheet_id} appears more than once")
        elif answer is None:
            problems.append(f"line {line}: id {sheet_id}: answer {row.answer!r} is not yes or no")
        elif unsure is None:
            problems.append(f"line {line}: id {sheet_id}: unsure {row.unsure!r} is not yes, no "
                            "or empty")
        else:
            answers[sheet_id] = {"answer": answer, "unsure": unsure}
    problems += [f"id {sheet_id} has no row" for sheet_id in sheet_ids if sheet_id not in present]
    if problems:
        raise SystemExit(f"{path}: {len(problems)} problem(s):\n" + "\n".join(problems[:50]))
    return answers


def _yes_no(value: str, empty: bool | None = None) -> bool | None:
    """True / False for a yes or no; ``empty`` for an empty cell (None: not allowed)."""
    folded = value.strip().lower()
    if not folded:
        return empty
    return True if folded in _YES else False if folded in _NO else None


def analyze_answers(key: pd.DataFrame, answers: dict[str, dict], evaluation: dict) -> dict:
    concepts = {}
    for concept, rows in key.groupby("concept", sort=True):
        judged = [_judged(row, answers[row.id]) for row in rows.itertuples(index=False)
                  if row.id]
        concepts[concept] = {
            "sheet_items": _cell_counts(judged),
            "marked_unsure": _cell_counts([row for row in judged if row["unsure"]]),
            "unresolved_yardstick_left_out": int((rows.cell == UNRESOLVED_CELL).sum()),
            "disagreements": _disagreements(judged),
            "agreements": _agreements(judged),
            "precision_recall_indicative": _precision_recall(judged),
            "held_out_scores_at_tag": _held_out_reference(evaluation, concept),
        }
    return {
        "meta": {
            "rule": "docs/detector_rules.md, 'Circularity check': the author codes, without "
                    "knowing which is which, the held-out items where detector and yardstick "
                    "disagree, mixed with an equal number where they agree; the share of "
                    "disagreements in which the author sides with the detector is reported.",
            "items_answered": len(answers),
            "interpretations": list(INTERPRETATIONS),
        },
        "concepts": concepts,
    }


def _judged(row, answer: dict) -> dict:
    """A key row with the author's answer and its weight back to the held-out half."""
    return {
        "cell": row.cell,
        "detector": row.detector == "true",
        "yardstick": row.yardstick == "true",
        "human": answer["answer"],
        "unsure": answer["unsure"],
        "weight": float(row.half_weight) * int(row.cell_items) / int(row.cell_drawn),
    }


def _cell_counts(rows: list[dict]) -> dict:
    return {cell: sum(row["cell"] == cell for row in rows)
            for cell in DISAGREEING_CELLS + AGREEING_CELLS}


def _disagreements(rows: list[dict]) -> dict:
    """How often the author sides with the detector, by cell and overall, with and without unsure."""
    def sides_with_detector(members: list[dict]) -> dict:
        return evaluate_detectors._exact_ratio(
            sum(row["human"] == row["detector"] for row in members), len(members))

    def by_cell(members: list[dict]) -> dict:
        return {
            "detector_only": sides_with_detector(
                [row for row in members if row["cell"] == "detector_only"]),
            "yardstick_only": sides_with_detector(
                [row for row in members if row["cell"] == "yardstick_only"]),
            "all": sides_with_detector(members),
        }

    disagreeing = [row for row in rows if row["cell"] in DISAGREEING_CELLS]
    return {
        "what": "share of disagreements in which the author's answer equals the detector's "
                "value (the rest side with the yardstick); detector_only: author says yes; "
                "yardstick_only: author says no",
        "sides_with_detector": by_cell(disagreeing),
        "sides_with_detector_excluding_unsure": by_cell(
            [row for row in disagreeing if not row["unsure"]]),
    }


def _agreements(rows: list[dict]) -> dict:
    def agrees(members: list[dict]) -> dict:
        return evaluate_detectors._exact_ratio(
            sum(row["human"] == row["detector"] for row in members), len(members))

    agreeing = [row for row in rows if row["cell"] in AGREEING_CELLS]
    return {
        "what": "share of agreeing items on which the author's answer equals both sources' value",
        "agrees_with_both": {
            "both": agrees([row for row in agreeing if row["cell"] == "both"]),
            "neither": agrees([row for row in agreeing if row["cell"] == "neither"]),
            "all": agrees(agreeing),
        },
    }


def _precision_recall(rows: list[dict]) -> dict:
    def scores(truth: str) -> dict:
        hits = sum(row["weight"] for row in rows if row["detector"])
        positives = sum(row["weight"] for row in rows if row[truth])
        joint = sum(row["weight"] for row in rows if row["detector"] and row[truth])
        return {
            "precision": estimates._num(joint / hits) if hits else None,
            "recall": estimates._num(joint / positives) if positives else None,
        }

    return {
        "label": "indicative: the agreeing items are a sample, weighted back by their sampling "
                 "fraction; no interval is given",
        "weighting": "half_weight x cell_items / cell_drawn (to the comments outside stratum R)",
        "with_human_answer": scores("human"),
        "with_yardstick_same_items": scores("yardstick"),
    }


def _held_out_reference(evaluation: dict, concept: str) -> dict | None:
    entry = evaluation["concepts"].get(concept, {})
    if "groups" not in entry:
        return None
    overall = entry["groups"]["all"]
    return {
        "source": f"reports/detector_eval.json concepts.{concept}.groups.all ({SEAL_TAG})",
        "tier": entry["tier"]["tier"],
        "precision": overall["precision"]["estimate"],
        "recall": overall["recall"]["estimate"],
    }


# --- Shared ------------------------------------------------------------------------


def _write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, lineterminator="\n")


def _rng(seed: int, stream: str) -> np.random.Generator:
    return np.random.default_rng([seed, _STREAMS[stream]])


if __name__ == "__main__":
    main()
