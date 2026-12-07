"""Draw the Portuguese and Korean supplement used to score language-specific detectors.

Running ``python supplement_sampling.py`` regenerates everything under
``annotation/supplement/`` (except the hand-written frame rule it reads)
deterministically from the frozen corpus, the existing sample and pilot keys,
the Portuguese frame rule and the seed.

Design:

* Frames: non-trivial comments outside the main sample and the pilot. The
  Korean frame is every such comment whose dominant script group is Hangul;
  the Portuguese frame is every Latin-script one that satisfies the token rule
  in ``portuguese_frame_rule.yaml``.
* Draw: 300 comments per frame (or the whole frame), split half top-level and
  half replies; a level with fewer rows than its half is taken whole and the
  other level fills the remainder. Each level is sampled systematically after
  sorting by song title and cid.
* Each language x level cell is halved at random into development and
  held-out sets.

These items only score detectors within their own language. They are never
used for corpus-wide prevalence, so they carry no corpus weights.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import regex
import yaml

from sampling import (
    BATCH_SIZE,
    LEVELS,
    RATER_KEYS,
    _dominant_script,
    _normalise,
    _rater_record,
    _sha256,
    _strip_urls_and_mentions,
    _systematic_sample,
    _write_json,
    _write_jsonl,
)

ROOT = Path(__file__).resolve().parent
DEFAULT_SEED = 20261121
PER_LANGUAGE = 300
LANGUAGES = ("pt", "ko")
DEVELOPMENT = "development"
HELD_OUT = "held_out"
KEY_COLUMNS = ["item_id", "cid", "language_frame", "level", "song_title", "half"]
KOREAN_FRAME_RULE = (
    "Comment whose dominant script group (the script holding the most letters, "
    "as computed by sampling.py after removing URLs and @mentions) is Hangul."
)
COMMON_FRAME_RULE = (
    "Both frames contain only non-trivial comments (at least one letter after "
    "removing URLs and @mentions) that are in neither annotation/sample_frame.csv "
    "nor annotation/pilot/pilot_frame.csv."
)

# Same derivation as sampling.py: each random step has its own generator built
# from (seed, stream), so changing one step never shifts the draws of another.
_STREAMS = {"draw_pt": 0, "draw_ko": 1, "halves": 2, "item_ids": 3, "pass_a": 4, "pass_b": 5}
_TOKEN_RE = regex.compile(r"[\p{L}\p{M}]+")


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    records = json.loads(args.dataset.read_text(encoding="utf-8"))
    rule = load_portuguese_rule(args.rule)
    already_sampled = _cids_in(args.sample_frame) | _cids_in(args.pilot_frame)
    frames = build_frames(records, already_sampled, rule)
    drawn, allocation = draw_supplement(frames, args.seed, PER_LANGUAGE)
    drawn["half"] = assign_halves(drawn, args.seed)
    supplement = assign_item_ids(drawn, args.seed)
    batch_counts = _write_batches(records, supplement, args.seed, args.output / "batches")
    supplement[KEY_COLUMNS].to_csv(
        args.output / "supplement_frame.csv", index=False, lineterminator="\n"
    )
    report = _design_report(args, rule, frames, supplement, allocation, batch_counts)
    _write_json(args.output / "supplement.json", report)
    print(json.dumps({"frames": report["frames"], "draws": report["draws"]}, indent=2))


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/comments_merged.json")
    parser.add_argument(
        "--sample-frame", type=Path, default=ROOT / "annotation/sample_frame.csv"
    )
    parser.add_argument(
        "--pilot-frame", type=Path, default=ROOT / "annotation/pilot/pilot_frame.csv"
    )
    parser.add_argument(
        "--rule",
        type=Path,
        default=ROOT / "annotation/supplement/portuguese_frame_rule.yaml",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "annotation/supplement")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    return parser.parse_args(argv)


def _cids_in(key_file: Path) -> set[str]:
    return set(pd.read_csv(key_file, dtype=str)["cid"])


def load_portuguese_rule(path: Path) -> dict:
    """Read the token lists (normalised like comment text) and the rule summary."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {
        "strong": frozenset(_normalise(token) for token in raw["strong"]),
        "supporting": frozenset(_normalise(token) for token in raw["supporting"]),
        "summary": raw["summary"],
    }


def looks_portuguese(text: str, rule: dict) -> bool:
    """One strong token, or two distinct supporting tokens (script is checked separately)."""
    tokens = set(_TOKEN_RE.findall(_normalise(_strip_urls_and_mentions(text))))
    return bool(tokens & rule["strong"]) or len(tokens & rule["supporting"]) >= 2


def build_frames(records: list[dict], already_sampled: set[str], rule: dict) -> pd.DataFrame:
    """Return every row of the Portuguese and Korean frames, tagged by language_frame."""
    rows = []
    for record in records:
        if record["cid"] in already_sampled:
            continue
        cleaned = _strip_urls_and_mentions(record["text"])
        if not any(char.isalpha() for char in cleaned):
            continue
        language = _language_frame(record["text"], _dominant_script(cleaned), rule)
        if language is None:
            continue
        rows.append(
            {
                "cid": record["cid"],
                "language_frame": language,
                "level": "reply" if record["reply"] else "top",
                "song_title": record["song_title"],
                "script_group": "hangul" if language == "ko" else "latin",
            }
        )
    return pd.DataFrame(
        rows, columns=["cid", "language_frame", "level", "song_title", "script_group"]
    )


def _language_frame(text: str, script_group: str, rule: dict) -> str | None:
    if script_group == "hangul":
        return "ko"
    if script_group == "latin" and looks_portuguese(text, rule):
        return "pt"
    return None


def draw_supplement(
    frames: pd.DataFrame, seed: int, per_language: int
) -> tuple[pd.DataFrame, dict]:
    """Systematic sample from each language x level cell.

    Within a frame the script group is constant, so the selection helper's
    sort (song title, script group, cid) is the song-title-then-cid order.
    Returns the drawn rows and the {language: {level: n}} allocation used.
    """
    parts, allocation = [], {}
    for language in LANGUAGES:
        frame = frames[frames.language_frame == language]
        sizes = {level: int((frame.level == level).sum()) for level in LEVELS}
        allocation[language] = _level_allocation(sizes, per_language)
        rng = _rng(seed, f"draw_{language}")
        for level in LEVELS:
            members = frame[frame.level == level]
            parts.append(_systematic_sample(members, allocation[language][level], rng))
    drawn = pd.concat(parts, ignore_index=True)
    if not drawn.cid.is_unique:
        raise RuntimeError("a comment was drawn twice")
    return drawn, allocation


def _level_allocation(sizes: dict[str, int], per_language: int) -> dict[str, int]:
    """Half per level; a level smaller than its half is taken whole and the other fills the rest."""
    total = min(per_language, sum(sizes.values()))
    half = total // 2
    if sizes["top"] < half:
        return {"top": sizes["top"], "reply": total - sizes["top"]}
    if sizes["reply"] < total - half:
        return {"top": total - sizes["reply"], "reply": sizes["reply"]}
    return {"top": half, "reply": total - half}


def assign_halves(drawn: pd.DataFrame, seed: int) -> pd.Series:
    """Halve each language x level cell at random; odd cells are settled by a coin per cell."""
    rng = _rng(seed, "halves")
    halves = pd.Series(DEVELOPMENT, index=drawn.index)
    canonical = drawn.sort_values("cid", kind="stable")
    for _, cell in canonical.groupby(["language_frame", "level"], sort=True):
        shuffled = cell.index[rng.permutation(len(cell))]
        held_out_count = len(cell) // 2
        if len(cell) % 2 == 1 and rng.random() < 0.5:
            held_out_count += 1
        halves.loc[shuffled[:held_out_count]] = HELD_OUT
    return halves


def assign_item_ids(drawn: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Give all items opaque IDs S0001... in one seeded shuffle (IDs encode nothing)."""
    canonical = drawn.sort_values(["language_frame", "level", "cid"], kind="stable")
    shuffled = canonical.iloc[_rng(seed, "item_ids").permutation(len(canonical))]
    ids = [f"S{number:04d}" for number in range(1, len(shuffled) + 1)]
    return shuffled.assign(item_id=ids).reset_index(drop=True)


def rater_passes(records: list[dict], supplement: pd.DataFrame, seed: int) -> dict:
    """Rater records for each pass, in that pass's own seeded order."""
    by_cid = {record["cid"]: record for record in records}
    passes = {}
    for name in ("pass_a", "pass_b"):
        order = supplement.iloc[_rng(seed, name).permutation(len(supplement))]
        passes[name] = [_rater_record(by_cid, row.cid, row.item_id) for row in order.itertuples()]
        if not all(tuple(record) == RATER_KEYS for record in passes[name]):
            raise RuntimeError(f"rater records in {name} do not match expected keys {RATER_KEYS}")
    return passes


def _write_batches(
    records: list[dict], supplement: pd.DataFrame, seed: int, directory: Path
) -> dict[str, int]:
    """Write each pass as batch_NN.jsonl files of BATCH_SIZE items, replacing old ones."""
    batch_counts = {}
    for name, rater_records in rater_passes(records, supplement, seed).items():
        pass_directory = directory / name
        pass_directory.mkdir(parents=True, exist_ok=True)
        for stale in pass_directory.glob("batch_*.jsonl"):
            stale.unlink()
        starts = range(0, len(rater_records), BATCH_SIZE)
        for number, start in enumerate(starts, start=1):
            _write_jsonl(
                pass_directory / f"batch_{number:02d}.jsonl",
                rater_records[start : start + BATCH_SIZE],
            )
        batch_counts[name] = len(starts)
    return batch_counts


def _design_report(
    args: argparse.Namespace,
    rule: dict,
    frames: pd.DataFrame,
    supplement: pd.DataFrame,
    allocation: dict,
    batch_counts: dict,
) -> dict:
    return {
        "seed": args.seed,
        "seed_streams": _STREAMS,
        "dataset": {"file": args.dataset.name, "sha256": _sha256(args.dataset)},
        "excluded_keys": {
            "main_sample": {"file": args.sample_frame.name, "sha256": _sha256(args.sample_frame)},
            "pilot": {"file": args.pilot_frame.name, "sha256": _sha256(args.pilot_frame)},
        },
        "frame_rules": {
            "common": COMMON_FRAME_RULE,
            "pt": rule["summary"],
            "ko": KOREAN_FRAME_RULE,
            "portuguese_rule_file": {"file": args.rule.name, "sha256": _sha256(args.rule)},
        },
        "frames": _level_counts(frames),
        "draws": {
            language: {
                level: {
                    "allocated": allocation[language][level],
                    **_half_counts(supplement, language, level),
                }
                for level in LEVELS
            }
            for language in LANGUAGES
        },
        "allocation_rule": (
            f"{PER_LANGUAGE} per language (or the whole frame): half top-level and half "
            "replies; a level with fewer rows than its half is taken whole and the "
            "other level fills the remainder; systematic selection with a seeded "
            "random start after sorting by song title then cid"
        ),
        "halving_rule": (
            "each language x level cell shuffled with a seeded generator and split in "
            "half; an odd cell's extra item goes to either half by a seeded coin"
        ),
        "supplement_size": len(supplement),
        "batches": {"batch_size": BATCH_SIZE, **batch_counts},
    }


def _level_counts(frame: pd.DataFrame) -> dict:
    return {
        language: {
            **{
                level: int(((frame.language_frame == language) & (frame.level == level)).sum())
                for level in LEVELS
            },
            "total": int((frame.language_frame == language).sum()),
        }
        for language in LANGUAGES
    }


def _half_counts(supplement: pd.DataFrame, language: str, level: str) -> dict:
    cell = supplement[(supplement.language_frame == language) & (supplement.level == level)]
    return {
        "drawn": len(cell),
        DEVELOPMENT: int((cell.half == DEVELOPMENT).sum()),
        HELD_OUT: int((cell.half == HELD_OUT).sum()),
    }


def _rng(seed: int, stream: str) -> np.random.Generator:
    return np.random.default_rng([seed, _STREAMS[stream]])


if __name__ == "__main__":
    main()
