"""Build third-pass rater batches from the items where passes A and B disagree."""

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COMPARED_FIELDS = [
    "object",
    "mode",
    "music",
    "stance",
    "form",
    "attacks_person",
    "parent_stance",
    "relation",
]


def _read_jsonl_dir(directory: Path) -> dict[str, dict]:
    records = {}
    for path in sorted(directory.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            records[record["item_id"]] = record
    return records


def _disagree(first: dict, second: dict) -> bool:
    if set(first["elements"]) != set(second["elements"]):
        return True
    return any(first[field] != second[field] for field in COMPARED_FIELDS)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotation", type=Path, default=ROOT / "annotation")
    parser.add_argument("--batch-size", type=int, default=90)
    parser.add_argument("--seed", type=int, default=20261119)
    args = parser.parse_args()

    pass_a = _read_jsonl_dir(args.annotation / "labels" / "pass_a")
    pass_b = _read_jsonl_dir(args.annotation / "labels" / "pass_b")
    if pass_a.keys() != pass_b.keys():
        raise SystemExit("passes A and B do not cover the same items")

    disputed = sorted(
        item_id for item_id in pass_a if _disagree(pass_a[item_id], pass_b[item_id])
    )
    random.Random(args.seed).shuffle(disputed)

    rater_items = _read_jsonl_dir(args.annotation / "batches" / "pass_a")
    output = args.annotation / "batches" / "pass_c"
    output.mkdir(parents=True, exist_ok=True)
    for batch_number, start in enumerate(range(0, len(disputed), args.batch_size), 1):
        batch = disputed[start : start + args.batch_size]
        lines = [json.dumps(rater_items[item_id], ensure_ascii=False) for item_id in batch]
        (output / f"batch_{batch_number:02d}.jsonl").write_text(
            "\n".join(lines) + "\n", encoding="utf-8"
        )
    print(f"{len(disputed)} disputed items of {len(pass_a)} written to {output}")


if __name__ == "__main__":
    main()
