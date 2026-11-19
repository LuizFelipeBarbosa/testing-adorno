"""Sample comment threads for the conversation analysis and analyse their labels.

The thread-level test fixed in docs/dialogue_rules.md, coded with
docs/codebook_dialogue.md, in two stages run at different times:

``sample``
    Every conversation thread (docs/dialogue_rules.md, "Population and
    sample") is placed in a stratum by its number of stored replies and by
    whether its top-level comment was critical in both census passes. A
    stratified random sample of 200 threads and a pilot of 12 others are drawn
    and written, speakers lettered, as rater batches under
    ``annotation/dialogue``.
``analyze``
    Validates the thread labels of passes A and B, measures their agreement,
    derives the emergent indicators, estimates weighted shares among
    conversation threads and applies the decision rule, writing
    ``reports/dialogue_results.json``.

Everything is deterministic given the corpus, the census labels, the thread
labels and the seed. Weighted shares come from ``estimates._Estimator``
(per stratum a Dirichlet posterior with Jeffreys prior; strata taken whole
count exactly), and a code the two passes disagree on is unresolved and counted
both ways, as in estimates.py.
"""

import argparse
import json
import math
import sys
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd

from annotation_data import MUSIC_LEVELS, ROOT, UNRESOLVED, PassLabels
from critic_census import (
    CENSUS_DIR,
    PARENT_TASK,
    _load_corpus,
    _parent_status,
    _read_csv,
    _require_complete,
    _rng,
    _write_batches,
)
from critic_census import _load_labels as _load_census_labels
from estimates import (
    _FALSE,
    _HIGHEST_FIRST,
    _LOWEST_FIRST,
    _OUT,
    _TRUE,
    _YES_NO,
    DEFAULT_BOOTSTRAP,
    DEFAULT_SEED,
    HIGH_MUSIC,
    MIN_DRAWS,
    NOT_COMPUTABLE,
    _bounds,
    _compare,
    _Dimension,
    _equals,
    _Estimator,
    _everything,
    _field_value,
    _NeedsValue,
    _num,
    _sha256,
    _Strict,
)
from sampling import _parent_cid, _write_json, _write_jsonl

DIALOGUE_DIR = ROOT / "annotation" / "dialogue"
RULES = ROOT / "docs" / "dialogue_rules.md"
CODEBOOK = ROOT / "docs" / "codebook_dialogue.md"

MIN_STORED_REPLIES = 3
REPLIES_SHOWN = 25
SAMPLE_SIZE = 200
CRITICAL_SHARE = 60
PILOT_SIZE = 12
BATCH_THREADS = 12
BATCH_COMMENTS = 220
# (name, fewest stored replies, most stored replies or None)
BANDS = (("3-9", 3, 9), ("10-29", 10, 29), ("30+", 30, None))
BAND_NAMES = tuple(name for name, _, _ in BANDS)
INVISIBLE = "​‌‍⁠﻿"

FRAME_COLUMNS = [
    "thread_id", "parent_cid", "stratum", "band", "critical_parent", "stored_replies",
    "replies_shown", "truncated", "weight",
]

SAMPLE_NOTES = (
    "People are identified by channel. 'Written by at least 2 different people' counts the "
    "authors of the stored replies; 'at least one person speaks more than once' counts the "
    "top-level comment and every stored reply.",
    "Critical parent: the top-level comment is NEG or MIXED in both census Task P passes "
    "(critic_census._parent_status).",
    "Allocation: if more than 60 critical-parent threads exist, 60 are spread over bands by "
    "largest remainders. The rest of the 200 is split equally over the three non-critical bands, "
    "a band no larger than its share being taken whole and the remainder re-split; units left "
    "over after equal division go to the bands with the largest populations (ties in band "
    "order). A stratum taken whole is a census (weight 1).",
    "Pilot: threads outside the sample, drawn round-robin over the strata (one per stratum per "
    "round, seeded order within each stratum) until 12 are drawn. With every stratum able to "
    "give two this is exactly two per stratum; strata with no thread left outside the sample "
    "give none and the others make up the number.",
    "Speakers are lettered over the comments shown (top-level comment and first 25 stored "
    "replies), in order of first appearance: A, B, ..., Z, AA, AB, ...",
    "Leading handle: after any leading whitespace or zero-width characters, the longest "
    "author handle of a lettered speaker that the reply text starts with (exact, "
    "case-sensitive). No word boundary is required, because the stored texts often run the "
    "handle into the reply; when the handle is followed directly by a letter or digit, one "
    "space is put after the speaker letter. Handles of people who speak only after reply 25, "
    "and any other text, are left untouched.",
    "Reply order is the stored order (file order of comments_merged.json).",
)

# --- Codebook (docs/codebook_dialogue.md) -----------------------------------

EXCHANGE_CODES = ("PARALLEL", "RESPONSIVE", "SUSTAINED")
TOPIC_CODES = ("SONG", "ARTIST", "VIDEO", "FANS", "INDUSTRY", "OTHER")
MANNER_CODES = ("REASONS", "PERSONAL", "BOTH", "NONE")
REASONS_CODES = ("NONE", "ONE_SIDE", "BOTH_SIDES")
CRITIQUE_CODES = ("SAMENESS", "FALSE_DIFFERENCE", "PROMOTION")
MUSIC_RANK = {"0": 0, "1": 1, "1L": 1, "2": 2, "3": 3}
REASONS_RANK = {code: rank for rank, code in enumerate(REASONS_CODES)}

LABEL_KEYS = (
    "thread_id", "unsure", "exchange", "topic", "disagreement", "manner", "thread_reasons",
    "thread_music", "thread_critique", "single_reasons", "single_music", "single_critique",
)
CHOICE_FIELDS = {
    "exchange": EXCHANGE_CODES,
    "topic": TOPIC_CODES,
    "manner": MANNER_CODES,
    "thread_reasons": REASONS_CODES,
    "thread_music": MUSIC_LEVELS,
    "single_reasons": REASONS_CODES,
    "single_music": MUSIC_LEVELS,
}
BOOLEAN_FIELDS = ("unsure", "disagreement")
LIST_FIELDS = ("thread_critique", "single_critique")
# Fields resolved between passes: one per code for the list fields; ``unsure`` is not used.
CONSENSUS_FIELDS = (
    *CHOICE_FIELDS, "disagreement",
    *(f"{field}.{code}" for field in LIST_FIELDS for code in CRITIQUE_CODES),
)

CONSISTENT = "consistent with the hypothesis"
AGAINST = "against the hypothesis"
INDETERMINATE = "indeterminate"
LOWER_BAR = 0.10
UPPER_BAR = 0.02

ANALYSIS_NOTES = (
    "Consensus is per field; thread_critique and single_critique are decided code by code. A "
    "field the passes code differently is unresolved, and a thread missing from a pass is "
    "unresolved on every field.",
    "Unresolved counted both ways, taking only the two values its raters gave "
    "(docs/dialogue_rules.md): for each estimate, each thread takes, over those two values of "
    "each unresolved field the estimate reads, the state that makes the share smallest "
    "(unresolved_as_false) or largest (unresolved_as_true). Combinations the codebook forbids (a "
    "thread-level code below its single-comment code, MUSIC 1 and 1L ranking equally; manner "
    "other than NONE without disagreement) are not considered. The interval is the envelope of "
    "the two scenarios, and the verdict is read from it.",
    "A thread missing from a pass (labels still incomplete, or an invalid record dropped with "
    "--allow-invalid) has no pair of rater values: its fields range over every allowed value.",
    "Weighted shares: estimates._Estimator over the thread strata (Dirichlet posterior with "
    "Jeffreys prior per sampled stratum; a stratum taken whole contributes its counts exactly). "
    "Its private _strata_in and _scenario methods are called directly so that the unresolved "
    "states can respect the codebook's constraints.",
    "Decision rule: 'If only emergent argument clears the bar' is read as: the emergent share "
    "is consistent with the hypothesis while the share leaving out emergent argument is not. "
    "The finding is then 'conversations debate'.",
    "'Critical only through a single comment': among critical threads, the share not emergent "
    "(every critical feature of the thread is reached by one comment alone).",
    "Sensitivity without truncated threads: the population becomes the conversation threads with "
    "at most 25 stored replies; each stratum is re-weighted with N_h and n_h counted within "
    "that subpopulation (the 30+ band drops out).",
    "Agreement is unweighted over the sampled threads coded in both passes; the derived "
    "indicators are also compared pass against pass. 'unsure' is reported, not used.",
)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    stages = {"sample": run_sample, "analyze": run_analyze}
    stages[args.stage](args)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/comments_merged.json")
    parser.add_argument("--census-dir", type=Path, default=CENSUS_DIR)
    parser.add_argument("--dialogue-dir", type=Path, default=DIALOGUE_DIR)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    stages = parser.add_subparsers(dest="stage", required=True)

    stages.add_parser("sample", help="draw the thread sample and pilot, write rater batches")

    analyze = stages.add_parser("analyze", help="validate labels and apply the decision rule")
    analyze.add_argument("--output", type=Path, default=ROOT / "reports/dialogue_results.json")
    analyze.add_argument("--allow-invalid", action="store_true")
    analyze.add_argument("--draws", type=int, default=MIN_DRAWS)
    analyze.add_argument("--bootstrap", type=int, default=DEFAULT_BOOTSTRAP)
    return parser.parse_args(argv)


# --- Stage: sample -----------------------------------------------------------


@dataclass(frozen=True)
class _Thread:
    parent: dict
    replies: list  # stored order


def run_sample(args: argparse.Namespace) -> None:
    """Population, allocation, sample, pilot and rater batches under ``--dialogue-dir``."""
    threads = _threads(_load_corpus(args.dataset))
    critical = _critical_parent_cids(args.census_dir)
    population = _population(threads, critical)
    sizes = population.stratum.value_counts().to_dict()
    allocation = _allocate({stratum: sizes.get(stratum, 0) for stratum in _strata_names()})
    sample = _draw_sample(population, allocation, args.seed)
    pilot = _draw_pilot(population, set(sample.parent_cid), args.seed)

    out = args.dialogue_dir
    (out / "pilot").mkdir(parents=True, exist_ok=True)
    sample.to_csv(out / "threads_frame.csv", index=False, lineterminator="\n")
    pilot.to_csv(out / "pilot/pilot_frame.csv", index=False, lineterminator="\n")

    items, handles = _rater_threads(sample, threads)
    batches = {}
    for name in ("pass_a", "pass_b"):
        order = _rng(args.seed, f"{name}.order").permutation(len(items))
        packed = _pack([items[k] for k in order])
        _write_batches(out / "batches" / name, packed)
        batches[name] = {
            "batches": len(packed),
            "threads_per_batch": [len(batch) for batch in packed],
            "comments_per_batch": [_comment_total(batch) for batch in packed],
        }
    pilot_items, pilot_handles = _rater_threads(pilot, threads)
    _write_jsonl(out / "pilot/pilot.jsonl", pilot_items)

    design = {
        "seed": args.seed,
        "dataset": {"file": args.dataset.name, "sha256": _sha256(args.dataset)},
        "rules_sha256": _sha256(RULES),
        "population": len(population),
        "sample_size": len(sample),
        "critical_parents": {
            "critical_top_level_comments": len(critical),
            "conversation_threads_with_critical_parent": int(population.critical_parent.sum()),
            "taken_whole": bool(population.critical_parent.sum() <= CRITICAL_SHARE),
        },
        "strata": _strata_table(population, sample),
        "weight_total": _num(sample.weight.sum()),
        "truncation": {
            "replies_shown": REPLIES_SHOWN,
            "population_truncated": int(population.truncated.sum()),
            "sample_truncated": int(sample.truncated.sum()),
            "pilot_truncated": int(pilot.truncated.sum()),
        },
        "reply_order": _reply_order(population, threads),
        "leading_handles": {"sample": dict(sorted(handles.items())),
                            "pilot": dict(sorted(pilot_handles.items()))},
        "batches": {"limits": {"threads": BATCH_THREADS, "comments": BATCH_COMMENTS}, **batches},
        "pilot": {
            "threads": len(pilot),
            "by_stratum": {s: int(n) for s, n in sorted(Counter(pilot.stratum).items())},
        },
        "notes": list(SAMPLE_NOTES),
    }
    _write_json(out / "strata.json", design)
    print(json.dumps(_sample_summary(design), indent=2))


def _threads(records: list[dict]) -> dict[str, _Thread]:
    """Every top-level comment with its stored replies, keyed by its cid; file order kept."""
    replies_of = {}
    for record in records:
        if record["reply"]:
            replies_of.setdefault(_parent_cid(record["cid"]), []).append(record)
    return {
        record["cid"]: _Thread(record, replies_of.get(record["cid"], []))
        for record in records if not record["reply"]
    }


def _critical_parent_cids(census_dir: Path) -> set[str]:
    """Top-level comments coded NEG or MIXED in both census Task P passes."""
    parents = _read_csv(census_dir / "parents_frame.csv")
    second = _read_csv(census_dir / "parents_b_frame.csv")
    pass_a, pass_b = (
        _require_complete(_load_census_labels(census_dir / "labels" / name, PARENT_TASK, expected),
                          f"labels/{name}", expected)
        for name, expected in (("parents_a", set(parents.item_id)),
                               ("parents_b", set(second.item_id)))
    )
    critical = _parent_status(parents, pass_a, pass_b).critical
    return set(parents[parents.item_id.isin(critical)].cid)


def _is_conversation(thread: _Thread) -> bool:
    """At least 3 stored replies, 2 or more reply authors, and someone who speaks twice."""
    reply_people = [reply["channel"] for reply in thread.replies]
    if len(reply_people) < MIN_STORED_REPLIES or len(set(reply_people)) < 2:
        return False
    turns = Counter([thread.parent["channel"], *reply_people])
    return max(turns.values()) > 1


def _population(threads: dict[str, _Thread], critical: set[str]) -> pd.DataFrame:
    """One row per conversation thread, in parent cid order."""
    rows = []
    for cid in sorted(threads):
        thread = threads[cid]
        if not _is_conversation(thread):
            continue
        stored = len(thread.replies)
        band = _band(stored)
        rows.append({
            "parent_cid": cid,
            "stratum": _stratum_name(cid in critical, band),
            "band": band,
            "critical_parent": cid in critical,
            "stored_replies": stored,
            "replies_shown": min(stored, REPLIES_SHOWN),
            "truncated": stored > REPLIES_SHOWN,
        })
    return pd.DataFrame(rows, columns=FRAME_COLUMNS[1:-1])


def _band(stored_replies: int) -> str:
    for name, low, high in BANDS:
        if stored_replies >= low and (high is None or stored_replies <= high):
            return name
    raise ValueError(f"{stored_replies} stored replies is below every band")


def _stratum_name(critical_parent: bool, band: str) -> str:
    return f"{'critical' if critical_parent else 'other'}_{band}"


def _strata_names() -> list[str]:
    return [_stratum_name(critical, band) for critical in (True, False) for band in BAND_NAMES]


def _allocate(sizes: dict[str, int]) -> dict[str, int]:
    """n_h per stratum: critical-parent threads first (all, or 60), the rest equally by band."""
    critical = {band: sizes[_stratum_name(True, band)] for band in BAND_NAMES}
    if sum(critical.values()) > CRITICAL_SHARE:
        critical = _proportional(critical, CRITICAL_SHARE)
    others = {band: sizes[_stratum_name(False, band)] for band in BAND_NAMES}
    others = _equal_split(others, SAMPLE_SIZE - sum(critical.values()))
    return {
        **{_stratum_name(True, band): n for band, n in critical.items()},
        **{_stratum_name(False, band): n for band, n in others.items()},
    }


def _proportional(sizes: dict[str, int], total: int) -> dict[str, int]:
    """``total`` spread in proportion to ``sizes`` by largest remainders (ties in band order)."""
    grand = sum(sizes.values())
    exact = {band: Fraction(total * size, grand) for band, size in sizes.items()}
    allocation = {band: math.floor(share) for band, share in exact.items()}
    left = total - sum(allocation.values())
    by_remainder = sorted(sizes, key=lambda band: allocation[band] - exact[band])
    for band in by_remainder[:left]:
        allocation[band] += 1
    return allocation


def _equal_split(sizes: dict[str, int], total: int) -> dict[str, int]:
    """``total`` split equally; a band no larger than its share is taken whole and the rest
    re-split. Units left after equal division go to the largest bands (ties in band order)."""
    allocation, open_bands, left = {}, list(sizes), total
    while open_bands:
        share = left / len(open_bands)
        whole = [band for band in open_bands if sizes[band] <= share]
        if not whole:
            break
        for band in whole:
            allocation[band] = sizes[band]
            left -= sizes[band]
            open_bands.remove(band)
    if open_bands:
        base, extra = divmod(left, len(open_bands))
        largest_first = sorted(open_bands, key=lambda band: -sizes[band])
        for rank, band in enumerate(largest_first):
            allocation[band] = base + (rank < extra)
    return {band: allocation[band] for band in sizes}


def _draw_sample(population: pd.DataFrame, allocation: dict[str, int], seed: int) -> pd.DataFrame:
    """Seeded simple random sampling within strata; IDs D001... after a seeded shuffle."""
    drawn = []
    for stratum in _strata_names():
        members = population[population.stratum == stratum]
        picks = _rng(seed, f"sample.{stratum}").permutation(len(members))[: allocation[stratum]]
        drawn.append(members.iloc[np.sort(picks)])
    sample = pd.concat(drawn).sort_values("parent_cid").reset_index(drop=True)
    sample = sample.iloc[_rng(seed, "sample.thread_ids").permutation(len(sample))]
    width = max(3, len(str(len(sample))))
    sample.insert(0, "thread_id", [f"D{n:0{width}d}" for n in range(1, len(sample) + 1)])

    population_size = population.stratum.value_counts()
    sample_size = sample.stratum.value_counts()
    sample["weight"] = [population_size[s] / sample_size[s] for s in sample.stratum]
    return sample.reset_index(drop=True)


def _draw_pilot(population: pd.DataFrame, sampled: set[str], seed: int) -> pd.DataFrame:
    """PILOT_SIZE threads outside the sample, one per stratum per round; IDs DP01..."""
    pools = {}
    for stratum in _strata_names():
        members = population[(population.stratum == stratum) & ~population.parent_cid.isin(sampled)]
        order = _rng(seed, f"pilot.{stratum}").permutation(len(members))
        pools[stratum] = [members.parent_cid.iloc[k] for k in order]
    picked = []
    while len(picked) < PILOT_SIZE and any(pools.values()):
        for stratum in _strata_names():
            if pools[stratum] and len(picked) < PILOT_SIZE:
                picked.append(pools[stratum].pop(0))
    pilot = population[population.parent_cid.isin(picked)].reset_index(drop=True)
    pilot = pilot.iloc[_rng(seed, "pilot.thread_ids").permutation(len(pilot))]
    width = max(2, len(str(len(pilot))))
    pilot.insert(0, "thread_id", [f"DP{n:0{width}d}" for n in range(1, len(pilot) + 1)])
    return pilot.reset_index(drop=True)


def _strata_table(population: pd.DataFrame, sample: pd.DataFrame) -> list[dict]:
    """N_h, n_h and weight per stratum, with the counts the truncation sensitivity needs."""
    table = []
    for stratum in _strata_names():
        in_population = population[population.stratum == stratum]
        in_sample = sample[sample.stratum == stratum]
        big, small = len(in_population), len(in_sample)
        table.append({
            "stratum": stratum,
            "band": stratum.split("_", 1)[1],
            "critical_parent": stratum.startswith("critical"),
            "N_h": big,
            "n_h": small,
            "weight": _num(big / small) if small else None,
            "weight_exact": str(Fraction(big, small)) if small else None,
            "census": small == big,
            "N_h_untruncated": int((~in_population.truncated).sum()),
            "n_h_untruncated": int((~in_sample.truncated).sum()),
        })
    return table


def _reply_order(population: pd.DataFrame, threads: dict[str, _Thread]) -> dict:
    """How the stored order of replies relates to time_parsed, over the population."""
    in_order, pairs, decreases = 0, 0, []
    for cid in population.parent_cid:
        times = [reply["time_parsed"] for reply in threads[cid].replies]
        steps = np.diff(times)
        pairs += len(steps)
        decreases += list(-steps[steps < 0])
        in_order += bool((steps >= 0).all())
    return {
        "threads": len(population),
        "threads_non_decreasing": in_order,
        "share_threads_non_decreasing": (
            _num(in_order / len(population)) if len(population) else None
        ),
        "adjacent_reply_pairs": pairs,
        "adjacent_pairs_decreasing": len(decreases),
        "median_decrease_days": _num(np.median(decreases) / 86400) if decreases else None,
        "note": "time_parsed comes from relative times ('3 weeks ago'), so it is coarse; the "
                "stored order is used regardless.",
    }


def _rater_threads(frame: pd.DataFrame, threads: dict[str, _Thread]) -> tuple[list[dict], Counter]:
    """Rater records in frame order and a tally of what happened to each reply's leading handle."""
    items, tally = [], Counter()
    for row in frame.itertuples():
        item, outcomes = _rater_thread(row.thread_id, threads[row.parent_cid])
        items.append(item)
        tally.update(outcomes)
    return items, tally


def _rater_thread(thread_id: str, thread: _Thread) -> tuple[dict, list[str]]:
    """The top-level comment and the first REPLIES_SHOWN replies, speakers lettered."""
    shown = [thread.parent, *thread.replies[:REPLIES_SHOWN]]
    letters = {}
    for comment in shown:
        letters.setdefault(comment["channel"], _speaker_label(len(letters)))
    letter_of_handle = {comment["author"]: letters[comment["channel"]] for comment in shown}

    comments = [{"speaker": letters[thread.parent["channel"]], "text": thread.parent["text"]}]
    outcomes = []
    for reply in shown[1:]:
        text, outcome = _address_by_letter(reply["text"], letter_of_handle)
        comments.append({"speaker": letters[reply["channel"]], "text": text})
        outcomes.append(outcome)
    item = {"thread_id": thread_id, "song_title": thread.parent["song_title"],
            "artists": thread.parent["artists"], "comments": comments}
    return item, outcomes


def _speaker_label(index: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA, 27 -> AB, ..."""
    label, number = "", index + 1
    while number:
        number, rest = divmod(number - 1, 26)
        label = chr(ord("A") + rest) + label
    return label


def _address_by_letter(text: str, letter_of_handle: dict[str, str]) -> tuple[str, str]:
    """Replace a leading participant handle with ``@<letter>``; say what was done."""
    start = 0
    while start < len(text) and (text[start].isspace() or text[start] in INVISIBLE):
        start += 1
    if not text.startswith("@", start):
        return text, "no_leading_handle"
    matches = [handle for handle in letter_of_handle if text.startswith(handle, start)]
    if not matches:
        return text, "leading_handle_not_a_shown_speaker"
    handle = max(matches, key=len)
    end = start + len(handle)
    glued = end < len(text) and text[end].isalnum()
    replacement = "@" + letter_of_handle[handle] + (" " if glued else "")
    return text[:start] + replacement + text[end:], (
        "rewritten_space_added" if glued else "rewritten"
    )


def _pack(threads: list[dict]) -> list[list[dict]]:
    """Fill batches in order up to BATCH_THREADS threads and BATCH_COMMENTS comments."""
    batches = []
    for thread in threads:
        size = len(thread["comments"])
        if (batches and len(batches[-1]) < BATCH_THREADS
                and _comment_total(batches[-1]) + size <= BATCH_COMMENTS):
            batches[-1].append(thread)
        else:
            batches.append([thread])
    return batches


def _comment_total(batch: list[dict]) -> int:
    return sum(len(thread["comments"]) for thread in batch)


def _sample_summary(design: dict) -> dict:
    return {
        "population": design["population"],
        "strata": {s["stratum"]: {"N_h": s["N_h"], "n_h": s["n_h"], "weight": s["weight"]}
                   for s in design["strata"]},
        "sample_size": design["sample_size"],
        "truncated": design["truncation"],
        "reply_order": {key: design["reply_order"][key] for key in (
            "threads_non_decreasing", "share_threads_non_decreasing", "adjacent_reply_pairs",
            "adjacent_pairs_decreasing", "median_decrease_days")},
        "leading_handles": design["leading_handles"],
        "batches": {name: {"batches": design["batches"][name]["batches"],
                           "comments_per_batch": design["batches"][name]["comments_per_batch"]}
                    for name in ("pass_a", "pass_b")},
        "pilot": design["pilot"],
    }


# --- Stage: analyze ----------------------------------------------------------


def run_analyze(args: argparse.Namespace) -> None:
    """Whatever labels exist -> reports/dialogue_results.json, saying what is missing."""
    frame = _read_frame(args.dialogue_dir / "threads_frame.csv")
    design = json.loads(_existing(args.dialogue_dir / "strata.json").read_text(encoding="utf-8"))
    expected = set(frame.thread_id)
    labels = {name: _load_pass_if_present(args.dialogue_dir / "labels" / name, expected)
              for name in ("pass_a", "pass_b")}
    violations = [v for passed in labels.values() if passed for v in passed.violations]
    if violations and not args.allow_invalid:
        print("\n".join(violations[:50]), file=sys.stderr)
        raise SystemExit(f"{len(violations)} label violations; fix them or pass --allow-invalid")

    report = {
        "meta": _analysis_meta(args, frame, labels),
        "validation": {"violations": len(violations), "messages": violations},
        **_analysis(frame, design, labels, args.seed, args.draws, args.bootstrap),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    _write_json(args.output, report)
    print(json.dumps(_headline(report), indent=2))


def _analysis(
    frame: pd.DataFrame, design: dict, labels: dict, seed: int, draws: int, replicates: int
) -> dict:
    pass_a, pass_b = labels["pass_a"], labels["pass_b"]
    if pass_a is None or pass_b is None:
        missing = [f"labels/{name}" for name, passed in labels.items() if passed is None]
        return {"available": False, "missing": missing}
    a, b = pass_a.records, pass_b.records
    both = sorted(set(a) & set(b))
    threads = [
        {"thread_id": row.thread_id, "stratum": row.stratum,
         "critical_parent": bool(row.critical_parent), "truncated": bool(row.truncated),
         **_consensus(a.get(row.thread_id), b.get(row.thread_id)),
         "candidates": _candidates(a.get(row.thread_id), b.get(row.thread_id))}
        for row in frame.itertuples()
    ]
    shares = _Shares(threads, design["strata"], seed, draws)
    untruncated = [thread for thread in threads if not thread["truncated"]]
    return {
        "available": True,
        "coverage": {
            "sampled_threads": len(frame),
            "coded_in_pass_a": len(a),
            "coded_in_pass_b": len(b),
            "coded_in_both": len(both),
            "not_coded_in_both": sorted(set(frame.thread_id) - set(both)),
        },
        "agreement": _agreement([(_flatten(a[i]), _flatten(b[i])) for i in both], seed, replicates),
        "consensus": {
            name: {"agreed": sum(t[name] is not UNRESOLVED for t in threads),
                   "unresolved": sum(t[name] is UNRESOLVED for t in threads)}
            for name in CONSENSUS_FIELDS
        },
        "unsure": {name: sum(record["unsure"] for record in passed.records.values())
                   for name, passed in labels.items()},
        "headline": _headline_results(shares, "headline"),
        "descriptive": _descriptive(shares),
        "sensitivity_excluding_truncated": _headline_results(
            _Shares(untruncated, _untruncated_design(design["strata"]), seed, draws),
            "sensitivity_excluding_truncated",
        ),
    }


def _consensus(first: dict | None, second: dict | None) -> dict:
    """Per consensus field: the value both passes give, otherwise UNRESOLVED."""
    if first is None or second is None:
        return dict.fromkeys(CONSENSUS_FIELDS, UNRESOLVED)
    a, b = _flatten(first), _flatten(second)
    return {name: a[name] if a[name] == b[name] else UNRESOLVED for name in CONSENSUS_FIELDS}


def _candidates(first: dict | None, second: dict | None) -> dict:
    """Per field the passes code differently, the two values they gave; empty if a pass is
    missing for the thread."""
    if first is None or second is None:
        return {}
    a, b = _flatten(first), _flatten(second)
    return {name: (a[name], b[name]) for name in CONSENSUS_FIELDS if a[name] != b[name]}


def _flatten(record: dict) -> dict:
    """One value per field; each critique code of each list becomes a yes/no field."""
    flat = {name: record[name] for name in (*CHOICE_FIELDS, *BOOLEAN_FIELDS)}
    flat.update({f"{field}.{code}": code in record[field]
                 for field in LIST_FIELDS for code in CRITIQUE_CODES})
    return flat


def _untruncated_design(strata: list[dict]) -> list[dict]:
    """The design restricted to threads with at most REPLIES_SHOWN stored replies."""
    restricted = []
    for stratum in strata:
        big, small = stratum["N_h_untruncated"], stratum["n_h_untruncated"]
        if big and not small:
            raise SystemExit(f"stratum {stratum['stratum']}: untruncated threads exist but none "
                             "was sampled; the sensitivity analysis is not computable")
        restricted.append({"stratum": stratum["stratum"], "N_h": big, "n_h": small,
                           "census": small == big})
    return restricted


# --- Derived indicators (docs/dialogue_rules.md, "Definitions") ---------------


def _critical_thread(t) -> bool:
    return (any(t[f"thread_critique.{code}"] for code in CRITIQUE_CODES)
            or t["thread_music"] in HIGH_MUSIC or t["thread_reasons"] == "BOTH_SIDES")


def _emergent_critique(t) -> bool:
    return any(t[f"thread_critique.{code}"] and not t[f"single_critique.{code}"]
               for code in CRITIQUE_CODES)


def _emergent_specificity(t) -> bool:
    return t["thread_music"] in HIGH_MUSIC and MUSIC_RANK[t["single_music"]] < 2


def _emergent_argument(t) -> bool:
    return t["thread_reasons"] == "BOTH_SIDES" and t["single_reasons"] != "BOTH_SIDES"


def _emergent(t) -> bool:
    return _emergent_critique(t) or _emergent_specificity(t) or _emergent_argument(t)


def _emergent_excluding_argument(t) -> bool:
    return _emergent_critique(t) or _emergent_specificity(t)


DERIVED = {
    "critical_thread": (_critical_thread, "thread_critique not empty, or thread_music 2 or 3, "
                        "or thread_reasons BOTH_SIDES"),
    "emergent_critique": (_emergent_critique, "thread_critique contains a code that "
                          "single_critique does not"),
    "emergent_specificity": (_emergent_specificity, "thread_music 2 or 3 and single_music "
                             "below 2"),
    "emergent_argument": (_emergent_argument, "thread_reasons BOTH_SIDES and single_reasons "
                          "not BOTH_SIDES"),
    "emergent": (_emergent, "emergent critique, specificity or argument"),
    "emergent_excluding_argument": (_emergent_excluding_argument, "emergent critique or "
                                    "specificity"),
}


# --- Weighted shares -----------------------------------------------------------


class _Shares:
    """Weighted shares among conversation threads, unresolved codes counted both ways."""

    def __init__(self, threads: list[dict], strata: list[dict], seed: int, draws: int):
        self._threads = threads
        self._estimator = _Estimator(threads, {"strata": strata}, seed, draws)

    def share(self, key: str, definition: str, domain, indicator, frame=_everything) -> dict:
        """P(indicator | frame and domain); ``frame`` reads stratum variables only."""
        possible = [_possible_states(thread, domain, indicator) if frame(thread) else {_OUT}
                    for thread in self._threads]
        strata = self._estimator._strata_in(frame, None)
        scenarios = {
            name: self._estimator._scenario(
                key, [next(s for s in order if s in p) for p in possible], strata
            )
            for name, order in (("unresolved_as_false", _LOWEST_FIRST),
                                ("unresolved_as_true", _HIGHEST_FIRST))
        }
        lowers = [s["lower"] for s in scenarios.values() if s["lower"] is not None]
        uppers = [s["upper"] for s in scenarios.values() if s["upper"] is not None]
        return {
            "definition": definition,
            "interval": {"lower": min(lowers) if lowers else None,
                         "upper": max(uppers) if uppers else None},
            **scenarios,
            "uncertain_threads": sum(len(p) > 1 for p in possible),
            "denominator_certain": sum(_OUT not in p for p in possible),
        }


def _possible_states(thread: dict, domain, indicator) -> set:
    """Every state the thread could be in over the values its unresolved fields may take
    (those the predicates read), leaving out combinations the codebook forbids."""
    states, pending = set(), [{}]
    while pending:
        filled = pending.pop()
        values = {**thread, **filled}
        view = _Strict(values)
        try:
            state = (_TRUE if indicator(view) else _FALSE) if domain(view) else _OUT
        except _NeedsValue as need:
            values_of_field = thread["candidates"].get(need.field) or _allowed(need.field)
            pending += [{**filled, need.field: value} for value in values_of_field]
            continue
        if not _incoherences(values):
            states.add(state)
    return states


def _allowed(field: str) -> tuple:
    """Every value a field may take: used only when no pair of rater values exists."""
    return CHOICE_FIELDS.get(field, _YES_NO)  # disagreement and each critique code are yes/no


def _incoherences(values: dict) -> list[str]:
    """The codebook's rules between fields, checked wherever both values are known."""

    def known(*names: str) -> bool:
        return all(values.get(name, UNRESOLVED) is not UNRESOLVED for name in names)

    problems = []
    if (known("thread_music", "single_music")
            and MUSIC_RANK[values["thread_music"]] < MUSIC_RANK[values["single_music"]]):
        problems.append(f"thread_music {values['thread_music']!r} is below single_music "
                        f"{values['single_music']!r}")
    if (known("thread_reasons", "single_reasons")
            and REASONS_RANK[values["thread_reasons"]] < REASONS_RANK[values["single_reasons"]]):
        problems.append(f"thread_reasons {values['thread_reasons']} is below single_reasons "
                        f"{values['single_reasons']}")
    for code in CRITIQUE_CODES:
        thread, single = f"thread_critique.{code}", f"single_critique.{code}"
        if known(thread, single) and values[single] and not values[thread]:
            problems.append(f"single_critique has {code} but thread_critique does not")
    if (known("disagreement", "manner")
            and not values["disagreement"] and values["manner"] != "NONE"):
        problems.append(f"manner {values['manner']} must be NONE when disagreement is false")
    return problems


# --- Results -------------------------------------------------------------------


def _headline_results(shares: _Shares, prefix: str) -> dict:
    """The derived indicators among conversation threads and the decision rule."""
    estimates = {
        name: shares.share(f"{prefix}.{name}", f"Share of conversation threads: {text}",
                           _everything, predicate)
        for name, (predicate, text) in DERIVED.items()
    }
    emergent = _verdict(_bounds(estimates["emergent"]))
    excluding = _verdict(_bounds(estimates["emergent_excluding_argument"]))
    return {
        "estimates": estimates,
        "decision": {
            "emergent": emergent,
            "emergent_excluding_argument": excluding,
            "finding": _finding(emergent, excluding),
        },
    }


def _verdict(bounds: tuple) -> str:
    lower, upper = bounds
    if lower is None or upper is None:
        return NOT_COMPUTABLE
    if lower > LOWER_BAR:
        return CONSISTENT
    if upper < UPPER_BAR:
        return AGAINST
    return INDETERMINATE


def _finding(emergent: str, excluding_argument: str) -> str:
    if excluding_argument == CONSISTENT:
        return "conversations become critical"
    if emergent == CONSISTENT:
        return "conversations debate: only with emergent argument does the share clear the bar"
    return emergent


def _descriptive(shares: _Shares) -> dict:
    def among_all(group: str, field: str, codes: tuple) -> dict:
        return {code: shares.share(f"descriptive.{group}.{code}",
                                   f"Share of conversation threads with {field} {code}",
                                   _everything, _equals(field, code))
                for code in codes}

    def critical_parent(flag: bool):
        return lambda thread: thread["critical_parent"] == flag

    return {
        "exchange": among_all("exchange", "exchange", EXCHANGE_CODES),
        "manner_among_disagreement": {
            code: shares.share(f"descriptive.manner.{code}", "Among conversation threads with "
                               f"disagreement: share with manner {code}",
                               _equals("disagreement", True), _equals("manner", code))
            for code in MANNER_CODES
        },
        "critical_only_through_single_comment": shares.share(
            "descriptive.critical_only_single", "Among critical threads: share not emergent "
            "(critical only through a single comment)", _critical_thread,
            lambda thread: not _emergent(thread),
        ),
        "by_critical_parent": {
            group: {
                name: shares.share(f"descriptive.{group}.{name}", f"Among conversation threads "
                                   f"under a {group.replace('_', ' ')}: {text}", _everything,
                                   predicate, frame=critical_parent(flag))
                for name, (predicate, text) in DERIVED.items()
            }
            for group, flag in (("critical_parent", True), ("non_critical_parent", False))
        },
        "topic": among_all("topic", "topic", TOPIC_CODES),
    }


def _agreement(pairs: list[tuple[dict, dict]], seed: int, replicates: int) -> dict:
    """Pass A against pass B: each field, each critique code, and each derived indicator."""
    dimensions = {name: _Dimension(codes, _field_value(name))
                  for name, codes in CHOICE_FIELDS.items() if not name.endswith("_music")}
    for name in ("thread_music", "single_music"):
        dimensions[name] = _Dimension(MUSIC_LEVELS, _field_value(name), ordinal=MUSIC_RANK)
    for name in (*BOOLEAN_FIELDS,
                 *(f"{field}.{code}" for field in LIST_FIELDS for code in CRITIQUE_CODES)):
        dimensions[name] = _Dimension(_YES_NO, _field_value(name), binary=True)
    fields = {
        name: _compare(dimension, pairs, np.ones(len(pairs)), np.zeros(len(pairs), dtype=int),
                       _rng(seed, f"agreement.{name}"), replicates, human=False)
        for name, dimension in dimensions.items()
    }
    derived = {
        name: _compare(_Dimension(_YES_NO, predicate, binary=True), pairs, np.ones(len(pairs)),
                       np.zeros(len(pairs), dtype=int), _rng(seed, f"agreement.derived.{name}"),
                       replicates, human=False)
        for name, (predicate, _) in DERIVED.items()
    }
    return {"threads": len(pairs), "fields": fields, "derived": derived}


def _headline(report: dict) -> dict:
    summary = {"inputs_present": report["meta"]["inputs_present"],
               "violations": report["validation"]["violations"]}
    if not report.get("available"):
        return {**summary, "missing": report.get("missing")}
    return {
        **summary,
        "coverage": {k: v for k, v in report["coverage"].items() if k != "not_coded_in_both"},
        "estimates": {name: entry["interval"]
                      for name, entry in report["headline"]["estimates"].items()},
        "decision": report["headline"]["decision"],
        "decision_excluding_truncated": report["sensitivity_excluding_truncated"]["decision"],
    }


def _analysis_meta(args: argparse.Namespace, frame: pd.DataFrame, labels: dict) -> dict:
    return {
        "dataset_sha256": _sha256(args.dataset),
        "seed": args.seed,
        "draws": args.draws,
        "bootstrap_replicates": args.bootstrap,
        "sampled_threads": len(frame),
        "labels_read": {
            name: None if passed is None else {
                "files": passed.files, "records_read": passed.lines_read,
                "valid_records": len(passed.records),
            }
            for name, passed in labels.items()
        },
        "inputs_present": {"threads_frame": True, "strata": True,
                           **{f"labels_{name}": passed is not None
                              for name, passed in labels.items()}},
        "rules_sha256": _sha256(RULES),
        "codebook_sha256": _sha256(CODEBOOK),
        "interpretations": list(ANALYSIS_NOTES),
    }


# --- Labels ------------------------------------------------------------------


def _load_pass_if_present(directory: Path, expected: set[str]) -> PassLabels | None:
    if not any(directory.glob("*.jsonl")):
        return None
    return _load_pass(directory, expected)


def _load_pass(directory: Path, expected: set[str]) -> PassLabels:
    """Every ``*.jsonl`` record in a pass directory, validated against the codebook.

    Invalid lines and every copy of a thread coded more than once are left out
    of ``records`` and reported; nothing is repaired.
    """
    result = PassLabels()
    copies: dict[str, list[tuple[str, dict]]] = {}
    for path in sorted(directory.glob("*.jsonl")):
        result.files += 1
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            result.lines_read += 1
            location = f"{directory.name}/{path.name}:{number}"
            problems, record = _parse_label(line, expected)
            if problems:
                result.violations += [f"{location}: {problem}" for problem in problems]
            else:
                copies.setdefault(record["thread_id"], []).append((location, record))
    for thread_id, found in sorted(copies.items()):
        if len(found) > 1:
            where = ", ".join(location for location, _ in found)
            result.violations.append(f"thread {thread_id} coded {len(found)} times ({where})")
        else:
            result.records[thread_id] = found[0][1]
    return result


def _parse_label(line: str, expected: set[str]) -> tuple[list[str], dict | None]:
    try:
        record = json.loads(line)
    except json.JSONDecodeError as error:
        return [f"not valid JSON ({error.msg})"], None
    if not isinstance(record, dict):
        return ["not a JSON object"], None
    if set(record) != set(LABEL_KEYS):
        missing = sorted(set(LABEL_KEYS) - set(record))
        extra = sorted(set(record) - set(LABEL_KEYS))
        return [f"keys differ from the codebook (missing {missing}, unexpected {extra})"], None
    if record["thread_id"] not in expected:
        return [f"thread_id {record['thread_id']!r} is not in threads_frame.csv"], None
    return [f"thread {record['thread_id']}: {error}" for error in _label_errors(record)], record


def _label_errors(record: dict) -> list[str]:
    """Departures from the allowed values, then from the rules between fields."""
    errors = [f"{name}={record[name]!r} not in {list(allowed)}"
              for name, allowed in CHOICE_FIELDS.items()
              if not isinstance(record[name], str) or record[name] not in allowed]
    errors += [f"{name}={record[name]!r} is not true/false"
               for name in BOOLEAN_FIELDS if not isinstance(record[name], bool)]
    for name in LIST_FIELDS:
        value = record[name]
        if not isinstance(value, list) or not all(isinstance(code, str) for code in value):
            errors.append(f"{name}={value!r} is not a list of codes")
        elif set(value) - set(CRITIQUE_CODES):
            errors.append(f"{name} has codes not in {list(CRITIQUE_CODES)}: "
                          f"{sorted(set(value) - set(CRITIQUE_CODES))}")
        elif len(set(value)) < len(value):
            errors.append(f"{name}={value!r} repeats a code")
    if errors:
        return errors
    return _incoherences(_flatten(record))


def _existing(path: Path) -> Path:
    if not path.exists():
        raise SystemExit(f"{path} does not exist; run the sample stage first")
    return path


def _read_frame(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(_existing(path), dtype=str, keep_default_na=False)
    for column in ("stored_replies", "replies_shown"):
        frame[column] = frame[column].astype(int)
    for column in ("critical_parent", "truncated"):
        frame[column] = frame[column].map({"True": True, "False": False})
    frame["weight"] = frame["weight"].astype(float)
    return frame


if __name__ == "__main__":
    main()
