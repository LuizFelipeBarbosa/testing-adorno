"""Build detector_workspace/, the directory pattern writers work from.

It holds only what docs/detector_rules.md lets writers see: the unlabelled
corpus, the concept definitions, the two coding guides, the pattern-writing
guide, the title/artist mask table, the development items with their codes, and
a README with the rules. This script reads nothing from reports/, article/ or
annotation/ itself: the development items come from the scoring step
(``evaluate_detectors.development_workspace_items``), which returns development
items only.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

from detectors.context import parent_cid
from detectors.normalize import listed_songs, mask_table
from evaluate_detectors import development_workspace_items

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT / "detector_workspace"
COPIED = [
    "docs/concepts.md",
    "docs/codebook.md",
    "docs/codebook_v2_supplement.md",
    "detectors/WRITING_PATTERNS.md",
]
FORBIDDEN_SOURCES = ("reports", "article", "annotation")

README = """\
# Detector workspace

Built by `make_detector_workspace.py`; do not edit by hand (rebuild instead).
Write patterns in `detectors/cues/*.yaml` in the repository, following
`WRITING_PATTERNS.md` (copied here).

## What is here

- `corpus.jsonl`: all {rows} comments, unlabelled. One JSON object per line with
  `cid`, `song_title`, `artists`, `text` (exactly as posted), `is_reply` and
  `parent_text` (the top-level comment of the thread, for replies).
- `concepts.md`: the 17 concepts. Write each detector from its "Counts" and
  "Does not count" lists and its "Rules that apply to every concept".
- `codebook.md`, `codebook_v2_supplement.md`: the coding guides behind the
  yardstick codes detectors are scored against.
- `title_artist_masks.csv`: the song titles and artist names that normalisation
  replaces with `<title>` and `<artist>` in each song's own comments.
- `development_items.jsonl`: the {main_items} development items of the coded
  sample, one JSON object per line: `item_id`, `cid`, `song_title`, `artists`,
  `text`, `is_reply`, `parent_text`, `language` (the raters' consensus
  language code), `codes` (the consensus v1 and supplement codes; an unresolved
  code shows `{{"unresolved_between": [...]}}`, the values the raters gave) and
  `yardsticks` (per concept: `true`, `false` or `"unresolved"`; unresolved
  items are left out of that concept's scores).
- `supplement_development_items.jsonl`: the same for the {supplement_items}
  development items of the Portuguese and Korean sample, with `language_frame`
  (`pt` or `ko`). Only items whose `language` matches the frame are scored.

## What you may read and run

- Read: this workspace, `detectors/` (where you write), `docs/concepts.md`,
  `docs/codebook.md`, `docs/codebook_v2_supplement.md` and `run_detectors.py`.
- Run: `run_detectors.py`, `python -m detectors.cues`, the detector tests, and
  `python evaluate_detectors.py --half development`. Read its two outputs:
  `reports/generated/detector_eval_development.json` (development scores per
  concept, by level, language and tier condition) and
  `reports/generated/detector_errors_development/<concept>.jsonl` (your false
  positives and false negatives on development items, with the yardstick codes).
- Do not open `annotation/`, `article/` or anything in `reports/` other than
  those two development outputs. Do not run held-out scoring
  (`--half held_out`); it is sealed and run once by the author.

## Rules for pattern writers (from docs/detector_rules.md)

1. You may see the unlabelled corpus, the development items with their codes,
   `concepts.md` and the two coding guides. You may not see held-out codes, the
   sample frame, the split file, `reports/` or `article/`. Do not go looking for
   them in the repository.
2. Detectors are scored against the model raters' consensus codes for the
   concept's yardstick (the "Yardstick" section of each concept). Where the
   concept and the yardstick differ, the detector is still scored against the
   yardstick.
3. Held-out scoring is run once, on the commit tagged `detectors-v1`. A pattern
   changed after that is reported next to the original score, never in place of
   it. Tune on development items only.
4. Scores are given per concept, for top-level comments and replies separately,
   and for English and Spanish separately (Portuguese and Korean from the
   supplement sample). Patterns are attributed to the language they are filed
   under, so file each pattern under the language it is written in.
5. Reporting tiers: A needs precision >= 0.80 and recall >= 0.60 (lower interval
   bounds >= 0.70 and 0.45), at least 30 held-out positives, and English and
   Spanish within 0.10 of each other; B needs the precision condition only; C is
   everything else. Scores are published whatever the tier.
6. Concepts marked "retrieve then verify every hit" get broad retrieval patterns
   whose every hit is then coded by two independent rater passes. Write those
   for recall; precision comes from the coding.
7. The "turning on critics" test does not use a regex to select threads.
8. Code what the comment asserts (negation, concession), check what the cue word
   is about (this song, not a commenter, city, film or other song), and match
   whole words. The loader enforces whole words; negation and target are yours
   to handle in the composite (see `WRITING_PATTERNS.md`).
"""


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/comments_merged.json")
    parser.add_argument("--output", type=Path, default=WORKSPACE)
    args = parser.parse_args(argv)

    records = json.loads(args.dataset.read_text(encoding="utf-8"))
    args.output.mkdir(parents=True, exist_ok=True)
    _write_corpus(args.output / "corpus.jsonl", records)
    for source in COPIED:
        _check_allowed(source)
        shutil.copyfile(ROOT / source, args.output / Path(source).name)
    _write_mask_table(args.output / "title_artist_masks.csv")
    main_items, supplement_items = add_development_items(args.output, records)
    readme = README.format(
        rows=len(records), main_items=main_items, supplement_items=supplement_items
    )
    (args.output / "README.md").write_text(readme, encoding="utf-8")
    print(f"wrote {args.output} ({len(records)} comments)")


def add_development_items(
    workspace: Path, records: list[dict], root: Path = ROOT
) -> tuple[int, int]:
    """Write the development items of the main sample and of the supplement, with their codes.

    ``development_items.jsonl`` and ``supplement_development_items.jsonl``; the rows
    come from the scoring step (reading ``root``/annotation) and hold development
    items only, with their texts from ``records``. Returns how many items each
    file holds.
    """
    main_rows, supplement_rows = development_workspace_items(records, root)
    for name, rows in (
        ("development_items.jsonl", main_rows),
        ("supplement_development_items.jsonl", supplement_rows),
    ):
        with (workspace / name).open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"development items: {len(main_rows)} (main sample), {len(supplement_rows)} (supplement)")
    return len(main_rows), len(supplement_rows)


def _write_corpus(path: Path, records: list[dict]) -> None:
    by_cid = {record["cid"]: record for record in records}
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            parent = parent_cid(record["cid"]) if record["reply"] else None
            row = {
                "cid": record["cid"],
                "song_title": record["song_title"],
                "artists": record["artists"],
                "text": record["text"],
                "is_reply": bool(record["reply"]),
                "parent_text": by_cid[parent]["text"] if parent else None,
            }
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _write_mask_table(path: Path) -> None:
    rows = mask_table(listed_songs())
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _check_allowed(source: str) -> None:
    if Path(source).parts[0] in FORBIDDEN_SOURCES:
        raise ValueError(f"{source}: the workspace must not contain anything from {FORBIDDEN_SOURCES}")


if __name__ == "__main__":
    main()
