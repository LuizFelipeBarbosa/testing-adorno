"""Find the critical-exchange candidates, build their rater batches and analyse the labels.

The post hoc test fixed in docs/exchange_rules.md, coded with
docs/codebook_exchange.md, in two stages run at different times:

``frame``
    Only on a clean working tree whose HEAD carries the tag ``exchanges-v1``
    (``--allow-untagged`` runs anyway and marks the output not final). Collects
    the candidate comments of groups (a) to (d), turns the threads they sit in
    into exchanges (a whole thread, or windows of a long one), and writes
    ``exchanges_frame.csv``, ``candidates.csv``, ``selection.json``, rater
    batches for passes A and B (the same exchanges in a different seeded order
    per pass) and a pilot of 12 exchanges under ``annotation/exchange``.
``analyze``
    Validates the exchange labels of passes A and B, measures their agreement,
    counts every indicator of the rules, estimates the shares built in dialogue
    with a bootstrap over threads, applies the reading table and writes
    ``reports/exchange_results.json``.

Everything is deterministic given the corpus, the earlier labels, the search
patterns, the exchange labels and the seed. Raters see only the exchange: rater
records never say which comment was a candidate or why the exchange was picked,
and IDs are assigned after a seeded shuffle. A code the two passes disagree on
is unresolved and counted both ways, as in dialogue_threads.py.
"""

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from annotation_data import ROOT, UNRESOLVED, PassLabels
from critic_census import (
    CENSUS_DIR,
    PARENT_TASK,
    _bootstrap_over_threads,
    _distribution,
    _load_corpus,
    _parent_status,
    _read_csv,
    _require_complete,
    _rng,
    _write_batches,
)
from critic_census import _load_labels as _load_census_labels
from dialogue_threads import (
    BATCH_COMMENTS,
    BATCH_THREADS,
    DIALOGUE_DIR,
    _address_by_letter,
    _comment_total,
    _is_conversation,
    _pack,
    _speaker_label,
    _Thread,
    _threads,
)
from dialogue_threads import _load_pass as _load_dialogue_pass
from estimates import (
    _FALSE,
    _HIGHEST_FIRST,
    _LOWEST_FIRST,
    _OUT,
    _TRUE,
    _YES_NO,
    DEFAULT_BOOTSTRAP,
    DEFAULT_SEED,
    NOT_COMPUTABLE,
    _bounds,
    _compare,
    _Dimension,
    _equals,
    _field_value,
    _NeedsValue,
    _sha256,
    _Strict,
)
from retrieval_verify import RETRIEVAL_DIR, _git_state, _is_instance
from retrieval_verify import _load_pass as _load_retrieval_pass
from retrieval_verify import _read_frame as _read_retrieval_frame
from sampling import _write_json, _write_jsonl

REPO = ROOT
EXCHANGE_DIR = ROOT / "annotation" / "exchange"
PATTERNS = EXCHANGE_DIR / "search_patterns.yaml"
RULES = ROOT / "docs" / "exchange_rules.md"
CODEBOOK = ROOT / "docs" / "codebook_exchange.md"
RELEASE_TAG = "exchanges-v1"

GROUPS = ("a", "b", "c", "d")
VERIFIED_CONCEPTS = (
    "12_voicing_standardization",
    "13_voicing_pseudo_individualization",
    "14_voicing_commodity_critique",
)
WHOLE_THREAD_MAX = 40  # stored replies; a longer thread is read in windows
REPLIES_BEFORE = 10
REPLIES_AFTER = 25
TOP_LEVEL_WINDOW = 25  # a top-level candidate gets the first 25 replies
WINDOW_MAX = 60
PILOT_SIZE = 12
PILOT_WITH_GROUP_A = 6

FRAME_COLUMNS = [
    "exchange_id", "parent_cid", "song_title", "stored_replies", "window_start", "window_end",
    "replies_shown", "whole_thread", "split", "is_conversation_thread",
    *(f"group_{group}" for group in GROUPS), "candidates",
]
CANDIDATE_COLUMNS = ["cid", "parent_cid", "position", *(f"group_{g}" for g in GROUPS),
                     "exchange_id"]

FRAME_NOTES = (
    "Candidates are kept only in threads whose top-level comment is stored and has at least "
    "one stored reply. Reply order is the stored order (file order of comments_merged.json), "
    "as in dialogue_threads.py.",
    "Group (a): comments that both retrieval passes make an instance of the same concept 12, 13 "
    "or 14 (retrieval_verify's yardsticks on annotation/retrieval/labels, the source of "
    "to_confirm.csv); the author's confirmations are not used.",
    "Group (b): annotation/exchange/search_patterns.yaml on the raw text; Latin patterns "
    "case-insensitive, each wrapped as (?<!\\w)(?:PATTERN)(?!\\w); Korean patterns as substrings.",
    "Group (c): top-level comments NEG or MIXED in both census Task P passes whose FORM is COPY "
    "or INDUSTRY in both passes, not necessarily the same one (critic_census 'strict critical').",
    "Group (d): the top-level comment of each conversation-sample thread for which either pass "
    "recorded a non-empty thread_critique or topic INDUSTRY.",
    "Windows: reply positions are 1-based; a reply candidate at position p gets replies "
    "max(1, p-10) to min(stored, p+25), a top-level candidate replies 1 to min(stored, 25). "
    "Windows that overlap or touch (next start <= previous end + 1) merge; a merged window of "
    "more than 60 replies is split into the fewest consecutive parts of at most 60 replies, as "
    "equal as possible; every part is an exchange marked split. Every kept "
    "candidate is shown in an exchange (frame stops otherwise).",
    "An exchange 'contains' a candidate when the candidate is shown in it: the top-level comment "
    "is shown in every exchange of its thread, so a top-level candidate flags them all. In "
    "candidates.csv a top-level candidate is assigned the exchange whose window starts at reply 1.",
    "Speakers are lettered over the comments shown, in order of first appearance, A being the "
    "top-level author; a leading participant handle is rewritten as in dialogue_threads.py.",
    "Passes A and B read the same exchanges (same IDs and content) in a separate seeded order "
    "each, packed separately like dialogue_threads.py; an {\"omitted\": N} marker counts "
    "towards the comment limit.",
    "Pilot: a seeded draw of 6 exchanges containing a group (a) candidate and 6 not (a shortfall "
    "in one is made up from the other). Pilot exchanges stay in the main batches.",
)

# --- Codebook (docs/codebook_exchange.md) ------------------------------------

EXCHANGE_CODES = ("PARALLEL", "RESPONSIVE", "SUSTAINED")
CRITIQUE_CODES = (
    "SAMENESS", "FALSE_DIFFERENCE", "PROMOTION", "COMMODITY", "CONTROL", "LABOUR", "DEPENDENCE",
)
SYSTEM_CODES = ("PROMOTION", "COMMODITY", "CONTROL", "LABOUR", "DEPENDENCE")
FIRST_IN_CODES = ("NONE", "TOP", "REPLY")
CRITICS_CODES = ("0", "1", "2", "3")
DEVELOPMENT_CODES = ("NONE", "REPEATED", "EXTENDED_SAME", "EXTENDED_OTHER")
RESPONSE_CODES = ("NONE", "REASONS", "PERSONAL", "BOTH")

LABEL_KEYS = (
    "exchange_id", "unsure", "exchange", "critique", "single_critique", "first_in", "critics",
    "development", "response",
)
CHOICE_FIELDS = {
    "exchange": EXCHANGE_CODES,
    "first_in": FIRST_IN_CODES,
    "critics": CRITICS_CODES,
    "development": DEVELOPMENT_CODES,
    "response": RESPONSE_CODES,
}
LIST_FIELDS = ("critique", "single_critique")
# Fields resolved between passes: one per code for the list fields; ``unsure`` is not used.
CONSENSUS_FIELDS = (
    *CHOICE_FIELDS, *(f"{field}.{code}" for field in LIST_FIELDS for code in CRITIQUE_CODES),
)

CONSISTENT = "consistent"
AGAINST = "against"
INDETERMINATE = "indeterminate"
LOWER_BAR = 0.50
UPPER_BAR = 0.20

ANALYSIS_NOTES = (
    "Only exchanges validly coded in both passes are analysed; exchanges missing from a pass "
    "are listed under validation.missing and left out (labels incomplete), not counted both "
    "ways.",
    "Counts: an indicator is computed on each pass's own record; 'both passes' counts exchanges "
    "where it holds in both, 'either pass' where it holds in at least one.",
    "Shares: consensus is per field, critique and single_critique code by code. A field the "
    "passes code differently is unresolved; for each share each exchange takes, over the two "
    "rater values of each unresolved field the share reads, the state that makes the share "
    "smallest (unresolved_as_false) or largest (unresolved_as_true). Being outside the "
    "denominator is one of the states, as in dialogue_threads.py. Combinations the codebook's "
    "consistency rules forbid are not considered. The interval is the envelope of the two "
    "scenarios, and the reading is taken from it.",
    "Because consensus is per field, a share's per-field bounds can be wider than the per-pass "
    "counts (e.g. two raters who both call an exchange critical, on different codes).",
    "Intervals: 2.5 and 97.5 percentiles of a bootstrap that resamples threads (parent_cid) "
    "with replacement; the exchanges found are a search, not a probability sample, so the "
    "interval describes variation between threads among the exchanges found.",
    "LABOUR alone: critique contains LABOUR (docs/exchange_rules.md reports it on its own "
    "because it is not a claim of Adorno's two texts).",
    "Repeated only: development REPEATED. Exchange shape (PARALLEL, RESPONSIVE, SUSTAINED) is "
    "counted among critical exchanges.",
    "By candidate group: an exchange is in 'contains (a) or (c)' when a group (a) or (c) "
    "candidate is shown in it, otherwise in 'only (b) or (d)'.",
    "Agreement is unweighted over exchanges coded in both passes; 'unsure' is reported, not used.",
)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    stages = {"frame": run_frame, "analyze": run_analyze}
    stages[args.stage](args)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/comments_merged.json")
    parser.add_argument("--exchange-dir", type=Path, default=EXCHANGE_DIR,
                        help="where frame writes and analyze reads (a temporary directory for "
                             "a dry run)")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    stages = parser.add_subparsers(dest="stage", required=True)

    frame = stages.add_parser("frame", help="collect candidates, build exchanges and batches")
    frame.add_argument("--patterns", type=Path, default=PATTERNS)
    frame.add_argument("--retrieval-dir", type=Path, default=RETRIEVAL_DIR)
    frame.add_argument("--census-dir", type=Path, default=CENSUS_DIR)
    frame.add_argument("--dialogue-dir", type=Path, default=DIALOGUE_DIR)
    frame.add_argument(
        "--allow-untagged", action="store_true",
        help=f"run without a clean tree tagged {RELEASE_TAG} (dry runs, pilot); marked not final",
    )

    analyze = stages.add_parser("analyze", help="validate labels and apply the reading table")
    analyze.add_argument("--output", type=Path, default=ROOT / "reports/exchange_results.json")
    analyze.add_argument("--allow-invalid", action="store_true")
    analyze.add_argument("--bootstrap", type=int, default=DEFAULT_BOOTSTRAP)
    return parser.parse_args(argv)


# --- Stage: frame --------------------------------------------------------------


@dataclass(frozen=True)
class _Exchange:
    parent_cid: str
    first: int  # first reply shown, 1-based
    last: int  # last reply shown
    whole_thread: bool
    split: bool  # one part of a merged window longer than WINDOW_MAX


def run_frame(args: argparse.Namespace) -> None:
    """Candidates, exchanges, rater batches and pilot under ``--exchange-dir``."""
    release = _release_state(args.allow_untagged)
    records = _load_corpus(args.dataset)
    threads = _threads(records)
    matchers = _search_matchers(args.patterns)
    found = {
        "a": _retrieval_verified_cids(args.retrieval_dir),
        "b": _pattern_cids(records, matchers),
        "c": _strict_critical_parent_cids(args.census_dir),
        "d": _dialogue_critique_parent_cids(args.dialogue_dir),
    }
    candidates = _candidate_table(threads, found)
    exchanges = _shuffled(_build_exchanges(threads, candidates), args.seed)
    frame = _exchange_frame(exchanges, threads, candidates)
    candidates["exchange_id"] = _exchange_of_candidates(candidates, frame)

    out = args.exchange_dir
    out.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out / "exchanges_frame.csv", index=False, lineterminator="\n")
    candidates[CANDIDATE_COLUMNS].to_csv(out / "candidates.csv", index=False, lineterminator="\n")

    items, handles = _rater_items(frame, threads)
    batches = {}
    for name in ("pass_a", "pass_b"):
        order = _rng(args.seed, f"{name}.order").permutation(len(items))
        packed = _pack([items[k] for k in order])
        _write_batches(out / "batches" / name, packed)
        batches[name] = {
            "batches": len(packed),
            "exchanges_per_batch": [len(batch) for batch in packed],
            "comments_per_batch": [_comment_total(batch) for batch in packed],
        }
    pilot_ids = _draw_pilot(frame, args.seed)
    (out / "pilot").mkdir(parents=True, exist_ok=True)
    _write_jsonl(out / "pilot/batch.jsonl",
                 [item for item in items if item["exchange_id"] in pilot_ids])

    selection = {
        "final": release["final"],
        "release": release,
        "seed": args.seed,
        "dataset": {"file": args.dataset.name, "sha256": _sha256(args.dataset)},
        "patterns_sha256": _sha256(args.patterns),
        "rules_sha256": _sha256(RULES),
        "codebook_sha256": _sha256(CODEBOOK),
        "limits": {
            "whole_thread_max_replies": WHOLE_THREAD_MAX, "replies_before": REPLIES_BEFORE,
            "replies_after": REPLIES_AFTER, "top_level_window": TOP_LEVEL_WINDOW,
            "window_max": WINDOW_MAX, "batch_exchanges": BATCH_THREADS,
            "batch_comments": BATCH_COMMENTS, "pilot_size": PILOT_SIZE,
        },
        "candidates": _candidate_summary(found, candidates, threads, records, matchers),
        "exchanges": _exchange_summary(frame),
        "batches": batches,
        "pilot": {
            "exchange_ids": pilot_ids,
            "with_group_a": int(frame[frame.exchange_id.isin(pilot_ids)].group_a.sum()),
        },
        "leading_handles": dict(sorted(handles.items())),
        "notes": list(FRAME_NOTES),
    }
    _write_json(out / "selection.json", selection)
    print(json.dumps(_frame_headline(selection), indent=2))


def _release_state(allow_untagged: bool) -> dict:
    """The git state, or stop unless the tree is clean and HEAD carries the tag.

    With ``allow_untagged`` it never stops, and the output is never final.
    """
    state = _git_state(REPO, RELEASE_TAG)
    problems = []
    if state["commit"] is None:
        problems.append(f"git could not be queried in {REPO}")
    else:
        if not state["clean_tree"]:
            problems.append("the git working tree is not clean (see `git status`)")
        if not state["head_tagged"]:
            problems.append(f"HEAD ({state['commit'][:12]}) does not carry the tag {RELEASE_TAG}")
    if problems and not allow_untagged:
        raise SystemExit(
            "frame refused: " + "; ".join(problems) + f". Exchanges are built only from the "
            f"rules, guide and patterns tagged {RELEASE_TAG}; use --allow-untagged for a dry run "
            "or the pilot (not final)."
        )
    return {**state, "tag": RELEASE_TAG, "allow_untagged": allow_untagged,
            "final": not problems and not allow_untagged}


# --- Candidate groups ------------------------------------------------------------


def _retrieval_verified_cids(retrieval_dir: Path) -> set[str]:
    """Group (a): comments both retrieval passes make an instance of concept 12, 13 or 14."""
    frame = _read_retrieval_frame(retrieval_dir / "candidates_frame.csv")
    second = _read_retrieval_frame(retrieval_dir / "pass_b_frame.csv")
    a, b = (_require_valid(_load_retrieval_pass(retrieval_dir / "labels" / name, expected),
                           f"retrieval labels/{name}")
            for name, expected in (("pass_a", set(frame.item_id)),
                                   ("pass_b", set(second.item_id))))
    verified = {
        item for item in a if item in b
        and any(_is_instance(concept, a[item]) and _is_instance(concept, b[item])
                for concept in VERIFIED_CONCEPTS)
    }
    return set(frame.cid[frame.item_id.isin(verified)])


def _search_matchers(path: Path) -> dict[str, re.Pattern]:
    """One matcher per pattern category: Latin whole words, case-insensitive; Korean substrings."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    matchers = {
        f"latin.{category}": re.compile(
            "|".join(rf"(?<!\w)(?:{pattern})(?!\w)" for pattern in patterns), re.IGNORECASE)
        for category, patterns in raw["latin"].items()
    }
    matchers["korean"] = re.compile("|".join(re.escape(term) for term in raw["korean"]))
    return matchers


def _pattern_cids(records: list[dict], matchers: dict[str, re.Pattern]) -> set[str]:
    """Group (b): comments whose raw text any search pattern matches."""
    return {record["cid"] for record in records
            if any(matcher.search(record["text"]) for matcher in matchers.values())}


def _strict_critical_parent_cids(census_dir: Path) -> set[str]:
    """Group (c): top-level comments NEG or MIXED with FORM COPY or INDUSTRY in both passes."""
    parents = _read_csv(census_dir / "parents_frame.csv")
    second = _read_csv(census_dir / "parents_b_frame.csv")
    pass_a, pass_b = (
        _require_complete(_load_census_labels(census_dir / "labels" / name, PARENT_TASK, expected),
                          f"labels/{name}", expected)
        for name, expected in (("parents_a", set(parents.item_id)),
                               ("parents_b", set(second.item_id)))
    )
    strict = _parent_status(parents, pass_a, pass_b).strict
    return set(parents[parents.item_id.isin(strict)].cid)


def _dialogue_critique_parent_cids(dialogue_dir: Path) -> set[str]:
    """Group (d): sampled conversation threads with a critique or topic INDUSTRY in either pass."""
    frame = _read_csv(dialogue_dir / "threads_frame.csv")
    expected = set(frame.thread_id)
    flagged = set()
    for name in ("pass_a", "pass_b"):
        records = _require_valid(_load_dialogue_pass(dialogue_dir / "labels" / name, expected),
                                 f"dialogue labels/{name}")
        flagged |= {thread for thread, record in records.items()
                    if record["thread_critique"] or record["topic"] == "INDUSTRY"}
    return set(frame.parent_cid[frame.thread_id.isin(flagged)])


def _require_valid(labels: PassLabels, name: str) -> dict:
    """The valid records, or stop: candidates are taken only from clean earlier labels."""
    if labels.violations:
        print("\n".join(labels.violations[:50]), file=sys.stderr)
        raise SystemExit(f"{name}: {len(labels.violations)} problems; fix them first")
    return labels.records


def _candidate_table(threads: dict[str, _Thread], found: dict[str, set]) -> pd.DataFrame:
    """One row per candidate in a thread with a stored top-level comment and a stored reply,
    in thread and stored order; position 0 is the top-level comment."""
    place = {}
    for parent_cid, thread in threads.items():
        if thread.replies:
            place[parent_cid] = (parent_cid, 0)
            place.update({reply["cid"]: (parent_cid, k)
                          for k, reply in enumerate(thread.replies, start=1)})
    cids = sorted(set().union(*found.values()) & set(place), key=lambda cid: place[cid])
    table = pd.DataFrame({
        "cid": cids,
        "parent_cid": [place[cid][0] for cid in cids],
        "position": [place[cid][1] for cid in cids],
    })
    for group in GROUPS:
        table[f"group_{group}"] = table.cid.isin(found[group])
    return table


# --- Exchanges ---------------------------------------------------------------------


def _windows(stored: int, positions) -> list[tuple[int, int, bool]]:
    """(first reply, last reply, split) of each exchange in a thread of ``stored`` replies
    with candidates at ``positions`` (0 = the top-level comment)."""
    if stored <= WHOLE_THREAD_MAX:
        return [(1, stored, False)]
    spans = sorted(
        (1, min(stored, TOP_LEVEL_WINDOW)) if position == 0
        else (max(1, position - REPLIES_BEFORE), min(stored, position + REPLIES_AFTER))
        for position in set(positions)
    )
    merged = []
    for first, last in spans:
        if merged and first <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], last)
        else:
            merged.append([first, last])
    return [(start, end, last - first + 1 > WINDOW_MAX)
            for first, last in merged for start, end in _equal_parts(first, last)]


def _equal_parts(first: int, last: int) -> list[tuple[int, int]]:
    """The span cut into the fewest consecutive parts of at most WINDOW_MAX replies,
    as equal as possible (66 replies become 33 + 33, not 60 + 6)."""
    length = last - first + 1
    parts = -(-length // WINDOW_MAX)
    size, longer = divmod(length, parts)
    spans, start = [], first
    for part in range(parts):
        end = start + size + (1 if part < longer else 0) - 1
        spans.append((start, end))
        start = end + 1
    return spans


def _build_exchanges(threads: dict[str, _Thread], candidates: pd.DataFrame) -> list[_Exchange]:
    """Every exchange, in parent cid and window order."""
    exchanges = []
    for parent_cid, group in candidates.groupby("parent_cid", sort=True):
        stored = len(threads[parent_cid].replies)
        exchanges += [_Exchange(parent_cid, first, last, stored <= WHOLE_THREAD_MAX, split)
                      for first, last, split in _windows(stored, group.position)]
    return exchanges


def _shuffled(exchanges: list[_Exchange], seed: int) -> list[_Exchange]:
    order = _rng(seed, "exchanges.ids").permutation(len(exchanges))
    return [exchanges[k] for k in order]


def _exchange_frame(
    exchanges: list[_Exchange], threads: dict[str, _Thread], candidates: pd.DataFrame
) -> pd.DataFrame:
    """One row per exchange, IDs X001... in the (shuffled) order given."""
    width = max(3, len(str(len(exchanges))))
    by_thread = dict(tuple(candidates.groupby("parent_cid")))
    rows = []
    for number, exchange in enumerate(exchanges, start=1):
        thread = threads[exchange.parent_cid]
        mine = by_thread[exchange.parent_cid]
        shown = mine[(mine.position == 0)
                     | mine.position.between(exchange.first, exchange.last)]
        rows.append({
            "exchange_id": f"X{number:0{width}d}",
            "parent_cid": exchange.parent_cid,
            "song_title": thread.parent["song_title"],
            "stored_replies": len(thread.replies),
            "window_start": exchange.first,
            "window_end": exchange.last,
            "replies_shown": exchange.last - exchange.first + 1,
            "whole_thread": exchange.whole_thread,
            "split": exchange.split,
            "is_conversation_thread": _is_conversation(thread),
            **{f"group_{group}": bool(shown[f"group_{group}"].any()) for group in GROUPS},
            "candidates": len(shown),
        })
    return pd.DataFrame(rows, columns=FRAME_COLUMNS)


def _exchange_of_candidates(candidates: pd.DataFrame, frame: pd.DataFrame) -> list[str]:
    """The exchange each candidate's own window (or part of it) ended up in; stops if a kept
    candidate is in none."""
    windows = {}
    for row in frame.itertuples():
        windows.setdefault(row.parent_cid, []).append(row)
    assigned = []
    for row in candidates.itertuples():
        position = max(row.position, 1)  # a top-level candidate's window starts at reply 1
        found = [w.exchange_id for w in windows.get(row.parent_cid, [])
                 if w.window_start <= position <= w.window_end]
        if not found:
            raise SystemExit(f"candidate {row.cid} (reply {row.position} of {row.parent_cid}) "
                             "is in no exchange; the window construction is wrong")
        assigned.append(found[0])
    return assigned


def _rater_items(frame: pd.DataFrame, threads: dict[str, _Thread]) -> tuple[list[dict], Counter]:
    """Rater records in frame order and a tally of what happened to each reply's leading handle."""
    items, tally = [], Counter()
    for row in frame.itertuples():
        thread = threads[row.parent_cid]
        item, outcomes = _rater_item(row.exchange_id, thread.parent,
                                     thread.replies[row.window_start - 1 : row.window_end],
                                     omitted=row.window_start - 1)
        items.append(item)
        tally.update(outcomes)
    return items, tally


def _rater_item(
    exchange_id: str, parent: dict, replies: list[dict], omitted: int
) -> tuple[dict, list[str]]:
    """The top-level comment, an omitted marker if replies are skipped, then the shown replies,
    speakers lettered over what is shown."""
    shown = [parent, *replies]
    letters = {}
    for comment in shown:
        letters.setdefault(comment["channel"], _speaker_label(len(letters)))
    letter_of_handle = {comment["author"]: letters[comment["channel"]] for comment in shown}

    comments = [{"speaker": letters[parent["channel"]], "text": parent["text"]}]
    if omitted:
        comments.append({"omitted": omitted})
    outcomes = []
    for reply in replies:
        text, outcome = _address_by_letter(reply["text"], letter_of_handle)
        comments.append({"speaker": letters[reply["channel"]], "text": text})
        outcomes.append(outcome)
    item = {"exchange_id": exchange_id, "song_title": parent["song_title"],
            "artists": parent["artists"], "comments": comments}
    return item, outcomes


def _draw_pilot(frame: pd.DataFrame, seed: int) -> list[str]:
    """PILOT_SIZE exchange IDs: half with a group (a) candidate, half without, seeded."""
    pools = []
    for flag in (True, False):
        members = sorted(frame.exchange_id[frame.group_a == flag])
        order = _rng(seed, f"pilot.group_a_{flag}").permutation(len(members))
        pools.append([members[k] for k in order])
    with_a, without_a = pools
    take_a = min(len(with_a), max(PILOT_WITH_GROUP_A, PILOT_SIZE - len(without_a)))
    picked = with_a[:take_a] + without_a[: PILOT_SIZE - take_a]
    return sorted(picked)


def _candidate_summary(
    found: dict[str, set], candidates: pd.DataFrame, threads: dict[str, _Thread],
    records: list[dict], matchers: dict[str, re.Pattern],
) -> dict:
    flags = candidates[[f"group_{group}" for group in GROUPS]]
    combinations = Counter("".join(g for g in GROUPS if row[f"group_{g}"])
                           for _, row in flags.iterrows())
    return {
        "found_before_restriction": {group: len(found[group]) for group in GROUPS},
        "kept": {group: int(candidates[f"group_{group}"].sum()) for group in GROUPS},
        "kept_total": len(candidates),
        "kept_top_level": int((candidates.position == 0).sum()),
        "pairwise_overlaps": {
            f"{first}&{second}": int((candidates[f"group_{first}"]
                                      & candidates[f"group_{second}"]).sum())
            for k, first in enumerate(GROUPS) for second in GROUPS[k + 1 :]
        },
        "group_combinations": dict(sorted(combinations.items())),
        "pattern_categories": {
            name: sum(bool(matcher.search(record["text"])) for record in records)
            for name, matcher in matchers.items()
        },
        "threads": int(candidates.parent_cid.nunique()),
        "threads_with_more_than_whole_thread_max": int(sum(
            len(threads[cid].replies) > WHOLE_THREAD_MAX for cid in candidates.parent_cid.unique()
        )),
        "without_exchange": int((candidates.exchange_id == "").sum()),
    }


def _exchange_summary(frame: pd.DataFrame) -> dict:
    comments_shown = 1 + frame.replies_shown
    return {
        "exchanges": len(frame),
        "threads": int(frame.parent_cid.nunique()),
        "whole_thread": int(frame.whole_thread.sum()),
        "windows": int((~frame.whole_thread).sum()),
        "split_parts": int(frame.split.sum()),
        "threads_with_split_windows": int(frame.parent_cid[frame.split].nunique()),
        "conversation_thread_exchanges": int(frame.is_conversation_thread.sum()),
        "conversation_threads": int(frame.parent_cid[frame.is_conversation_thread].nunique()),
        "by_group": {group: int(frame[f"group_{group}"].sum()) for group in GROUPS},
        "comments_shown": _distribution(comments_shown),
        "replies_omitted_before_window": int((frame.window_start - 1).sum()),
    }


def _frame_headline(selection: dict) -> dict:
    return {
        "final": selection["final"],
        "candidates": {key: selection["candidates"][key] for key in (
            "found_before_restriction", "kept", "kept_total", "pairwise_overlaps", "threads",
            "without_exchange")},
        "exchanges": selection["exchanges"],
        "batches_per_pass": {name: entry["batches"]
                             for name, entry in selection["batches"].items()},
        "pilot": selection["pilot"],
        "leading_handles": selection["leading_handles"],
    }


# --- Stage: analyze ----------------------------------------------------------------


def run_analyze(args: argparse.Namespace) -> None:
    """Whatever labels exist -> reports/exchange_results.json, saying what is missing."""
    out = args.exchange_dir
    frame = _read_frame(out / "exchanges_frame.csv")
    candidates = _read_frame(out / "candidates.csv")
    selection = json.loads(_existing(out / "selection.json").read_text(encoding="utf-8"))
    expected = set(frame.exchange_id)
    labels = {name: _load_pass_if_present(out / "labels" / name, expected)
              for name in ("pass_a", "pass_b")}
    violations = [v for passed in labels.values() if passed for v in passed.violations]
    if violations and not args.allow_invalid:
        print("\n".join(violations[:50]), file=sys.stderr)
        raise SystemExit(f"{len(violations)} label violations; fix them or pass --allow-invalid")

    missing = {name: sorted(expected - set(passed.records)) if passed else sorted(expected)
               for name, passed in labels.items()}
    report = {
        "meta": _analysis_meta(args, frame, selection, labels),
        "validation": {
            "violations": len(violations),
            "messages": violations,
            "complete": not any(missing.values()),
            "missing": missing,
        },
        "frame": _frame_section(frame, candidates),
        **_analysis(frame, labels, args.seed, args.bootstrap),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    _write_json(args.output, report)
    print(_summary_text(report))


def _analysis(frame: pd.DataFrame, labels: dict, seed: int, replicates: int) -> dict:
    if labels["pass_a"] is None or labels["pass_b"] is None:
        absent = [f"labels/{name}" for name, passed in labels.items() if passed is None]
        return {"available": False, "missing_inputs": absent}
    a, b = labels["pass_a"].records, labels["pass_b"].records
    exchanges = [_analysed_exchange(row, a[row.exchange_id], b[row.exchange_id])
                 for row in frame.itertuples() if row.exchange_id in a and row.exchange_id in b]
    conversation = [e for e in exchanges if e["conversation"]]
    return {
        "available": True,
        "coverage": {
            "exchanges": len(frame),
            "coded_in_pass_a": len(a),
            "coded_in_pass_b": len(b),
            "analysed_coded_in_both": len(exchanges),
            "threads_analysed": len({e["parent_cid"] for e in exchanges}),
        },
        "agreement": _agreement([(e["pass_a"], e["pass_b"]) for e in exchanges], seed, replicates),
        "consensus": {
            name: {"agreed": sum(e[name] is not UNRESOLVED for e in exchanges),
                   "unresolved": sum(e[name] is UNRESOLVED for e in exchanges)}
            for name in CONSENSUS_FIELDS
        },
        "unsure": {name: sum(record["unsure"] for record in passed.records.values())
                   for name, passed in labels.items()},
        **_results(exchanges, "all", seed, replicates),
        "conversation_threads_only": _results(conversation, "conversation", seed, replicates),
        "by_candidate_group": {
            group: {
                "exchanges": len(members),
                **{name: _count(members, INDICATORS[name][0])
                   for name in ("critical_exchange", "built_in_dialogue")},
            }
            for group, members in (
                ("contains_a_or_c", [e for e in exchanges if e["a_or_c"]]),
                ("only_b_or_d", [e for e in exchanges if not e["a_or_c"]]),
            )
        },
        "examples": {
            "built_in_dialogue_both_passes": [
                {"exchange_id": e["exchange_id"], "parent_cid": e["parent_cid"]}
                for e in exchanges if _built_in_dialogue(e["pass_a"])
                and _built_in_dialogue(e["pass_b"])
            ],
        },
    }


def _analysed_exchange(row, first: dict, second: dict) -> dict:
    """Frame facts, each pass's flattened record and the consensus of one exchange."""
    flat_a, flat_b = _flatten(first), _flatten(second)
    return {"exchange_id": row.exchange_id, "parent_cid": row.parent_cid,
            "conversation": bool(row.is_conversation_thread),
            "a_or_c": bool(row.group_a or row.group_c),
            "pass_a": flat_a, "pass_b": flat_b, **_consensus(flat_a, flat_b)}


def _consensus(first: dict, second: dict) -> dict:
    """Per consensus field the value both passes give, otherwise UNRESOLVED; and, under
    ``candidates``, the two values given for each unresolved field."""
    return {
        **{name: first[name] if first[name] == second[name] else UNRESOLVED
           for name in CONSENSUS_FIELDS},
        "candidates": {name: (first[name], second[name])
                       for name in CONSENSUS_FIELDS if first[name] != second[name]},
    }


def _flatten(record: dict) -> dict:
    """One value per field; each critique code of each list becomes a yes/no field."""
    flat = {name: record[name] for name in CHOICE_FIELDS}
    flat.update({f"{field}.{code}": code in record[field]
                 for field in LIST_FIELDS for code in CRITIQUE_CODES})
    return flat


# --- Indicators (docs/exchange_rules.md, "Definitions") -------------------------


def _any_code(codes: tuple):
    return lambda e: any(e[f"critique.{code}"] for code in codes)


def _emergent(e) -> bool:
    return any(e[f"critique.{code}"] and not e[f"single_critique.{code}"]
               for code in CRITIQUE_CODES)


def _built_in_dialogue(e) -> bool:
    return _emergent(e) or e["development"] == "EXTENDED_OTHER"


_critical = _any_code(CRITIQUE_CODES)
_system = _any_code(SYSTEM_CODES)

INDICATORS = {
    "critical_exchange": (_critical, "critique not empty"),
    **{f"critique_{code}": (_any_code((code,)), f"critique contains {code}")
       for code in CRITIQUE_CODES},
    "system_critique": (_system, "critique contains " + ", ".join(SYSTEM_CODES)),
    "system_critique_excluding_labour": (
        _any_code(tuple(c for c in SYSTEM_CODES if c != "LABOUR")),
        "critique contains PROMOTION, COMMODITY, CONTROL or DEPENDENCE"),
    "labour": (_any_code(("LABOUR",)), "critique contains LABOUR (reported alone)"),
    "emergent": (_emergent, "critique contains a code that single_critique does not"),
    "built_in_dialogue": (_built_in_dialogue, "emergent, or development EXTENDED_OTHER"),
    "developed": (lambda e: e["development"] in ("EXTENDED_SAME", "EXTENDED_OTHER"),
                  "development EXTENDED_SAME or EXTENDED_OTHER"),
    "repeated_only": (_equals("development", "REPEATED"), "development REPEATED"),
    "arises_in_reply": (_equals("first_in", "REPLY"), "first_in REPLY"),
    **{f"critics_{n}": (_equals("critics", n), f"critics {n}") for n in ("1", "2", "3")},
    **{f"response_{code}": (_equals("response", code), f"response {code}")
       for code in ("REASONS", "PERSONAL", "BOTH")},
    **{f"exchange_{code}_among_critical": (
        lambda e, code=code: _critical(e) and e["exchange"] == code,
        f"critical exchange with exchange {code}") for code in EXCHANGE_CODES},
}
SHARE_DOMAINS = ("critical_exchange", "system_critique")
SHARE_INDICATORS = ("built_in_dialogue", "emergent", "developed", "repeated_only",
                    "arises_in_reply")


# --- Results -------------------------------------------------------------------------


def _results(exchanges: list[dict], prefix: str, seed: int, replicates: int) -> dict:
    """Counts of every indicator, shares among critical and system-critique exchanges, and
    the reading of the share built in dialogue."""
    shares = {
        domain: {
            name: {"definition": f"Among exchanges with {INDICATORS[domain][1]}: share with "
                                 f"{INDICATORS[name][1]}",
                   **_share(f"{prefix}.{domain}.{name}", exchanges, INDICATORS[domain][0],
                            INDICATORS[name][0], seed, replicates)}
            for name in SHARE_INDICATORS
        }
        for domain in SHARE_DOMAINS
    }
    return {
        "counts": {
            "exchanges": len(exchanges),
            "threads": len({e["parent_cid"] for e in exchanges}),
            "indicators": {name: {"definition": text, **_count(exchanges, predicate)}
                           for name, (predicate, text) in INDICATORS.items()},
        },
        "shares": shares,
        "decision": {
            f"built_in_dialogue_among_{domain}": _reading(
                _bounds(shares[domain]["built_in_dialogue"]))
            for domain in SHARE_DOMAINS
        },
    }


def _count(exchanges: list[dict], predicate) -> dict:
    """Exchanges and distinct threads where the indicator holds in both passes / either pass."""
    both = [e for e in exchanges if predicate(e["pass_a"]) and predicate(e["pass_b"])]
    either = [e for e in exchanges if predicate(e["pass_a"]) or predicate(e["pass_b"])]
    return {
        "exchanges_both_passes": len(both),
        "threads_both_passes": len({e["parent_cid"] for e in both}),
        "exchanges_either_pass": len(either),
        "threads_either_pass": len({e["parent_cid"] for e in either}),
    }


def _share(
    key: str, exchanges: list[dict], domain, indicator, seed: int, replicates: int
) -> dict:
    """P(indicator | domain), unresolved counted both ways, bootstrap over threads."""
    possible = [_possible_states(e, domain, indicator) for e in exchanges]
    threads = sorted({e["parent_cid"] for e in exchanges})
    position = {thread: k for k, thread in enumerate(threads)}
    thread_of = np.array([position[e["parent_cid"]] for e in exchanges], dtype=int)
    scenarios = {
        name: _bootstrap_over_threads(key, thread_of, [next(s for s in order if s in p)
                                                       for p in possible],
                                      len(threads), seed, replicates)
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
        "uncertain_exchanges": sum(len(p) > 1 for p in possible),
        "denominator_certain": sum(_OUT not in p for p in possible),
    }


def _possible_states(exchange: dict, domain, indicator) -> set:
    """Every state the exchange could be in over the two rater values of each unresolved field
    the predicates read, leaving out combinations the codebook forbids."""
    states, pending = set(), [{}]
    while pending:
        filled = pending.pop()
        values = {**exchange, **filled}
        view = _Strict(values)
        try:
            state = (_TRUE if indicator(view) else _FALSE) if domain(view) else _OUT
        except _NeedsValue as need:
            pending += [{**filled, need.field: value}
                        for value in exchange["candidates"][need.field]]
            continue
        if not _incoherences(values):
            states.add(state)
    return states


def _incoherences(values: dict) -> list[str]:
    """The codebook's consistency rules, checked wherever the values involved are known."""

    def value(name: str):
        return values.get(name, UNRESOLVED)

    problems = [f"single_critique has {code} but critique does not" for code in CRITIQUE_CODES
                if value(f"single_critique.{code}") is True and value(f"critique.{code}") is False]
    critique = [value(f"critique.{code}") for code in CRITIQUE_CODES]
    if all(flag is False for flag in critique):
        problems += [f"{name} {value(name)} must be {required} when critique is empty"
                     for name, required in (("first_in", "NONE"), ("critics", "0"),
                                            ("development", "NONE"), ("response", "NONE"))
                     if value(name) is not UNRESOLVED and value(name) != required]
    elif any(flag is True for flag in critique):
        if value("first_in") == "NONE":
            problems.append("first_in NONE when critique is not empty")
        if value("critics") == "0":
            problems.append("critics 0 when critique is not empty")
    if value("development") in ("REPEATED", "EXTENDED_OTHER") and value("critics") in ("0", "1"):
        problems.append(f"development {value('development')} needs critics of at least 2, "
                        f"not {value('critics')}")
    return problems


def _reading(bounds: tuple) -> str:
    """The table in docs/exchange_rules.md, 'Reading the result'."""
    lower, upper = bounds
    if lower is None or upper is None:
        return NOT_COMPUTABLE
    if lower > LOWER_BAR:
        return CONSISTENT
    if upper < UPPER_BAR:
        return AGAINST
    return INDETERMINATE


def _agreement(pairs: list[tuple[dict, dict]], seed: int, replicates: int) -> dict:
    """Pass A against pass B: each field, each critique code of both lists, and each indicator."""
    dimensions = {name: _Dimension(codes, _field_value(name))
                  for name, codes in CHOICE_FIELDS.items() if name != "critics"}
    dimensions["critics"] = _Dimension(CRITICS_CODES, _field_value("critics"),
                                       ordinal={code: int(code) for code in CRITICS_CODES})
    for field in LIST_FIELDS:
        for code in CRITIQUE_CODES:
            name = f"{field}.{code}"
            dimensions[name] = _Dimension(_YES_NO, _field_value(name), binary=True)

    def compare(name: str, dimension: _Dimension) -> dict:
        return _compare(dimension, pairs, np.ones(len(pairs)), np.zeros(len(pairs), dtype=int),
                        _rng(seed, f"agreement.{name}"), replicates, human=False)

    return {
        "exchanges": len(pairs),
        "fields": {name: compare(name, dimension) for name, dimension in dimensions.items()},
        "indicators": {name: compare(f"indicator.{name}",
                                     _Dimension(_YES_NO, predicate, binary=True))
                       for name, (predicate, _) in INDICATORS.items()},
    }


def _frame_section(frame: pd.DataFrame, candidates: pd.DataFrame) -> dict:
    return {
        "candidates": {group: int(candidates[f"group_{group}"].sum()) for group in GROUPS},
        "candidates_total": len(candidates),
        "exchanges": len(frame),
        "threads": int(frame.parent_cid.nunique()),
        "conversation_thread_exchanges": int(frame.is_conversation_thread.sum()),
        "conversation_threads": int(frame.parent_cid[frame.is_conversation_thread].nunique()),
        "split_parts": int(frame.split.sum()),
    }


def _analysis_meta(
    args: argparse.Namespace, frame: pd.DataFrame, selection: dict, labels: dict
) -> dict:
    dataset_sha256 = _sha256(args.dataset)
    hashes = {"rules_sha256": _sha256(RULES), "codebook_sha256": _sha256(CODEBOOK),
              "patterns_sha256": _sha256(PATTERNS)}
    return {
        **{f"analysis_{key}": value for key, value in _git_state(REPO, RELEASE_TAG).items()},
        "release_tag": RELEASE_TAG,
        "frame": {key: selection.get(key) for key in (
            "final", "release", "seed", "dataset", "patterns_sha256", "rules_sha256",
            "codebook_sha256")},
        "seed": args.seed,
        "bootstrap_replicates": args.bootstrap,
        "bootstrap_unit": "thread (parent_cid)",
        "dataset_sha256": dataset_sha256,
        "dataset_matches_frame": dataset_sha256 == selection.get("dataset", {}).get("sha256"),
        **hashes,
        "hashes_match_frame": {name: digest == selection.get(name)
                               for name, digest in hashes.items()},
        "exchanges_in_frame": len(frame),
        "labels_read": {
            name: None if passed is None else {
                "files": passed.files, "records_read": passed.lines_read,
                "valid_records": len(passed.records),
            }
            for name, passed in labels.items()
        },
        "interpretations": list(ANALYSIS_NOTES),
    }


def _summary_text(report: dict) -> str:
    validation = report["validation"]
    lines = [f"Label violations: {validation['violations']}"]
    if not report.get("available"):
        return "\n".join(lines + [f"Not analysed; missing {', '.join(report['missing_inputs'])}"])
    coverage = report["coverage"]
    lines.append(
        f"Exchanges: {coverage['exchanges']}; coded in pass A {coverage['coded_in_pass_a']}, "
        f"pass B {coverage['coded_in_pass_b']}, "
        f"analysed (both) {coverage['analysed_coded_in_both']}"
        + ("" if validation["complete"] else " -- LABELS INCOMPLETE, partial result")
    )
    for title, section in (("All exchanges", report),
                           ("Conversation threads only", report["conversation_threads_only"])):
        critical = section["counts"]["indicators"]["critical_exchange"]
        lines.append(f"{title}: critical exchanges {critical['exchanges_both_passes']} (both "
                     f"passes) to {critical['exchanges_either_pass']} (either pass)")
        for domain, among in (("critical_exchange", "critical exchanges"),
                              ("system_critique", "system-critique exchanges")):
            interval = section["shares"][domain]["built_in_dialogue"]["interval"]
            reading = section["decision"][f"built_in_dialogue_among_{domain}"]
            lines.append(f"  built in dialogue among {among}: "
                         f"[{_percent(interval['lower'])}, {_percent(interval['upper'])}] -> "
                         f"{reading}")
    return "\n".join(lines)


def _percent(share: float | None) -> str:
    return "n/a" if share is None else f"{share:.1%}"


# --- Labels ----------------------------------------------------------------------


def _load_pass_if_present(directory: Path, expected: set[str]) -> PassLabels | None:
    if not any(directory.glob("*.jsonl")):
        return None
    return _load_pass(directory, expected)


def _load_pass(directory: Path, expected: set[str]) -> PassLabels:
    """Every ``*.jsonl`` record in a pass directory, validated against the codebook.

    Invalid lines and every copy of an exchange coded more than once are left
    out of ``records`` and reported; nothing is repaired.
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
                copies.setdefault(record["exchange_id"], []).append((location, record))
    for exchange_id, found in sorted(copies.items()):
        if len(found) > 1:
            where = ", ".join(location for location, _ in found)
            result.violations.append(f"exchange {exchange_id} coded {len(found)} times ({where})")
        else:
            result.records[exchange_id] = found[0][1]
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
    if record["exchange_id"] not in expected:
        return [f"exchange_id {record['exchange_id']!r} is not in exchanges_frame.csv"], None
    return [f"exchange {record['exchange_id']}: {error}" for error in _label_errors(record)], record


def _label_errors(record: dict) -> list[str]:
    """Departures from the allowed values, then from the consistency rules."""
    errors = [f"{name}={record[name]!r} not in {list(allowed)}"
              for name, allowed in CHOICE_FIELDS.items()
              if not isinstance(record[name], str) or record[name] not in allowed]
    if not isinstance(record["unsure"], bool):
        errors.append(f"unsure={record['unsure']!r} is not true/false")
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
        raise SystemExit(f"{path} does not exist; run the frame stage first")
    return path


def _read_frame(path: Path) -> pd.DataFrame:
    """exchanges_frame.csv or candidates.csv, with integer and boolean columns restored."""
    frame = pd.read_csv(_existing(path), dtype=str, keep_default_na=False)
    for column in ("stored_replies", "window_start", "window_end", "replies_shown",
                   "candidates", "position"):
        if column in frame:
            frame[column] = frame[column].astype(int)
    for column in ("whole_thread", "split", "is_conversation_thread",
                   *(f"group_{group}" for group in GROUPS)):
        if column in frame:
            frame[column] = frame[column].map({"True": True, "False": False}).astype(bool)
    return frame


if __name__ == "__main__":
    main()
