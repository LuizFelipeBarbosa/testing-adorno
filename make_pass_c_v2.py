"""Build third-pass rater batches for the supplement codes from the items where passes A and B disagree.

Reads ``annotation/labels_v2/pass_a`` and ``pass_b`` (both must be complete and
valid under docs/codebook_v2_supplement.md), takes every item on which they
differ in any of the five supplement fields, shuffles them with a fixed seed and
writes them, in the rater-facing format of ``annotation/batches/pass_a``, to
``annotation/batches_v2/pass_c/batch_NN.jsonl`` in batches of about
``--batch-size`` items (split evenly). Raters' output goes to
``annotation/labels_v2/pass_c`` under the same file names.
"""

import argparse
import json
import math
import random
import sys
from pathlib import Path

from annotation_data import (
    ANNOTATION_DIR,
    load_frame,
    load_items,
    load_supplement_pass,
    supplement_disagreement_items,
)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--annotation-dir", type=Path, default=ANNOTATION_DIR)
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261120)
    parser.add_argument("--force", action="store_true", help="replace existing pass C batches")
    args = parser.parse_args(argv)

    frame = load_frame(args.annotation_dir)
    pass_a, pass_b = (_load_complete_pass(args.annotation_dir, name, frame)
                      for name in ("pass_a", "pass_b"))
    disputed = sorted(supplement_disagreement_items(pass_a, pass_b, frame.item_id))
    random.Random(args.seed).shuffle(disputed)

    output = args.annotation_dir / "batches_v2" / "pass_c"
    _clear_output(output, args.force)
    items = load_items(args.annotation_dir)
    for number, batch in enumerate(_even_batches(disputed, args.batch_size), start=1):
        lines = [json.dumps(items[item_id], ensure_ascii=False) for item_id in batch]
        (output / f"batch_{number:02d}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(disputed)} disputed items of {len(frame)} written to {output}")


def _load_complete_pass(annotation_dir: Path, name: str, frame) -> dict:
    """The pass's records; stops, naming absent batch files, unless it is complete and valid."""
    directory = annotation_dir / "labels_v2" / name
    is_reply = dict(zip(frame.item_id, frame.is_reply))
    labels = load_supplement_pass(directory, is_reply, complete=True)
    if not labels.violations:
        return labels.records
    expected = {path.name for path in (annotation_dir / "batches" / "pass_a").glob("*.jsonl")}
    present = {path.name for path in directory.glob("*.jsonl")}
    print(f"labels_v2/{name}: {len(labels.violations)} problem(s); fix them first", file=sys.stderr)
    if expected - present:
        print(f"batches absent: {', '.join(sorted(expected - present))}", file=sys.stderr)
    print("\n".join(labels.violations[:50]), file=sys.stderr)
    raise SystemExit(1)


def _clear_output(output: Path, force: bool) -> None:
    existing = sorted(output.glob("*.jsonl")) if output.is_dir() else []
    if existing and not force:
        raise SystemExit(f"{output} already holds {len(existing)} batch file(s) (use --force)")
    for path in existing:
        path.unlink()
    output.mkdir(parents=True, exist_ok=True)


def _even_batches(item_ids: list[str], size: int) -> list[list[str]]:
    """Consecutive batches of near-equal length, none longer than ``size``."""
    if not item_ids:
        return []
    count = math.ceil(len(item_ids) / size)
    bounds = [round(k * len(item_ids) / count) for k in range(count + 1)]
    return [item_ids[start:end] for start, end in zip(bounds, bounds[1:])]


if __name__ == "__main__":
    main()
