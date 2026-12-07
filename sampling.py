"""Draw the stratified probability sample for the annotation study.

Running ``python sampling.py`` regenerates everything under ``annotation/``
deterministically from the frozen corpus, the lexicon file and the seed.

Design (fixed before labelling):

* Stratum R: every comment matched by the regex pipeline, taken with
  certainty (weight 1).
* All other comments are split by level (top-level / reply) and band
  (trivial / ordinary / high-prior) into six strata, each sampled
  systematically after sorting by song, script group and cid.
* Weights are N_h / n_h, so the sample's weights sum to the corpus size.
* A 60-row pilot set is drawn from rows outside the sample, unweighted.
"""

import argparse
import hashlib
import json
import math
import unicodedata
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import regex
import yaml

from analysis import LABELS, build_frame

ROOT = Path(__file__).resolve().parent
DEFAULT_SEED = 20261118
LENGTH_PERCENTILE = 95
PILOT_PER_CELL = 10
BATCH_SIZE = 100
REGEX_STRATUM = "R"
LEVELS = ("top", "reply")
BANDS = ("trivial", "ordinary", "high_prior")
ALLOCATION = {
    ("top", "trivial"): 50,
    ("top", "ordinary"): 500,
    ("top", "high_prior"): 300,
    ("reply", "trivial"): 50,
    ("reply", "ordinary"): 530,
    ("reply", "high_prior"): 300,
}
SCRIPT_GROUPS = (
    "latin",
    "hangul",
    "cjk_kana",
    "cyrillic",
    "arabic",
    "thai",
    "devanagari",
    "other",
)
RATER_KEYS = ("item_id", "song_title", "artists", "text", "is_reply", "parent_text")
SAMPLE_COLUMNS = [
    "item_id",
    "cid",
    "stratum",
    "level",
    "band",
    "script_group",
    "song_title",
    "weight",
    "regex_labels",
]
PILOT_COLUMNS = ["item_id", "cid", "cell", "level", "band", "script_group", "song_title"]

# Every random choice uses its own generator derived from (seed, stream), so
# changing one step (e.g. the pilot) never shifts the draws of another.
_STREAMS = {"sample": 0, "pilot": 1, "item_ids": 2, "pilot_ids": 3, "pass_a": 4, "pass_b": 5}
_URL_RE = regex.compile(r"https?://\S+|www\.\S+", regex.IGNORECASE)
_MENTION_RE = regex.compile(r"@[\w.\-]+")
_UNSPACED_SCRIPT_RE = regex.compile(r"[\p{Hangul}\p{Han}\p{Hiragana}\p{Katakana}\p{Thai}]")
_SCRIPT_PATTERNS = [
    ("latin", regex.compile(r"\p{scx=Latin}")),
    ("hangul", regex.compile(r"\p{scx=Hangul}")),
    ("cjk_kana", regex.compile(r"[\p{scx=Han}\p{scx=Hiragana}\p{scx=Katakana}]")),
    ("cyrillic", regex.compile(r"\p{scx=Cyrillic}")),
    ("arabic", regex.compile(r"\p{scx=Arabic}")),
    ("thai", regex.compile(r"\p{scx=Thai}")),
    ("devanagari", regex.compile(r"\p{scx=Devanagari}")),
]


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    records = json.loads(args.dataset.read_text(encoding="utf-8"))
    regex_labels = _regex_labels(args.dataset)
    lexicons = load_lexicons(args.lexicons)
    population, cutoffs = classify_population(records, regex_labels, lexicons)
    sample, strata = draw_sample(population, args.seed)
    pilot, pilot_cells = draw_pilot(population, sample, args.seed)
    sample = _assign_item_ids(sample, args.seed, "item_ids", prefix="I", width=4)
    pilot = _assign_item_ids(pilot, args.seed, "pilot_ids", prefix="P", width=2)
    batch_counts = _write_rater_files(records, sample, pilot, args.seed, args.output)
    _write_keys(sample, pilot, args.output)
    report = _design_report(
        args, population, sample, strata, cutoffs, pilot_cells, batch_counts
    )
    _write_json(args.output / "strata.json", report)
    print(json.dumps({"strata": report["strata"], "warnings": report["warnings"]}, indent=2))


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/comments_merged.json")
    parser.add_argument(
        "--lexicons", type=Path, default=ROOT / "annotation/strata_lexicons.yaml"
    )
    parser.add_argument("--output", type=Path, default=ROOT / "annotation")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    return parser.parse_args(argv)


def _regex_labels(dataset: Path) -> dict[str, list[str]]:
    """Return {cid: matched labels} for comments matching any regex rule."""
    frame = build_frame(dataset)
    labels = {}
    for row in frame.itertuples(index=False):
        matched = [label for label in LABELS if getattr(row, f"rule_{label}")]
        if matched:
            labels[row.comment_id] = matched
    return labels


def load_lexicons(path: Path) -> dict[str, regex.Pattern]:
    """Compile each lexicon in the YAML file into a single matcher."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {
        name: _compile_lexicon(term for terms in by_language.values() for term in terms)
        for name, by_language in raw.items()
    }


def classify_population(
    records: list[dict], regex_labels: dict[str, list[str]], lexicons: dict
) -> tuple[pd.DataFrame, dict]:
    """Assign every corpus row to exactly one stratum.

    Returns the population frame and the length cut-offs used, keyed by level
    and script group.
    """
    by_cid = {record["cid"]: record for record in records}
    unknown = set(regex_labels) - set(by_cid)
    if unknown:
        raise ValueError(f"regex matches not in corpus: {sorted(unknown)[:5]}")

    rows = []
    for record in records:
        cleaned = _strip_urls_and_mentions(record["text"])
        is_trivial = not any(char.isalpha() for char in cleaned)
        parent_criticism = record["reply"] and _matches(
            lexicons["criticism"],
            _strip_urls_and_mentions(by_cid[_parent_cid(record["cid"])]["text"]),
        )
        rows.append(
            {
                "cid": record["cid"],
                "level": "reply" if record["reply"] else "top",
                "song_title": record["song_title"],
                "script_group": "none" if is_trivial else _dominant_script(cleaned),
                "is_trivial": is_trivial,
                "length": len(cleaned.strip()),
                "music": _matches(lexicons["music_vocabulary"], cleaned),
                "parent_criticism": bool(parent_criticism),
                "regex_labels": ";".join(regex_labels.get(record["cid"], [])),
            }
        )
    population = pd.DataFrame(rows)

    in_regex = population.regex_labels != ""
    stratified = ~in_regex & ~population.is_trivial
    cutoffs = _length_cutoffs(population[stratified])
    row_cutoffs = [
        cutoffs[level][script]["cutoff"] if eligible else math.inf
        for level, script, eligible in zip(
            population.level, population.script_group, stratified
        )
    ]
    population["long"] = population.length >= np.array(row_cutoffs)
    high_prior = population.long | population.music | population.parent_criticism
    population["band"] = np.select(
        [in_regex, population.is_trivial, high_prior],
        ["", "trivial", "high_prior"],
        default="ordinary",
    )
    population["stratum"] = np.where(
        in_regex, REGEX_STRATUM, population.level + "_" + population.band
    )
    return population, cutoffs


def draw_sample(population: pd.DataFrame, seed: int) -> tuple[pd.DataFrame, list[dict]]:
    """Take stratum R whole and a systematic sample from every other stratum.

    Returns the sample with a ``weight`` column and one summary dict per stratum.
    """
    rng = _rng(seed, "sample")
    parts, strata, weights = [], [], {}
    for stratum, allocation in [(REGEX_STRATUM, None)] + [
        (f"{level}_{band}", n) for (level, band), n in ALLOCATION.items()
    ]:
        members = population[population.stratum == stratum]
        size = len(members)
        drawn = members if allocation is None else _systematic_sample(members, allocation, rng)
        weight = weights[stratum] = Fraction(size, len(drawn)) if size else None
        parts.append(drawn.assign(weight=float(weight or 0)))
        strata.append(
            {
                "stratum": stratum,
                "N_h": size,
                "allocation": allocation if allocation is not None else size,
                "n_h": len(drawn),
                "weight": float(weight) if size else None,
                "weight_exact": f"{weight.numerator}/{weight.denominator}" if size else None,
                "census": len(drawn) == size,
            }
        )
    sample = pd.concat(parts, ignore_index=True)

    if sum(s["N_h"] for s in strata) != len(population):
        raise RuntimeError("strata do not partition")
    if not sample.cid.is_unique:
        raise RuntimeError("a comment was drawn twice")
    exact_total = sum(weights[stratum] for stratum in sample.stratum)
    if exact_total != len(population):
        raise RuntimeError("weights do not sum to N")
    float_total = math.fsum(sample.weight)
    if not math.isclose(float_total, len(population), rel_tol=0, abs_tol=1e-6):
        raise RuntimeError(f"floating weights sum to {float_total}, expected {len(population)}")
    return sample, strata


def draw_pilot(
    population: pd.DataFrame, sample: pd.DataFrame, seed: int
) -> tuple[pd.DataFrame, dict]:
    """Draw PILOT_PER_CELL rows per level x band cell from rows outside the sample."""
    rng = _rng(seed, "pilot")
    available = population[~population.cid.isin(sample.cid)]
    parts, cells = [], {}
    for level, band in ALLOCATION:
        cell = f"{level}_{band}"
        members = available[available.stratum == cell]
        drawn = _systematic_sample(members, PILOT_PER_CELL, rng)
        parts.append(drawn.assign(cell=cell))
        cells[cell] = {"available": len(members), "n": len(drawn)}
    return pd.concat(parts, ignore_index=True), cells


def _systematic_sample(members: pd.DataFrame, n: int, rng: np.random.Generator) -> pd.DataFrame:
    """Systematic sample of n rows with a random start and interval N / n.

    Integer form of the fractional-interval method: with start r drawn
    uniformly from {0, ..., N-1}, position i is floor((r + i * N) / n). Each
    row is then selected with probability exactly n / N, and positions are
    distinct because the interval N / n is at least 1. If n >= N the whole
    stratum is returned.
    """
    ordered = members.sort_values(["song_title", "script_group", "cid"], kind="stable")
    size = len(ordered)
    if n >= size:
        return ordered
    start = int(rng.integers(size))
    positions = (start + np.arange(n, dtype=np.int64) * size) // n
    return ordered.iloc[positions]


def _assign_item_ids(
    frame: pd.DataFrame, seed: int, stream: str, prefix: str, width: int
) -> pd.DataFrame:
    """Give rows opaque IDs in a seeded random order (IDs encode neither cid nor stratum)."""
    canonical = frame.sort_values(["stratum", "cid"], kind="stable").reset_index(drop=True)
    shuffled = canonical.iloc[_rng(seed, stream).permutation(len(canonical))]
    ids = [f"{prefix}{number:0{width}d}" for number in range(1, len(shuffled) + 1)]
    return shuffled.assign(item_id=ids).reset_index(drop=True)


def _write_rater_files(
    records: list[dict], sample: pd.DataFrame, pilot: pd.DataFrame, seed: int, output: Path
) -> dict[str, int]:
    """Write the blind rater batches for both passes and the pilot file."""
    by_cid = {record["cid"]: record for record in records}
    batch_counts = {}
    for stream in ("pass_a", "pass_b"):
        directory = output / "batches" / stream
        directory.mkdir(parents=True, exist_ok=True)
        for stale in directory.glob("batch_*.jsonl"):
            stale.unlink()
        order = sample.iloc[_rng(seed, stream).permutation(len(sample))]
        starts = range(0, len(order), BATCH_SIZE)
        for number, start in enumerate(starts, start=1):
            batch = order.iloc[start : start + BATCH_SIZE]
            _write_jsonl(
                directory / f"batch_{number:02d}.jsonl",
                [_rater_record(by_cid, row.cid, row.item_id) for row in batch.itertuples()],
            )
        batch_counts[stream] = len(starts)
    (output / "pilot").mkdir(parents=True, exist_ok=True)
    _write_jsonl(
        output / "pilot/pilot.jsonl",
        [_rater_record(by_cid, row.cid, row.item_id) for row in pilot.itertuples()],
    )
    return batch_counts


def _rater_record(by_cid: dict, cid: str, item_id: str) -> dict:
    record = by_cid[cid]
    return {
        "item_id": item_id,
        "song_title": record["song_title"],
        "artists": record["artists"],
        "text": record["text"],
        "is_reply": bool(record["reply"]),
        "parent_text": by_cid[_parent_cid(cid)]["text"] if record["reply"] else None,
    }


def _write_keys(sample: pd.DataFrame, pilot: pd.DataFrame, output: Path) -> None:
    sample[SAMPLE_COLUMNS].to_csv(output / "sample_frame.csv", index=False, lineterminator="\n")
    pilot[PILOT_COLUMNS].to_csv(
        output / "pilot/pilot_frame.csv", index=False, lineterminator="\n"
    )


def _design_report(
    args: argparse.Namespace,
    population: pd.DataFrame,
    sample: pd.DataFrame,
    strata: list[dict],
    cutoffs: dict,
    pilot_cells: dict,
    batch_counts: dict,
) -> dict:
    warnings = [
        f"stratum {s['stratum']} has {s['N_h']} rows, fewer than its allocation "
        f"of {s['allocation']}; all were taken"
        for s in strata
        if s["stratum"] != REGEX_STRATUM and s["N_h"] < s["allocation"]
    ]
    warnings += [
        f"pilot cell {cell} had only {info['available']} rows available"
        for cell, info in pilot_cells.items()
        if info["n"] < PILOT_PER_CELL
    ]
    warnings += [
        f"length cut-off for {level}/{script} rests on only {info['rows']} rows"
        for level, groups in cutoffs.items()
        for script, info in groups.items()
        if info["rows"] < 20
    ]
    return {
        "seed": args.seed,
        "seed_streams": _STREAMS,
        "dataset": {
            "file": args.dataset.name,
            "sha256": _sha256(args.dataset),
            "rows": len(population),
            "top_level_rows": int((population.level == "top").sum()),
            "reply_rows": int((population.level == "reply").sum()),
        },
        "lexicons": {"file": args.lexicons.name, "sha256": _sha256(args.lexicons)},
        "sample_size": len(sample),
        "weight_total": len(population),
        "strata": strata,
        "length_cutoffs": {
            "definition": (
                f"{LENGTH_PERCENTILE}th percentile (numpy linear interpolation) of "
                "character length after removing URLs and @mentions and trimming, "
                "over non-trivial rows outside stratum R, per level and script group; "
                "a row qualifies at or above the cut-off"
            ),
            "by_level": cutoffs,
        },
        "high_prior_criteria": _criteria_counts(population),
        "script_groups": {
            "population": _script_counts(population),
            "sample": _script_counts(sample),
        },
        "pilot": {"per_cell": PILOT_PER_CELL, "cells": pilot_cells},
        "batches": {"batch_size": BATCH_SIZE, **batch_counts},
        "warnings": warnings,
    }


def _criteria_counts(population: pd.DataFrame) -> dict:
    """Rows (outside R, non-trivial) qualifying for high-prior by each criterion."""
    criteria = ["long", "music", "parent_criticism"]
    counts = {}
    for level in LEVELS:
        eligible = population[
            (population.stratum != REGEX_STRATUM)
            & (population.level == level)
            & ~population.is_trivial
        ]
        combinations = eligible[criteria].apply(
            lambda row: "+".join(c for c in criteria if row[c]) or "none", axis=1
        )
        counts[level] = {
            "eligible_rows": len(eligible),
            **{c: int(eligible[c].sum()) for c in criteria},
            "combinations": {k: int(v) for k, v in sorted(combinations.value_counts().items())},
        }
    return counts


def _script_counts(frame: pd.DataFrame) -> dict[str, int]:
    counts = frame.script_group.value_counts()
    return {group: int(counts.get(group, 0)) for group in (*SCRIPT_GROUPS, "none")}


def _length_cutoffs(rows: pd.DataFrame) -> dict:
    return {
        level: {
            script: {
                "cutoff": float(np.percentile(group.length, LENGTH_PERCENTILE)),
                "rows": len(group),
            }
            for script, group in sorted(rows[rows.level == level].groupby("script_group"))
        }
        for level in LEVELS
    }


def _strip_urls_and_mentions(text: str) -> str:
    return _MENTION_RE.sub(" ", _URL_RE.sub(" ", text))


def _parent_cid(cid: str) -> str:
    return cid.split(".", 1)[0]


def _dominant_script(text: str) -> str:
    """Script group holding the most alphabetic characters (ties: SCRIPT_GROUPS order)."""
    counts = dict.fromkeys(SCRIPT_GROUPS, 0)
    for char in text:
        if char.isalpha():
            counts[_script_of(char)] += 1
    return max(SCRIPT_GROUPS, key=lambda group: counts[group])


@lru_cache(maxsize=None)
def _script_of(char: str) -> str:
    for group, pattern in _SCRIPT_PATTERNS:
        if pattern.match(char):
            return group
    return "other"


def _compile_lexicon(terms) -> regex.Pattern:
    """Compile terms into one matcher, following the rules in the YAML header.

    Substring terms (unspaced scripts) and whole-word terms form two
    alternations; the word-boundary checks wrap the second one once rather
    than every term, which keeps matching fast on the full corpus.
    """
    normalised = {_normalise(term) for term in terms}
    substring = sorted(regex.escape(t) for t in normalised if _UNSPACED_SCRIPT_RE.search(t))
    whole_word = sorted(
        _word_pattern(t) for t in normalised if not _UNSPACED_SCRIPT_RE.search(t)
    )
    alternatives = substring
    if whole_word:
        bounded = r"(?<![\w\p{M}])(?:" + "|".join(whole_word) + r")(?![\w\p{M}])"
        alternatives = [bounded, *substring]
    return regex.compile("|".join(alternatives))


def _word_pattern(term: str) -> str:
    """Escape a whole-word term; a trailing `*` on a word makes it a stem."""
    words = [
        regex.escape(word[:-1]) + r"[\w\p{M}]*" if word.endswith("*") else regex.escape(word)
        for word in term.split()
    ]
    return r"\s+".join(words)


def _matches(pattern: regex.Pattern, text: str) -> bool:
    return pattern.search(_normalise(text)) is not None


def _normalise(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def _rng(seed: int, stream: str) -> np.random.Generator:
    return np.random.default_rng([seed, _STREAMS[stream]])


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    lines = [json.dumps(row, ensure_ascii=False) + "\n" for row in rows]
    path.write_text("".join(lines), encoding="utf-8")


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
