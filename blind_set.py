"""Draw the 150 items the human codes blind, once LLM passes A and B exist.

* 110 probability items: a simple random subsample, within each design stratum
  (stratum R excluded), of the eligible sampled items. 15 come from the trivial
  strata, 50 from ordinary and 45 from high-prior, each band's total split
  between top-level and reply in proportion to the sample's own counts in
  those strata (largest remainder; an exact tie is broken by a seeded coin).
  Each item's selection probability within its stratum is recorded.
* 40 targeted items: drawn at random from the remaining eligible non-R items
  that either pass coded MUSIC 2 or 3, stance NEG or MIXED, relation DISMISS or
  BOTH, or attacks_person true. If fewer qualify, all are taken and the rest
  are filled at random from the remaining eligible non-R items (group "fill").

An item is eligible if both passes' ``language`` is one the human reads or
``und``. Outputs go to ``annotation/human/``: ``blind_sheet.csv`` (shuffled, no
labels, strata or groups; an empty column for each v1 code and each supplement
code of docs/codebook_v2_supplement.md) and ``blind_key.csv`` (not for the human).
The draw uses only the v1 passes, so adding columns leaves the drawn items unchanged.

``--music-audit`` instead writes ``music_audit_sheet.csv``: every item whose
consensus MUSIC is 2 or 3 (passes A, B and C if present), for the non-blind check.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from annotation_data import (
    ANNOTATION_DIR,
    CRITICAL_STANCES,
    REGEX_STRATUM,
    SUPPLEMENT_FIELDS,
    consensus,
    load_frame,
    load_items,
    load_pass,
)

BAND_TOTALS = {"trivial": 15, "ordinary": 50, "high_prior": 45}
TARGETED_SIZE = 40
TEXT_COLUMNS = ["item_id", "song_title", "artists", "is_reply", "parent_text", "text"]
LABEL_COLUMNS = [
    "object", "mode", "music", "elements", "stance", "form", "attacks_person",
    "parent_stance", "relation",
]
SUPPLEMENT_COLUMNS = list(SUPPLEMENT_FIELDS)
KEY_COLUMNS = ["item_id", "group", "stratum", "selection_probability"]
_STREAMS = {"allocation": 0, "probability": 1, "targeted": 2, "fill": 3, "shuffle": 4}


def main(argv: list[str] | None = None) -> None:
    parser = _parser()
    args = parser.parse_args(argv)
    frame = load_frame(args.annotation_dir)
    items = load_items(args.annotation_dir)
    output_dir = args.annotation_dir / "human"
    pass_a = _load_complete_pass(args.annotation_dir, "pass_a", frame)
    pass_b = _load_complete_pass(args.annotation_dir, "pass_b", frame)
    if args.music_audit:
        _write_music_audit_sheet(args.annotation_dir, frame, items, pass_a, pass_b, output_dir)
        return
    if args.languages is None or args.seed is None:
        parser.error("--languages and --seed are required to draw the blind set")
    _refuse_to_redraw(output_dir, args.force)

    eligible = _eligible(frame, pass_a, pass_b, set(args.languages))
    probability = _draw_probability(frame, eligible, args.seed)
    targeted = _draw_targeted(eligible, probability, pass_a, pass_b, args.seed)
    key = pd.concat([probability, targeted], ignore_index=True)
    _write_blind_files(key, items, output_dir, args.seed)
    print(key.groupby(["group", "stratum"]).size().to_string())


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--languages", nargs="+", help="ISO 639-1 codes the human can read")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--annotation-dir", type=Path, default=ANNOTATION_DIR)
    parser.add_argument(
        "--music-audit", action="store_true",
        help="write music_audit_sheet.csv instead of drawing the blind set",
    )
    parser.add_argument("--force", action="store_true", help="overwrite an existing blind sheet")
    return parser


def _load_complete_pass(annotation_dir: Path, name: str, frame: pd.DataFrame) -> dict:
    is_reply = dict(zip(frame.item_id, frame.is_reply))
    labels = load_pass(annotation_dir / "labels" / name, is_reply, complete=True)
    if labels.violations:
        print(f"{name}: {len(labels.violations)} problem(s); fix them first:", file=sys.stderr)
        print("\n".join(labels.violations[:50]), file=sys.stderr)
        raise SystemExit(1)
    return labels.records


def _refuse_to_redraw(output_dir: Path, force: bool) -> None:
    existing = [
        path for path in (output_dir / "blind_sheet.csv", output_dir / "blind_labels.csv")
        if path.exists()
    ]
    if existing and not force:
        names = ", ".join(str(path) for path in existing)
        raise SystemExit(f"{names} already exists; the blind set is drawn once (use --force)")


def _eligible(frame: pd.DataFrame, pass_a: dict, pass_b: dict, languages: set[str]) -> pd.DataFrame:
    readable = languages | {"und"}
    both_readable = [
        pass_a[item]["language"] in readable and pass_b[item]["language"] in readable
        for item in frame.item_id
    ]
    eligible = frame[(frame.stratum != REGEX_STRATUM) & np.array(both_readable, dtype=bool)]
    return eligible.sort_values("item_id").reset_index(drop=True)


def _draw_probability(frame: pd.DataFrame, eligible: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Simple random sample without replacement within each stratum, at its allocation."""
    rng = _rng(seed, "probability")
    parts = []
    for stratum, allocated in _allocation(frame, seed).items():
        pool = eligible[eligible.stratum == stratum]
        if len(pool) < allocated:
            print(
                f"warning: {stratum} has {len(pool)} eligible items, fewer than its "
                f"allocation of {allocated}; all were taken",
                file=sys.stderr,
            )
        parts.append(_simple_random(pool, allocated, rng, "probability"))
    return pd.concat(parts, ignore_index=True)[KEY_COLUMNS]


def _allocation(frame: pd.DataFrame, seed: int) -> dict[str, int]:
    """Split each band's total between top-level and reply by the sample's stratum counts."""
    rng = _rng(seed, "allocation")
    counts = frame.stratum.value_counts()
    allocation = {}
    for band, total in BAND_TOTALS.items():
        strata = [f"{level}_{band}" for level in ("top", "reply")]
        sizes = np.array([counts.get(stratum, 0) for stratum in strata], dtype=float)
        quotas = total * sizes / sizes.sum()
        whole = np.floor(quotas).astype(int)
        # Largest remainder; the random key only matters for exact ties.
        order = np.lexsort((rng.random(len(strata)), -(quotas - whole)))
        whole[order[: total - whole.sum()]] += 1
        allocation.update(zip(strata, whole.tolist()))
    return allocation


def _draw_targeted(
    eligible: pd.DataFrame, probability: pd.DataFrame, pass_a: dict, pass_b: dict, seed: int
) -> pd.DataFrame:
    remaining = eligible[~eligible.item_id.isin(probability.item_id)]
    qualifies = np.array(
        [_is_targeted(pass_a[item]) or _is_targeted(pass_b[item]) for item in remaining.item_id],
        dtype=bool,
    )
    pool, rest = remaining[qualifies], remaining[~qualifies]
    targeted = _simple_random(pool, TARGETED_SIZE, _rng(seed, "targeted"), "targeted")
    fill = _simple_random(rest, TARGETED_SIZE - len(targeted), _rng(seed, "fill"), "fill")
    if len(fill):
        print(f"warning: only {len(targeted)} items qualify as targeted; "
              f"{len(fill)} filled at random", file=sys.stderr)
    return pd.concat([targeted, fill], ignore_index=True)[KEY_COLUMNS]


def _is_targeted(record: dict) -> bool:
    return (
        record["music"] in ("2", "3")
        or record["stance"] in CRITICAL_STANCES
        or record["relation"] in ("DISMISS", "BOTH")
        or record["attacks_person"] is True
    )


def _simple_random(
    pool: pd.DataFrame, n: int, rng: np.random.Generator, group: str
) -> pd.DataFrame:
    take = min(n, len(pool))
    chosen = pool.iloc[np.sort(rng.choice(len(pool), size=take, replace=False))]
    return chosen.assign(group=group, selection_probability=take / len(pool) if take else 0.0)


def _write_blind_files(key: pd.DataFrame, items: dict, output_dir: Path, seed: int) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    order = _rng(seed, "shuffle").permutation(len(key))
    sheet = _text_rows(key.item_id.iloc[order], items)
    for column in LABEL_COLUMNS + SUPPLEMENT_COLUMNS:
        sheet[column] = ""
    _write_csv(sheet, output_dir / "blind_sheet.csv")
    _write_csv(key.sort_values("item_id"), output_dir / "blind_key.csv")


def _write_music_audit_sheet(
    annotation_dir: Path, frame: pd.DataFrame, items: dict, pass_a: dict, pass_b: dict,
    output_dir: Path,
) -> None:
    is_reply = dict(zip(frame.item_id, frame.is_reply))
    pass_c_dir = annotation_dir / "labels" / "pass_c"
    pass_c = load_pass(pass_c_dir, is_reply, complete=False) if pass_c_dir.is_dir() else None
    if pass_c is not None and pass_c.violations:
        print("\n".join(pass_c.violations[:50]), file=sys.stderr)
        raise SystemExit(1)
    values, _ = consensus(frame.item_id, pass_a, pass_b, pass_c.records if pass_c else {})
    audited = sorted(item for item, labels in values.items() if labels["music"] in ("2", "3"))
    sheet = _text_rows(pd.Series(audited, dtype=str), items)
    sheet["consensus_music"] = [values[item]["music"] for item in audited]
    sheet["confirmed"] = ""
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(sheet, output_dir / "music_audit_sheet.csv")
    print(f"{len(audited)} items with consensus MUSIC 2 or 3; pass C present: {pass_c is not None}")


def _text_rows(item_ids: pd.Series, items: dict) -> pd.DataFrame:
    rows = [{column: items[item][column] for column in TEXT_COLUMNS} for item in item_ids]
    return pd.DataFrame(rows, columns=TEXT_COLUMNS)


def _write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, lineterminator="\n")


def _rng(seed: int, stream: str) -> np.random.Generator:
    return np.random.default_rng([seed, _STREAMS[stream]])


if __name__ == "__main__":
    main()
