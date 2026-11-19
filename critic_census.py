"""Build the rater batches for the critic threads census and analyse its labels.

The test of rule 4a described in docs/detector_rules.md ("Critic threads"), in
three stages run at different times as rater labels arrive:

``parents``
    Every top-level comment with at least one stored reply becomes a Task P
    item (docs/codebook_census.md): ``parents_frame.csv`` and pass A batches.
``replies --second-pass-batches``
    After pass A: every parent pass A coded NEG or MIXED plus a seeded random
    350 of the others become the pass B batches (``parents_b_frame.csv``).
``replies --reply-batches``
    After pass B: critical parents (NEG or MIXED in both passes), two matched
    controls per critical parent, and every stored reply under them become the
    Task R batches for passes A and B (``replies_frame.csv``).
``replies --third-pass-batches``
    After reply passes A and B: the reply items on which they disagree, with
    thread context, become optional pass C batches (``replies_c_frame.csv``).
    This step was added after the two-pass result had been seen.
``analyze``
    Validates the labels, measures agreement, applies rule 4a of
    docs/decision_rules.md as clarified in docs/decision_rules_addendum.md four
    ways, and writes ``reports/census_results.json``. With pass C labels, every
    reply-stage result is reported a second time, next to the two-pass one.

Everything is deterministic given the corpus, the labels and the seed. Rule 4a
itself (its verdict function and the "unresolved counted both ways" envelope)
is imported from ``estimates.py``, so the census applies it exactly as the
sample does; only the interval method differs (a bootstrap over threads).
"""

import argparse
import json
import math
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from annotation_data import (
    CRITICAL_STANCES,
    FORM_CODES,
    OBJECT_CODES,
    RELATION_CODES,
    ROOT,
    STANCE_CODES,
    UNRESOLVED,
    PassLabels,
    _MISSING,
)
from estimates import (
    _FALSE,
    _HIGHEST_FIRST,
    _LOWEST_FIRST,
    _OUT,
    _TRUE,
    DEFAULT_BOOTSTRAP,
    DEFAULT_SEED,
    DIMENSIONS,
    _bounds,
    _clopper_pearson,
    _compare,
    _Dimension,
    _everything,
    _field_value,
    _num,
    _possible_states,
    _sha256,
    _stable_int,
    _verdict_rule_4a,
)
from sampling import RATER_KEYS, _parent_cid, _rater_record, _write_json, _write_jsonl

CENSUS_DIR = ROOT / "annotation" / "census"
PARENT_BATCH_SIZE = 200
REPLY_BATCH_TARGET = 150
RANDOM_SECOND_PASS = 350
CONTROLS_PER_CRITICAL = 2
STRICT_FORMS = ("COPY", "INDUSTRY")
LARGEST_THREADS_SHARE = 0.05
THIRD_PASS_ITEM_LIMIT = 600
THIRD_PASS_SHORT_THREAD = 20
THIRD_PASS_NOTE = (
    "Third pass added after the two-pass result was computed; the two-pass result under "
    "reply_stage is the pre-specified one."
)

ADDRESSEE_CODES = ("PARENT", "REPLIER", "ARTIST", "NOBODY")
SIDE_CODES = ("DEFENDS", "CRITICIZES", "NEITHER")
REPLY_RATER_KEYS = ("item_id", "thread_id", *RATER_KEYS[1:])
REPLY_FIELDS = (
    "stance", "form", "attacks_person", "parent_stance", "relation", "addressee", "side",
)
CRITICAL_ROLES = ("critical", "strict_critical")

INTERPRETATIONS = (
    "Rule 4a groups replies by the census classification of their top-level comment (critical: "
    "NEG or MIXED in both Task P passes; control: matched POS or NONE parent), not by each "
    "reply's own parent_stance code. The rule's baseline 'replies to POS or NONE parents' is "
    "represented by the replies under the matched controls.",
    "The sample-size guard ('fewer than 50 such replies') counts replies certainly in the "
    "domain (relation COUNTER, DISMISS or BOTH by consensus), as estimates.py does.",
    "Unresolved codes are counted both ways as in estimates.py: each reply takes, over every "
    "allowed value of its unresolved fields, the state that makes the share smallest "
    "(unresolved_as_false) or largest (unresolved_as_true); the published interval is the "
    "envelope of the two scenarios.",
    "The agreement gate of the addendum (human-versus-consensus kappa on the 110 probability "
    "items) is not applied: no human codes exist for census items. The verdict is the rule's "
    "verdict on the model consensus, before any gate.",
    "Strict critical: both passes code FORM COPY or INDUSTRY (not necessarily the same one). "
    "Its baseline is the controls matched to strict critical parents.",
    "Excluding main-sample parents drops every critical and control parent whose cid is in "
    "annotation/sample_frame.csv.",
    "Excluding the largest threads drops the ceil(5%) census threads with the most reply items "
    "(after any cap), ties broken by thread_id (assigned after a seeded shuffle).",
)
INTERVAL_NOTE = (
    "The census covers every stored thread under the selected parents, so these intervals are "
    "not sampling intervals for a wider population: they reflect variation between threads "
    "(2.5 and 97.5 percentiles of a bootstrap that resamples threads with replacement)."
)


@dataclass(frozen=True)
class _Task:
    """The output format of one coding task in docs/codebook_census.md."""

    keys: tuple
    codes: dict
    booleans: tuple


PARENT_TASK = _Task(
    keys=("item_id", "unsure", "object", "stance", "form"),
    codes={"object": OBJECT_CODES, "stance": STANCE_CODES},
    booleans=("unsure",),
)
REPLY_TASK = _Task(
    keys=("item_id", "unsure", "stance", "form", "attacks_person", "parent_stance", "relation",
          "addressee", "side"),
    codes={"stance": STANCE_CODES, "parent_stance": STANCE_CODES, "relation": RELATION_CODES,
           "addressee": ADDRESSEE_CODES, "side": SIDE_CODES},
    booleans=("unsure", "attacks_person"),
)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    stages = {"parents": run_parents, "replies": run_replies, "analyze": run_analyze}
    stages[args.stage](args)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/comments_merged.json")
    parser.add_argument("--census-dir", type=Path, default=CENSUS_DIR)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    stages = parser.add_subparsers(dest="stage", required=True)

    parents = stages.add_parser("parents", help="build the Task P batches for pass A")
    parents.add_argument(
        "--sample-frame", type=Path, default=ROOT / "annotation/sample_frame.csv"
    )

    replies = stages.add_parser("replies", help="build pass B parents or the Task R batches")
    replies.add_argument("--second-pass-batches", action="store_true")
    replies.add_argument("--reply-batches", action="store_true")
    replies.add_argument("--max-replies-per-thread", type=int, default=None)
    replies.add_argument("--third-pass-batches", action="store_true")

    analyze = stages.add_parser("analyze", help="validate labels and apply rule 4a")
    analyze.add_argument("--output", type=Path, default=ROOT / "reports/census_results.json")
    analyze.add_argument("--allow-invalid", action="store_true")
    analyze.add_argument("--bootstrap", type=int, default=DEFAULT_BOOTSTRAP)
    return parser.parse_args(argv)


# --- Stage: parents ----------------------------------------------------------


def run_parents(args: argparse.Namespace) -> None:
    """Every reply-bearing top-level comment, shuffled, as pass A Task P batches."""
    records = _load_corpus(args.dataset)
    main_sample = set(pd.read_csv(args.sample_frame, dtype=str, keep_default_na=False).cid)
    frame = _parent_frame(records, main_sample, args.seed)
    args.census_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.census_dir / "parents_frame.csv", index=False, lineterminator="\n")

    by_cid = {record["cid"]: record for record in records}
    items = [_rater_record(by_cid, row.cid, row.item_id) for row in frame.itertuples()]
    batches = _write_batches(
        args.census_dir / "batches/parents_a", _chunks(items, PARENT_BATCH_SIZE)
    )
    print(json.dumps({
        "reply_bearing_parents": len(frame),
        "in_main_sample": int(frame.in_main_sample.sum()),
        "parent_batches": batches,
        "stored_replies_per_parent": _distribution(frame.stored_replies),
    }, indent=2))


def _parent_frame(records: list[dict], main_sample: set[str], seed: int) -> pd.DataFrame:
    """One row per top-level comment with a stored reply, IDs C00001... after a seeded shuffle."""
    reply_counts = Counter(_parent_cid(r["cid"]) for r in records if r["reply"])
    parents = sorted(
        (r for r in records if not r["reply"] and r["cid"] in reply_counts),
        key=lambda r: r["cid"],
    )
    shuffled = [parents[k] for k in _rng(seed, "parents.item_ids").permutation(len(parents))]
    return pd.DataFrame({
        "item_id": [f"C{number:05d}" for number in range(1, len(shuffled) + 1)],
        "cid": [r["cid"] for r in shuffled],
        "song_title": [r["song_title"] for r in shuffled],
        "stored_replies": [reply_counts[r["cid"]] for r in shuffled],
        "in_main_sample": [r["cid"] in main_sample for r in shuffled],
    })


# --- Stage: replies ----------------------------------------------------------


def run_replies(args: argparse.Namespace) -> None:
    if not (args.second_pass_batches or args.reply_batches or args.third_pass_batches):
        raise SystemExit(
            "replies: give --second-pass-batches, --reply-batches and/or --third-pass-batches"
        )
    if args.second_pass_batches or args.reply_batches:
        parents = _read_csv(args.census_dir / "parents_frame.csv")
        pass_a = _require_complete(
            _load_labels(args.census_dir / "labels/parents_a", PARENT_TASK, set(parents.item_id)),
            "labels/parents_a", set(parents.item_id),
        )
        if args.second_pass_batches:
            build_second_pass(args, parents, pass_a)
        if args.reply_batches:
            build_reply_batches(args, parents, pass_a)
    if args.third_pass_batches:
        build_third_pass(args)


def build_second_pass(args: argparse.Namespace, parents: pd.DataFrame, pass_a: dict) -> None:
    """Pass-A critical parents plus a seeded random sample of the others, shuffled together."""
    critical = sorted(i for i, label in pass_a.items() if label["stance"] in CRITICAL_STANCES)
    others = sorted(i for i, label in pass_a.items() if label["stance"] not in CRITICAL_STANCES)
    picks = _rng(args.seed, "parents_b.random").permutation(len(others))[:RANDOM_SECOND_PASS]
    random_others = sorted(others[k] for k in picks)
    selection = pd.DataFrame({
        "item_id": critical + random_others,
        "selection": (["pass_a_critical"] * len(critical)
                      + ["random_non_critical"] * len(random_others)),
    })
    selection = selection.iloc[_rng(args.seed, "parents_b.order").permutation(len(selection))]
    selection.to_csv(args.census_dir / "parents_b_frame.csv", index=False, lineterminator="\n")

    records = _load_corpus(args.dataset)
    by_cid = {record["cid"]: record for record in records}
    cid_of = dict(zip(parents.item_id, parents.cid))
    items = [_rater_record(by_cid, cid_of[i], i) for i in selection.item_id]
    batches = _write_batches(
        args.census_dir / "batches/parents_b", _chunks(items, PARENT_BATCH_SIZE)
    )
    print(json.dumps({
        "pass_a_critical": len(critical),
        "random_non_critical": len(random_others),
        "pass_a_non_critical_available": len(others),
        "parent_batches_b": batches,
    }, indent=2))


def build_reply_batches(args: argparse.Namespace, parents: pd.DataFrame, pass_a: dict) -> None:
    """Critical parents, their matched controls and every stored reply under them."""
    second = _read_csv(args.census_dir / "parents_b_frame.csv")
    pass_b = _require_complete(
        _load_labels(args.census_dir / "labels/parents_b", PARENT_TASK, set(second.item_id)),
        "labels/parents_b", set(second.item_id),
    )
    status = _parent_status(parents, pass_a, pass_b)
    critical_ids = sorted(status.critical)
    controls, shortfalls = _match_controls(
        parents, critical_ids, status.control_eligible, args.seed
    )
    threads = _thread_table(critical_ids, status.strict, controls, args.seed)

    records = _load_corpus(args.dataset)
    frame = _reply_frame(threads, parents, records, args.max_replies_per_thread)
    frame.to_csv(args.census_dir / "replies_frame.csv", index=False, lineterminator="\n")
    batch_counts = _write_reply_batches(args.census_dir, frame, records, args.seed)

    summary = _reply_selection_summary(
        args, status, controls, shortfalls, threads, frame, batch_counts
    )
    _write_json(args.census_dir / "replies_selection.json", summary)
    print(json.dumps({k: v for k, v in summary.items() if k != "set_aside_item_ids"}, indent=2))


@dataclass(frozen=True)
class _ParentStatus:
    critical: set
    strict: set
    set_aside: set
    control_eligible: set


def _parent_status(parents: pd.DataFrame, pass_a: dict, pass_b: dict) -> _ParentStatus:
    """Critical needs NEG/MIXED in both passes; controls must not be critical in either pass."""

    def critical_in(labels: dict, item: str) -> bool:
        return item in labels and labels[item]["stance"] in CRITICAL_STANCES

    def strict_ground(item: str) -> bool:
        return pass_a[item]["form"] in STRICT_FORMS and pass_b[item]["form"] in STRICT_FORMS

    flagged_a = {i for i in parents.item_id if critical_in(pass_a, i)}
    critical = {i for i in flagged_a if critical_in(pass_b, i)}
    return _ParentStatus(
        critical=critical,
        strict={i for i in critical if strict_ground(i)},
        set_aside=flagged_a - critical,
        control_eligible={
            i for i in parents.item_id if not critical_in(pass_a, i) and not critical_in(pass_b, i)
        },
    )


def _match_controls(
    parents: pd.DataFrame, critical_ids: list[str], eligible: set[str], seed: int
) -> tuple[list[tuple[str, str]], list[dict]]:
    """(control, critical) pairs: same song, nearest in stored replies, without replacement.

    Each song's eligible parents are put in a seeded random order once, so a
    stable sort by distance breaks ties by that order. Critical parents are
    served in a seeded random order.
    """
    song = dict(zip(parents.item_id, parents.song_title))
    size = dict(zip(parents.item_id, parents.stored_replies))
    pool_rng = _rng(seed, "controls.pools")
    pools = {}
    for title in sorted({song[i] for i in eligible}):
        members = sorted(i for i in eligible if song[i] == title)
        pools[title] = [members[k] for k in pool_rng.permutation(len(members))]

    order = [critical_ids[k] for k in _rng(seed, "controls.order").permutation(len(critical_ids))]
    pairs, shortfalls = [], []
    for critical in order:
        pool = pools.get(song[critical], [])
        nearest = sorted(pool, key=lambda c: abs(size[c] - size[critical]))[:CONTROLS_PER_CRITICAL]
        for control in nearest:
            pool.remove(control)
        pairs += [(control, critical) for control in nearest]
        if len(nearest) < CONTROLS_PER_CRITICAL:
            shortfalls.append(
                {"critical": critical, "song_title": song[critical], "controls_found": len(nearest)}
            )
    return pairs, shortfalls


def _thread_table(
    critical_ids: list[str], strict: set[str], controls: list[tuple[str, str]], seed: int
) -> pd.DataFrame:
    """One row per selected parent: its role and an opaque thread_id assigned after a shuffle."""
    rows = [
        {"parent_item_id": i, "role": "strict_critical" if i in strict else "critical",
         "matched_to": ""}
        for i in critical_ids
    ] + [
        {"parent_item_id": control, "role": "control", "matched_to": critical}
        for control, critical in controls
    ]
    table = pd.DataFrame(rows, columns=["parent_item_id", "role", "matched_to"])
    table = table.sort_values("parent_item_id", kind="stable").reset_index(drop=True)
    shuffled = table.iloc[_rng(seed, "threads.ids").permutation(len(table))].reset_index(drop=True)
    width = max(4, len(str(len(shuffled))))
    shuffled.insert(0, "thread_id", [f"H{n:0{width}d}" for n in range(1, len(shuffled) + 1)])
    return shuffled


def _reply_frame(
    threads: pd.DataFrame, parents: pd.DataFrame, records: list[dict], cap: int | None
) -> pd.DataFrame:
    """Every kept stored reply, thread by thread in thread_id order, stored order within."""
    replies_of = {}
    for record in records:  # file order is stored order
        if record["reply"]:
            replies_of.setdefault(_parent_cid(record["cid"]), []).append(record["cid"])
    cid_of = dict(zip(parents.item_id, parents.cid))
    rows = []
    for thread in threads.itertuples():
        stored = replies_of[cid_of[thread.parent_item_id]]
        kept = stored if cap is None else stored[:cap]
        rows += [
            {"cid": cid, "thread_id": thread.thread_id, "parent_item_id": thread.parent_item_id,
             "role": thread.role, "matched_to": thread.matched_to, "position_in_thread": position,
             "thread_stored_replies": len(stored), "thread_capped": len(kept) < len(stored)}
            for position, cid in enumerate(kept, start=1)
        ]
    frame = pd.DataFrame(rows, columns=[
        "cid", "thread_id", "parent_item_id", "role", "matched_to", "position_in_thread",
        "thread_stored_replies", "thread_capped",
    ])
    width = max(5, len(str(len(frame))))
    frame.insert(0, "item_id", [f"T{n:0{width}d}" for n in range(1, len(frame) + 1)])
    return frame


def _write_reply_batches(
    census_dir: Path, frame: pd.DataFrame, records: list[dict], seed: int
) -> dict[str, int]:
    """Passes A and B: the same threads in different seeded orders, never split across batches."""
    by_cid = {record["cid"]: record for record in records}
    threads = [
        [_reply_rater_record(by_cid, row) for row in group.itertuples()]
        for _, group in frame.groupby("thread_id", sort=True)
    ]
    counts = {}
    for name in ("replies_a", "replies_b"):
        order = _rng(seed, f"{name}.order").permutation(len(threads))
        batches = _pack_threads([threads[k] for k in order], REPLY_BATCH_TARGET)
        counts[name] = _write_batches(census_dir / "batches" / name, batches)
    return counts


def _reply_rater_record(by_cid: dict, row) -> dict:
    record = _rater_record(by_cid, row.cid, row.item_id)
    return {"item_id": row.item_id, "thread_id": row.thread_id,
            **{key: record[key] for key in RATER_KEYS[1:]}}


def _pack_threads(threads: list[list[dict]], target: int) -> list[list[dict]]:
    """Fill batches thread by thread up to ``target`` items; a longer thread gets its own batch."""
    batches = []
    for thread in threads:
        if batches and len(batches[-1]) + len(thread) <= target:
            batches[-1] = batches[-1] + thread
        else:
            batches.append(list(thread))
    return batches


def _reply_selection_summary(
    args: argparse.Namespace, status: _ParentStatus, controls: list, shortfalls: list,
    threads: pd.DataFrame, frame: pd.DataFrame, batch_counts: dict,
) -> dict:
    per_thread = frame.groupby("thread_id").agg(
        kept=("item_id", "size"), stored=("thread_stored_replies", "first"),
        role=("role", "first"), capped=("thread_capped", "first"),
    )
    critical_threads = per_thread[per_thread.role.isin(CRITICAL_ROLES)]
    control_threads = per_thread[per_thread.role == "control"]
    return {
        "seed": args.seed,
        "max_replies_per_thread": args.max_replies_per_thread,
        "critical_parents": len(status.critical),
        "strict_critical_parents": len(status.strict),
        "set_aside_critical_in_a_only": len(status.set_aside),
        "set_aside_item_ids": sorted(status.set_aside),
        "control_parents": len(controls),
        "control_shortfalls": shortfalls,
        "threads": len(threads),
        "reply_items": len(frame),
        "replies_dropped_by_cap": int((per_thread.stored - per_thread.kept).sum()),
        "capped_threads": int(per_thread.capped.sum()),
        "stored_replies_per_thread": {
            "all": _distribution(per_thread.stored),
            "critical": _distribution(critical_threads.stored),
            "control": _distribution(control_threads.stored),
        },
        "reply_items_per_thread": _distribution(per_thread.kept),
        "batches": batch_counts,
    }


def build_third_pass(args: argparse.Namespace) -> None:
    """Reply items disputed between passes A and B, with thread context, as pass C batches.

    Nothing in the batches marks which items are disputed: the rater codes every
    item, and ``analyze`` uses pass C only where A and B disagree.
    """
    frame = _read_csv(args.census_dir / "replies_frame.csv")
    expected = set(frame.item_id)
    pass_a, pass_b = (
        _require_complete(_load_labels(args.census_dir / "labels" / name, REPLY_TASK, expected),
                          f"labels/{name}", expected)
        for name in ("replies_a", "replies_b")
    )
    disputed = {i for i in expected if _disputed(pass_a[i], pass_b[i])}
    selected, rule, totals = _third_pass_items(frame, disputed)
    selected = selected.assign(disputed=selected.item_id.isin(disputed))
    selected[["item_id", "thread_id", "disputed"]].to_csv(
        args.census_dir / "replies_c_frame.csv", index=False, lineterminator="\n"
    )

    by_cid = {record["cid"]: record for record in _load_corpus(args.dataset)}
    threads = [
        [_reply_rater_record(by_cid, row) for row in group.itertuples()]
        for _, group in selected.groupby("thread_id", sort=True)
    ]
    order = _rng(args.seed, "replies_c.order").permutation(len(threads))
    batches = _pack_threads([threads[k] for k in order], REPLY_BATCH_TARGET)
    _write_batches(args.census_dir / "batches/replies_c", batches)

    summary = {
        "note": "Third pass added after the two-pass result was computed.",
        "seed": args.seed,
        "disputed_items": len(disputed),
        "threads_with_disputed_items": len(threads),
        "candidate_totals": totals,
        "item_limit": THIRD_PASS_ITEM_LIMIT,
        "short_thread_limit": THIRD_PASS_SHORT_THREAD,
        "inclusion_rule": rule,
        "third_pass_items": len(selected),
        "batches": len(batches),
        "batch_sizes": [len(batch) for batch in batches],
    }
    if len(selected) > THIRD_PASS_ITEM_LIMIT:
        summary["warning"] = "both inclusion rules exceed the item limit; the smaller was used"
    _write_json(args.census_dir / "replies_c_selection.json", summary)
    print(json.dumps(summary, indent=2))


def _disputed(first: dict, second: dict) -> bool:
    return any(first[name] != second[name] for name in REPLY_FIELDS)


def _third_pass_items(
    frame: pd.DataFrame, disputed: set[str]
) -> tuple[pd.DataFrame, str, dict]:
    """Rows for pass C, the rule that chose them, and the totals under both rules.

    Whole threads that contain a disputed item, if that stays within
    THIRD_PASS_ITEM_LIMIT. Otherwise, per thread: in a thread of at most
    THIRD_PASS_SHORT_THREAD replies, every reply up to its last disputed one;
    in a longer thread, only the disputed replies. Stored order throughout.
    """
    threads = [thread for _, thread in frame.groupby("thread_id", sort=True)
               if thread.item_id.isin(disputed).any()]
    if not threads:
        return frame.iloc[:0], "whole_threads", {"whole_threads": 0, "preceding_context": 0}
    whole = pd.concat(threads)
    context = pd.concat([_preceding_context(thread, disputed) for thread in threads])
    totals = {"whole_threads": len(whole), "preceding_context": len(context)}
    if len(whole) <= THIRD_PASS_ITEM_LIMIT:
        return whole, "whole_threads", totals
    return context, "preceding_context", totals


def _preceding_context(thread: pd.DataFrame, disputed: set[str]) -> pd.DataFrame:
    is_disputed = thread.item_id.isin(disputed).to_numpy()
    if len(thread) <= THIRD_PASS_SHORT_THREAD:
        return thread.iloc[: np.flatnonzero(is_disputed)[-1] + 1]
    return thread[is_disputed]


# --- Stage: analyze ----------------------------------------------------------


def run_analyze(args: argparse.Namespace) -> None:
    """Whatever inputs exist -> reports/census_results.json, saying what was missing."""
    census = args.census_dir
    parents = _read_csv_if_present(census / "parents_frame.csv")
    second = _read_csv_if_present(census / "parents_b_frame.csv")
    replies = _read_csv_if_present(census / "replies_frame.csv")
    third = _read_csv_if_present(census / "replies_c_frame.csv")
    labels = {
        "parents_a": _load_labels_if_frame(census, "parents_a", PARENT_TASK, parents),
        "parents_b": _load_labels_if_frame(census, "parents_b", PARENT_TASK, second),
        "replies_a": _load_labels_if_frame(census, "replies_a", REPLY_TASK, replies),
        "replies_b": _load_labels_if_frame(census, "replies_b", REPLY_TASK, replies),
        "replies_c": _load_labels_if_frame(census, "replies_c", REPLY_TASK, third),
    }
    violations = [v for passed in labels.values() if passed for v in passed.violations]
    if violations and not args.allow_invalid:
        print("\n".join(violations[:50]), file=sys.stderr)
        raise SystemExit(f"{len(violations)} label violations; fix them or pass --allow-invalid")

    frames = {"parents_frame": parents, "parents_b_frame": second, "replies_frame": replies,
              "replies_c_frame": third}
    report = {
        "meta": _meta(args, frames, labels),
        "validation": {"violations": len(violations), "messages": violations},
        "parent_stage": _parent_stage(parents, second, labels, args.seed, args.bootstrap),
        "reply_stage": _reply_stage(replies, parents, labels, args.seed, args.bootstrap),
        "reply_stage_with_third_pass": _reply_stage_with_third_pass(
            replies, parents, labels, args.seed, args.bootstrap
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    _write_json(args.output, report)
    print(json.dumps(_headline(report), indent=2))


def _parent_stage(
    parents: pd.DataFrame | None, second: pd.DataFrame | None, labels: dict,
    seed: int, replicates: int,
) -> dict:
    pass_a, pass_b = labels["parents_a"], labels["parents_b"]
    if parents is None or pass_a is None:
        return {"available": False, "missing": _missing(
            parents_frame=parents, labels_parents_a=pass_a)}
    a = pass_a.records
    stage = {
        "available": True,
        "pass_a": {
            "parents": len(parents),
            "coded": len(a),
            "by_stance": _counts([label["stance"] for label in a.values()], STANCE_CODES),
        },
    }
    if second is None or pass_b is None:
        stage["pass_b"] = {"available": False, "missing": _missing(
            parents_b_frame=second, labels_parents_b=pass_b)}
        return stage
    b = pass_b.records
    both = sorted(set(a) & set(b))
    pairs = [(a[i], b[i]) for i in both]
    stage["pass_b"] = {
        "available": True,
        "selected": len(second),
        "coded": len(b),
        "doubly_coded": len(both),
        "agreement_note": "Doubly coded parents are all pass-A critical parents plus a random "
                          "350 of the others, so this set is enriched for critical parents.",
        "agreement": {
            name: _compare(DIMENSIONS[name], pairs, np.ones(len(pairs)),
                           np.zeros(len(pairs), dtype=int),
                           _rng(seed, f"parent_stage.agreement.{name}"), replicates, human=False)
            for name in ("stance", "stance_neg_or_mixed", "form")
        },
        "miss_rate": _miss_rate(second, a, b),
    }
    status = _parent_status(parents, a, b)
    stage["classification"] = {
        "critical": len(status.critical),
        "strict_critical": len(status.strict),
        "set_aside_critical_in_a_only": len(status.set_aside),
        "control_eligible": len(status.control_eligible),
    }
    return stage


def _miss_rate(second: pd.DataFrame, pass_a: dict, pass_b: dict) -> dict:
    """Among the random pass-A non-critical parents, the share pass B coded critical."""
    random_ids = [i for i in second[second.selection == "random_non_critical"].item_id
                  if i in pass_b]
    flagged = sum(pass_b[i]["stance"] in CRITICAL_STANCES for i in random_ids)
    lower, upper = _clopper_pearson(flagged, len(random_ids))
    rate = flagged / len(random_ids) if random_ids else None
    non_critical_a = sum(label["stance"] not in CRITICAL_STANCES for label in pass_a.values())

    def scaled(share):
        return None if share is None else _num(share * non_critical_a)

    return {
        "random_non_critical_coded_in_b": len(random_ids),
        "coded_critical_by_b": flagged,
        "rate": _num(rate),
        "interval": {"lower": _num(lower), "upper": _num(upper),
                     "method": "exact binomial (Clopper-Pearson), 95%"},
        "pass_a_non_critical_parents": non_critical_a,
        "implied_missed_critical_parents": {
            "estimate": scaled(rate), "lower": scaled(lower), "upper": scaled(upper),
        },
    }


def _reply_stage(
    replies: pd.DataFrame | None, parents: pd.DataFrame | None, labels: dict,
    seed: int, replicates: int,
) -> dict:
    pass_a, pass_b = labels["replies_a"], labels["replies_b"]
    if replies is None or parents is None or pass_a is None or pass_b is None:
        return {"available": False, "missing": _missing(
            replies_frame=replies, parents_frame=parents, labels_replies_a=pass_a,
            labels_replies_b=pass_b)}
    a, b = pass_a.records, pass_b.records
    both = sorted(set(a) & set(b))
    codes = {i: _consensus_codes(a.get(i), b.get(i)) for i in replies.item_id}
    items = _reply_items(replies, parents, codes)
    return {
        "available": True,
        "reply_items": len(items),
        "doubly_coded": len(both),
        "agreement": _reply_agreement([(a[i], b[i]) for i in both], seed, replicates),
        "consensus": {
            name: {"agreed": sum(item[name] is not UNRESOLVED for item in items),
                   "unresolved": sum(item[name] is UNRESOLVED for item in items)}
            for name in REPLY_FIELDS
        },
        **_reply_results(items, seed, replicates),
    }


def _reply_stage_with_third_pass(
    replies: pd.DataFrame | None, parents: pd.DataFrame | None, labels: dict,
    seed: int, replicates: int,
) -> dict:
    """Every reply-stage result again, with pass C resolving A-B disagreements (an addition)."""
    pass_a, pass_b, pass_c = labels["replies_a"], labels["replies_b"], labels["replies_c"]
    if any(part is None for part in (replies, parents, pass_a, pass_b, pass_c)):
        return {"note": THIRD_PASS_NOTE, "available": False, "missing": _missing(
            replies_frame=replies, parents_frame=parents, labels_replies_a=pass_a,
            labels_replies_b=pass_b, labels_replies_c=pass_c)}
    a, b, c = pass_a.records, pass_b.records, pass_c.records
    both = sorted(set(a) & set(b))
    two_pass = {i: _consensus_codes(a.get(i), b.get(i)) for i in replies.item_id}
    codes = {i: _consensus_codes(a.get(i), b.get(i), c.get(i)) for i in replies.item_id}
    items = _reply_items(replies, parents, codes)
    disputed = {i for i in replies.item_id
                if any(value is UNRESOLVED for value in two_pass[i].values())}
    return {
        "note": THIRD_PASS_NOTE,
        "available": True,
        "reply_items": len(items),
        "doubly_coded": len(both),
        "third_pass": {
            "disputed_items": len(disputed),
            "disputed_items_coded_in_c": len(disputed & set(c)),
            "context_items_coded_in_c": len(set(c) - disputed),
        },
        "agreement": _reply_agreement([(a[i], b[i]) for i in both], seed, replicates),
        "consensus": {
            name: {
                "agreed": sum(two_pass[i][name] is not UNRESOLVED for i in codes),
                "resolved_by_third_pass": sum(two_pass[i][name] is UNRESOLVED
                                              and codes[i][name] is not UNRESOLVED
                                              for i in codes),
                "unresolved": sum(codes[i][name] is UNRESOLVED for i in codes),
            }
            for name in REPLY_FIELDS
        },
        **_reply_results(items, seed, replicates),
    }


def _reply_results(items: list[dict], seed: int, replicates: int) -> dict:
    """Rule 4a four ways and the descriptive tables, from consensus-coded reply items."""
    groups = _analysis_groups(items)
    return {
        "rule_4a": {
            "interval_note": INTERVAL_NOTE,
            "agreement_gate": "not applied: no human codes on census items "
                              "(see meta.interpretations)",
            **{name: _rule_4a(name, critical, control, seed, replicates)
               for name, (critical, control) in groups.items()},
        },
        "descriptive": _descriptive(*groups["all_critical"]),
    }


def _reply_items(replies: pd.DataFrame, parents: pd.DataFrame, codes: dict) -> list[dict]:
    """One dict per reply item: its thread, role, parent flags and consensus codes."""
    in_main = dict(zip(parents.item_id, parents.in_main_sample))
    thread_items = replies.groupby("thread_id").item_id.transform("size")
    return [
        {"item_id": row.item_id, "thread_id": row.thread_id, "role": row.role,
         "parent_item_id": row.parent_item_id, "matched_to": row.matched_to,
         "in_main_sample": bool(in_main[row.parent_item_id]), "thread_items": int(size),
         "is_reply": True, **codes[row.item_id]}
        for row, size in zip(replies.itertuples(), thread_items)
    ]


def _consensus_codes(first: dict | None, second: dict | None, third: dict | None = None) -> dict:
    """Per field: A = B gives that value; otherwise a pass C value that agrees with A or B;
    otherwise UNRESOLVED. A pass missing for the item never agrees with anything."""
    codes = {}
    for name in REPLY_FIELDS:
        a, b, c = (_MISSING if labels is None else labels[name]
                   for labels in (first, second, third))
        if a is not _MISSING and a == b:
            codes[name] = a
        elif c is not _MISSING and (c == a or c == b):
            codes[name] = c
        else:
            codes[name] = UNRESOLVED
    return codes


def _analysis_groups(items: list[dict]) -> dict[str, tuple[list, list]]:
    """(critical replies, control replies) for each of the four ways rule 4a is reported."""
    critical = [item for item in items if item["role"] in CRITICAL_ROLES]
    control = [item for item in items if item["role"] == "control"]
    strict = {item["parent_item_id"] for item in items if item["role"] == "strict_critical"}
    largest = _largest_threads(items)
    return {
        "all_critical": (critical, control),
        "strict_critical": (
            [item for item in critical if item["role"] == "strict_critical"],
            [item for item in control if item["matched_to"] in strict],
        ),
        "excluding_main_sample_parents": (
            [item for item in critical if not item["in_main_sample"]],
            [item for item in control if not item["in_main_sample"]],
        ),
        "excluding_largest_5pct_threads": (
            [item for item in critical if item["thread_id"] not in largest],
            [item for item in control if item["thread_id"] not in largest],
        ),
    }


def _largest_threads(items: list[dict]) -> set[str]:
    sizes = {item["thread_id"]: item["thread_items"] for item in items}
    ranked = sorted(sizes, key=lambda thread: (-sizes[thread], thread))
    return set(ranked[: math.ceil(LARGEST_THREADS_SHARE * len(ranked))])


def _rule_4a(
    key: str, critical: list[dict], control: list[dict], seed: int, replicates: int
) -> dict:
    """Rule 4a as in estimates._rule_4a, with intervals from a bootstrap over threads."""

    def disagrees(item: dict) -> bool:
        return item["relation"] in ("COUNTER", "DISMISS", "BOTH")

    def dismisses(item: dict) -> bool:
        return item["relation"] in ("DISMISS", "BOTH")

    def attacks(item: dict) -> bool:
        return item["attacks_person"] is True

    def share(name: str, items: list[dict], domain, indicator) -> dict:
        return _thread_share(f"rule_4a.{key}.{name}", items, domain, indicator, seed, replicates)

    dismiss = share("dismiss_or_both", critical, disagrees, dismisses)
    attacks_critical = share("attacks_critical_parents", critical, _everything, attacks)
    attacks_control = share("attacks_control_parents", control, _everything, attacks)
    replies_in_domain = dismiss["denominator_certain"]
    return {
        "critical_parents": len({item["parent_item_id"] for item in critical}),
        "control_parents": len({item["parent_item_id"] for item in control}),
        "estimates": {
            "dismiss_or_both": {
                "definition": "Among replies under critical parents whose relation is COUNTER, "
                              "DISMISS or BOTH: share DISMISS or BOTH",
                **dismiss,
            },
            "attacks_critical_parents": {
                "definition": "attacks_person rate among all replies under critical parents",
                **attacks_critical,
            },
            "attacks_control_parents": {
                "definition": "attacks_person rate among all replies under control parents "
                              "(the rule's POS-or-NONE baseline)",
                **attacks_control,
            },
        },
        "replies_in_domain": replies_in_domain,
        "verdict": _verdict_rule_4a(
            _bounds(dismiss), replies_in_domain, _bounds(attacks_critical), _bounds(attacks_control)
        ),
    }


def _thread_share(
    key: str, items: list[dict], domain, indicator, seed: int, replicates: int
) -> dict:
    """Share of ``indicator`` within ``domain``, with unresolved codes counted both ways."""
    possible = [_possible_states(item, _everything, domain, indicator) for item in items]
    threads = sorted({item["thread_id"] for item in items})
    position = {thread: k for k, thread in enumerate(threads)}
    thread_of = np.array([position[item["thread_id"]] for item in items], dtype=int)
    scenarios = {
        name: _bootstrap_over_threads(
            key, thread_of, [next(s for s in order if s in p) for p in possible],
            len(threads), seed, replicates,
        )
        for name, order in (("unresolved_as_false", _LOWEST_FIRST),
                            ("unresolved_as_true", _HIGHEST_FIRST))
    }
    lowers = [s["lower"] for s in scenarios.values() if s["lower"] is not None]
    uppers = [s["upper"] for s in scenarios.values() if s["upper"] is not None]
    return {
        "interval": {"lower": min(lowers) if lowers else None,
                     "upper": max(uppers) if uppers else None},
        **scenarios,
        "threads": len(threads),
        "uncertain_items": sum(len(p) > 1 for p in possible),
        "denominator_certain": sum(_OUT not in p for p in possible),
    }


def _bootstrap_over_threads(
    key: str, thread_of: np.ndarray, states: list[int], n_threads: int, seed: int,
    replicates: int,
) -> dict:
    """Pooled ratio and its percentile interval over resamples of whole threads."""
    states = np.array(states, dtype=int)
    numerator = int((states == _TRUE).sum())
    denominator = int(((states == _TRUE) | (states == _FALSE)).sum())
    result = {"estimate": _num(numerator / denominator) if denominator else None,
              "numerator": numerator, "denominator": denominator, "lower": None, "upper": None}
    if not n_threads:
        return result
    true_per_thread = np.bincount(thread_of, weights=states == _TRUE, minlength=n_threads)
    domain_per_thread = np.bincount(thread_of, weights=states != _OUT, minlength=n_threads)
    rng = np.random.default_rng([seed, _stable_int(key)])
    picks = rng.integers(0, n_threads, size=(replicates, n_threads))
    with np.errstate(invalid="ignore", divide="ignore"):
        ratios = true_per_thread[picks].sum(axis=1) / domain_per_thread[picks].sum(axis=1)
    defined = ratios[np.isfinite(ratios)]
    if len(defined):
        lower, upper = np.percentile(defined, [2.5, 97.5])
        result.update(lower=_num(lower), upper=_num(upper))
    return result


def _reply_agreement(pairs: list[tuple[dict, dict]], seed: int, replicates: int) -> dict:
    dimensions = {
        name: DIMENSIONS[name]
        for name in ("stance", "form", "attacks_person", "parent_stance", "relation",
                     "relation_dismiss_or_both")
    }
    dimensions["addressee"] = _Dimension(ADDRESSEE_CODES, _field_value("addressee"))
    dimensions["side"] = _Dimension(SIDE_CODES, _field_value("side"))
    return {
        name: _compare(dimension, pairs, np.ones(len(pairs)), np.zeros(len(pairs), dtype=int),
                       _rng(seed, f"reply_stage.agreement.{name}"), replicates, human=False)
        for name, dimension in dimensions.items()
    }


def _descriptive(critical: list[dict], control: list[dict]) -> dict:
    """side, addressee and side by attacks_person for replies under critical vs control parents."""
    groups = {"critical": critical, "control": control}
    return {
        "note": "Consensus codes; UNRESOLVED where the passes disagree.",
        "side": {g: _counts([i["side"] for i in items], SIDE_CODES) for g, items in groups.items()},
        "addressee": {g: _counts([i["addressee"] for i in items], ADDRESSEE_CODES)
                      for g, items in groups.items()},
        "parent_stance": {g: _counts([i["parent_stance"] for i in items], STANCE_CODES)
                          for g, items in groups.items()},
        "side_by_attacks_person": {g: _side_by_attacks(items) for g, items in groups.items()},
    }


def _side_by_attacks(items: list[dict]) -> dict:
    table = {}
    for side in (*SIDE_CODES, UNRESOLVED):
        attacks = [item["attacks_person"] for item in items if item["side"] == side]
        resolved = [value for value in attacks if value is not UNRESOLVED]
        table[_label(side)] = {
            "replies": len(attacks),
            "attacks_true": sum(value is True for value in attacks),
            "attacks_false": sum(value is False for value in attacks),
            "attacks_unresolved": len(attacks) - len(resolved),
            "attack_rate_among_resolved": _num(sum(resolved) / len(resolved)) if resolved else None,
        }
    return table


def _headline(report: dict) -> dict:
    def verdicts(stage: dict) -> dict:
        return {name: entry["verdict"] for name, entry in stage.get("rule_4a", {}).items()
                if isinstance(entry, dict) and "verdict" in entry}

    return {
        "inputs_present": report["meta"]["inputs_present"],
        "violations": report["validation"]["violations"],
        "verdicts": verdicts(report["reply_stage"]),
        "verdicts_with_third_pass": verdicts(report["reply_stage_with_third_pass"]),
    }


def _meta(args: argparse.Namespace, frames: dict, labels: dict) -> dict:
    return {
        "dataset_sha256": _sha256(args.dataset),
        "seed": args.seed,
        "bootstrap_replicates": args.bootstrap,
        "bootstrap_unit": "thread (top-level comment and its replies)",
        "rows_read": {name: None if frame is None else len(frame)
                      for name, frame in frames.items()},
        "labels_read": {
            name: None if passed is None else {
                "files": passed.files, "records_read": passed.lines_read,
                "valid_records": len(passed.records),
            }
            for name, passed in labels.items()
        },
        "inputs_present": {
            **{name: frame is not None for name, frame in frames.items()},
            **{f"labels_{name}": passed is not None for name, passed in labels.items()},
        },
        "codebook_census_sha256": _sha256(ROOT / "docs/codebook_census.md"),
        "decision_rules_sha256": _sha256(ROOT / "docs/decision_rules.md"),
        "decision_rules_addendum_sha256": _sha256(ROOT / "docs/decision_rules_addendum.md"),
        "interpretations": list(INTERPRETATIONS),
    }


# --- Labels -----------------------------------------------------------------


def _load_labels(directory: Path, task: _Task, expected: set[str]) -> PassLabels:
    """Every ``*.jsonl`` record in a pass directory, validated against the task's format.

    Invalid lines and every copy of an item coded more than once are left out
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
            problems, record = _parse_label(line, task, expected)
            if problems:
                result.violations += [f"{location}: {problem}" for problem in problems]
            else:
                copies.setdefault(record["item_id"], []).append((location, record))
    for item_id, found in sorted(copies.items()):
        if len(found) > 1:
            where = ", ".join(location for location, _ in found)
            result.violations.append(f"item {item_id} coded {len(found)} times ({where})")
        else:
            result.records[item_id] = found[0][1]
    return result


def _parse_label(line: str, task: _Task, expected: set[str]) -> tuple[list[str], dict | None]:
    try:
        record = json.loads(line)
    except json.JSONDecodeError as error:
        return [f"not valid JSON ({error.msg})"], None
    if not isinstance(record, dict):
        return ["not a JSON object"], None
    if set(record) != set(task.keys):
        missing, extra = sorted(set(task.keys) - set(record)), sorted(set(record) - set(task.keys))
        return [f"keys differ from the codebook (missing {missing}, unexpected {extra})"], None
    if record["item_id"] not in expected:
        return [f"item_id {record['item_id']!r} is not in this pass's frame"], None
    return [f"item {record['item_id']}: {error}" for error in _label_errors(record, task)], record


def _label_errors(record: dict, task: _Task) -> list[str]:
    """Departures from the allowed values, including the rule that FORM goes with NEG/MIXED."""
    errors = [
        f"{name}={record[name]!r} not in {list(allowed)}"
        for name, allowed in task.codes.items() if record[name] not in allowed
    ]
    if record["stance"] in CRITICAL_STANCES and record["form"] not in FORM_CODES:
        errors.append(f"form={record['form']!r} not in {list(FORM_CODES)}")
    if record["stance"] not in CRITICAL_STANCES and record["form"] is not None:
        errors.append(f"form={record['form']!r} must be null unless stance is NEG or MIXED")
    errors += [f"{name}={record[name]!r} is not true/false"
               for name in task.booleans if not isinstance(record[name], bool)]
    return errors


def _require_complete(labels: PassLabels, name: str, expected: set[str]) -> dict:
    """The valid records, or stop: selection needs every item coded once and validly."""
    missing = sorted(expected - set(labels.records))
    problems = labels.violations + [f"{name}: item {i} not validly coded" for i in missing]
    if problems:
        print("\n".join(problems[:50]), file=sys.stderr)
        raise SystemExit(f"{name}: {len(problems)} problems; selection needs complete valid labels")
    return labels.records


def _load_labels_if_frame(
    census: Path, name: str, task: _Task, frame: pd.DataFrame | None
) -> PassLabels | None:
    directory = census / "labels" / name
    if frame is None or not any(directory.glob("*.jsonl")):
        return None
    return _load_labels(directory, task, set(frame.item_id))


# --- Small helpers ------------------------------------------------------------


def _load_corpus(dataset: Path) -> list[dict]:
    return json.loads(dataset.read_text(encoding="utf-8"))


def _rng(seed: int, stream: str) -> np.random.Generator:
    return np.random.default_rng([seed, _stable_int(stream)])


def _chunks(items: list, size: int) -> list[list]:
    return [items[start : start + size] for start in range(0, len(items), size)]


def _write_batches(directory: Path, batches: list[list[dict]]) -> int:
    """Replace the directory's ``batch_NN.jsonl`` files with these batches."""
    directory.mkdir(parents=True, exist_ok=True)
    for stale in directory.glob("batch_*.jsonl"):
        stale.unlink()
    width = max(2, len(str(len(batches))))
    for number, batch in enumerate(batches, start=1):
        _write_jsonl(directory / f"batch_{number:0{width}d}.jsonl", batch)
    return len(batches)


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise SystemExit(f"{path} does not exist; run the earlier stage first")
    return _read_csv_if_present(path)


def _read_csv_if_present(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    for column in ("stored_replies", "position_in_thread", "thread_stored_replies"):
        if column in frame:
            frame[column] = frame[column].astype(int)
    for column in ("in_main_sample", "thread_capped"):
        if column in frame:
            frame[column] = frame[column].map({"True": True, "False": False})
    return frame


def _distribution(values) -> dict:
    values = np.asarray(list(values), dtype=float)
    if not len(values):
        return {"count": 0}
    p50, p90, p99 = np.percentile(values, [50, 90, 99])
    return {
        "count": len(values), "min": int(values.min()), "median": _num(p50),
        "p90": _num(p90), "p99": _num(p99), "max": int(values.max()), "total": int(values.sum()),
    }


def _counts(values: list, categories: tuple) -> dict:
    tally = Counter(_label(value) for value in values)
    return {_label(c): tally.get(_label(c), 0) for c in (*categories, UNRESOLVED)}


def _label(value) -> str:
    return "UNRESOLVED" if value is UNRESOLVED else str(value)


def _missing(**inputs) -> list[str]:
    return [name for name, value in inputs.items() if value is None]


if __name__ == "__main__":
    main()
