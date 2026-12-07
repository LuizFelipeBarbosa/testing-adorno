"""Split the annotated sample into a development half and a held-out half.

The old-regex stratum goes entirely to development. Every other stratum is
halved at random within script group, so the held-out half remains a
probability sample of the comments the old rules did not match.
"""

import argparse
import json
import random
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
REGEX_STRATUM = "R"
DEVELOPMENT = "development"
HELD_OUT = "held_out"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotation", type=Path, default=ROOT / "annotation")
    parser.add_argument("--seed", type=int, default=20261120)
    args = parser.parse_args()

    frame = pd.read_csv(args.annotation / "sample_frame.csv", dtype=str)
    population_sizes = _population_sizes(args.annotation / "strata.json")

    frame["half"] = _assign_halves(frame, args.seed)
    frame["half_weight"] = _half_weights(frame, population_sizes)
    _check(frame, population_sizes)

    split = frame[["item_id", "stratum", "script_group", "half", "half_weight"]]
    split.sort_values("item_id").to_csv(args.annotation / "split.csv", index=False)
    print(split.groupby(["half", "stratum"]).size().unstack(fill_value=0).to_string())


def _population_sizes(strata_path: Path) -> dict[str, int]:
    strata = json.loads(strata_path.read_text(encoding="utf-8"))["strata"]
    return {entry["stratum"]: entry["N_h"] for entry in strata}


def _assign_halves(frame: pd.DataFrame, seed: int) -> pd.Series:
    """Halve each (stratum, script group) cell; odd cells are settled by a coin per cell."""
    rng = random.Random(seed)
    halves = pd.Series(DEVELOPMENT, index=frame.index)
    sampled = frame[frame["stratum"] != REGEX_STRATUM].sort_values("item_id")
    for _, cell in sampled.groupby(["stratum", "script_group"], sort=True):
        positions = list(cell.index)
        rng.shuffle(positions)
        held_out_count = len(positions) // 2
        if len(positions) % 2 == 1 and rng.random() < 0.5:
            held_out_count += 1
        halves.loc[positions[:held_out_count]] = HELD_OUT
    return halves


def _half_weights(frame: pd.DataFrame, population_sizes: dict[str, int]) -> pd.Series:
    """Weight of an item within its own half: stratum size over the half's count in it."""
    half_counts = frame.groupby(["stratum", "half"])["item_id"].transform("size")
    stratum_sizes = frame["stratum"].map(population_sizes)
    return stratum_sizes / half_counts


def _check(frame: pd.DataFrame, population_sizes: dict[str, int]) -> None:
    held_out = frame[frame["half"] == HELD_OUT]
    non_regex_population = sum(
        size for stratum, size in population_sizes.items() if stratum != REGEX_STRATUM
    )
    if (held_out["stratum"] == REGEX_STRATUM).any():
        raise RuntimeError(f"held-out half contains {REGEX_STRATUM} items")
    held_out_total = held_out["half_weight"].sum()
    if abs(held_out_total - non_regex_population) >= 1e-6:
        raise RuntimeError(
            f"held-out half weights sum to {held_out_total}, expected {non_regex_population}"
        )
    development = frame[frame["half"] == DEVELOPMENT]
    development_total = development["half_weight"].sum()
    total_population = sum(population_sizes.values())
    if abs(development_total - total_population) >= 1e-6:
        raise RuntimeError(
            f"development half weights sum to {development_total}, expected {total_population}"
        )


if __name__ == "__main__":
    main()
