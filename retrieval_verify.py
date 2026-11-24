"""Collect, batch and analyse the rater verification of comments retrieved by broad searches.

The "Rare concepts" procedure of docs/detector_rules.md, for the seven concepts
docs/concepts.md marks "retrieve then verify every hit" (5, 11 to 16), in three
stages run at different times as rater labels arrive. Everything lives under
``annotation/retrieval``.

``batches``
    Only on a clean working tree whose HEAD carries the tag ``detectors-v1``
    (``--allow-untagged`` runs anyway and marks the output not final). Runs the
    detectors on the corpus, takes every comment each retrieval concept flags (a
    seeded random 1,500 when a concept flags more), pools them, and writes
    ``candidates_frame.csv``, ``selection.json`` and the pass A batches. Every
    candidate is coded afresh, those in the main sample included.
``second-pass``
    After pass A: every candidate that pass A's codes make an instance of at
    least one retrieval concept, plus a seeded random 300 of the others, shuffled,
    become the pass B batches (``pass_b_frame.csv``).
``analyze``
    Validates both passes against docs/codebook_verification.md and writes
    ``reports/retrieval_results.json`` and ``to_confirm.csv`` (every verified
    instance, for the author to confirm). The author's answers are read back from
    ``human_confirmed.csv`` (columns item_id, concept, confirmed; extra columns
    such as those of ``to_confirm.csv`` are ignored).

A candidate is an instance of a concept exactly when the concept's yardstick
(yardstick.py) is true on its codes, and is verified when both passes make it
one. Raters are never told which search retrieved an item: rater records carry
only the six keys of the other coding tasks, and IDs are assigned after a seeded
shuffle of the pooled candidates. Everything is deterministic given the corpus,
the detectors, the labels and the seed.
"""

import argparse
import contextlib
import io
import json
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

import run_detectors
from annotation_data import (
    ANNOTATION_DIR,
    FORM_TALK_CODES,
    INDUSTRY_TALK_CODES,
    MODE_CODES,
    MUSIC_LEVELS,
    ROOT,
    STANCE_CODES,
    PassLabels,
    consensus,
    consensus_candidates,
    load_frame,
    load_pass,
    load_supplement_pass,
    supplement_candidates,
    supplement_consensus,
)
from critic_census import (
    _chunks,
    _load_corpus,
    _load_labels,
    _require_complete,
    _rng,
    _Task,
    _write_batches,
)
from estimates import (
    _YES_NO,
    DEFAULT_BOOTSTRAP,
    DEFAULT_SEED,
    DIMENSIONS,
    SUPPLEMENT_DIMENSIONS,
    _clopper_pearson,
    _compare,
    _Dimension,
    _num,
    _sha256,
)
from evaluate_detectors import SEAL_TAG, _git
from sampling import _rater_record, _write_json
from yardstick import DEFINITIONS, YARDSTICKS

REPO = ROOT
RETRIEVAL_DIR = ROOT / "annotation" / "retrieval"
RETRIEVAL_CONCEPTS = (
    "5_bodily_response",
    "11_ambivalence",
    "12_voicing_standardization",
    "13_voicing_pseudo_individualization",
    "14_voicing_commodity_critique",
    "15_analysing_music",
    "16_harmony_or_form_talk",
)
SAMPLE_CAP = 1500
BATCH_SIZE = 100
RANDOM_SECOND_PASS = 300
CP_METHOD = "exact binomial (Clopper-Pearson), 95%"

# The output format of docs/codebook_verification.md.
VERIFY_TASK = _Task(
    keys=("item_id", "unsure", "mode", "mode2", "music", "stance", "form", "industry_talk",
          "form_talk", "voices_pseudo"),
    codes={"mode": MODE_CODES, "mode2": (None, *MODE_CODES), "music": MUSIC_LEVELS,
           "stance": STANCE_CODES, "industry_talk": INDUSTRY_TALK_CODES,
           "form_talk": FORM_TALK_CODES},
    booleans=("unsure", "voices_pseudo"),
)
RECORDED_FIELDS = VERIFY_TASK.keys[2:]

INTERPRETATIONS = (
    "Two passes: pass A codes every candidate; pass B codes every candidate pass A made an "
    "instance of any retrieval concept, plus a seeded random 300 of the others. Rule 3's 'every "
    "hit is coded by two independent rater passes' is therefore applied to pass A's instances, "
    "as the critic census did (docs/detector_rules_addendum.md, 'Critic threads', 1); the random "
    "300 estimate how many instances pass A missed. This departure should be recorded in the "
    "addendum before results are computed.",
    "Instance: the concept's yardstick (yardstick.py) is true on one pass's codes. Verified: "
    "true on both passes' codes. `unsure` does not change either; verified instances with "
    "`unsure` true in either pass are counted.",
    "Sampling: a concept whose patterns flag more than 1,500 comments has a seeded simple random "
    "sample of 1,500 of them coded (per concept, before pooling). Its estimated verified total is "
    "(verified / coded) x flagged, with the exact binomial interval of verified / coded times "
    "flagged (counts divided by the sampling fraction). The sample is drawn without replacement, so the binomial interval is conservative "
    "(a hypergeometric interval would be narrower).",
    "A comment flagged by a sampled concept but outside its random sample is coded when another "
    "search sampled it. If verified, it counts in the concept's verified lower bound (as 'own "
    "search, outside sample') but not in the scaled estimate, which already stands for it.",
    "Cross-retrieval: verified instances of a concept among candidates its own search did not "
    "flag. They are instances the search missed, a floor on its misses. Among a sampled search's "
    "candidates only its random sample is coded, so cross-retrieval counts are not scaled.",
    "Precision: verified / candidates of the concept's search (its sample, if sampled) coded by "
    "pass A.",
    "Ceiling: the upper bound of the 95% interval of the direct sample estimate "
    "(reports/results.json, supplement.concept_yardsticks.concepts.<concept>.all_rows.interval, "
    "the envelope of the unresolved scenarios) times meta.corpus_rows of that file.",
    "Main-sample check: the main sample is annotation/sample_frame.csv (1,999 comments). The "
    "600-comment supplement sample is not compared.",
)
ENRICHED_NOTE = (
    "Pass B coded every pass-A instance plus a random 300 others, so the doubly coded items are "
    "enriched for instances: these figures describe agreement on that selection, not on the "
    "candidates as a whole."
)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    stages = {"batches": run_batches, "second-pass": run_second_pass, "analyze": run_analyze}
    stages[args.stage](args)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/comments_merged.json")
    parser.add_argument("--retrieval-dir", type=Path, default=RETRIEVAL_DIR)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    stages = parser.add_subparsers(dest="stage", required=True)

    batches = stages.add_parser("batches", help="collect the candidates and write pass A batches")
    batches.add_argument("--sample-frame", type=Path, default=ROOT / "annotation/sample_frame.csv")
    batches.add_argument(
        "--allow-untagged", action="store_true",
        help="run without a clean tree tagged detectors-v1 (tests, dry runs); marked not final",
    )

    stages.add_parser("second-pass", help="write pass B batches from pass A labels")

    analyze = stages.add_parser("analyze", help="validate labels and write the results")
    analyze.add_argument("--output", type=Path, default=ROOT / "reports/retrieval_results.json")
    analyze.add_argument("--results", type=Path, default=ROOT / "reports/results.json",
                         help="direct sample estimates, read for the ceilings")
    analyze.add_argument("--annotation-dir", type=Path, default=ANNOTATION_DIR,
                         help="main-sample frame and labels, for the consensus check")
    analyze.add_argument("--allow-invalid", action="store_true")
    analyze.add_argument("--bootstrap", type=int, default=DEFAULT_BOOTSTRAP)
    return parser.parse_args(argv)


# --- Stage: batches ----------------------------------------------------------


@dataclass(frozen=True)
class _Search:
    """One concept's retrieval: what its patterns flag and what of that is sent to raters."""

    flagged: tuple[str, ...]  # cids, sorted
    sampled: tuple[str, ...]  # all of flagged, or a seeded random SAMPLE_CAP of them

    def summary(self) -> dict:
        return {
            "flagged": len(self.flagged),
            "sampled": len(self.sampled),
            "sampled_at_cap": len(self.flagged) > SAMPLE_CAP,
            "sampling_fraction": _num(len(self.sampled) / len(self.flagged)) if self.flagged else None,
        }


def run_batches(args: argparse.Namespace) -> None:
    """Every comment a retrieval concept flags (capped per concept), pooled, as pass A batches."""
    release = _release_state(REPO, args.allow_untagged)
    flagged, cue_hashes = _detector_flags(args.dataset)
    searches = {
        concept: _search(flagged[concept], concept, args.seed) for concept in RETRIEVAL_CONCEPTS
    }
    main_sample = set(pd.read_csv(args.sample_frame, dtype=str, keep_default_na=False).cid)
    frame = _candidate_frame(searches, main_sample, args.seed)

    out = args.retrieval_dir
    out.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out / "candidates_frame.csv", index=False, lineterminator="\n")
    by_cid = {record["cid"]: record for record in _load_corpus(args.dataset)}
    items = [_rater_record(by_cid, row.cid, row.item_id) for row in frame.itertuples()]
    batches = _write_batches(out / "batches/pass_a", _chunks(items, BATCH_SIZE))

    summary = {
        "searches": {concept: search.summary() for concept, search in searches.items()},
        "pooled_candidates": len(frame),
        "in_main_sample": int(frame.in_main_sample.sum()),
        "batches_pass_a": batches,
    }
    _write_json(out / "selection.json", {
        "final": release["final"],
        "release": release,
        "seed": args.seed,
        "dataset_sha256": _sha256(args.dataset),
        "cue_files_sha256": cue_hashes,
        "sample_cap": SAMPLE_CAP,
        "batch_size": BATCH_SIZE,
        **summary,
    })
    print(json.dumps({"final": release["final"], **summary}, indent=2))


def _git_state(repo: Path, tag: str = SEAL_TAG) -> dict:
    """The HEAD commit, whether it carries the release tag and whether the tree is clean."""
    try:
        commit = _git(repo, "rev-parse", "HEAD").strip()
        tags = _git(repo, "tag", "--points-at", "HEAD").split()
        status = _git(repo, "status", "--porcelain")
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {"commit": None, "head_tagged": False, "clean_tree": False}
    return {"commit": commit, "head_tagged": tag in tags, "clean_tree": not status.strip()}


def _release_state(repo: Path, allow_untagged: bool) -> dict:
    """The git state, or stop unless the tree is clean and HEAD carries the tag.

    With ``allow_untagged`` it never stops, and the output is never final.
    """
    state = _git_state(repo)
    problems = []
    if state["commit"] is None:
        problems.append(f"git could not be queried in {repo}")
    else:
        if not state["clean_tree"]:
            problems.append("the git working tree is not clean (see `git status`)")
        if not state["head_tagged"]:
            problems.append(f"HEAD ({state['commit'][:12]}) does not carry the tag {SEAL_TAG}")
    if problems and not allow_untagged:
        raise SystemExit(
            "batches refused: " + "; ".join(problems) + f". Candidates are collected only from "
            f"the detectors tagged {SEAL_TAG}; use --allow-untagged for a dry run (not final)."
        )
    return {**state, "tag": SEAL_TAG, "allow_untagged": allow_untagged,
            "final": not problems and not allow_untagged}


def _detector_flags(dataset: Path) -> tuple[dict[str, list[str]], dict]:
    """The cids each retrieval concept's detector flags (sorted), and the cue files' hashes.

    run_detectors is run on the corpus into a temporary directory, so no stale
    output under reports/generated is ever read.
    """
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        run_detectors.main(["--dataset", str(dataset), "--output", tmp])
        concepts = pd.read_csv(Path(tmp) / "comment_concepts.csv", dtype=str,
                               keep_default_na=False)
        summary = json.loads((Path(tmp) / "summary.json").read_text(encoding="utf-8"))
    missing = [concept for concept in RETRIEVAL_CONCEPTS if concept not in concepts]
    if missing:
        raise SystemExit(f"run_detectors wrote no column for {', '.join(missing)}: "
                         f"every retrieval concept needs a written detector")
    flagged = {
        concept: sorted(concepts.cid[concepts[concept] == "1"]) for concept in RETRIEVAL_CONCEPTS
    }
    return flagged, summary["cue_files_sha256"]


def _search(flagged: list[str], concept: str, seed: int) -> _Search:
    """All flagged comments, or a seeded simple random sample of SAMPLE_CAP of them."""
    if len(flagged) <= SAMPLE_CAP:
        return _Search(tuple(flagged), tuple(flagged))
    picks = _rng(seed, f"sample.{concept}").permutation(len(flagged))[:SAMPLE_CAP]
    return _Search(tuple(flagged), tuple(sorted(flagged[k] for k in picks)))


def _candidate_frame(searches: dict[str, _Search], main_sample: set[str], seed: int) -> pd.DataFrame:
    """One row per pooled candidate, IDs V00001... after a seeded shuffle.

    A comment sampled by several searches is one candidate. ``<concept>`` says
    whether the concept's patterns flagged it, ``sampled_<concept>`` whether it
    is in that concept's coded sample (the same unless the concept was capped).
    """
    pooled = sorted(set().union(*(search.sampled for search in searches.values())))
    shuffled = [pooled[k] for k in _rng(seed, "candidates.item_ids").permutation(len(pooled))]
    columns = {
        "item_id": [f"V{number:05d}" for number in range(1, len(shuffled) + 1)],
        "cid": shuffled,
    }
    for concept, search in searches.items():
        flagged = set(search.flagged)
        columns[concept] = [cid in flagged for cid in shuffled]
    for concept, search in searches.items():
        sampled = set(search.sampled)
        columns[f"sampled_{concept}"] = [cid in sampled for cid in shuffled]
    columns["in_main_sample"] = [cid in main_sample for cid in shuffled]
    return pd.DataFrame(columns)


# --- Stage: second-pass ------------------------------------------------------


def run_second_pass(args: argparse.Namespace) -> None:
    """Pass A's instances of any retrieval concept plus a seeded random sample of the rest."""
    out = args.retrieval_dir
    frame = _read_frame(out / "candidates_frame.csv")
    expected = set(frame.item_id)
    pass_a = _require_complete(
        _load_labels(out / "labels/pass_a", VERIFY_TASK, expected), "labels/pass_a", expected
    )
    instances = sorted(item for item, codes in pass_a.items() if _instance_of_any(codes))
    rest = sorted(item for item, codes in pass_a.items() if not _instance_of_any(codes))
    picks = _rng(args.seed, "pass_b.random").permutation(len(rest))[:RANDOM_SECOND_PASS]
    random_rest = sorted(rest[k] for k in picks)
    selection = pd.DataFrame({
        "item_id": instances + random_rest,
        "selection": ["pass_a_instance"] * len(instances) + ["random_rest"] * len(random_rest),
    })
    selection = selection.iloc[_rng(args.seed, "pass_b.order").permutation(len(selection))]
    selection.to_csv(out / "pass_b_frame.csv", index=False, lineterminator="\n")

    by_cid = {record["cid"]: record for record in _load_corpus(args.dataset)}
    cid_of = dict(zip(frame.item_id, frame.cid))
    items = [_rater_record(by_cid, cid_of[item], item) for item in selection.item_id]
    batches = _write_batches(out / "batches/pass_b", _chunks(items, BATCH_SIZE))
    print(json.dumps({
        "pass_a_instances": len(instances),
        "random_rest": len(random_rest),
        "rest_available": len(rest),
        "batches_pass_b": batches,
    }, indent=2))


# --- Stage: analyze ----------------------------------------------------------


@dataclass(frozen=True)
class _Sources:
    """A concept's verified instances, split by which search brought them to the raters."""

    own_search: list  # in the concept's coded sample
    outside_sample: list  # flagged by the concept, coded because another search sampled them
    other_searches: list  # not flagged by the concept at all

    @property
    def parts(self) -> tuple[list, list, list]:
        return self.own_search, self.outside_sample, self.other_searches

    @property
    def total(self) -> int:
        return sum(len(part) for part in self.parts)


@dataclass
class _HumanConfirmed:
    answers: dict = field(default_factory=dict)  # (item_id, concept) -> True / False
    violations: list = field(default_factory=list)
    rows_read: int = 0


def run_analyze(args: argparse.Namespace) -> None:
    """Both passes (and the author's confirmations) -> reports/retrieval_results.json."""
    out = args.retrieval_dir
    frame = _read_frame(out / "candidates_frame.csv")
    second = _read_frame(out / "pass_b_frame.csv")
    selection = json.loads((out / "selection.json").read_text(encoding="utf-8"))
    labels = {
        "pass_a": _load_pass(out / "labels/pass_a", set(frame.item_id)),
        "pass_b": _load_pass(out / "labels/pass_b", set(second.item_id)),
    }
    a, b = labels["pass_a"].records, labels["pass_b"].records
    verified = {
        concept: {item for item in a if item in b and _is_instance(concept, a[item])
                  and _is_instance(concept, b[item])}
        for concept in RETRIEVAL_CONCEPTS
    }
    human = _load_human_confirmed(out / "human_confirmed.csv", verified)
    violations = [v for passed in labels.values() for v in passed.violations]
    violations += human.violations if human else []
    if violations and not args.allow_invalid:
        print("\n".join(violations[:50]), file=sys.stderr)
        raise SystemExit(f"{len(violations)} violations; fix them or pass --allow-invalid")

    sources = {concept: _sources(frame, verified[concept], concept) for concept in RETRIEVAL_CONCEPTS}
    results = _read_json_if_present(args.results)
    report = {
        "meta": _meta(args, frame, second, selection, labels, human, results),
        "validation": {"violations": len(violations), "messages": violations},
        "searches": {
            concept: _search_results(frame, selection, a, b, verified[concept], concept)
            for concept in RETRIEVAL_CONCEPTS
        },
        "cross_retrieval": {
            concept: _cross_retrieval(frame, sources[concept]) for concept in RETRIEVAL_CONCEPTS
        },
        "pass_a_misses": _pass_a_misses(second, a, b),
        "agreement_between_passes": _pass_agreement(a, b, args.seed, args.bootstrap),
        "agreement_with_main_sample": _main_sample_agreement(frame, a, args.annotation_dir),
        "lower_bounds": {
            concept: _lower_bound(concept, sources[concept], _ceiling(results, concept))
            for concept in RETRIEVAL_CONCEPTS
        },
        "human_confirmed": _human_section(human, frame, selection, a, sources),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    _write_json(args.output, report)
    _write_to_confirm(out / "to_confirm.csv", frame, verified, args.dataset)
    print(json.dumps(
        {concept: entry["statement"] for concept, entry in report["lower_bounds"].items()},
        indent=2, ensure_ascii=False,
    ))


def _search_results(
    frame: pd.DataFrame, selection: dict, a: dict, b: dict, verified: set, concept: str
) -> dict:
    """Among the candidates the concept's own search sent to raters."""
    search = selection["searches"][concept]
    coded = [item for item in frame.item_id[frame[f"sampled_{concept}"]] if item in a]
    by_a = [item for item in coded if _is_instance(concept, a[item])]
    confirmed = [item for item in by_a if item in verified]
    entry = {
        "yardstick": DEFINITIONS[concept],
        **search,
        "coded": len(coded),
        "instances_pass_a": len(by_a),
        "pass_a_instances_not_coded_in_pass_b": sum(item not in b for item in by_a),
        "verified": len(confirmed),
        "verified_with_unsure_in_a_pass": sum(a[i]["unsure"] or b[i]["unsure"] for i in confirmed),
        "precision": _proportion(len(confirmed), len(coded)),
    }
    if search["sampled_at_cap"]:
        entry["estimated_verified_total"] = _scaled_estimate(
            len(confirmed), len(coded), search["flagged"]
        )
    return entry


def _cross_retrieval(frame: pd.DataFrame, sources: _Sources) -> dict:
    """Verified instances the concept's search did not flag, by the searches that sampled them."""
    sampled_by = frame.set_index("item_id")
    return {
        "verified": len(sources.other_searches),
        "by_search": {
            other: int(sum(sampled_by.at[item, f"sampled_{other}"] for item in sources.other_searches))
            for other in RETRIEVAL_CONCEPTS
        },
        "note": "Instances the concept's own search missed (a floor on its misses). An item "
                "sampled by several other searches is counted under each in by_search.",
    }


def _pass_a_misses(second: pd.DataFrame, a: dict, b: dict) -> dict:
    """Among the random candidates pass A made no instance, the share pass B made one, per concept."""
    random_ids = [item for item in second.item_id[second.selection == "random_rest"] if item in b]
    rest = sum(not _instance_of_any(codes) for codes in a.values())
    concepts = {}
    for concept in RETRIEVAL_CONCEPTS:
        found = sum(_is_instance(concept, b[item]) for item in random_ids)
        concepts[concept] = {
            "found_by_b": found,
            "rate": _proportion(found, len(random_ids)),
            "implied_missed_by_a": _scaled(found, len(random_ids), rest),
        }
    return {
        "random_rest_coded_in_b": len(random_ids),
        "pass_a_rest": rest,
        "note": "pass_a_rest: candidates pass A made an instance of no retrieval concept, from "
                "which the random items were drawn. An instance found only by pass B is not "
                "verified.",
        "concepts": concepts,
    }


def _pass_agreement(a: dict, b: dict, seed: int, replicates: int) -> dict:
    """Raw agreement and Cohen's kappa between passes, per recorded field and per yardstick."""
    both = sorted(set(a) & set(b))
    pairs = [(a[item], b[item]) for item in both]

    def compare(name: str, dimension: _Dimension) -> dict:
        return _compare(dimension, pairs, np.ones(len(pairs)), np.zeros(len(pairs), dtype=int),
                        _rng(seed, f"agreement.{name}"), replicates, human=False)

    return {
        "doubly_coded": len(both),
        "note": ENRICHED_NOTE,
        "fields": {name: compare(name, dimension) for name, dimension in _field_dimensions().items()},
        "yardsticks": {
            concept: compare(concept, _Dimension(_YES_NO, _yardstick_value(concept), True))
            for concept in RETRIEVAL_CONCEPTS
        },
    }


def _main_sample_agreement(frame: pd.DataFrame, a: dict, annotation_dir: Path) -> dict:
    """Pass A's fresh codes against the main-sample consensus, per yardstick (counts only)."""
    overlap = [(row.item_id, row.cid) for row in frame[frame.in_main_sample].itertuples()
               if row.item_id in a]
    consensus_of = _main_sample_yardsticks(annotation_dir, {cid for _, cid in overlap})
    concepts = {}
    for concept in RETRIEVAL_CONCEPTS:
        cells = Counter(
            f"fresh_{_word(_is_instance(concept, a[item]))}_consensus_"
            f"{_word(consensus_of[cid][concept])}"
            for item, cid in overlap
        )
        concepts[concept] = {
            f"fresh_{fresh}_consensus_{existing}": cells[f"fresh_{fresh}_consensus_{existing}"]
            for fresh in ("true", "false") for existing in ("true", "false", "unresolved")
        }
    return {
        "items": len(overlap),
        "note": "Candidates in annotation/sample_frame.csv coded by pass A. Consensus is "
                "unresolved where the main sample's raters' values give different answers.",
        "concepts": concepts,
    }


def _main_sample_yardsticks(annotation_dir: Path, cids: set[str]) -> dict[str, dict]:
    """The main sample's consensus yardstick (True / False / None) per retrieval concept, by cid."""
    if not cids:
        return {}
    frame = load_frame(annotation_dir)
    is_reply = dict(zip(frame.item_id, frame.is_reply))
    passes = ("pass_a", "pass_b", "pass_c")
    v1 = [_pass_records(load_pass, annotation_dir / "labels" / name, is_reply) for name in passes]
    v2 = [_pass_records(load_supplement_pass, annotation_dir / "labels_v2" / name, is_reply)
          for name in passes]
    rows = frame[frame.cid.isin(cids)]
    item_ids = list(rows.item_id)
    codes, _ = consensus(item_ids, *v1)
    extra, _ = supplement_consensus(item_ids, *v2)
    candidates = consensus_candidates(item_ids, *v1)
    extra_candidates = supplement_candidates(item_ids, *v2)
    result = {}
    for row in rows.itertuples():
        item = {**codes[row.item_id], **extra[row.item_id], "is_reply": bool(row.is_reply),
                "candidates": {**candidates[row.item_id], **extra_candidates[row.item_id]}}
        result[row.cid] = {concept: YARDSTICKS[concept](item) for concept in RETRIEVAL_CONCEPTS}
    return result


def _pass_records(loader, directory: Path, is_reply: dict) -> dict:
    return loader(directory, is_reply, complete=False).records if directory.is_dir() else {}


def _lower_bound(concept: str, sources: _Sources, ceiling: dict) -> dict:
    """The verified count as a lower bound, "recall unknown", and the ceiling it is set beside."""
    exceeds = ceiling["available"] and sources.total > ceiling["ceiling_comments"]
    return {
        "verified": sources.total,
        "own_search": len(sources.own_search),
        "own_search_outside_sample": len(sources.outside_sample),
        "other_searches_only": len(sources.other_searches),
        "recall": "recall unknown",
        "ceiling": ceiling,
        "exceeds_ceiling": exceeds if ceiling["available"] else None,
        "flag": (
            "VERIFIED COUNT EXCEEDS THE CEILING: more instances were verified in the corpus than "
            "the upper bound of the direct sample estimate allows. This is informative (the "
            "sample estimate understates the concept), not an error."
        ) if exceeds else None,
        "statement": _statement(concept, sources, ceiling, exceeds),
    }


def _ceiling(results: dict | None, concept: str) -> dict:
    """The direct sample estimate's 95% interval as counts of corpus comments; its upper bound."""
    try:
        estimate = results["supplement"]["concept_yardsticks"]["concepts"][concept]["all_rows"]
        corpus_rows = results["meta"]["corpus_rows"]
        lower, upper = estimate["interval"]["lower"], estimate["interval"]["upper"]
    except (KeyError, TypeError):
        return {"available": False, "reason": "no direct sample estimate in the results file"}
    if upper is None:
        return {"available": False, "reason": "the direct sample estimate has no interval"}
    return {
        "available": True,
        "share_interval": {"lower": lower, "upper": upper},
        "corpus_rows": corpus_rows,
        "count_interval": {"lower": _num(lower * corpus_rows), "upper": _num(upper * corpus_rows)},
        "ceiling_comments": _num(upper * corpus_rows),
        "source": f"supplement.concept_yardsticks.concepts.{concept}.all_rows.interval",
    }


def _statement(concept: str, sources: _Sources, ceiling: dict, exceeds: bool) -> str:
    outside = (f", {len(sources.outside_sample):,} flagged by it outside its random sample"
               if sources.outside_sample else "")
    text = (
        f"Concept {concept}: at least {sources.total:,} comments, coded as instances by two "
        f"independent rater passes ({len(sources.own_search):,} retrieved by its own search"
        f"{outside}, {len(sources.other_searches):,} only by other searches); recall unknown."
    )
    if not ceiling["available"]:
        return text + " Ceiling not available."
    text += (
        f" Ceiling: {ceiling['ceiling_comments']:,.1f} comments (upper 95% bound of the direct "
        f"sample estimate, {ceiling['share_interval']['upper']:.6f} of "
        f"{ceiling['corpus_rows']:,} comments)."
    )
    return text + (" The verified count exceeds the ceiling." if exceeds else "")


def _human_section(
    human: _HumanConfirmed | None, frame: pd.DataFrame, selection: dict, a: dict,
    sources: dict[str, _Sources],
) -> dict:
    """Verified counts restricted to the instances the author confirmed (not blind)."""
    if human is None:
        return {"available": False}
    concepts = {}
    for concept in RETRIEVAL_CONCEPTS:
        parts = sources[concept].parts
        answers = {item: human.answers.get((item, concept)) for part in parts for item in part}
        confirmed = _Sources(*([item for item in part if answers[item] is True] for part in parts))
        entry = {
            "verified": sources[concept].total,
            "confirmed": confirmed.total,
            "rejected": sum(answer is False for answer in answers.values()),
            "not_reviewed": sum(answer is None for answer in answers.values()),
            "confirmed_own_search": len(confirmed.own_search),
            "confirmed_own_search_outside_sample": len(confirmed.outside_sample),
            "confirmed_other_searches_only": len(confirmed.other_searches),
        }
        search = selection["searches"][concept]
        if search["sampled_at_cap"]:
            coded = sum(item in a for item in frame.item_id[frame[f"sampled_{concept}"]])
            entry["estimated_confirmed_total"] = _scaled_estimate(
                len(confirmed.own_search), coded, search["flagged"]
            )
        concepts[concept] = entry
    return {
        "available": True,
        "label": "Verified by both rater passes and confirmed by the author, who was not blind "
                 "to the passes' codes.",
        "rows_read": human.rows_read,
        "concepts": concepts,
    }


def _meta(
    args: argparse.Namespace, frame: pd.DataFrame, second: pd.DataFrame, selection: dict,
    labels: dict[str, PassLabels], human: _HumanConfirmed | None, results: dict | None,
) -> dict:
    a, b = labels["pass_a"].records, labels["pass_b"].records
    dataset_sha256 = _sha256(args.dataset)
    return {
        **{f"analysis_{key}": value for key, value in _git_state(REPO).items()},
        "release_tag": SEAL_TAG,
        "batches": {
            "final": selection["final"],
            "release": selection["release"],
            "seed": selection["seed"],
            "dataset_sha256": selection["dataset_sha256"],
            "cue_files_sha256": selection["cue_files_sha256"],
        },
        "seed": args.seed,
        "bootstrap_replicates": args.bootstrap,
        "dataset_sha256": dataset_sha256,
        "dataset_matches_batches": dataset_sha256 == selection["dataset_sha256"],
        "sample_cap": selection["sample_cap"],
        "sampling_fractions": {
            concept: selection["searches"][concept]["sampling_fraction"]
            for concept in RETRIEVAL_CONCEPTS
        },
        "counts": {
            "candidates": len(frame),
            "in_main_sample": int(frame.in_main_sample.sum()),
            "pass_b_items": len(second),
            "pass_b_random_rest": int((second.selection == "random_rest").sum()),
            "coded_pass_a": len(a),
            "coded_pass_b": len(b),
            "doubly_coded": len(set(a) & set(b)),
        },
        "labels_read": {
            name: {"files": passed.files, "records_read": passed.lines_read,
                   "valid_records": len(passed.records)}
            for name, passed in labels.items()
        },
        "human_confirmed_present": human is not None,
        "results_sha256": _sha256(args.results) if results is not None else None,
        "codebook_verification_sha256": _sha256(ROOT / "docs/codebook_verification.md"),
        "detector_rules_sha256": _sha256(ROOT / "docs/detector_rules.md"),
        "concepts_sha256": _sha256(ROOT / "docs/concepts.md"),
        "interpretations": list(INTERPRETATIONS),
    }


def _write_to_confirm(path: Path, frame: pd.DataFrame, verified: dict, dataset: Path) -> None:
    """Every verified instance, concept by concept, with an empty column for the author."""
    by_cid = {record["cid"]: record for record in _load_corpus(dataset)}
    cid_of = dict(zip(frame.item_id, frame.cid))
    rows = []
    for concept in RETRIEVAL_CONCEPTS:
        for item in sorted(verified[concept]):
            record = _rater_record(by_cid, cid_of[item], item)
            rows.append({"item_id": item, "concept": concept, "song": record["song_title"],
                         "text": record["text"], "parent_text": record["parent_text"] or "",
                         "confirmed": ""})
    columns = ["item_id", "concept", "song", "text", "parent_text", "confirmed"]
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False, lineterminator="\n")


# --- Instances and estimates -------------------------------------------------


def _is_instance(concept: str, codes: dict) -> bool:
    """The concept's yardstick on one pass's codes (all resolved, so never unresolved)."""
    return YARDSTICKS[concept]({**codes, "candidates": {}}) is True


def _instance_of_any(codes: dict) -> bool:
    return any(_is_instance(concept, codes) for concept in RETRIEVAL_CONCEPTS)


def _sources(frame: pd.DataFrame, verified: set, concept: str) -> _Sources:
    in_sample = frame[f"sampled_{concept}"]
    flagged_only = frame[concept] & ~in_sample

    def verified_in(rows) -> list:
        return sorted(item for item in frame.item_id[rows] if item in verified)

    return _Sources(verified_in(in_sample), verified_in(flagged_only), verified_in(~frame[concept]))


def _proportion(successes: int, trials: int) -> dict:
    lower, upper = _clopper_pearson(successes, trials)
    return {
        "estimate": _num(successes / trials) if trials else None,
        "lower": _num(lower),
        "upper": _num(upper),
        "successes": successes,
        "trials": trials,
        "method": CP_METHOD,
    }


def _scaled_estimate(verified: int, coded: int, flagged: int) -> dict:
    """The verified total among all ``flagged`` comments, from a random sample of ``coded``.

    The share verified / coded and its exact interval, times ``flagged`` (that
    is, verified counts divided by the sampling fraction coded / flagged).
    """
    return {
        **_scaled(verified, coded, flagged),
        "verified_in_sample": verified,
        "coded_in_sample": coded,
        "flagged": flagged,
        "method": f"{CP_METHOD} on verified / coded, times flagged",
    }


def _scaled(successes: int, trials: int, population: int) -> dict:
    """successes / trials and its exact 95% interval, as counts in a population of that size."""
    if not trials:
        return {"estimate": None, "lower": None, "upper": None}
    lower, upper = _clopper_pearson(successes, trials)
    return {
        "estimate": _num(successes / trials * population),
        "lower": _num(lower * population),
        "upper": _num(upper * population),
    }


def _field_dimensions() -> dict[str, _Dimension]:
    """The recorded fields as agreement dimensions; a null mode2 is the category 'none'."""
    return {
        "mode": DIMENSIONS["mode"],
        "mode2": _Dimension(("none", *MODE_CODES), lambda codes: codes["mode2"] or "none"),
        "music": DIMENSIONS["music"],
        "stance": DIMENSIONS["stance"],
        "form": DIMENSIONS["form"],
        "industry_talk": SUPPLEMENT_DIMENSIONS["industry_talk"],
        "form_talk": SUPPLEMENT_DIMENSIONS["form_talk"],
        "voices_pseudo": SUPPLEMENT_DIMENSIONS["voices_pseudo"],
    }


def _yardstick_value(concept: str):
    return lambda codes: _is_instance(concept, codes)


def _word(value: bool | None) -> str:
    return "unresolved" if value is None else str(value).lower()


# --- Inputs ------------------------------------------------------------------


_BOOLEAN_COLUMNS = (
    *RETRIEVAL_CONCEPTS, *(f"sampled_{concept}" for concept in RETRIEVAL_CONCEPTS), "in_main_sample",
)


def _read_frame(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise SystemExit(f"{path} does not exist; run the earlier stage first")
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    for column in _BOOLEAN_COLUMNS:
        if column in frame:
            frame[column] = frame[column].map({"True": True, "False": False}).astype(bool)
    return frame


def _load_pass(directory: Path, expected: set[str]) -> PassLabels:
    """A pass's labels; an item of the frame without a valid record is a violation."""
    if not any(directory.glob("*.jsonl")):
        raise SystemExit(f"{directory}: no label files")
    labels = _load_labels(directory, VERIFY_TASK, expected)
    labels.violations += [
        f"{directory.name}: item {item} not validly coded"
        for item in sorted(expected - set(labels.records))
    ]
    return labels


def _load_human_confirmed(path: Path, verified: dict[str, set]) -> _HumanConfirmed | None:
    """The author's yes/no per verified instance; a blank answer means not yet reviewed."""
    if not path.exists():
        return None
    rows = pd.read_csv(path, dtype=str, keep_default_na=False)
    human = _HumanConfirmed(rows_read=len(rows))
    missing = sorted({"item_id", "concept", "confirmed"} - set(rows.columns))
    if missing:
        human.violations.append(f"{path.name}: missing columns {missing}")
        return human
    seen = set()
    for number, row in enumerate(rows.itertuples(), start=2):
        where = f"{path.name}:{number}"
        pair = (row.item_id, row.concept)
        answer = row.confirmed.strip().lower()
        if pair in seen:
            human.violations.append(f"{where}: {row.item_id} / {row.concept} listed twice")
        elif row.concept not in verified or row.item_id not in verified[row.concept]:
            human.violations.append(
                f"{where}: {row.item_id} / {row.concept} is not an instance verified by both passes"
            )
        elif answer not in ("yes", "no", ""):
            human.violations.append(f"{where}: confirmed={row.confirmed!r} is not yes, no or blank")
        elif answer:
            human.answers[pair] = answer == "yes"
        seen.add(pair)
    return human


def _read_json_if_present(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


if __name__ == "__main__":
    main()
