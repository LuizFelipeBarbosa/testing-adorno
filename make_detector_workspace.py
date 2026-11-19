"""Build detector_workspace/, the directory pattern writers work from.

It holds only what docs/detector_rules.md lets writers see: the unlabelled
corpus, the concept definitions, the two coding guides, the pattern-writing
guide, the title/artist mask table, and a README with the rules. Nothing is read
from reports/, article/ or annotation/. The development items with their codes
are added later by the scoring step (see ``add_development_items``).
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

from detectors.context import parent_cid
from detectors.normalize import listed_songs, mask_table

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
- `development_items.jsonl`: the development items with their codes. Not here
  yet: the scoring step adds it.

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
    (args.output / "README.md").write_text(README.format(rows=len(records)), encoding="utf-8")
    add_development_items(args.output)
    print(f"wrote {args.output} ({len(records)} comments)")


def add_development_items(workspace: Path) -> None:
    """HOOK FOR THE SCORING STEP: write ``workspace / "development_items.jsonl"`` here.

    The scoring step will add the development items (the development half of
    annotation/split.csv) with their consensus codes, one JSON object per line.
    This script must not read annotation/ itself, so until then nothing is written.
    """
    print("development items: not added (left for the scoring step)")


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
