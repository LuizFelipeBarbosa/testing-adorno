"""Score each written concept detector against its yardstick, as docs/detector_rules.md sets out.

    python evaluate_detectors.py --half development
    python evaluate_detectors.py --half held_out --unseal
    python evaluate_detectors.py --apply-yardstick-gate

Development scoring uses the development items of annotation/split.csv (all of
stratum R plus the development half of every other stratum), weighted with
``half_weight`` to the whole corpus, and the development half of the Portuguese
and Korean supplement. It writes reports/generated/detector_eval_development.json
and, per concept, the false positives and false negatives under
reports/generated/detector_errors_development/<concept>.jsonl. It can be run
freely: pattern writers tune on it.

Held-out scoring uses the held-out half, weighted to the 84,547 comments outside
stratum R, and the held-out half of the supplement. It is sealed: it runs only
with ``--unseal``, on a clean working tree whose HEAD carries the tag
``detectors-v1``, and only once. It writes reports/detector_eval.json and
reports/detector_eval_record.json (the commit and the output's sha256). No error
lists are ever written for held-out items.

The yardstick gate (docs/detector_rules.md, "Yardstick") needs the author's blind
codes, which did not exist when held-out scoring ran, so the sealed output marks
every yardstick "not yet human-validated". ``--apply-yardstick-gate`` applies the
gate to the stored held-out scores once annotation/human/blind_labels.csv exists
and estimates.py has been rerun: it checks reports/detector_eval.json against its
record, refuses a reports/results.json that does not reflect the current sheet,
and writes reports/detector_yardstick_gate.json (per concept: the gate with the
agreement behind it, the sealed tier and what may be reported once the gate is
applied). It never re-scores and never rewrites the sealed files.

Detector output is computed here, by running the detectors on the sampled
comments the way run_detectors.py does (thread by thread, so a reply sees its
parent and the thread's handles), never read from a CSV that may be stale.

Precision ("yardstick true among detector hits") and recall ("detector hit among
yardstick true") use the stratified Dirichlet estimator of estimates.py; F1 is
derived from the share TP / (TP + FP + FN), estimated the same way. The
supplement is scored unweighted with exact binomial intervals.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import pandas as pd

import estimates
import yardstick
from annotation_data import (
    SUPPLEMENT_FIELDS,
    UNRESOLVED,
    consensus,
    consensus_candidates,
    load_frame,
    load_pass,
    load_strata,
    load_supplement_pass,
    supplement_candidates,
    supplement_consensus,
)
from detectors.context import parent_cid
from detectors.cues import find_hits, load_cues
from detectors.normalize import normalize
from run_detectors import _threads, _written_concepts
from split import DEVELOPMENT, HELD_OUT

ROOT = Path(__file__).resolve().parent
DETECTORS_DIR = ROOT / "detectors"
SEAL_TAG = "detectors-v1"
SUPPLEMENT_FRAMES = ("pt", "ko")
NOT_YET_VALIDATED = "yardstick not yet human-validated"

# The codes each yardstick reads (yardstick.PREDICATES), for the yardstick gate and the
# error lists. Concept 10 reads relation and parent_stance for replies, attacks_person
# for top-level comments.
YARDSTICK_FIELDS: dict[str, tuple[str, ...]] = {
    "1_enthusiasm_no_musical_item": ("stance", "music"),
    "3_recognition_resemblance": ("mode", "mode2"),
    "4_emotional_release": ("mode", "mode2"),
    "5_bodily_response": ("mode", "mode2"),
    "6_belonging_rollcalls": ("mode", "mode2", "social_kind"),
    "7_fans_promoting": ("social_kind",),
    "8_part_over_whole": ("mode", "mode2", "form_talk"),
    "9_asserting_difference": ("distinct",),
    "10_turning_on_critics": ("relation", "parent_stance", "attacks_person"),
    "11_ambivalence": ("stance",),
    "12_voicing_standardization": ("stance", "form"),
    "13_voicing_pseudo_individualization": ("voices_pseudo",),
    "14_voicing_commodity_critique": ("industry_talk",),
    "15_analysing_music": ("music",),
    "16_harmony_or_form_talk": ("form_talk",),
    **{
        concept: (f"el_{concept.rsplit('_', 1)[1]}",)
        for concept in yardstick.PREDICATES if concept.startswith("17_")
    },
}

YARDSTICK_GATE_INTERPRETATION = (
    "Yardstick gate: unweighted Cohen's kappa of the author against consensus on the blind "
    "sheet's probability items (reports/results.json), per field the yardstick reads; for a "
    "composite yardstick the worst field decides. A yes/no field with fewer than 10 human "
    "positives is 'too rare' (estimates.py's test); MODE2 is not on the blind sheet; either way "
    "the scores are labelled 'yardstick not human-validated'. A kappa that cannot be computed "
    "for another reason is labelled the same way. Below kappa 0.4 the concept is not scored."
)

# How docs/detector_rules.md is read where it leaves a choice. Written into every output.
INTERPRETATIONS = (
    "Unresolved yardstick: an item whose yardstick is unresolved for a concept (its raters' "
    "candidate values give different answers; docs/detector_rules_addendum.md) is left out of "
    "that concept's scoring and counted. Its half_weight is not redistributed: it sits outside "
    "every domain.",
    "Weighting: development items are weighted to the whole corpus and held-out items to the "
    "comments outside stratum R, each with half_weight = N_h / (items of stratum h in the half). "
    "The point estimate is the weighted (Horvitz-Thompson ratio) estimate; the 95% interval is "
    "the 2.5 and 97.5 percentiles of the stratified Dirichlet posterior of estimates.py "
    "(Jeffreys prior per sampled stratum, stratum R a census).",
    "F1 = 2J / (1 + J) with J = TP / (TP + FP + FN), the share of joint hits among items that "
    "are a detector hit or yardstick-positive, estimated as a share like precision and recall. "
    "F1 is increasing in J, so its interval is J's interval transformed.",
    "A share whose domain holds no sampled item (e.g. precision with no detector hits) is "
    "reported as null, not as the prior's interval.",
    "Item language: the raters' consensus v1 `language` code (A = B, else a pass C agreeing with "
    "one of them). Items with unresolved language are left out of the English and Spanish rows.",
    "Wordless: script_group 'none' in the sample frame (no letters in any script; sampling.py's "
    "trivial test).",
    "Duplicates (held-out only): a held-out item whose normalised text (the folded view of "
    "detectors.normalize, with title/artist masking and the thread's handles, as the detectors "
    "see it) equals that of any development item of the main sample.",
    "Positives: the number of yardstick-positive items scored (unweighted): 30 or more "
    "'estimated', 10 to 29 'indicative', fewer than 10 'not estimable'.",
    "Tiers (docs/detector_rules_addendum.md, 'Reporting tiers'): the precision condition is "
    "precision >= 0.80 with lower bound >= 0.70 (language parity is not part of it). A = every "
    "condition in the table; B = the precision condition holds and the detector is not A, for "
    "whatever reason (recall fails, recall not estimable, fewer than 30 positives, or "
    "English/Spanish parity); C = otherwise. 'Recall fails' (recall < 0.60 or lower bound < "
    "0.45) and 'not estimable' (fewer than 10 positives) are shown for information. A value that "
    "cannot be computed fails its condition. On development the tier is a guide only: the "
    "reporting tier is the held-out one.",
    YARDSTICK_GATE_INTERPRETATION,
    "Supplement (Portuguese, Korean): unweighted counts, Clopper-Pearson 95% intervals for "
    "precision, recall and J (F1 from J as above); only items whose consensus language matches "
    "the frame are scored. Consensus there is A = B (no third pass).",
)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    paths = _Paths(args.root)
    if args.apply_yardstick_gate:
        _apply_yardstick_gate(paths)
        return
    commit = None
    if args.half == HELD_OUT:
        commit = _check_seal(args.root, paths.held_out_output, args.unseal)

    detectors, unscorable = _written_detectors()
    main_items = _load_main_sample(paths.annotation)
    supplement_items = _load_supplement_sample(paths.annotation / "supplement")
    records = json.loads(paths.dataset.read_text(encoding="utf-8"))
    cids = [item.cid for item in main_items + supplement_items]
    detections = _run_detectors(records, cids, detectors, load_cues())

    report = evaluate(
        main_items, supplement_items, detections, load_strata(paths.annotation), args.half,
        _yardstick_gates(paths, detectors), args.seed, args.draws,
    )
    report["meta"].update(_provenance(paths, detectors, unscorable))

    if args.half == DEVELOPMENT:
        _write_json(paths.development_output, report)
        _write_error_lists(
            paths.errors_dir, list(detectors), main_items, supplement_items, detections, records
        )
        print(f"wrote {paths.development_output} and {paths.errors_dir}")
    else:
        _write_held_out(paths, report, commit)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument("--half", choices=(DEVELOPMENT, HELD_OUT))
    task.add_argument(
        "--apply-yardstick-gate", action="store_true",
        help="apply the human yardstick gate to the sealed held-out scores "
             "(writes reports/detector_yardstick_gate.json; never re-scores)",
    )
    parser.add_argument("--unseal", action="store_true", help="required for held-out scoring")
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (for tests)")
    parser.add_argument("--seed", type=int, default=estimates.DEFAULT_SEED)
    parser.add_argument("--draws", type=int, default=estimates.MIN_DRAWS)
    return parser.parse_args(argv)


@dataclass(frozen=True)
class _Paths:
    root: Path

    @property
    def annotation(self) -> Path:
        return self.root / "annotation"

    @property
    def dataset(self) -> Path:
        return self.root / "data" / "comments_merged.json"

    @property
    def results(self) -> Path:
        return self.root / "reports" / "results.json"

    @property
    def blind_labels(self) -> Path:
        return self.annotation / "human" / "blind_labels.csv"

    @property
    def development_output(self) -> Path:
        return self.root / "reports" / "generated" / "detector_eval_development.json"

    @property
    def errors_dir(self) -> Path:
        return self.root / "reports" / "generated" / "detector_errors_development"

    @property
    def held_out_output(self) -> Path:
        return self.root / "reports" / "detector_eval.json"

    @property
    def held_out_record(self) -> Path:
        return self.root / "reports" / "detector_eval_record.json"

    @property
    def yardstick_gate_output(self) -> Path:
        return self.root / "reports" / "detector_yardstick_gate.json"


# --- The seal ----------------------------------------------------------------------


def _check_seal(repo: Path, output: Path, unseal: bool) -> str:
    """The HEAD commit, if held-out scoring may run: --unseal, clean tree, tag on HEAD, first run."""
    if not unseal:
        raise SystemExit(_refusal("--unseal was not given"))
    try:
        status = _git(repo, "status", "--porcelain")
        tags = _git(repo, "tag", "--points-at", "HEAD").split()
        commit = _git(repo, "rev-parse", "HEAD").strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as error:
        raise SystemExit(_refusal(f"git could not be queried in {repo} ({error})"))
    if status.strip():
        raise SystemExit(_refusal("the git working tree is not clean (see `git status`)"))
    if SEAL_TAG not in tags:
        raise SystemExit(_refusal(f"HEAD ({commit[:12]}) does not carry the tag {SEAL_TAG}"))
    if output.exists():
        raise SystemExit(_refusal(f"{output} already exists: held-out scoring is run once"))
    return commit


def _refusal(reason: str) -> str:
    return (
        f"Held-out scoring refused: {reason}.\n"
        f"It runs only with --unseal, on a clean working tree whose HEAD carries the tag "
        f"{SEAL_TAG}, and only once (docs/detector_rules.md, 'Scoring'). "
        f"Use --half development to score development items."
    )


def _git(repo: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *arguments], capture_output=True, text=True, check=True
    ).stdout


def _write_held_out(paths: _Paths, report: dict, commit: str) -> None:
    _write_json(paths.held_out_output, report)
    record = {
        "tag": SEAL_TAG,
        "commit": commit,
        "output": str(paths.held_out_output.relative_to(paths.root)),
        "output_sha256": hashlib.sha256(paths.held_out_output.read_bytes()).hexdigest(),
    }
    _write_json(paths.held_out_record, record)
    print(f"wrote {paths.held_out_output} (sha256 {record['output_sha256']}) and "
          f"{paths.held_out_record}")


# --- Detectors ---------------------------------------------------------------------

Detector = Callable  # composites.Detector: (comment, hits, parent, parent_hits) -> bool


def _written_detectors() -> tuple[dict[str, tuple[str, Detector]], dict[str, str]]:
    """Written detectors keyed by the yardstick concept they are scored against.

    Returns ``{concept: (detector key, detector)}`` and, for written detectors that
    have no yardstick, ``{detector key: reason}``.
    """
    written, _ = _written_concepts()
    by_concept, unscorable = {}, {}
    for key, detector in written.items():
        concept, reason = _yardstick_concept(key)
        if concept is None:
            unscorable[key] = reason
        else:
            by_concept[concept] = (key, detector)
    return by_concept, unscorable


def _yardstick_concept(detector_key: str) -> tuple[str | None, str]:
    """The yardstick.PREDICATES key a detector (e.g. "04_emotional_release") is scored against."""
    number = int(detector_key.split("_", 1)[0])
    candidates = [c for c in yardstick.PREDICATES if int(c.split("_", 1)[0]) == number]
    if number == 17:
        candidates = [c for c in candidates
                      if detector_key.upper().endswith("_" + c.rsplit("_", 1)[1])]
        if len(candidates) != 1:
            return None, ("concept 17 is scored one element at a time: name the detector "
                          "17_element_<CODE> (VOICE, MELODY, RHYTHM, INSTR, HARMONY, FORM, LYRICS)")
    if not candidates:
        return None, yardstick.NOT_EXPRESSIBLE.get(
            f"{number}_repeated_formulas", f"no yardstick for concept {number}"
        )
    return candidates[0], ""


@dataclass(frozen=True)
class _Detection:
    hits: dict[str, bool]  # yardstick concept -> the detector fired
    folded: str  # the normalised text the detectors saw (folded view)


def _run_detectors(
    records: list[dict], cids: list[str], detectors: dict, cues: dict
) -> dict[str, _Detection]:
    """Run the detectors on the comments ``cids`` exactly as run_detectors.py does."""
    wanted = set(cids)
    detections = {}
    for members in _threads(records).values():
        needed = [record for record in members if record["cid"] in wanted]
        if not needed:
            continue
        handles = {record["author"] for record in members}
        by_cid = {record["cid"]: record for record in members}

        def prepared(cid: str):
            record = by_cid[cid]
            comment = normalize(
                record["text"], record["song_title"], record["artists"], record["reply"], handles
            )
            return comment, find_hits(comment, cues)

        for record in needed:
            comment, hits = prepared(record["cid"])
            parent_key = parent_cid(record["cid"])
            parent, parent_hits = prepared(parent_key) if parent_key in by_cid else (None, ())
            detections[record["cid"]] = _Detection(
                hits={
                    concept: bool(detector(comment, hits, parent, parent_hits))
                    for concept, (_, detector) in detectors.items()
                },
                folded=comment.folded,
            )
    missing = wanted - set(detections)
    if missing:
        raise SystemExit(f"{len(missing)} sampled comment(s) not in the dataset, e.g. "
                         f"{sorted(missing)[:3]}")
    return detections


# --- Samples -----------------------------------------------------------------------


@dataclass(frozen=True)
class _Item:
    """One coded item with its consensus codes and yardstick values."""

    item_id: str
    cid: str
    half: str
    is_reply: bool
    language: object  # consensus v1 language code, or UNRESOLVED
    language_given: tuple  # the passes' language codes, when unresolved
    codes: dict  # consensus v1 flat fields and supplement fields (a field may be UNRESOLVED)
    candidates: dict  # unresolved field -> the values its raters gave
    yardsticks: dict  # concept -> True / False / None (unresolved)
    stratum: str = ""  # main sample only
    half_weight: float = 0.0  # main sample only
    wordless: bool = False  # main sample only
    language_frame: str = ""  # supplement sample only


def _load_main_sample(annotation: Path) -> list[_Item]:
    frame = load_frame(annotation)
    split = pd.read_csv(annotation / "split.csv", dtype=str, keep_default_na=False)
    frame = frame.merge(split[["item_id", "half", "half_weight"]], on="item_id", validate="1:1")
    if len(frame) != len(split):
        raise SystemExit("annotation/split.csv does not cover the sample frame")
    is_reply = dict(zip(frame.item_id, frame.is_reply))
    v1 = _read_passes(annotation / "labels", is_reply, load_pass)
    supplement = _read_passes(annotation / "labels_v2", is_reply, load_supplement_pass)
    rows = [
        {"item_id": row.item_id, "cid": row.cid, "half": row.half, "is_reply": bool(row.is_reply),
         "stratum": row.stratum, "half_weight": float(row.half_weight),
         "wordless": bool(row.is_trivial)}
        for row in frame.itertuples(index=False)
    ]
    return _coded_items(rows, v1, supplement)


def _load_supplement_sample(supplement_dir: Path) -> list[_Item]:
    """The Portuguese and Korean sample; its consensus is A = B (no third pass exists)."""
    frame = pd.read_csv(supplement_dir / "supplement_frame.csv", dtype=str, keep_default_na=False)
    is_reply = dict(zip(frame.item_id, frame.level == "reply"))
    v1 = _read_passes(supplement_dir / "labels", is_reply, load_pass)
    supplement = _read_passes(supplement_dir / "labels_v2", is_reply, load_supplement_pass)
    rows = [
        {"item_id": row.item_id, "cid": row.cid, "half": row.half,
         "is_reply": row.level == "reply", "language_frame": row.language_frame}
        for row in frame.itertuples(index=False)
    ]
    return _coded_items(rows, v1, supplement)


def _read_passes(directory: Path, is_reply: dict, loader: Callable) -> tuple[dict, dict, dict]:
    """Records of passes A, B (required, complete) and C (optional); any invalid record stops."""
    records = []
    for name in ("pass_a", "pass_b", "pass_c"):
        path, required = directory / name, name != "pass_c"
        if not path.is_dir():
            if required:
                raise SystemExit(f"{path} not found: passes A and B are required")
            records.append({})
            continue
        labels = loader(path, is_reply, complete=required)
        if labels.violations:
            raise SystemExit(f"{path}: {len(labels.violations)} label problem(s), e.g. "
                             f"{labels.violations[:3]}")
        records.append(labels.records)
    return tuple(records)


def _coded_items(rows: list[dict], v1: tuple, supplement: tuple) -> list[_Item]:
    item_ids = [row["item_id"] for row in rows]
    v1_codes, _ = consensus(item_ids, *v1)
    v1_candidates = consensus_candidates(item_ids, *v1)
    supplement_codes, _ = supplement_consensus(item_ids, *supplement)
    supplement_given = supplement_candidates(item_ids, *supplement)
    items = []
    for row in rows:
        item_id = row["item_id"]
        codes = {**v1_codes[item_id], **supplement_codes[item_id]}
        candidates = {**v1_candidates[item_id], **supplement_given[item_id]}
        yardstick_item = {**codes, "is_reply": row["is_reply"], "candidates": candidates}
        language, language_given = _language_consensus(item_id, v1)
        items.append(_Item(
            **row,
            language=language,
            language_given=language_given,
            codes=codes,
            candidates=candidates,
            yardsticks={c: test(yardstick_item) for c, test in yardstick.YARDSTICKS.items()},
        ))
    return items


def _language_consensus(item_id: str, passes: tuple) -> tuple[object, tuple]:
    """The v1 `language` code by the consensus rule, and the passes' codes when unresolved."""
    a, b, c = (p[item_id]["language"] if item_id in p else None for p in passes)
    if a is not None and a == b:
        return a, ()
    if c is not None and c in (a, b):
        return c, ()
    return UNRESOLVED, tuple(dict.fromkeys(code for code in (a, b, c) if code is not None))


# --- Scoring -----------------------------------------------------------------------


def evaluate(
    main_items: list[_Item], supplement_items: list[_Item], detections: dict[str, _Detection],
    design: dict, half: str, gates: dict[str, dict], seed: int, draws: int,
) -> dict:
    """The report for one half: per concept on the main sample, and the supplement section."""
    scored = [item for item in main_items if item.half == half]
    half_design = _half_design(scored, design)
    duplicates = _duplicates_of_development(main_items, detections) if half == HELD_OUT else set()
    concepts = {}
    for concept, gate in gates.items():
        entry = {"yardstick": yardstick.DEFINITIONS[concept], "yardstick_gate": gate}
        if gate["scored"]:
            rows = [_estimator_row(item, detections, concept, duplicates) for item in scored]
            groups = _score_groups(rows, half_design, f"detectors.{half}.{concept}", half,
                                   seed, draws)
            entry["groups"] = groups
            entry["tier"] = _tier(groups["all"], groups["english"], groups["spanish"])
        concepts[concept] = entry
    return {
        "meta": {
            "half": half,
            "main_sample_items_scored": len(scored),
            "weighting": _WEIGHTING[half],
            "design": half_design["strata"],
            "seed": seed,
            "posterior_draws": draws,
            "yardstick_validation": _validation_summary(gates),
            "interpretations": list(INTERPRETATIONS),
        },
        "concepts": concepts,
        "supplement": _score_supplement(
            supplement_items, detections, [c for c, gate in gates.items() if gate["scored"]], half
        ),
    }


_WEIGHTING = {
    DEVELOPMENT: "development items (all of stratum R, census, plus the development half of "
                 "each other stratum), weighted with half_weight to the whole corpus",
    HELD_OUT: "held-out half, weighted with half_weight to the comments outside stratum R",
}


def _half_design(items: list[_Item], design: dict) -> dict:
    """The strata of one half: N_h from strata.json, n_h the half's count; half_weight checked."""
    counts = Counter(item.stratum for item in items)
    strata = []
    for info in design["strata"]:
        n_h = counts.get(info["stratum"], 0)
        if not n_h:
            continue
        if info["census"] and n_h != info["N_h"]:
            raise SystemExit(f"census stratum {info['stratum']} is split across halves")
        strata.append({"stratum": info["stratum"], "N_h": info["N_h"], "n_h": n_h,
                       "census": info["census"]})
    weights = {s["stratum"]: s["N_h"] / s["n_h"] for s in strata}
    for item in items:
        if abs(item.half_weight - weights[item.stratum]) > 1e-9 * weights[item.stratum]:
            raise SystemExit(f"{item.item_id}: half_weight {item.half_weight} is not "
                             f"N_h / n_h = {weights[item.stratum]} for its half")
    return {"strata": strata}


def _duplicates_of_development(items: list[_Item], detections: dict[str, _Detection]) -> set:
    """Held-out cids whose normalised text also occurs among development items."""
    development = {detections[i.cid].folded for i in items if i.half == DEVELOPMENT}
    return {i.cid for i in items if i.half == HELD_OUT and detections[i.cid].folded in development}


def _estimator_row(item: _Item, detections: dict, concept: str, duplicates: set) -> dict:
    """What the estimator needs of one item for one concept (no unresolved fields left)."""
    return {
        "stratum": item.stratum,
        "is_reply": item.is_reply,
        "language": None if item.language is UNRESOLVED else item.language,  # in no language row
        "wordless": item.wordless,
        "duplicate": item.cid in duplicates,
        "hit": detections[item.cid].hits[concept],
        "truth": item.yardsticks[concept],
    }


def _everything(row: dict) -> bool:
    return True


# name -> (frame test on frame variables, further test on the item)
_GROUPS: dict[str, tuple[Callable, Callable]] = {
    "all": (_everything, _everything),
    "top_level": (lambda row: not row["is_reply"], _everything),
    "replies": (lambda row: row["is_reply"], _everything),
    "english": (_everything, lambda row: row["language"] == "en"),
    "spanish": (_everything, lambda row: row["language"] == "es"),
    "excluding_wordless": (_everything, lambda row: not row["wordless"]),
    "excluding_duplicates_of_development": (_everything, lambda row: not row["duplicate"]),
}


def _score_groups(
    rows: list[dict], design: dict, key: str, half: str, seed: int, draws: int
) -> dict:
    estimator = estimates._Estimator(rows, design, seed, draws)
    groups = {}
    for name, (frame, keep) in _GROUPS.items():
        if name == "excluding_duplicates_of_development" and half == DEVELOPMENT:
            groups[name] = "not applicable: development items are not compared with themselves"
            continue
        groups[name] = _score_group(estimator, rows, frame, keep, f"{key}.{name}")
    return groups


def _score_group(estimator, rows: list[dict], frame: Callable, keep: Callable, key: str) -> dict:
    members = [row for row in rows if frame(row) and keep(row)]
    resolved = [row for row in members if row["truth"] is not None]
    counts = {
        "true_positives": sum(row["hit"] and row["truth"] for row in resolved),
        "false_positives": sum(row["hit"] and not row["truth"] for row in resolved),
        "false_negatives": sum(not row["hit"] and row["truth"] for row in resolved),
        "true_negatives": sum(not row["hit"] and not row["truth"] for row in resolved),
        "unresolved_yardstick_left_out": len(members) - len(resolved),
    }
    positives = counts["true_positives"] + counts["false_negatives"]

    def share(metric: str, domain: Callable, indicator: Callable) -> dict:
        def in_domain(row: dict) -> bool:
            return keep(row) and row["truth"] is not None and domain(row)

        entry = estimator.share(f"{key}.{metric}", metric, frame, in_domain, indicator)
        return _weighted_ratio(entry)

    jaccard = share("jaccard", lambda r: r["hit"] or r["truth"], lambda r: r["hit"] and r["truth"])
    return {
        "counts": counts,
        "yardstick_positives": positives,
        "positives_label": _positives_label(positives),
        "precision": share("precision", lambda r: r["hit"], lambda r: r["truth"]),
        "recall": share("recall", lambda r: r["truth"], lambda r: r["hit"]),
        "f1": _f1_from_jaccard(jaccard),
    }


def _weighted_ratio(entry: dict) -> dict:
    """Estimate and interval from an estimates.py share (no unresolved items: one scenario)."""
    scenario = entry["unresolved_as_false"]
    if scenario["denominator"] == 0:
        return {"estimate": None, "lower": None, "upper": None, "numerator": 0, "denominator": 0}
    return {
        "estimate": scenario["ht_estimate"],
        "lower": entry["interval"]["lower"],
        "upper": entry["interval"]["upper"],
        "numerator": scenario["numerator"],
        "denominator": scenario["denominator"],
    }


def _f1_from_jaccard(jaccard: dict) -> dict:
    def f1(j: float | None) -> float | None:
        return None if j is None else estimates._num(2 * j / (1 + j))

    return {
        "estimate": f1(jaccard["estimate"]),
        "lower": f1(jaccard["lower"]),
        "upper": f1(jaccard["upper"]),
        "from_jaccard": jaccard,
    }


def _positives_label(positives: int) -> str:
    if positives >= 30:
        return "estimated"
    return "indicative" if positives >= 10 else "not estimable"


# --- Reporting tier ----------------------------------------------------------------


def _tier(overall: dict, english: dict, spanish: dict) -> dict:
    """Tier A / B / C of docs/detector_rules.md with the outcome of each condition."""
    precision, recall = overall["precision"], overall["recall"]
    positives = overall["yardstick_positives"]
    conditions = {
        "precision_at_least_0.80": _at_least(precision["estimate"], 0.80),
        "precision_lower_bound_at_least_0.70": _at_least(precision["lower"], 0.70),
        "recall_at_least_0.60": _at_least(recall["estimate"], 0.60),
        "recall_lower_bound_at_least_0.45": _at_least(recall["lower"], 0.45),
        "at_least_30_positives": _at_least(positives, 30),
        "english_spanish_precision_within_0.10": _within(
            english["precision"]["estimate"], spanish["precision"]["estimate"], 0.10),
        "english_spanish_recall_within_0.10": _within(
            english["recall"]["estimate"], spanish["recall"]["estimate"], 0.10),
    }
    precision_holds = all(conditions[name]["met"] for name in (
        "precision_at_least_0.80", "precision_lower_bound_at_least_0.70"))
    recall_fails = not all(conditions[name]["met"] for name in (
        "recall_at_least_0.60", "recall_lower_bound_at_least_0.45"))
    recall_not_estimable = positives < 10
    if all(condition["met"] for condition in conditions.values()):
        tier = "A"
    elif precision_holds:
        tier = "B"
    else:
        tier = "C"
    return {
        "tier": tier,
        "conditions": conditions,
        "precision_condition_holds": precision_holds,
        "recall_fails": recall_fails,
        "recall_not_estimable": recall_not_estimable,
    }


def _at_least(value, threshold) -> dict:
    met = value is not None and value >= threshold
    return {"value": value, "threshold": threshold, "met": met}


def _within(english: float | None, spanish: float | None, limit: float) -> dict:
    if english is None or spanish is None:
        return {"english": english, "spanish": spanish, "difference": None, "limit": limit,
                "met": False, "why": "not computable: a language has no scored items"}
    difference = round(abs(english - spanish), 6)
    return {"english": english, "spanish": spanish, "difference": difference, "limit": limit,
            "met": difference <= limit}


# --- Portuguese and Korean ---------------------------------------------------------


def _score_supplement(
    items: list[_Item], detections: dict[str, _Detection], concepts: list[str], half: str
) -> dict:
    frames = {}
    for code in SUPPLEMENT_FRAMES:
        in_frame = [item for item in items if item.half == half and item.language_frame == code]
        kept = [item for item in in_frame if item.language == code]
        unresolved = sum(item.language is UNRESOLVED for item in in_frame)
        frames[code] = {
            "items_in_frame": len(in_frame),
            "items_scored": len(kept),
            "dropped_language_mismatch": len(in_frame) - len(kept),
            "of_which_language_unresolved": unresolved,
            "concepts": {
                concept: _binomial_scores(
                    [(detections[item.cid].hits[concept], item.yardsticks[concept])
                     for item in kept]
                )
                for concept in concepts
            },
        }
    return {
        "method": f"Unweighted: the {half} half of the supplement sample, each item counted "
                  "once; Clopper-Pearson 95% intervals. Only items whose consensus language "
                  "matches the frame are scored.",
        "frames": frames,
    }


def _binomial_scores(pairs: list[tuple[bool, bool | None]]) -> dict:
    resolved = [(hit, truth) for hit, truth in pairs if truth is not None]
    tp = sum(hit and truth for hit, truth in resolved)
    fp = sum(hit and not truth for hit, truth in resolved)
    fn = sum(truth and not hit for hit, truth in resolved)
    jaccard = _exact_ratio(tp, tp + fp + fn)
    return {
        "counts": {
            "true_positives": tp, "false_positives": fp, "false_negatives": fn,
            "true_negatives": len(resolved) - tp - fp - fn,
            "unresolved_yardstick_left_out": len(pairs) - len(resolved),
        },
        "yardstick_positives": tp + fn,
        "positives_label": _positives_label(tp + fn),
        "precision": _exact_ratio(tp, tp + fp),
        "recall": _exact_ratio(tp, tp + fn),
        "f1": _f1_from_jaccard(jaccard),
    }


def _exact_ratio(successes: int, trials: int) -> dict:
    lower, upper = estimates._clopper_pearson(successes, trials)
    return {
        "estimate": estimates._num(successes / trials) if trials else None,
        "lower": estimates._num(lower),
        "upper": estimates._num(upper),
        "numerator": successes,
        "denominator": trials,
    }


# --- Yardstick gate ----------------------------------------------------------------

# Worst first; with several fields the worst decides.
_GATE_ORDER = (
    "agreement too low", "agreement undefined", "not on the blind sheet", "too rare", "caveat",
    "plain",
)
_GATE_LABELS = {
    "agreement too low": "not scored: the author's agreement with the yardstick is below "
                         "kappa 0.4",
    "agreement undefined": "yardstick not human-validated (kappa cannot be computed)",
    "not on the blind sheet": "yardstick not human-validated (MODE2 is not on the blind sheet)",
    "too rare": "yardstick not human-validated",
    "caveat": "caveat: the author's agreement with the yardstick is between kappa 0.4 and 0.6",
    "plain": "yardstick human-validated (kappa at least 0.6)",
}


def _yardstick_gates(paths: _Paths, detectors: dict) -> dict[str, dict]:
    """Per scored concept, the gate of docs/detector_rules.md ('Yardstick')."""
    if not paths.blind_labels.exists():
        pending = {"outcome": "pending", "label": NOT_YET_VALIDATED, "scored": True}
        return {concept: dict(pending) for concept in detectors}
    results = json.loads(paths.results.read_text(encoding="utf-8"))
    v1 = results["agreement"]["human_vs_consensus"]
    supplement = results.get("supplement", {}).get("agreement", {}).get(
        "human_vs_consensus", {"available": False})
    sheet_rows = len(pd.read_csv(paths.blind_labels, dtype=str, keep_default_na=False))
    if (not v1["available"] or not supplement["available"]
            or results["meta"]["human_rows_read"] != sheet_rows):
        raise SystemExit(f"{paths.blind_labels} exists but {paths.results} does not reflect it: "
                         "rerun estimates.py")
    return {
        concept: _gate(concept, v1["probability"], supplement["probability"])
        for concept in detectors
    }


def _gate(concept: str, v1_agreement: dict, supplement_agreement: dict) -> dict:
    fields = {}
    for field in YARDSTICK_FIELDS[concept]:
        dimension = _blind_sheet_dimension(field)
        if dimension is None:
            fields[field] = {"dimension": None, "outcome": "not on the blind sheet"}
            continue
        source = supplement_agreement if field in SUPPLEMENT_FIELDS else v1_agreement
        agreement = source[dimension]
        kappa = agreement["cohen_kappa"]["estimate"]
        positives = agreement.get("human_positives")
        fields[field] = {
            "dimension": dimension,
            "kappa": kappa,
            "kappa_interval": {"lower": agreement["cohen_kappa"].get("lower"),
                               "upper": agreement["cohen_kappa"].get("upper")},
            "items_compared": agreement.get("n_items"),
            "human_positives": positives,
            "outcome": estimates._gate_outcome(kappa, positives),
        }
    outcome = min((entry["outcome"] for entry in fields.values()), key=_GATE_ORDER.index)
    return {
        "outcome": outcome,
        "label": _GATE_LABELS[outcome],
        "scored": outcome != "agreement too low",
        "decided_by": "the worst of its fields" if len(fields) > 1 else "its one field",
        "fields": fields,
    }


def _blind_sheet_dimension(field: str) -> str | None:
    """The agreement dimension in reports/results.json of a yardstick field; None for MODE2."""
    if field == "mode2":
        return None
    return f"element_{field[3:]}" if field.startswith("el_") else field


def _validation_summary(gates: dict[str, dict]) -> str:
    if all(gate["outcome"] == "pending" for gate in gates.values()):
        return (f"annotation/human/blind_labels.csv does not exist: every score is marked "
                f"'{NOT_YET_VALIDATED}'")
    return "yardstick gate applied from the human-vs-consensus agreement in reports/results.json"


# --- The yardstick gate on the sealed scores, after the fact ---------------------------

GATE_STATUS = {
    "plain": "passed",
    "caveat": "passed with caveat",
    "agreement too low": "failed",
    "agreement undefined": "not computable",
    "not on the blind sheet": "not computable",
    "too rare": "not computable",
}
_TIER_ALLOWS = {
    "A": "corpus-wide prevalence and comparisons by song and by language may be reported",
    "B": "only counts of verified hits may be reported, as lower bounds",
    "C": "nothing beyond its held-out scores may be reported",
    None: "not scored on held-out: nothing may be reported",
}
GATE_APPLICATION_INTERPRETATIONS = (
    "Applied after the fact: held-out scoring ran once, at the tag detectors-v1, before the blind "
    "sheet existed, so reports/detector_eval.json marks every yardstick 'yardstick not yet "
    "human-validated'. This file applies the same gate (the functions held-out scoring uses) to "
    "the stored scores. reports/detector_eval.json is checked against the sha256 in "
    "reports/detector_eval_record.json and read; it is never re-scored or rewritten.",
    "Freshness: reports/results.json is used only if it reflects annotation/human/blind_labels.csv "
    "as it is now: the number of rows read matches, and for every dimension the gate reads the "
    "confusion matrix of the author against consensus on the probability items, recomputed from "
    "the sheet and the rater passes, equals the recorded one (unweighted kappa is a function of "
    "that matrix).",
    "Gate status: 'passed' (every field kappa at least 0.6); 'passed with caveat' (the worst field "
    "between 0.4 and 0.6); 'failed' (a field below 0.4: docs/detector_rules.md says the concept is "
    "then not scored, so its sealed tier no longer counts and nothing may be reported); 'not "
    "computable' (a field too rare, not on the blind sheet, or with a kappa that cannot be "
    "computed: as held-out scoring's gate does, the scores stand with the label 'yardstick not "
    "human-validated' and the tier is unchanged).",
    "Reportable: the effective tier is A, that is the sealed tier is A and the gate did not fail. "
    "A 'not computable' gate does not block reporting (docs/detector_rules.md: such scores 'are "
    "reported and labelled'), but its label goes with every figure.",
    "Yardsticks that read MODE2 (concepts 3, 4, 5, 6 and 8) cannot pass: MODE2 is not on the "
    "blind sheet, so their best outcome is 'not computable'. Their fields that are on the sheet "
    "(MODE, social_kind, form_talk) can still fail the gate.",
)


def _apply_yardstick_gate(paths: _Paths) -> None:
    """Gate the sealed held-out scores with the author's agreement now in reports/results.json."""
    sealed, record = _verified_sealed_scores(paths)
    if not paths.blind_labels.exists():
        print(f"{paths.blind_labels} does not exist: the yardstick gate stays pending; "
              "nothing was written.")
        return
    gates = _yardstick_gates(paths, sealed["concepts"])
    results = json.loads(paths.results.read_text(encoding="utf-8"))
    _check_agreement_reflects_sheet(paths, results, sealed["concepts"])

    inputs = {
        str(path.relative_to(paths.root)): _sha256(path)
        for path in (paths.held_out_output, paths.results, paths.blind_labels)
    }
    report = gate_report(sealed, gates, record, inputs)
    _write_json(paths.yardstick_gate_output, report)
    summary = report["meta"]["summary"]
    counts = ", ".join(f"{status} {len(concepts)}"
                       for status, concepts in summary["by_gate_status"].items())
    print(f"wrote {paths.yardstick_gate_output}\n"
          f"yardstick gate: {counts}; reportable: {', '.join(summary['reportable']) or 'none'}")


def _verified_sealed_scores(paths: _Paths) -> tuple[dict, dict]:
    """The sealed held-out report and its record, once the report's sha256 matches the record."""
    for path in (paths.held_out_output, paths.held_out_record):
        if not path.exists():
            raise SystemExit(f"Yardstick gate refused: {path} not found. The gate is applied to "
                             "the sealed held-out scores.")
    record = json.loads(paths.held_out_record.read_text(encoding="utf-8"))
    digest = _sha256(paths.held_out_output)
    if digest != record["output_sha256"]:
        raise SystemExit(
            f"Yardstick gate refused: {paths.held_out_output} has sha256 {digest}, but "
            f"{paths.held_out_record} records {record['output_sha256']}. The sealed scores have "
            "changed since held-out scoring; restore them with "
            "`git checkout -- reports/detector_eval.json`."
        )
    return json.loads(paths.held_out_output.read_text(encoding="utf-8")), record


def _check_agreement_reflects_sheet(paths: _Paths, results: dict, concepts) -> None:
    """Stop unless the agreement the gate reads is what the blind sheet gives as it is now.

    For every dimension the gate reads, the author-against-consensus confusion matrix on
    the probability items is recomputed from blind_labels.csv and the rater passes and
    compared with reports/results.json. Kappa is a function of that matrix.
    """
    frame = load_frame(paths.annotation)
    is_reply = dict(zip(frame.item_id, frame.is_reply))
    item_ids = list(frame.item_id)
    v1_consensus, _ = consensus(item_ids, *_read_passes(paths.annotation / "labels", is_reply,
                                                       load_pass))
    supplement_codes, _ = supplement_consensus(
        item_ids, *_read_passes(paths.annotation / "labels_v2", is_reply, load_supplement_pass))
    gated = {_blind_sheet_dimension(field) for concept in concepts
             for field in YARDSTICK_FIELDS[concept]} - {None}
    human_dir = paths.annotation / "human"
    sources = (
        (estimates._load_human(human_dir, frame), v1_consensus, estimates.DIMENSIONS,
         results["agreement"]["human_vs_consensus"]),
        (estimates._load_human_supplement(human_dir, frame), supplement_codes,
         estimates.SUPPLEMENT_DIMENSIONS, results["supplement"]["agreement"]["human_vs_consensus"]),
    )
    stale = [
        dimension
        for human, codes, dimensions, recorded in sources
        for dimension in sorted(gated & set(dimensions))
        if _probability_confusion(human, codes, dimensions[dimension])
        != recorded["probability"][dimension]["confusion_matrix"]
    ]
    if stale:
        raise SystemExit(
            f"Yardstick gate refused: {paths.results} does not reflect {paths.blind_labels} as it "
            f"is now (the agreement on {', '.join(stale)} differs). Rerun "
            "`python estimates.py`, then this command."
        )


def _probability_confusion(human, codes: dict, dimension) -> dict:
    """The author (rows) against consensus (columns) on the probability items, as estimates.py
    records it: items where either value is not applicable or unresolved are left out."""
    names = [estimates._category_name(category) for category in dimension.categories]
    matrix = {row: {column: 0 for column in names} for row in names}
    key = human.key
    for item_id in key[key.group == "probability"].item_id:
        if item_id not in human.labels:
            continue
        pair = (dimension.value(human.labels[item_id]), dimension.value(codes[item_id]))
        if None in pair or UNRESOLVED in pair:
            continue
        author, model = (estimates._category_name(value) for value in pair)
        matrix[author][model] += 1
    return matrix


def gate_report(sealed: dict, gates: dict[str, dict], record: dict, inputs_sha256: dict) -> dict:
    """The contents of reports/detector_yardstick_gate.json, from the sealed report and gates."""
    concepts = {
        concept: _gated_concept(entry, gates[concept])
        for concept, entry in sealed["concepts"].items()
    }
    return {
        "meta": {
            "reading": "The yardstick gate of docs/detector_rules.md ('Yardstick') applied to the "
                       "sealed held-out scores of reports/detector_eval.json, which are not "
                       "recomputed or changed. Per concept: the gate and the agreement behind "
                       "it, the sealed tier, and what may be reported once the gate is applied.",
            "sealed_record": record,
            "inputs_sha256": inputs_sha256,
            "agreement_source": "reports/results.json: agreement.human_vs_consensus.probability "
                                "(v1 codes) and supplement.agreement.human_vs_consensus."
                                "probability (supplement codes), the author against the model "
                                "consensus on the blind sheet's probability items",
            "interpretations": [YARDSTICK_GATE_INTERPRETATION, *GATE_APPLICATION_INTERPRETATIONS],
            "summary": _gate_summary(concepts),
        },
        "concepts": concepts,
    }


def _gated_concept(sealed_entry: dict, gate: dict) -> dict:
    tier = sealed_entry.get("tier", {}).get("tier")
    effective_tier = tier if gate["scored"] else None
    return {
        "yardstick": sealed_entry["yardstick"],
        "gate_status": GATE_STATUS[gate["outcome"]],
        "yardstick_gate": gate,
        "sealed_tier": tier,
        "sealed_yardstick_gate": sealed_entry["yardstick_gate"]["label"],
        "effective_tier": effective_tier,
        "reportable": effective_tier == "A",
        "reporting_status": _reporting_status(tier, gate),
    }


def _reporting_status(tier: str | None, gate: dict) -> str:
    if not gate["scored"]:
        return (f"Not scored: {gate['label']}. Its sealed held-out scores (Tier {tier}) no longer "
                "count and nothing may be reported from this detector.")
    return f"Tier {tier}: {_TIER_ALLOWS[tier]}. Its scores carry the label '{gate['label']}'."


def _gate_summary(concepts: dict[str, dict]) -> dict:
    return {
        "by_gate_status": {
            status: [concept for concept, entry in concepts.items()
                     if entry["gate_status"] == status]
            for status in dict.fromkeys(GATE_STATUS.values())
        },
        "reportable": [concept for concept, entry in concepts.items() if entry["reportable"]],
        "not_computable_by_the_rule": {
            concept: entry["yardstick_gate"]["label"] for concept, entry in concepts.items()
            if entry["gate_status"] == "not computable"
        },
    }


# --- Outputs -----------------------------------------------------------------------


def _write_error_lists(
    directory: Path, concepts: list[str], main_items: list[_Item], supplement_items: list[_Item],
    detections: dict[str, _Detection], records: list[dict],
) -> None:
    """Per concept, the development false positives and false negatives. Development only.

    The main sample's development items and the supplement's development items
    that are scored (consensus language matching the frame).
    """
    by_cid = {record["cid"]: record for record in records}
    development = [("main", item) for item in main_items if item.half == DEVELOPMENT] + [
        (f"supplement_{item.language_frame}", item)
        for item in supplement_items
        if item.half == DEVELOPMENT and item.language == item.language_frame
    ]
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir(parents=True)
    for concept in concepts:
        rows = []
        for sample, item in development:
            hit, truth = detections[item.cid].hits[concept], item.yardsticks[concept]
            if truth is None or hit == truth:
                continue
            rows.append({
                "error": "false_positive" if hit else "false_negative",
                "sample": sample,
                **_described(item, by_cid),
                "yardstick_codes": {
                    field: _shown(item.codes[field], item.candidates.get(field))
                    for field in YARDSTICK_FIELDS[concept]
                },
            })
        with (directory / f"{concept}.jsonl").open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _described(item: _Item, by_cid: dict) -> dict:
    """The comment as the corpus holds it: ids, song, text and the thread's top-level text."""
    record = by_cid[item.cid]
    parent = parent_cid(item.cid) if record["reply"] else None
    return {
        "item_id": item.item_id,
        "cid": item.cid,
        "song_title": record["song_title"],
        "artists": record["artists"],
        "text": record["text"],
        "is_reply": bool(record["reply"]),
        "parent_text": by_cid[parent]["text"] if parent in by_cid else None,
        "language": _shown(item.language, item.language_given),
    }


def _shown(value, given) -> object:
    """A consensus value for people to read; an unresolved one shows what the raters gave."""
    if value is UNRESOLVED:
        return {"unresolved_between": list(given) if given else "a pass did not code the item"}
    return value


def development_workspace_items(
    records: list[dict], root: Path = ROOT
) -> tuple[list[dict], list[dict]]:
    """Development items of the main sample and of the supplement, for detector_workspace/.

    ``records`` is the corpus. Each row has the comment, its consensus v1 and
    supplement codes and, per concept, its yardstick value (true, false or
    "unresolved"). Nothing about held-out items is returned.
    """
    paths = _Paths(root)
    by_cid = {record["cid"]: record for record in records}

    def row(item: _Item) -> dict:
        return {
            **_described(item, by_cid),
            "codes": {name: _shown(value, item.candidates.get(name))
                      for name, value in item.codes.items()},
            "yardsticks": {concept: "unresolved" if value is None else value
                           for concept, value in item.yardsticks.items()},
        }

    main_rows = [row(item) for item in _load_main_sample(paths.annotation)
                 if item.half == DEVELOPMENT]
    supplement_rows = [
        {"language_frame": item.language_frame, **row(item)}
        for item in _load_supplement_sample(paths.annotation / "supplement")
        if item.half == DEVELOPMENT
    ]
    return main_rows, supplement_rows


def _provenance(paths: _Paths, detectors: dict, unscorable: dict) -> dict:
    return {
        "detectors": {concept: key for concept, (key, _) in detectors.items()},
        "written_detectors_without_yardstick": unscorable,
        "dataset_sha256": hashlib.sha256(paths.dataset.read_bytes()).hexdigest(),
        "detector_files_sha256": {
            str(path.relative_to(DETECTORS_DIR)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(DETECTORS_DIR.rglob("*"))
            if path.is_file() and "__pycache__" not in path.parts
        },
    }


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(content, indent=2, ensure_ascii=False, default=estimates._json_default)
    path.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
