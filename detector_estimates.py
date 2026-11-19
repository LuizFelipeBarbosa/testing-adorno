"""Corpus figures from the concept detectors, for the reporting docs/detector_rules.md allows.

    python detector_estimates.py

Runs every written detector over the whole corpus through run_detectors.py's
own thread worker (never a CSV that may be stale) and writes
reports/detector_results.json:

* per concept: the held-out tier, precision and recall (copied from
  reports/detector_eval.json); the direct sample estimate (copied from
  reports/results.json, the anchor); the raw hit count and share; and a
  difference estimate of the number of comments meeting the yardstick,
  with a stratified bootstrap interval and the "unresolved counted both
  ways" envelope;
* for Tier A concepts only: raw hit shares by song and by detected language;
* criticism detectors scored against the thread census of reply-bearing
  top-level comments (critic_census.py), with exact binomial intervals;
* ``meta``: commit and tag state, hashes, seeds, counts and interpretations.

Yardstick gate. Once ``evaluate_detectors.py --apply-yardstick-gate`` has
written reports/detector_yardstick_gate.json, a concept is reportable only if
its held-out tier allows it and the gate did not fail its yardstick; each
concept then carries its gate status and ``meta.yardstick_gate`` says the gate
was applied. Without that file the output is as before (every held-out score
"yardstick not yet human-validated") and the run says the gate is pending.

Difference estimate. Stratum R (the old-regex comments) is a census held
entirely in development, so its yardstick values enter directly. Outside R the
detector's hits are known for every comment and only held-out items correct
them, because the detectors were tuned on development items:

    total = (yardstick positives in R) + (detector hits outside R)
            + sum over held-out items of half_weight * (yardstick - detector)

Its expectation is the yardstick total whatever the detector, because the
held-out half is a stratified simple random sample outside R. The figure is an
estimate of the yardstick quantity, not a count of detector hits.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

import critic_census
import estimates
import evaluate_detectors
import run_detectors
import yardstick
from annotation_data import CRITICAL_STANCES, REGEX_STRATUM, load_strata
from detectors.cues import CUES_DIR, load_cues
from detectors.normalize import normalize
from split import DEVELOPMENT, HELD_OUT

ROOT = Path(__file__).resolve().parent
SEAL_TAG = evaluate_detectors.SEAL_TAG
BOOTSTRAP_REPLICATES = 20_000
LANGUAGES = ("en", "es", "pt", "ko", "undetermined")
SCORE_GROUPS = ("all", "top_level", "replies", "english", "spanish")

DIFFERENCE_READING = (
    "An estimate of the number of comments in the corpus that meet the concept's yardstick "
    "(the raters' codes), corrected from the detector's hits by the held-out sample. It is not "
    "a count of detector hits."
)
CONFOUNDING_CAVEAT = (
    "Language and artist are confounded in this corpus: six of the fifteen songs are by one "
    "Spanish-language artist, so a difference between languages may be a difference between "
    "songs, and the reverse. These are raw detector hit shares with the held-out precision and "
    "recall attached, not corrected estimates."
)

# docs/detector_rules.md, "Reporting tiers" (with the addendum's reading of Tier B).
MAY_REPORT = {
    "A": "Corpus-wide prevalence and comparisons by song and by language. Three numbers side by "
         "side: the direct sample estimate (the anchor), the raw detector hits (description "
         "only) and the difference estimate.",
    "B": "Counts of verified hits, as lower bounds. The raw hits and the difference estimate "
         "here are not verified hits and are not reportable from this detector.",
    "C": "Nothing beyond its held-out scores: the direct sample estimate stands alone. The raw "
         "hits and the difference estimate here were computed on request and are not for "
         "publication.",
    None: "Not scored on held-out: nothing may be reported from this detector.",
}
GATE_FAILED = (
    "Not scored: the author's agreement with the yardstick is below kappa 0.4 "
    "(docs/detector_rules.md, 'Yardstick'), so the held-out scores and tier no longer count and "
    "nothing may be reported from this detector. The raw hits and the difference estimate here "
    "are not for publication."
)
GATE_READING = (
    "The yardstick gate is applied from reports/detector_yardstick_gate.json "
    "(evaluate_detectors.py --apply-yardstick-gate): a concept is reportable only if its held-out "
    "tier is A and the gate did not fail its yardstick. A gate that is 'not computable' by the "
    "rule (a field too rare, not on the blind sheet, or with a kappa that cannot be computed) "
    "leaves the tier as it is, and its label goes with every figure."
)


@dataclass(frozen=True)
class _CensusMapping:
    """A census Task P code that corresponds to a detector concept's yardstick."""

    census_code: str
    test: Callable[[dict], bool]  # on one pass's Task P record
    correspondence: str
    flagged: bool


def _critical_with_form(form: str) -> Callable[[dict], bool]:
    return lambda label: label["stance"] in CRITICAL_STANCES and label["form"] == form


CENSUS_MAPPINGS: dict[str, _CensusMapping] = {
    "11_ambivalence": _CensusMapping(
        census_code="STANCE = MIXED",
        test=lambda label: label["stance"] == "MIXED",
        correspondence="The yardstick itself (STANCE = MIXED), coded in Task P under the same "
                       "codebook definitions.",
        flagged=False,
    ),
    "12_voicing_standardization": _CensusMapping(
        census_code="STANCE in NEG, MIXED and FORM = COPY",
        test=_critical_with_form("COPY"),
        correspondence="The yardstick itself (STANCE in NEG, MIXED and FORM = COPY), coded in "
                       "Task P under the same codebook definitions.",
        flagged=False,
    ),
    "14_voicing_commodity_critique": _CensusMapping(
        census_code="STANCE in NEG, MIXED and FORM = INDUSTRY",
        test=_critical_with_form("INDUSTRY"),
        correspondence="Approximate, flagged. The yardstick is the supplement code "
                       "industry_talk in CRITIQUE_THIS, CRITIQUE_GENERAL, which the census does "
                       "not code. FORM INDUSTRY is a neighbouring code: it needs a NEG or MIXED "
                       "stance (CRITIQUE_GENERAL does not), records only the first ground stated, "
                       "and promotion complaints such as 'pushed on me, everywhere' are FORM "
                       "FATIGUE while industry_talk counts them. These figures measure agreement "
                       "with FORM INDUSTRY, not with the yardstick.",
        flagged=True,
    ),
}
CENSUS_NOT_MAPPED = {
    "critical, any ground (STANCE in NEG, MIXED)": "No general criticism composite exists: the "
        "registry (detectors/composites.py) holds only the yardstick concepts 1 to 17. "
        "docs/detector_rules.md says 'The criticism detector is then scored against this "
        "census', but there is no such detector, and no union of concept detectors was built "
        "after the fact.",
    "FORM = BARE, DATED, CRAFT, FATIGUE or MORAL": "No concept detector corresponds to these "
        "grounds.",
    "10_turning_on_critics": "Its top-level yardstick is attacks_person, which Task P does not "
        "code. Its reply yardstick could be scored on the census replies (Task R codes relation "
        "and parent_stance), but those are replies under critical and control parents only, "
        "not reply-bearing parents; not computed here.",
    "13_voicing_pseudo_individualization": "Its yardstick, voices_pseudo, is not coded in the "
        "census.",
}

# How docs/detector_rules.md and the addendum are read where they leave a choice.
INTERPRETATIONS = (
    "Reporting tiers: only a Tier A concept's corpus figures may be published "
    "(docs/detector_rules.md, 'Reporting tiers'). Raw hits and difference estimates are computed "
    "for every written detector, as requested, but every concept carries `reportable` and "
    "`what_may_be_reported`; for Tier C both are 'nothing beyond its scores'. Tier B would allow "
    "only verified-hit counts, which raw hits are not, so raw hits are never reportable for B.",
    "Tier: read from reports/detector_eval.json (the sealed held-out scoring), never re-scored "
    "and never hard-coded. A concept missing there counts as not scored.",
    "Direct estimate (the anchor): the 'all_rows' share of supplement.concept_yardsticks in "
    "reports/results.json, copied with its envelope interval. As a corpus total it is the share "
    "times the corpus rows, because the domain is every comment and its size is known; the "
    "interval is scaled the same way.",
    "Difference estimate: (yardstick positives in stratum R) + (detector hits among corpus "
    "comments outside R) + sum over held-out items of half_weight * (yardstick - detector). "
    "Development items outside R are not used, because the patterns were tuned on them. "
    "half_weight = N_h / (held-out items of stratum h), checked against annotation/split.csv. "
    "Totals and bounds are not truncated at zero or at the corpus size: truncation would bias "
    "the estimator, and a negative value says the held-out sample found mostly false hits.",
    "Unresolved yardstick values are counted both ways, as in estimates.py: every unresolved "
    "item (in R or held-out) is set to false in one scenario and true in the other; the "
    "published interval is the envelope (lowest lower bound, highest upper bound). "
    "evaluate_detectors.py leaves such items out of its scores; leaving them out of a total "
    "would bias it downwards.",
    "Bootstrap: within each held-out stratum, n_h - 1 items are drawn with replacement and "
    "weighted N_h / (n_h - 1) (the rescaling of McCarthy and Snowden), so that the bootstrap "
    "variance equals the usual unbiased variance estimate; plain n_h draws understate it by "
    "(n_h - 1) / n_h. No finite population correction is applied, which widens the interval "
    "slightly. Both scenarios use the same resamples; the interval is the 2.5 and 97.5 "
    "percentiles; the generator is seeded with the seed and the concept key.",
    "Interval-width ratio: the difference estimate's envelope width divided by the direct "
    "estimate's envelope width, both as corpus totals. The direct interval uses all 1,999 "
    "sampled items and a stratified Dirichlet posterior; the difference interval uses the "
    "held-out half and a bootstrap. Below 1 the detector buys precision.",
    "Interval reliability: only held-out items where yardstick and detector disagree carry the "
    "correction's sampling error. Their unweighted count (the smaller of the two scenarios) is "
    "labelled with the thresholds docs/detector_rules.md uses for positives: 30 or more "
    "'estimated', 10 to 29 'indicative', 1 to 9 'unreliable', and 0 'degenerate' (a zero-width "
    "bootstrap that understates the error). For a degenerate interval the width ratio is null.",
    "Held-out detector hits are recomputed from this run and their counts compared with those "
    "sealed in reports/detector_eval.json (`held_out_counts_reproduced`).",
    "Detected language: detectors/language.py's rule as the detectors apply it (Comment.language "
    "of the comment normalised with its song, artists and thread handles); None is "
    "'undetermined'. The held-out English and Spanish scores attached to Tier A tables group "
    "items by the raters' language code instead.",
    "Census scoring: unweighted counts over the census parents (every top-level comment with a "
    "stored reply), Clopper-Pearson 95% intervals. Precision and recall there describe "
    "reply-bearing top-level comments only.",
    "Census 'pass A': each parent's pass A code. 'Both passes': a parent with a second pass "
    "keeps its code only if both passes give the same answer for the mapping, and is set aside "
    "(counted) otherwise; a parent without a second pass keeps its pass A code. Every pass A "
    "critical parent had a second pass, so every positive in this set is confirmed by both "
    "passes; negatives without a second pass rest on pass A alone (pass B's miss rate on a random "
    "350 is in reports/census_results.json).",
    "Census 'excluding development half': parents whose cid is a development item of the main "
    "sample (annotation/split.csv; stratum R is all development) are dropped, since patterns "
    "were tuned on those items. Parents that are held-out items stay.",
    "Census mappings: a detector is scored only where the census codes its yardstick or a "
    "close neighbour; a neighbour is flagged, and concepts without a census code are listed "
    "under `not_mapped` rather than forced.",
    "Code state: the detectors count as those scored at the tag if HEAD descends from "
    f"{SEAL_TAG}, `git diff {SEAL_TAG} HEAD -- detectors` is empty, the working tree has no "
    "change under detectors/, and every detectors/ file hashes as recorded in "
    "reports/detector_eval.json.",
)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    paths = _Paths(args.root)
    records = json.loads(paths.dataset.read_text(encoding="utf-8"))
    detected, written, skipped = _detect_corpus(records, args.jobs)
    items = evaluate_detectors._load_main_sample(paths.annotation)
    evaluation = _read_json(paths.detector_eval)
    gate = _read_yardstick_gate(paths)

    report = build_report(
        detected, written, skipped, items, load_strata(paths.annotation), evaluation,
        _read_json(paths.results), _load_census(paths.census, items), args.seed,
        args.replicates, gate,
    )
    report["meta"].update(_provenance(paths, records, evaluation))
    evaluate_detectors._write_json(paths.output, report)
    print(f"wrote {paths.output}")
    print(_gate_note(paths, report, gate))


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (for tests)")
    parser.add_argument("--seed", type=int, default=estimates.DEFAULT_SEED)
    parser.add_argument("--replicates", type=int, default=BOOTSTRAP_REPLICATES)
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1,
                        help="worker processes for the detectors (1: run in this process)")
    return parser.parse_args(argv)


@dataclass(frozen=True)
class _Paths:
    root: Path

    @property
    def annotation(self) -> Path:
        return self.root / "annotation"

    @property
    def census(self) -> Path:
        return self.annotation / "census"

    @property
    def dataset(self) -> Path:
        return self.root / "data" / "comments_merged.json"

    @property
    def detector_eval(self) -> Path:
        return self.root / "reports" / "detector_eval.json"

    @property
    def detector_eval_record(self) -> Path:
        return self.root / "reports" / "detector_eval_record.json"

    @property
    def results(self) -> Path:
        return self.root / "reports" / "results.json"

    @property
    def yardstick_gate(self) -> Path:
        return self.root / "reports" / "detector_yardstick_gate.json"

    @property
    def output(self) -> Path:
        return self.root / "reports" / "detector_results.json"


# --- The yardstick gate --------------------------------------------------------------


def _read_yardstick_gate(paths: _Paths) -> dict | None:
    """The applied yardstick gate, or None while it is pending; refused if its inputs changed."""
    if not paths.yardstick_gate.exists():
        return None
    gate = _read_json(paths.yardstick_gate)
    changed = [
        name for name, digest in gate["meta"]["inputs_sha256"].items()
        if not (paths.root / name).exists() or _sha256(paths.root / name) != digest
    ]
    if changed:
        raise SystemExit(
            f"{paths.yardstick_gate} was written from other versions of {', '.join(changed)}. "
            "Rerun `python evaluate_detectors.py --apply-yardstick-gate` (after "
            "`python estimates.py` if the blind sheet changed), then this command."
        )
    return gate


def _gate_note(paths: _Paths, report: dict, gate: dict | None) -> str:
    """What the run says about the yardstick gate."""
    if gate is None:
        return (f"yardstick gate pending: {paths.yardstick_gate} does not exist, so every "
                f"held-out score is still '{evaluate_detectors.NOT_YET_VALIDATED}'. Once the blind "
                "sheet is in, run `python estimates.py` and "
                "`python evaluate_detectors.py --apply-yardstick-gate`, then this command again.")
    reportable = [concept for concept, entry in report["concepts"].items()
                  if entry.get("reportable")]
    return (f"yardstick gate applied from {paths.yardstick_gate}; reportable: "
            f"{', '.join(reportable) or 'none'}")


# --- Detectors on the corpus ---------------------------------------------------------


@dataclass(frozen=True)
class _Detected:
    """One corpus comment with its detector flags and detected language."""

    cid: str
    song_title: str
    artists: str
    is_reply: bool
    language: str | None
    hits: dict  # written concept -> the detector fired


def _detect_corpus(records: list[dict], jobs: int) -> tuple[list[_Detected], list[str], dict]:
    """Every comment's flags, in corpus order, plus the written and the skipped concepts."""
    written, skipped = run_detectors._written_concepts()
    threads = list(run_detectors._threads(records).values())
    by_cid = {cid: (flags, language) for cid, flags, language in _detect_threads(threads, jobs)}
    if len(by_cid) != len(records):
        raise SystemExit("comment ids in the dataset are not unique")
    detected = []
    for record in records:
        flags, language = by_cid[record["cid"]]
        detected.append(_Detected(record["cid"], record["song_title"], record["artists"],
                                  bool(record["reply"]), language, flags))
    return detected, list(written), skipped


def _detect_threads(threads: list[list[dict]], jobs: int) -> list[tuple[str, dict, str | None]]:
    """run_detectors.py's worker on every thread, in order, whatever the number of workers."""
    if jobs <= 1:
        run_detectors._start_worker(CUES_DIR)
        return [result for members in threads for result in _detect_thread(members)]
    with multiprocessing.Pool(
        jobs, initializer=run_detectors._start_worker, initargs=(CUES_DIR,)
    ) as pool:
        return [result for results in pool.imap(_detect_thread, threads, chunksize=64)
                for result in results]


def _detect_thread(members: list[dict]) -> list[tuple[str, dict, str | None]]:
    """(cid, concept flags, detected language) for each comment of one thread."""
    handles = {record["author"] for record in members}
    flags = run_detectors._detect_thread(members)
    return [
        (cid, comment_flags, normalize(record["text"], record["song_title"], record["artists"],
                                       record["reply"], handles).language)
        for record, (cid, comment_flags, _, _) in zip(members, flags)
    ]


# --- The report ----------------------------------------------------------------------


def build_report(
    detected: list[_Detected], written: list[str], skipped: dict, items: list, design: dict,
    evaluation: dict, results: dict, census_parents: list, seed: int, replicates: int,
    gate: dict | None = None,
) -> dict:
    """Everything but provenance, from the detector run and the loaded inputs.

    ``gate`` is reports/detector_yardstick_gate.json, or None while the gate is pending.
    """
    held_out = [item for item in items if item.half == HELD_OUT]
    population = {
        stratum["stratum"]: stratum["N_h"]
        for stratum in evaluate_detectors._half_design(held_out, design)["strata"]
    }
    census_stratum = [item for item in items if item.stratum == REGEX_STRATUM]
    census_cids = _checked_census_stratum(census_stratum, design, detected, population)
    hits_of = {row.cid: row.hits for row in detected}
    held_out_counts = Counter(item.stratum for item in held_out)

    concepts = {}
    for concept in sorted([*written, *skipped], key=_concept_number):
        if concept in skipped:
            concepts[concept] = {"detector": "not written", "message": skipped[concept]}
            continue
        concepts[concept] = _concept_entry(
            concept, detected, hits_of, census_cids, census_stratum, held_out, population,
            evaluation, results, seed, replicates,
            gate["concepts"].get(concept) if gate else None,
        )
    applied = {"yardstick_gate": _applied_gate(gate)} if gate else {}
    return {
        "meta": {
            "corpus_rows": len(detected),
            "top_level_rows": sum(not row.is_reply for row in detected),
            "reply_rows": sum(row.is_reply for row in detected),
            "census_stratum_R_items": len(census_stratum),
            "held_out_items": len(held_out),
            "held_out_design": [
                {"stratum": stratum, "N_h": size, "n_h": held_out_counts[stratum],
                 "weight": estimates._num(size / held_out_counts[stratum])}
                for stratum, size in population.items()
            ],
            "held_out_weight_sum": estimates._num(sum(item.half_weight for item in held_out)),
            "seed": seed,
            "bootstrap_replicates": replicates,
            "difference_estimate_reading": DIFFERENCE_READING,
            "interpretations": list(INTERPRETATIONS),
            **applied,
        },
        "concepts": concepts,
        "census_criticism": _census_section(census_parents, hits_of, written),
    }


def _concept_number(key: str) -> int:
    return int(key.split("_", 1)[0])


def _checked_census_stratum(
    census_stratum: list, design: dict, detected: list[_Detected], population: dict
) -> set[str]:
    """The cids of stratum R, after checking that R and the held-out strata cover the corpus."""
    sizes = {stratum["stratum"]: stratum["N_h"] for stratum in design["strata"]}
    cids = {item.cid for item in census_stratum}
    if len(cids) != sizes.get(REGEX_STRATUM):
        raise SystemExit(f"stratum R has {len(cids)} coded items, strata.json says "
                         f"{sizes.get(REGEX_STRATUM)}")
    if any(item.half != DEVELOPMENT for item in census_stratum):
        raise SystemExit("stratum R is not held entirely in development")
    if cids - {row.cid for row in detected}:
        raise SystemExit("stratum R items are missing from the dataset")
    outside = {stratum: size for stratum, size in sizes.items() if stratum != REGEX_STRATUM}
    if population != outside:
        raise SystemExit(f"held-out strata {sorted(population)} do not cover the strata outside "
                         f"R {sorted(outside)}")
    if len(cids) + sum(population.values()) != len(detected):
        raise SystemExit(f"strata sizes sum to {len(cids) + sum(population.values())}, the "
                         f"dataset has {len(detected)} comments")
    return cids


def _concept_entry(
    concept: str, detected: list[_Detected], hits_of: dict, census_cids: set,
    census_stratum: list, held_out: list, population: dict, evaluation: dict, results: dict,
    seed: int, replicates: int, gated: dict | None,
) -> dict:
    """One concept; ``gated`` is its entry in the yardstick gate file, None while pending."""
    scored = evaluation["concepts"].get(concept, {}).get("tier")
    tier = scored["tier"] if scored else None
    entry = {
        "yardstick": yardstick.DEFINITIONS.get(concept),
        "tier": tier,
        **_reporting(tier, gated),
        "held_out_scores": _held_out_scores(evaluation, concept, gated) if scored else None,
        "raw_hits": {
            "reading": "Description only: detector hits, not an estimate of the yardstick.",
            **_hit_shares(detected, concept),
        },
    }
    if concept not in yardstick.PREDICATES:
        entry["no_yardstick"] = "No yardstick in the coded sample: only raw hits are given."
        return entry

    entry["held_out_counts_reproduced"] = _reproduced_counts(evaluation, concept, held_out,
                                                             hits_of)
    direct = _direct_estimate(results, concept, len(detected))
    difference = difference_estimate(
        census_truths=[item.yardsticks[concept] for item in census_stratum],
        hits_outside_census=sum(row.hits[concept] for row in detected
                                if row.cid not in census_cids),
        held_out=[(item.stratum, item.yardsticks[concept], hits_of[item.cid][concept])
                  for item in held_out],
        population=population,
        key=f"detector_estimates.difference.{concept}",
        seed=seed,
        replicates=replicates,
    )
    difference["share_of_corpus"] = {
        bound: estimates._num(difference["interval"][bound] / len(detected))
        for bound in ("lower", "upper")
    }
    entry["direct_estimate"] = direct
    entry["difference_estimate"] = difference
    entry["interval_width_ratio"] = _width_ratio(difference,
                                                 direct["as_corpus_total"]["interval"])
    if entry["reportable"]:
        entry["tier_a_breakdowns"] = _tier_a_breakdowns(detected, concept, evaluation)
    return entry


def _reporting(tier: str | None, gated: dict | None) -> dict:
    """Whether the concept's corpus figures may be published: its tier and, once applied, the
    yardstick gate (a failed gate means the concept is not scored)."""
    if gated is None:
        return {"reportable": tier == "A", "what_may_be_reported": MAY_REPORT[tier]}
    gate = gated["yardstick_gate"]
    return {
        "yardstick_gate": {"status": gated["gate_status"], "label": gate["label"],
                           "source": "reports/detector_yardstick_gate.json"},
        "reportable": tier == "A" and gate["scored"],
        "what_may_be_reported": MAY_REPORT[tier] if gate["scored"] else GATE_FAILED,
    }


def _applied_gate(gate: dict) -> dict:
    summary = gate["meta"]["summary"]
    return {
        "applied": True,
        "source": "reports/detector_yardstick_gate.json",
        "reading": GATE_READING,
        "by_gate_status": summary["by_gate_status"],
        "not_computable_by_the_rule": summary["not_computable_by_the_rule"],
    }


def _held_out_scores(evaluation: dict, concept: str, gated: dict | None) -> dict:
    scores = evaluation["concepts"][concept]
    overall = scores["groups"]["all"]
    gate = gated["yardstick_gate"] if gated else scores["yardstick_gate"]
    return {
        "source": f"reports/detector_eval.json concepts.{concept} (groups.all), scored once at "
                  f"{SEAL_TAG}",
        "yardstick_gate": gate.get("label"),
        "precision": overall["precision"],
        "recall": overall["recall"],
        "yardstick_positives": overall["yardstick_positives"],
        "positives_label": overall["positives_label"],
    }


def _reproduced_counts(evaluation: dict, concept: str, held_out: list, hits_of: dict) -> dict:
    """This run's held-out confusion counts against the sealed ones."""
    pairs = [(hits_of[item.cid][concept], item.yardsticks[concept]) for item in held_out]
    resolved = [(hit, truth) for hit, truth in pairs if truth is not None]
    counts = {
        "true_positives": sum(hit and truth for hit, truth in resolved),
        "false_positives": sum(hit and not truth for hit, truth in resolved),
        "false_negatives": sum(truth and not hit for hit, truth in resolved),
        "true_negatives": sum(not hit and not truth for hit, truth in resolved),
        "unresolved_yardstick_left_out": len(pairs) - len(resolved),
    }
    sealed = evaluation["concepts"].get(concept, {}).get("groups", {}).get("all", {})
    return {"counts": counts, "matches_detector_eval": counts == sealed.get("counts")}


def _hit_shares(rows: list[_Detected], concept: str) -> dict:
    """Comments, hits and hit share overall, among top-level comments and among replies."""
    def share(members: list[_Detected]) -> dict:
        hits = sum(row.hits[concept] for row in members)
        return {"comments": len(members), "hits": hits,
                "share": estimates._num(hits / len(members)) if members else None}

    return {
        "all": share(rows),
        "top_level": share([row for row in rows if not row.is_reply]),
        "replies": share([row for row in rows if row.is_reply]),
    }


def _width_ratio(difference: dict, direct: dict) -> float | None:
    """Difference-interval width over direct-interval width; None when either is meaningless."""
    direct_width = direct["upper"] - direct["lower"]
    if not direct_width or difference["interval_reliability"].startswith(DEGENERATE):
        return None
    interval = difference["interval"]
    return estimates._num((interval["upper"] - interval["lower"]) / direct_width)


# --- Direct estimate -----------------------------------------------------------------


def _direct_estimate(results: dict, concept: str, corpus_rows: int) -> dict:
    """The coded sample's own estimate, copied from reports/results.json."""
    entry = results["supplement"]["concept_yardsticks"]["concepts"][concept]
    all_rows = _copied_share(entry["all_rows"])

    def total(share: float) -> float:
        return estimates._num(share * corpus_rows)

    return {
        "role": "The anchor: the direct estimate from the coded sample (all 1,999 items, "
                "stratified Dirichlet posterior). The detector figures stand beside it, never "
                "in its place.",
        "source": f"reports/results.json supplement.concept_yardsticks.concepts.{concept}",
        "all_rows": all_rows,
        "as_corpus_total": {
            "unresolved_as_false": total(all_rows["unresolved_as_false"]),
            "unresolved_as_true": total(all_rows["unresolved_as_true"]),
            "interval": {bound: total(all_rows["interval"][bound]) for bound in ("lower", "upper")},
        },
        "top_level_non_trivial": _copied_share(entry["top_level_non_trivial"]),
        "replies_non_trivial": _copied_share(entry["replies_non_trivial"]),
    }


def _copied_share(entry: dict) -> dict:
    return {
        "unresolved_as_false": entry["unresolved_as_false"]["ht_estimate"],
        "unresolved_as_true": entry["unresolved_as_true"]["ht_estimate"],
        "interval": entry["interval"],
        "uncertain_items": entry.get("uncertain_items"),
    }


# --- Difference estimate -------------------------------------------------------------

_SCENARIOS = (("unresolved_as_false", False), ("unresolved_as_true", True))


def difference_estimate(
    census_truths: list, hits_outside_census: int, held_out: list[tuple[str, object, bool]],
    population: dict[str, int], key: str, seed: int, replicates: int,
) -> dict:
    """The difference estimate of the yardstick total, with its bootstrap interval.

    ``census_truths``: yardstick values (True, False or None for unresolved) of
    the census stratum. ``hits_outside_census``: detector hits among all corpus
    comments outside it. ``held_out``: (stratum, yardstick value, detector hit)
    for each held-out item. ``population``: N_h of each held-out stratum.
    """
    by_stratum: dict[str, list[tuple[object, bool]]] = {}
    for stratum, truth, hit in held_out:
        by_stratum.setdefault(stratum, []).append((truth, hit))
    if set(by_stratum) != set(population):
        raise ValueError(f"held-out strata {sorted(by_stratum)} differ from the population "
                         f"strata {sorted(population)}")
    if any(len(rows) < 2 for rows in by_stratum.values()):
        raise ValueError("every held-out stratum needs at least two items for the bootstrap")

    rng = np.random.default_rng([seed, estimates._stable_int(key)])
    corrections = {name: 0.0 for name, _ in _SCENARIOS}
    resampled = {name: np.zeros(replicates) for name, _ in _SCENARIOS}
    disagreements = {name: 0 for name, _ in _SCENARIOS}
    for stratum in sorted(by_stratum):
        rows, size = by_stratum[stratum], population[stratum]
        draws = rng.integers(0, len(rows), size=(replicates, len(rows) - 1))
        for name, fill in _SCENARIOS:
            gaps = np.array([_filled(truth, fill) - hit for truth, hit in rows], dtype=float)
            corrections[name] += size * gaps.mean()
            resampled[name] += size * gaps[draws].mean(axis=1)
            disagreements[name] += int(np.count_nonzero(gaps))

    scenarios = {}
    for name, fill in _SCENARIOS:
        census_positives = sum(_filled(truth, fill) for truth in census_truths)
        base = census_positives + hits_outside_census
        lower, upper = np.percentile(base + resampled[name], [2.5, 97.5])
        scenarios[name] = {
            "total": estimates._num(base + corrections[name]),
            "lower": estimates._num(lower),
            "upper": estimates._num(upper),
            "census_stratum_positives": census_positives,
            "detector_hits_outside_census_stratum": hits_outside_census,
            "held_out_correction": estimates._num(corrections[name]),
            "held_out_disagreements": disagreements[name],
        }
    return {
        "reading": DIFFERENCE_READING,
        "interval": {
            "lower": min(s["lower"] for s in scenarios.values()),
            "upper": max(s["upper"] for s in scenarios.values()),
        },
        "interval_reliability": _interval_reliability(min(disagreements.values())),
        **scenarios,
        "unresolved_items": {
            "census_stratum": sum(truth is None for truth in census_truths),
            "held_out": sum(truth is None for _, truth, _ in held_out),
        },
        "method": "Stratified bootstrap of held-out items within strata (n_h - 1 draws with "
                  "replacement, weight N_h / (n_h - 1)); 95% percentile interval; envelope of "
                  "the two unresolved scenarios.",
    }


def _filled(truth, fill: bool) -> int:
    return int(fill if truth is None else truth)


DEGENERATE = "degenerate"


def _interval_reliability(disagreements: int) -> str:
    """How far the bootstrap can be trusted, from the held-out items where yardstick and
    detector disagree (the only items that carry the correction's sampling error)."""
    if disagreements == 0:
        return (f"{DEGENERATE}: no held-out item where yardstick and detector disagree, so the "
                "bootstrap shows no sampling error at all; the interval understates it")
    if disagreements < 10:
        return "unreliable: fewer than 10 held-out disagreements"
    return "indicative: 10 to 29 held-out disagreements" if disagreements < 30 else "estimated"


# --- Tier A breakdowns ---------------------------------------------------------------


def _tier_a_breakdowns(detected: list[_Detected], concept: str, evaluation: dict) -> dict:
    """Raw hit shares by song and by detected language, with the held-out scores attached."""
    songs = sorted({(row.song_title, row.artists) for row in detected})
    return {
        "caveat": CONFOUNDING_CAVEAT,
        "held_out_scores_attached": _attached_scores(evaluation, concept),
        "language_rule": "detectors/language.py, as the detectors apply it; None = undetermined",
        "by_song": {
            title: {"artists": artists,
                    **_hit_shares([row for row in detected if row.song_title == title], concept)}
            for title, artists in songs
        },
        "by_language": {
            language: _hit_shares(
                [row for row in detected if (row.language or "undetermined") == language], concept
            )
            for language in LANGUAGES
        },
    }


def _attached_scores(evaluation: dict, concept: str) -> dict:
    groups = evaluation["concepts"][concept]["groups"]
    attached = {
        group: {"precision": groups[group]["precision"], "recall": groups[group]["recall"]}
        for group in SCORE_GROUPS if group in groups
    }
    for code, frame in evaluation.get("supplement", {}).get("frames", {}).items():
        scores = frame["concepts"].get(concept)
        if scores:
            attached[f"supplement_{code}"] = {"precision": scores["precision"],
                                              "recall": scores["recall"]}
    return attached


# --- Criticism against the thread census ---------------------------------------------


@dataclass(frozen=True)
class _CensusParent:
    """A reply-bearing top-level comment with its Task P codes."""

    cid: str
    in_development_half: bool
    pass_a: dict
    pass_b: dict | None  # None: not in the second pass


def _load_census(census: Path, items: list) -> list[_CensusParent]:
    parents = critic_census._read_csv(census / "parents_frame.csv")
    second = critic_census._read_csv(census / "parents_b_frame.csv")
    pass_a = _complete_labels(census, "parents_a", set(parents.item_id))
    pass_b = _complete_labels(census, "parents_b", set(second.item_id))
    development = {item.cid for item in items if item.half == DEVELOPMENT}
    return [
        _CensusParent(row.cid, row.cid in development, pass_a[row.item_id],
                      pass_b.get(row.item_id))
        for row in parents.itertuples(index=False)
    ]


def _complete_labels(census: Path, name: str, expected: set[str]) -> dict:
    labels = critic_census._load_labels(census / "labels" / name, critic_census.PARENT_TASK,
                                        expected)
    return critic_census._require_complete(labels, f"labels/{name}", expected)


def _census_section(parents: list[_CensusParent], hits_of: dict, written: list[str]) -> dict:
    mappings = {}
    for concept, mapping in CENSUS_MAPPINGS.items():
        entry = {"census_code": mapping.census_code, "correspondence": mapping.correspondence,
                 "flagged": mapping.flagged}
        if concept in written:
            entry["scores"] = census_scores(parents, {p.cid: hits_of[p.cid][concept]
                                                      for p in parents}, mapping.test)
        else:
            entry["scores"] = None
            entry["why"] = "detector not written"
        mappings[concept] = entry
    return {
        "population": "Every top-level comment with at least one stored reply (the census of "
                      "critic_census.py), unweighted.",
        "parents": len(parents),
        "parents_with_second_pass": sum(p.pass_b is not None for p in parents),
        "parents_in_development_half": sum(p.in_development_half for p in parents),
        "method": "Clopper-Pearson 95% intervals; precision = census-positive among detector "
                  "hits, recall = detector hit among census positives.",
        "mappings": mappings,
        "not_mapped": dict(CENSUS_NOT_MAPPED),
    }


def census_scores(
    parents: list[_CensusParent], hits: dict[str, bool], test: Callable[[dict], bool]
) -> dict:
    """Precision and recall of one detector on census parents, by pass rule and subset."""
    def truth_both(parent: _CensusParent) -> bool | None:
        first = test(parent.pass_a)
        if parent.pass_b is None:
            return first
        return first if test(parent.pass_b) == first else None

    scores = {}
    for rule, truth in (("pass_a", lambda parent: test(parent.pass_a)),
                        ("both_passes", truth_both)):
        scores[rule] = {
            subset: _binomial_scores([(hits[p.cid], truth(p)) for p in parents if keep(p)])
            for subset, keep in (("all_parents", lambda p: True),
                                 ("excluding_development_half",
                                  lambda p: not p.in_development_half))
        }
    return scores


def _binomial_scores(pairs: list[tuple[bool, bool | None]]) -> dict:
    resolved = [(hit, truth) for hit, truth in pairs if truth is not None]
    tp = sum(hit and truth for hit, truth in resolved)
    fp = sum(hit and not truth for hit, truth in resolved)
    fn = sum(truth and not hit for hit, truth in resolved)
    return {
        "counts": {
            "true_positives": tp, "false_positives": fp, "false_negatives": fn,
            "true_negatives": len(resolved) - tp - fp - fn,
            "set_aside_passes_disagree": len(pairs) - len(resolved),
        },
        "precision": evaluate_detectors._exact_ratio(tp, tp + fp),
        "recall": evaluate_detectors._exact_ratio(tp, tp + fn),
    }


# --- Provenance ----------------------------------------------------------------------


def _provenance(paths: _Paths, records: list[dict], evaluation: dict) -> dict:
    detector_files = _detector_file_hashes()
    cue_files = dict(sorted(
        (path.name, _sha256(path)) for cue in load_cues().values() for path in cue.paths
    ))
    dataset_sha = _sha256(paths.dataset)
    eval_sha = _sha256(paths.detector_eval)
    sealed = _read_json(paths.detector_eval_record)
    return {
        "code": _code_state(detector_files, evaluation),
        "dataset": {
            "path": "data/comments_merged.json",
            "sha256": dataset_sha,
            "rows": len(records),
            "matches_held_out_scoring": dataset_sha == evaluation["meta"].get("dataset_sha256"),
        },
        "cue_files_sha256": cue_files,
        "cue_files_combined_sha256": _combined_sha256(cue_files),
        "detector_files_sha256": detector_files,
        "detector_eval": {
            "sha256": eval_sha,
            "sealed_record_sha256": sealed.get("output_sha256"),
            "matches_sealed_record": eval_sha == sealed.get("output_sha256"),
            "sealed_commit": sealed.get("commit"),
        },
        "inputs_sha256": {
            str(path.relative_to(paths.root)): _sha256(path)
            for path in (paths.results, paths.annotation / "sample_frame.csv",
                         paths.annotation / "split.csv", paths.annotation / "strata.json",
                         paths.census / "parents_frame.csv", paths.census / "parents_b_frame.csv")
        },
        "label_directories_sha256": {
            str(directory.relative_to(paths.root)): _directory_sha256(directory)
            for directory in (paths.annotation / "labels", paths.annotation / "labels_v2",
                              paths.census / "labels" / "parents_a",
                              paths.census / "labels" / "parents_b")
        },
    }


def _code_state(detector_files: dict, evaluation: dict) -> dict:
    head = _git_output("rev-parse", "HEAD")
    tag = _git_output("rev-parse", f"{SEAL_TAG}^{{commit}}")
    status = _git_output("status", "--porcelain", "--", "detectors")
    state = {
        "commit": head,
        "tag": SEAL_TAG,
        "tag_commit": tag,
        "head_is_tag_commit": head is not None and head == tag,
        "head_descends_from_tag": _git_succeeds("merge-base", "--is-ancestor", SEAL_TAG, "HEAD"),
        "detectors_unchanged_since_tag": _git_succeeds("diff", "--quiet", SEAL_TAG, "HEAD", "--",
                                                       "detectors"),
        "detectors_clean_in_working_tree": status == "",
        "detector_files_match_held_out_scoring":
            detector_files == evaluation["meta"].get("detector_files_sha256"),
    }
    state["at_or_after_tag_with_unchanged_detectors"] = all(state[name] for name in (
        "head_descends_from_tag", "detectors_unchanged_since_tag",
        "detectors_clean_in_working_tree", "detector_files_match_held_out_scoring",
    ))
    return state


def _git_output(*arguments: str) -> str | None:
    try:
        return evaluate_detectors._git(ROOT, *arguments).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def _git_succeeds(*arguments: str) -> bool:
    try:
        completed = subprocess.run(["git", "-C", str(ROOT), *arguments], capture_output=True)
    except FileNotFoundError:
        return False
    return completed.returncode == 0


def _detector_file_hashes() -> dict:
    """As evaluate_detectors.py records them, so the two can be compared."""
    directory = evaluate_detectors.DETECTORS_DIR
    return {
        str(path.relative_to(directory)): _sha256(path)
        for path in sorted(directory.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    }


def _directory_sha256(directory: Path) -> str:
    """One hash over every file below a directory (relative path and content hash)."""
    return _combined_sha256({
        str(path.relative_to(directory)): _sha256(path)
        for path in sorted(directory.rglob("*")) if path.is_file()
    })


def _combined_sha256(hashes: dict[str, str]) -> str:
    lines = "".join(f"{name}\t{digest}\n" for name, digest in sorted(hashes.items()))
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
