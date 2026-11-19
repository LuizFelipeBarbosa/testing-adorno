"""Compute the estimates fixed in docs/decision_rules.md from the annotation labels.

``python estimates.py`` reads the sample frame, the design (strata.json) and
whatever label files exist under ``annotation/labels`` and ``annotation/human``,
and writes ``reports/results.json``. Passes A and B are required; pass C, the
human blind labels and the MUSIC audit are optional and their absence is
recorded in ``meta.inputs_present``.

Supplement. When ``annotation/labels_v2`` exists (the five codes of
docs/codebook_v2_supplement.md), a top-level ``supplement`` key is added and no
other key changes: consensus resolution, weighted distributions, agreement
(A vs B, and the human's supplement columns against consensus) and the weighted
prevalence of each concept's yardstick (yardstick.py). Absent batches are
listed; ``--skip-supplement`` ignores the supplement labels entirely.

Prevalence. For a domain D and indicator Y, each stratum h contributes the
cells {in D and Y, in D and not Y, outside D}. A sampled stratum gets a
Dirichlet posterior with Jeffreys prior (0.5 per cell) over its observed
counts, scaled by N_h; stratum R is a census and contributes its counts
exactly. Summing over strata and taking Y/D per draw gives the posterior of
the share: the 2.5 and 97.5 percentiles are the interval and the mean of draws
is reported next to the plain weighted (Horvitz-Thompson ratio) estimate.
Every share is computed twice, with unresolved items set to whatever makes the
share smallest and largest; the published interval is the envelope of the two.

Agreement. Raw agreement, Cohen's kappa and Gwet's AC1 (with percentile
bootstrap intervals over items) for pass A vs pass B, and for the human against
the consensus on the probability part of the blind set (unweighted and
design-weighted) and on the whole blind set.
"""

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
from scipy.stats import beta

import yardstick
from annotation_data import (
    ANNOTATION_DIR,
    CRITICAL_STANCES,
    ELEMENT_CODES,
    FAMILY_NAMES,
    FLAT_FIELDS,
    FORM_CODES,
    MODE_CODES,
    MODE_FAMILIES,
    MUSIC_LEVELS,
    OBJECT_CODES,
    REGEX_STRATUM,
    RELATION_CODES,
    ROOT,
    STANCE_CODES,
    SUPPLEMENT_FIELDS,
    SUPPLEMENT_VALUES,
    UNRESOLVED,
    YES_NO,
    PassLabels,
    allowed_values,
    consensus,
    consensus_candidates,
    disagreement_items,
    flatten,
    label_errors,
    load_frame,
    load_pass,
    load_strata,
    load_supplement_pass,
    supplement_candidates,
    supplement_codes,
    supplement_consensus,
    supplement_disagreement_items,
    supplement_label_errors,
)

DEFAULT_SEED = 20261118
MIN_DRAWS = 20_000
DEFAULT_BOOTSTRAP = 2_000
JEFFREYS = 0.5
RARE_POSITIVES = 10
HIGH_MUSIC = ("2", "3")
# The six regex labels of analysis.LABELS (not imported: analysis pulls in the NLP pipeline).
CRITIQUE_LABELS = (
    "STANDARDIZATION",
    "PSEUDO_INDIVIDUALIZATION",
    "COMMODIFICATION_MARKET_LOGIC",
    "REGRESSIVE_LISTENING",
    "AFFECTIVE_PREPACKAGING",
)
REGEX_LABELS = CRITIQUE_LABELS + ("FORMAL_RESISTANCE",)
HUMAN_LABEL_COLUMNS = (
    "object", "mode", "music", "elements", "stance", "form", "attacks_person",
    "parent_stance", "relation",
)

CONSISTENT = "consistent"
IN_TENSION = "in tension"
NOT_INFORMATIVE = "not informative"
DESCRIPTIVE = "descriptive"
NOT_TESTABLE = "not testable"
NOT_COMPUTABLE = "not computable"
NOT_YET_VERIFIED = "not yet verified"
NOT_REPORTABLE = "not reportable: agreement too low"

# How docs/decision_rules.md and docs/decision_rules_addendum.md are read where
# they leave a choice. Written into results.json so every number carries them.
INTERPRETATIONS = (
    "Unresolved labels that define the domain (not only the indicator): each item takes, among "
    "the states achievable by any allowed value of its unresolved fields (outside the domain / in "
    "it and indicator false / in it and indicator true), the one that makes the share smallest "
    "(unresolved_as_false) or largest (unresolved_as_true). With a resolved domain this is exactly "
    "'unresolved counted as indicator-false / indicator-true'.",
    "A stratum whose population cannot contain the domain by frame variables (level, band) gets "
    "no posterior mass; otherwise the Jeffreys prior would invent domain members there (e.g. "
    "top-level comments in reply strata). Likewise, when the indicator is itself a frame variable "
    "(regex recall: 'matched by a rule'), the cell it rules out in a sampled stratum gets no mass "
    "and the Jeffreys prior is put on the remaining two cells.",
    "Consensus is per field: an item where A and B give different values implying the same "
    "indicator (e.g. MUSIC 2 vs 3 for MUSIC >= 2) is unresolved for that indicator unless pass C "
    "agrees with one of them.",
    "TLNT = level 'top' and not trivial (script_group 'none' is sampling.py's trivial test); the "
    "top-level rows of stratum R are included.",
    "Agreement gate (addendum): unweighted Cohen's kappa (quadratic-weighted for MUSIC in rule 5a) "
    "on the 110 probability items. With several governing dimensions the worst outcome decides, "
    "in the order: agreement too low, agreement undefined, too rare, caveat, plain.",
    "'Too rare' (fewer than 10 human positives) is tested only for yes/no governing dimensions "
    "(MUSIC >= 2, attacks_person, each element); stance, relation, mode family and MUSIC levels "
    "have no single positive category. A kappa that cannot be computed and is not 'too rare' "
    "leaves the verdict unchanged, labelled 'agreement undefined'.",
    "Rule 6's gate uses all seven elements ('each element as a binary'), VOICE and LYRICS "
    "included.",
    "Human-vs-consensus agreement leaves out items whose consensus is unresolved on that "
    "dimension (count reported). In rule 1's human check, 'the model did not' code MUSIC >= 2 "
    "includes unresolved consensus, counted separately.",
    "Rule 1b: the MUSIC audit cannot verify FORM or MODE, so only blind-set human codes count. "
    "Rule 4c before human labels exist: zero verified items, verdict provisional.",
    "Rules 4a and 6: the sample-size guard counts sampled items certainly in the domain.",
    "Rule 3 is described for TLNT and for non-trivial replies.",
)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    inputs = _load_inputs(args)
    labels, sources = consensus(
        inputs.frame.item_id,
        inputs.passes["pass_a"].records,
        inputs.passes["pass_b"].records,
        inputs.passes["pass_c"].records if inputs.passes["pass_c"] else {},
    )
    audit = _load_music_audit(args.annotation_dir / "human", labels)
    validation = _validation(inputs, audit, args.allow_invalid)
    supplement = None if args.skip_supplement else _supplement_section(args, inputs, labels)

    estimator = _Estimator(_item_table(inputs.frame, labels), inputs.design, args.seed, args.draws)
    agreement = _agreement(inputs, labels, args.seed, args.bootstrap)
    results = {
        "meta": _meta(args, inputs, audit),
        "validation": validation,
        "consensus": _consensus_summary(inputs, sources),
        "rules": _rules(estimator, inputs, agreement, labels, audit),
        "descriptive": _descriptive(estimator),
        "agreement": agreement,
        "music_audit": _music_audit(estimator, audit),
        "regex_baseline": _regex_baseline(estimator),
    }
    if supplement is not None:
        results["supplement"] = supplement
    args.output.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(results, indent=2, ensure_ascii=False, default=_json_default)
    args.output.write_text(text + "\n", encoding="utf-8")
    print(f"wrote {args.output}")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--annotation-dir", type=Path, default=ANNOTATION_DIR)
    parser.add_argument("--output", type=Path, default=ROOT / "reports/results.json")
    parser.add_argument(
        "--standardization", type=Path, default=ROOT / "reports/generated/standardization.json",
        help="output of standardization.py, quoted for rule 5c if present",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--draws", type=int, default=MIN_DRAWS)
    parser.add_argument("--bootstrap", type=int, default=DEFAULT_BOOTSTRAP)
    parser.add_argument("--timestamp", help="recorded in meta; omit for byte-identical reruns")
    parser.add_argument(
        "--allow-invalid", action="store_true",
        help="drop invalid records (reported) instead of stopping",
    )
    parser.add_argument(
        "--skip-supplement", action="store_true",
        help="ignore annotation/labels_v2 and the human's supplement columns (v1 results only)",
    )
    args = parser.parse_args(argv)
    if args.draws < MIN_DRAWS:
        parser.error(f"--draws must be at least {MIN_DRAWS}")
    return args


# --- Inputs and validation -------------------------------------------------


@dataclass
class _Human:
    labels: dict[str, dict]  # item_id -> flat labels, valid rows only
    key: pd.DataFrame  # blind_key.csv
    violations: list[str]
    rows_read: int


@dataclass
class _Audit:
    confirmed: set[str]
    violations: list[str]
    rows_read: int


@dataclass
class _Inputs:
    frame: pd.DataFrame
    design: dict
    passes: dict[str, PassLabels | None]
    human: _Human | None
    standardization: dict | None
    standardization_sha256: str | None


def _load_inputs(args: argparse.Namespace) -> _Inputs:
    frame = load_frame(args.annotation_dir)
    is_reply = dict(zip(frame.item_id, frame.is_reply))
    passes = {}
    for name, required in (("pass_a", True), ("pass_b", True), ("pass_c", False)):
        directory = args.annotation_dir / "labels" / name
        if directory.is_dir():
            passes[name] = load_pass(directory, is_reply, complete=required)
        elif required:
            raise SystemExit(f"{directory} not found: passes A and B are required")
        else:
            passes[name] = None
    standardization = None
    if args.standardization.exists():
        standardization = json.loads(args.standardization.read_text(encoding="utf-8"))
    return _Inputs(
        frame=frame,
        design=load_strata(args.annotation_dir),
        passes=passes,
        human=_load_human(args.annotation_dir / "human", frame),
        standardization=standardization,
        standardization_sha256=_sha256(args.standardization) if standardization else None,
    )


def _load_human(human_dir: Path, frame: pd.DataFrame) -> _Human | None:
    """Parse the v1 columns of the human's filled-in blind sheet against blind_key.csv."""
    return _read_human_sheet(
        human_dir, frame, HUMAN_LABEL_COLUMNS, _human_record, label_errors, flatten
    )


def _load_human_supplement(human_dir: Path, frame: pd.DataFrame) -> _Human | None:
    """Parse the supplement columns of the same sheet, as strictly as the v1 columns."""
    return _read_human_sheet(
        human_dir, frame, SUPPLEMENT_FIELDS, _human_supplement_record, supplement_label_errors,
        supplement_codes,
    )


def _read_human_sheet(
    human_dir: Path, frame: pd.DataFrame, columns: tuple, to_record: Callable[[dict], dict],
    errors_of: Callable[[dict, bool], list[str]], codes_of: Callable[[dict], dict],
) -> _Human | None:
    """Rows coded in ``columns`` become records checked by ``errors_of``; every key item must be."""
    labels_path, key_path = human_dir / "blind_labels.csv", human_dir / "blind_key.csv"
    if not labels_path.exists():
        return None
    if not key_path.exists():
        raise SystemExit(f"{labels_path} exists but {key_path} does not")
    key = pd.read_csv(key_path, dtype=str, keep_default_na=False)
    key["selection_probability"] = key.selection_probability.astype(float)
    sheet = pd.read_csv(labels_path, dtype=str, keep_default_na=False)
    absent = [column for column in ("item_id", *columns) if column not in sheet]
    if absent:
        raise SystemExit(f"{labels_path} lacks columns {absent}")

    is_reply = dict(zip(frame.item_id, frame.is_reply))
    key_items = set(key.item_id)
    labels, violations, problem_items = {}, [], set()
    counts = Counter(sheet.item_id.str.strip())
    for line, row in enumerate(sheet.to_dict("records"), start=2):
        item_id = row["item_id"].strip()
        where = f"blind_labels.csv:{line}: item {item_id}"
        if item_id not in key_items:
            violations.append(f"{where} is not in blind_key.csv")
        elif counts[item_id] > 1:
            problem_items.add(item_id)
        elif any(row[column].strip() for column in columns):
            record = to_record(row)
            errors = errors_of(record, is_reply[item_id])
            if errors:
                problem_items.add(item_id)
                violations += [f"{where}: {error}" for error in errors]
            else:
                labels[item_id] = codes_of(record)
    violations += [f"blind_labels.csv: item {i} appears {counts[i]} times"
                   for i in sorted(i for i in problem_items if counts[i] > 1)]
    uncoded = sorted(key_items - set(labels) - problem_items)
    violations += [f"blind_labels.csv: item {item_id} not coded" for item_id in uncoded]
    return _Human(labels=labels, key=key, violations=violations, rows_read=len(sheet))


_BOOLEAN_WORDS = {"true": True, "false": False, "yes": True, "no": False, "1": True, "0": False}


def _human_record(row: dict) -> dict:
    """A codebook-format record from a sheet row (case and separators are forgiven)."""

    def code(column: str) -> str | None:
        text = row[column].strip().upper()
        return text or None

    attacks = row["attacks_person"].strip()
    return {
        "object": code("object"),
        "mode": code("mode"),
        "music": code("music"),
        "elements": [e for e in re.split(r"[;,\s]+", row["elements"].strip().upper()) if e],
        "stance": code("stance"),
        "form": code("form"),
        "attacks_person": _BOOLEAN_WORDS.get(attacks.lower(), attacks),
        "parent_stance": code("parent_stance"),
        "relation": code("relation"),
    }


def _human_supplement_record(row: dict) -> dict:
    """A supplement-format record from a sheet row, forgiving case as ``_human_record`` does."""
    record = {}
    for name, allowed in SUPPLEMENT_VALUES.items():
        text = row[name].strip()
        if allowed == YES_NO:
            record[name] = _BOOLEAN_WORDS.get(text.lower(), text)
        else:
            record[name] = text.upper() or None
    return record


def _load_music_audit(human_dir: Path, labels: dict[str, dict]) -> _Audit | None:
    """The author's yes/no check of every item whose consensus MUSIC is 2 or 3."""
    path = human_dir / "music_audit.csv"
    if not path.exists():
        return None
    sheet = pd.read_csv(path, dtype=str, keep_default_na=False)
    expected = {item for item, values in labels.items() if values["music"] in HIGH_MUSIC}
    counts = Counter(sheet.item_id.str.strip())
    confirmed, violations = set(), []
    for line, row in enumerate(sheet.to_dict("records"), start=2):
        item_id, answer = row["item_id"].strip(), row["confirmed"].strip().lower()
        where = f"music_audit.csv:{line}: item {item_id}"
        if item_id not in expected:
            violations.append(f"{where} does not have consensus MUSIC 2 or 3")
        elif counts[item_id] > 1:
            violations.append(f"{where} appears {counts[item_id]} times")
        elif answer not in ("yes", "no"):
            violations.append(f"{where}: confirmed={answer!r} is not yes/no")
        elif answer == "yes":
            confirmed.add(item_id)
    violations += [
        f"music_audit.csv: item {item_id} (consensus MUSIC 2 or 3) not audited"
        for item_id in sorted(expected - set(counts))
    ]
    return _Audit(confirmed=confirmed, violations=violations, rows_read=len(sheet))


def _validation(inputs: _Inputs, audit: _Audit | None, allow_invalid: bool) -> dict:
    """Stop on any violation unless --allow-invalid; otherwise report what was dropped."""
    sheets = {"human_blind_labels": inputs.human, "music_audit": audit}
    return _checked_report(inputs.passes, sheets, allow_invalid)


def _checked_report(
    passes: dict[str, PassLabels | None], sheets: dict, allow_invalid: bool,
    notes: tuple[str, ...] = (),
) -> dict:
    """Violations per source; any violation stops the run (``notes`` printed) unless allowed."""
    report = {"allow_invalid": allow_invalid}
    for name, labels in passes.items():
        if labels is not None:
            report[name] = {
                "records_read": labels.lines_read,
                "valid_records": len(labels.records),
                "violations": len(labels.violations),
                "examples": labels.violations[:50],
            }
    for name, part in sheets.items():
        if part is not None:
            report[name] = {
                "rows_read": part.rows_read,
                "violations": len(part.violations),
                "examples": part.violations[:50],
            }
    total = sum(entry["violations"] for entry in report.values() if isinstance(entry, dict))
    if total and not allow_invalid:
        print(f"{total} validation problem(s); first examples per source:", file=sys.stderr)
        for name, entry in report.items():
            if isinstance(entry, dict) and entry["violations"]:
                print(f"[{name}]\n" + "\n".join(entry["examples"]), file=sys.stderr)
        for note in notes:
            print(note, file=sys.stderr)
        raise SystemExit(1)
    report["violations_total"] = total
    return report


def _item_table(frame: pd.DataFrame, labels: dict[str, dict]) -> list[dict]:
    """One dict per sampled item: frame variables plus consensus labels."""
    return [
        {
            "item_id": row.item_id,
            "stratum": row.stratum,
            "level": row.level,
            "is_reply": bool(row.is_reply),
            "is_trivial": bool(row.is_trivial),
            "regex_labels": frozenset(label for label in row.regex_labels.split(";") if label),
            **labels[row.item_id],
        }
        for row in frame.itertuples(index=False)
    ]


# --- Weighted prevalence ---------------------------------------------------

_OUT, _FALSE, _TRUE = 0, 1, 2
_LOWEST_FIRST = (_FALSE, _OUT, _TRUE)
_HIGHEST_FIRST = (_TRUE, _OUT, _FALSE)
Predicate = Callable[[dict], bool]
ValuesOf = Callable[[str, dict], tuple]  # (field, item) -> values an unresolved field may take


class _Estimator:
    """Weighted domain shares with Dirichlet-posterior intervals and the unresolved envelope."""

    def __init__(self, items: list[dict], design: dict, seed: int, draws: int):
        self._items = items
        self._strata = {s["stratum"]: s for s in design["strata"]}
        self._seed, self._draws = seed, draws
        sampled = Counter(item["stratum"] for item in items)
        for stratum, info in self._strata.items():
            if sampled.get(stratum, 0) != info["n_h"]:
                raise SystemExit(
                    f"stratum {stratum}: frame has {sampled.get(stratum, 0)} items, "
                    f"strata.json says n_h = {info['n_h']}"
                )

    def share(
        self, key: str, definition: str, frame: Predicate, domain: Predicate,
        indicator: Predicate, indicator_is_frame: bool = False,
        unresolved_values: ValuesOf | None = None,
    ) -> dict:
        """Estimate P(indicator | frame and domain) over the corpus.

        ``frame`` may use only frame variables; ``domain`` and ``indicator``
        read consensus labels. ``key`` names the estimate and seeds its draws.
        With ``indicator_is_frame`` the indicator is a frame variable too (e.g.
        "in stratum R"), so in a sampled stratum the cell it rules out gets no
        prior mass. ``unresolved_values(field, item)`` gives the values an
        unresolved field may take; by default, every allowed value.
        """
        values_of = unresolved_values or _any_allowed_value
        possible = [
            _possible_states(item, frame, domain, indicator, values_of) for item in self._items
        ]
        strata = self._strata_in(frame, indicator if indicator_is_frame else None)
        scenarios = {
            name: self._scenario(key, [next(s for s in order if s in p) for p in possible], strata)
            for name, order in (
                ("unresolved_as_false", _LOWEST_FIRST),
                ("unresolved_as_true", _HIGHEST_FIRST),
            )
        }
        lowers = [s["lower"] for s in scenarios.values() if s["lower"] is not None]
        uppers = [s["upper"] for s in scenarios.values() if s["upper"] is not None]
        return {
            "definition": definition,
            "interval": {
                "lower": min(lowers) if lowers else None,
                "upper": max(uppers) if uppers else None,
            },
            **scenarios,
            "uncertain_items": sum(len(p) > 1 for p in possible),
            "denominator_certain": sum(_OUT not in p for p in possible),
        }

    def _strata_in(self, frame: Predicate, frame_indicator: Predicate | None) -> dict:
        """The strata that can contain the domain, each with the cells its population can fill.

        Frame variables are constant within a sampled stratum (it is defined by
        level and band), which is checked here.
        """
        included = {}
        for stratum, info in sorted(self._strata.items()):
            members = [item for item in self._items if item["stratum"] == stratum]
            passes = {frame(item) for item in members}
            if True not in passes:
                continue
            cells = (_OUT, _FALSE, _TRUE)
            if not info["census"]:
                indicated = {frame_indicator(item) for item in members} if frame_indicator else {}
                if len(passes) > 1 or len(indicated) > 1:
                    raise ValueError(f"frame test is not constant within sampled stratum {stratum}")
                if indicated:
                    cells = (_OUT, _TRUE if indicated.pop() else _FALSE)
            included[stratum] = cells
        return included

    def _scenario(self, key: str, states: list[int], strata: dict) -> dict:
        counts = {stratum: np.zeros(3) for stratum in strata}
        for item, state in zip(self._items, states):
            if item["stratum"] in counts:
                counts[item["stratum"]][state] += 1
        rng = np.random.default_rng([self._seed, _stable_int(key)])
        true_total = np.zeros(self._draws)
        domain_total = np.zeros(self._draws)
        ht_true = ht_domain = 0.0
        for stratum in strata:
            info, observed = self._strata[stratum], counts[stratum]
            weight = info["N_h"] / info["n_h"]
            ht_true += weight * observed[_TRUE]
            ht_domain += weight * (observed[_TRUE] + observed[_FALSE])
            if info["census"]:
                true_total += observed[_TRUE]
                domain_total += observed[_TRUE] + observed[_FALSE]
            else:
                cells = list(strata[stratum])
                shares = np.zeros((self._draws, 3))
                shares[:, cells] = rng.dirichlet(observed[cells] + JEFFREYS, size=self._draws)
                true_total += info["N_h"] * shares[:, _TRUE]
                domain_total += info["N_h"] * (shares[:, _TRUE] + shares[:, _FALSE])
        with np.errstate(invalid="ignore", divide="ignore"):
            ratio = true_total / domain_total
        defined = ratio[np.isfinite(ratio)]
        lower, upper = np.percentile(defined, [2.5, 97.5]) if len(defined) else (None, None)
        return {
            "ht_estimate": _num(ht_true / ht_domain) if ht_domain else None,
            "mean_of_draws": _num(defined.mean()) if len(defined) else None,
            "lower": _num(lower),
            "upper": _num(upper),
            "numerator": int(sum(c[_TRUE] for c in counts.values())),
            "denominator": int(sum(c[_TRUE] + c[_FALSE] for c in counts.values())),
        }


class _NeedsValue(Exception):
    def __init__(self, field: str):
        self.field = field


class _Strict(dict):
    """An item view that refuses to hand out an unresolved value."""

    def __getitem__(self, name):
        value = super().__getitem__(name)
        if value is UNRESOLVED:
            raise _NeedsValue(name)
        return value


def _any_allowed_value(field: str, item: dict) -> tuple:
    return allowed_values(field, item["is_reply"])


def _possible_states(
    item: dict, frame: Predicate, domain: Predicate, indicator: Predicate,
    values_of: ValuesOf = _any_allowed_value,
) -> set:
    """Every state the item could be in, over the values ``values_of`` lets its unresolved fields take.

    Fields are filled in only when the predicates actually read them, so an
    unresolved field the estimate does not depend on never widens it.
    """
    if not frame(item):
        return {_OUT}
    states, pending = set(), [{}]
    while pending:
        filled = pending.pop()
        view = _Strict({**item, **filled})
        try:
            states.add((_TRUE if indicator(view) else _FALSE) if domain(view) else _OUT)
        except _NeedsValue as need:
            values = values_of(need.field, item)
            pending += [{**filled, need.field: v} for v in values]
    return states


# --- Domains and indicators ------------------------------------------------


def _tlnt(item: dict) -> bool:
    return item["level"] == "top" and not item["is_trivial"]


def _replies_non_trivial(item: dict) -> bool:
    return item["level"] == "reply" and not item["is_trivial"]


def _replies(item: dict) -> bool:
    return item["level"] == "reply"


def _everything(item: dict) -> bool:
    return True


DOMAINS = {
    "top_level_non_trivial": _tlnt,
    "replies_non_trivial": _replies_non_trivial,
    "all_rows": _everything,
}


def _equals(field: str, value) -> Predicate:
    return lambda item: item[field] == value


def _among(field: str, values) -> Predicate:
    return lambda item: item[field] in values


def _family_among(*families: str) -> Predicate:
    return lambda item: MODE_FAMILIES[item["mode"]] in families


def _any_element(*codes: str) -> Predicate:
    return lambda item: any(item[f"el_{code}"] for code in codes)


# --- Decision rules --------------------------------------------------------


def _rules(
    estimator: _Estimator, inputs: _Inputs, agreement: dict, labels: dict[str, dict],
    audit: _Audit | None,
) -> dict:
    share = estimator.share
    human = _human_items(inputs)

    def gate(verdict: str, *governing: tuple[str, str]) -> dict:
        return _apply_gate(agreement, verdict, governing)

    rules = {}

    music_ge2 = share("rules.rule_1.music_ge2", "Share of TLNT with MUSIC 2 or 3",
                      _tlnt, _everything, _among("music", HIGH_MUSIC))
    rules["rule_1"] = {
        "proxy": "Share of TLNT coded MUSIC >= 2",
        "estimates": {"music_ge2": music_ge2},
        **gate(_verdict_rule_1(_bounds(music_ge2)), ("music_ge2", "cohen_kappa")),
        "human_check": _music_human_check(inputs, labels, audit),
    }

    verified = sorted(
        item for item, values in (human or {}).items()
        if values["form"] == "COPY" or values["mode"] == "RESEMBLE"
    )
    rules["rule_1b"] = {
        "proxy": "Human-verified comments with FORM = COPY or MODE = RESEMBLE",
        "human_labels_available": human is not None,
        "human_verified_count": len(verified),
        "human_verified_items": verified,
        "verdict": _verdict_rule_1b(len(verified)),
    }

    release_belonging = share("rules.rule_2.release_belonging", "Share of TLNT whose primary "
                              "mode is in Release or Belonging", _tlnt, _everything,
                              _family_among("Release", "Belonging"))
    argument = share("rules.rule_2.argument", "Share of TLNT whose primary mode is ARGUE",
                     _tlnt, _everything, _family_among("Argument"))
    rules["rule_2"] = {
        "proxy": "Among TLNT: Release + Belonging share versus Argument share",
        "estimates": {"release_belonging": release_belonging, "argument": argument},
        **gate(_verdict_rule_2(_bounds(release_belonging), _bounds(argument)),
               ("mode_family", "cohen_kappa")),
    }

    rules["rule_3"] = {
        "proxy": "EMO and BODY shares",
        "estimates": {
            f"{code.lower()}_{domain}": share(
                f"rules.rule_3.{code.lower()}_{domain}", f"Share of {domain} with primary mode "
                f"{code}", DOMAINS[domain], _everything, _equals("mode", code))
            for domain in ("top_level_non_trivial", "replies_non_trivial")
            for code in ("EMO", "BODY")
        },
        "verdict": DESCRIPTIVE,
    }

    rules["rule_4a"] = _rule_4a(share, gate)
    rules["rule_4b"] = {"proxy": "none", "verdict": NOT_TESTABLE}

    critical_share = share("rules.tlnt_neg_or_mixed", "Share of TLNT with stance NEG or MIXED",
                           _tlnt, _everything, _among("stance", CRITICAL_STANCES))
    critical_verified = sorted(
        item for item, values in (human or {}).items()
        if values["is_tlnt"] and values["stance"] in CRITICAL_STANCES
    )
    rules["rule_4c"] = {
        "proxy": "Share of TLNT with stance NEG or MIXED",
        "estimates": {"neg_or_mixed": critical_share},
        "human_labels_available": human is not None,
        "human_verified_count": len(critical_verified),
        "human_verified_items": critical_verified,
        **gate(_verdict_rule_4c(_bounds(critical_share), len(critical_verified)),
               ("stance", "cohen_kappa")),
    }

    silent_praise = share("rules.rule_5a.music_0_among_pos", "Share of TLNT with stance POS "
                          "that are MUSIC = 0", _tlnt, _equals("stance", "POS"),
                          _equals("music", "0"))
    rules["rule_5a"] = {
        "proxy": "Share of TLNT with stance POS that are MUSIC = 0",
        "estimates": {"music_0_among_pos": silent_praise},
        **gate(_verdict_rule_5a(_bounds(silent_praise)),
               ("stance", "cohen_kappa"), ("music", "quadratic_weighted_kappa")),
    }
    rules["rule_5b"] = {
        "proxy": "Share of TLNT with stance NEG or MIXED",
        "estimates": {"neg_or_mixed": critical_share},
        **gate(_verdict_rule_5b(_bounds(critical_share)), ("stance", "cohen_kappa")),
    }
    rules["rule_5c"] = {
        "proxy": "Duplicate and template measures from standardization.py",
        "available": inputs.standardization is not None,
        "standardization_sha256": inputs.standardization_sha256,
        "headline": (inputs.standardization or {}).get("headline"),
        "verdict": DESCRIPTIVE,
    }
    rules["rule_6"] = _rule_6(share, gate)
    return rules


def _rule_4a(share, gate) -> dict:
    """Addendum: attacks_person compared over all replies by parent stance; trivial replies in."""
    critical_parent = _among("parent_stance", CRITICAL_STANCES)

    def disagreeing_with_critical(item: dict) -> bool:
        return critical_parent(item) and item["relation"] in ("COUNTER", "DISMISS", "BOTH")

    dismiss = share("rules.rule_4a.dismiss_or_both", "Among replies whose parent is NEG or MIXED "
                    "and whose relation is COUNTER, DISMISS or BOTH: share DISMISS or BOTH",
                    _replies, disagreeing_with_critical, _among("relation", ("DISMISS", "BOTH")))
    attacks = _equals("attacks_person", True)
    critical = share("rules.rule_4a.attacks_critical_parents", "attacks_person rate among all "
                     "replies to NEG or MIXED parents", _replies, critical_parent, attacks)
    baseline = share("rules.rule_4a.attacks_baseline", "attacks_person rate among all replies to "
                     "POS or NONE parents", _replies, _among("parent_stance", ("POS", "NONE")),
                     attacks)
    sample_size = dismiss["denominator_certain"]
    verdict = _verdict_rule_4a(_bounds(dismiss), sample_size, _bounds(critical), _bounds(baseline))
    return {
        "proxy": "Among replies to NEG/MIXED parents that disagree: share DISMISS or BOTH; "
                 "attacks_person under NEG/MIXED parents versus POS/NONE parents",
        "estimates": {
            "dismiss_or_both": dismiss,
            "attacks_critical_parents": critical,
            "attacks_baseline": baseline,
        },
        "sample_replies_in_domain": sample_size,
        **gate(verdict, ("relation", "cohen_kappa"), ("attacks_person", "cohen_kappa")),
    }


def _rule_6(share, gate) -> dict:
    structural = _any_element("MELODY", "RHYTHM", "INSTR", "HARMONY", "FORM")
    domain_text = "TLNT whose ELEMENTS include MELODY, RHYTHM, INSTR, HARMONY or FORM"
    estimates = {
        name: share(f"rules.rule_6.{name}", f"Among {domain_text}: share with {' or '.join(codes)}",
                    _tlnt, structural, _any_element(*codes))
        for name, codes in (
            ("melody_or_rhythm", ("MELODY", "RHYTHM")),
            ("instr", ("INSTR",)),
            ("harmony_or_form", ("HARMONY", "FORM")),
        )
    }
    any_element = _any_element(*ELEMENT_CODES)
    for code in ("VOICE", "LYRICS"):
        name = f"{code.lower()}_among_any_element"
        estimates[name] = share(f"rules.rule_6.{name}", f"Among TLNT mentioning any element: "
                                f"share with {code}", _tlnt, any_element, _any_element(code))
    sample_size = estimates["harmony_or_form"]["denominator_certain"]
    verdict = _verdict_rule_6(
        _bounds(estimates["harmony_or_form"]), _bounds(estimates["melody_or_rhythm"]), sample_size
    )
    return {
        "proxy": f"Among {domain_text}: MELODY-or-RHYTHM, INSTR and HARMONY-or-FORM shares "
                 "(VOICE and LYRICS descriptive, among TLNT mentioning any element)",
        "estimates": estimates,
        "sample_comments_in_domain": sample_size,
        **gate(verdict, *((f"element_{code}", "cohen_kappa") for code in ELEMENT_CODES)),
    }


def _verdict_rule_1(music_ge2: tuple) -> str:
    lower, upper = music_ge2
    if lower is None:
        return NOT_COMPUTABLE
    if upper < 0.05:
        return CONSISTENT
    if lower > 0.20:
        return IN_TENSION
    return NOT_INFORMATIVE


def _verdict_rule_1b(human_verified: int) -> str:
    return CONSISTENT if human_verified >= 1 else NOT_YET_VERIFIED


def _verdict_rule_2(release_belonging: tuple, argument: tuple) -> str:
    if None in release_belonging or None in argument:
        return NOT_COMPUTABLE
    if release_belonging[0] > argument[1]:
        return CONSISTENT
    if argument[0] > release_belonging[1]:
        return IN_TENSION
    return NOT_INFORMATIVE


def _verdict_rule_4a(
    dismiss: tuple, sample_replies: int, critical_attacks: tuple, baseline_attacks: tuple
) -> str:
    lower, upper = dismiss
    if lower is None:
        return NOT_COMPUTABLE
    if sample_replies < 50:
        return NOT_INFORMATIVE
    if upper < 0.5:
        return IN_TENSION
    if lower <= 0.5:
        return NOT_INFORMATIVE  # the interval spans 50%
    if None in critical_attacks or None in baseline_attacks:
        return NOT_COMPUTABLE
    if critical_attacks[0] > baseline_attacks[1]:
        return CONSISTENT
    return NOT_INFORMATIVE  # addendum: "consistent" needs the attacks_person comparison too


def _verdict_rule_4c(neg_or_mixed: tuple, human_verified: int) -> str:
    """Addendum order: the tension test, then a human-coded TLNT NEG/MIXED item."""
    lower, upper = neg_or_mixed
    if upper is None:
        return NOT_COMPUTABLE
    if upper < 0.005:
        return IN_TENSION
    if human_verified >= 1:
        return CONSISTENT
    return NOT_INFORMATIVE


def _verdict_rule_5a(music_0_among_pos: tuple) -> str:
    lower, upper = music_0_among_pos
    if lower is None:
        return NOT_COMPUTABLE
    if lower >= 0.80:
        return CONSISTENT
    if upper <= 0.50:
        return IN_TENSION
    return NOT_INFORMATIVE


def _verdict_rule_5b(neg_or_mixed: tuple) -> str:
    lower, upper = neg_or_mixed
    if lower is None:
        return NOT_COMPUTABLE
    if upper < 0.02:
        return CONSISTENT
    if lower > 0.10:
        return IN_TENSION
    return NOT_INFORMATIVE


def _verdict_rule_6(harmony_form: tuple, melody_rhythm: tuple, sample_comments: int) -> str:
    if None in harmony_form or None in melody_rhythm:
        return NOT_COMPUTABLE
    if sample_comments < 50:
        return NOT_INFORMATIVE
    if harmony_form[1] < 0.10 and harmony_form[1] < melody_rhythm[0]:
        return CONSISTENT
    if harmony_form[0] > 0.25 or harmony_form[0] > melody_rhythm[1]:
        return IN_TENSION
    return NOT_INFORMATIVE


def _bounds(entry: dict) -> tuple:
    return entry["interval"]["lower"], entry["interval"]["upper"]


# Gate outcomes from worst to best; with several governing dimensions the worst one decides.
_GATE_OUTCOMES = ("agreement too low", "agreement undefined", "too rare", "caveat", "plain")
_GATE_LABELS = {
    "agreement too low": None,
    "agreement undefined": "agreement undefined: kappa cannot be computed (not covered by the "
                           "addendum); verdict shown unchanged",
    "too rare": "model-coded; too rare for human agreement",
    "caveat": "caveat: governing agreement kappa between 0.4 and 0.6",
    "plain": None,
    "pending": "provisional: agreement gate pending (no human labels yet)",
}


def _apply_gate(agreement: dict, verdict: str, governing: tuple[tuple[str, str], ...]) -> dict:
    """Addendum gate: unweighted kappa on the 110 probability items for each governing dimension."""
    human = agreement["human_vs_consensus"]
    names = [f"{dimension} ({statistic})" for dimension, statistic in governing]
    if not human["available"]:
        return {
            "verdict": verdict,
            "verdict_label": _GATE_LABELS["pending"],
            "agreement_gate": {"outcome": "pending", "governing": names},
        }
    dimensions = {}
    for dimension, statistic in governing:
        entry = human["probability"][dimension]
        weighted = human["probability_weighted"][dimension]
        kappa = entry[statistic]["estimate"]
        positives = entry.get("human_positives")
        dimensions[dimension] = {
            "statistic": statistic,
            "kappa": kappa,
            "kappa_design_weighted": weighted[statistic]["estimate"],
            "human_positives": positives,
            "outcome": _gate_outcome(kappa, positives),
        }
    outcome = min((d["outcome"] for d in dimensions.values()), key=_GATE_OUTCOMES.index)
    return {
        "verdict": NOT_REPORTABLE if outcome == "agreement too low" else verdict,
        "verdict_label": _GATE_LABELS[outcome],
        "verdict_before_gate": verdict,
        "agreement_gate": {"outcome": outcome, "governing": names, "dimensions": dimensions},
    }


def _gate_outcome(kappa: float | None, human_positives: int | None) -> str:
    if human_positives is not None and human_positives < RARE_POSITIVES:
        return "too rare"
    if kappa is None:
        return "agreement undefined"
    if kappa < 0.4:
        return "agreement too low"
    return "caveat" if kappa < 0.6 else "plain"


def _music_human_check(inputs: _Inputs, labels: dict[str, dict], audit: _Audit | None) -> dict:
    """Addendum item 4 for MUSIC >= 2: the audit count and human-only positives among the 110."""
    frame = inputs.frame.set_index("item_id")
    check = {"music_audit_available": audit is not None}
    if audit is not None:
        check["audit_confirmed_all_rows"] = len(audit.confirmed)
        check["audit_confirmed_top_level_non_trivial"] = sum(
            frame.at[item, "level"] == "top" and not frame.at[item, "is_trivial"]
            for item in audit.confirmed
        )
    check["human_labels_available"] = inputs.human is not None
    if inputs.human is not None:
        key = inputs.human.key
        probability = [i for i in key[key.group == "probability"].item_id
                       if i in inputs.human.labels]
        human_only = [i for i in probability
                      if inputs.human.labels[i]["music"] in HIGH_MUSIC
                      and labels[i]["music"] not in HIGH_MUSIC]
        check["probability_items_human_ge2_model_not"] = len(human_only)
        check["of_which_consensus_unresolved"] = sum(
            labels[i]["music"] is UNRESOLVED for i in human_only
        )
    return check


def _human_items(inputs: _Inputs) -> dict[str, dict] | None:
    """Human labels with an ``is_tlnt`` flag, or None when there is no human file."""
    if inputs.human is None:
        return None
    frame = inputs.frame.set_index("item_id")
    return {
        item: {**values, "is_tlnt": frame.at[item, "level"] == "top"
               and not frame.at[item, "is_trivial"]}
        for item, values in inputs.human.labels.items()
    }


# --- Descriptive distributions ---------------------------------------------


def _descriptive(estimator: _Estimator) -> dict:
    section = {}
    for name, frame in DOMAINS.items():

        def share(key: str, definition: str, domain: Predicate, indicator: Predicate) -> dict:
            key = f"descriptive.{name}.{key}"
            return estimator.share(key, definition, frame, domain, indicator)

        def distribution(field: str, codes) -> dict:
            return {
                str(code): share(f"{field}.{code}", f"Share of {name} with {field} = {code}",
                                 _everything, _equals(field, code))
                for code in codes
            }

        section[name] = {
            "object": distribution("object", OBJECT_CODES),
            "mode": distribution("mode", MODE_CODES),
            "mode_family": {
                family: share(f"mode_family.{family}", f"Share of {name} whose primary mode is "
                              f"in the {family} family", _everything, _family_among(family))
                for family in FAMILY_NAMES
            },
            "music": distribution("music", MUSIC_LEVELS),
            "music_ge2": share("music_ge2", f"Share of {name} with MUSIC 2 or 3",
                               _everything, _among("music", HIGH_MUSIC)),
            "music_ge2_counting_1L": share(
                "music_ge2_counting_1L", f"Share of {name} with MUSIC 1L, 2 or 3 (1L counted "
                "as level 2)", _everything, _among("music", ("1L", *HIGH_MUSIC))),
            "elements": {
                code: share(f"elements.{code}", f"Share of {name} whose ELEMENTS include {code}",
                            _everything, _any_element(code))
                for code in ELEMENT_CODES
            },
            "stance": distribution("stance", STANCE_CODES),
            "form_among_neg_or_mixed": {
                code: share(f"form.{code}", f"Among {name} with stance NEG or MIXED: share with "
                            f"FORM = {code}", _among("stance", CRITICAL_STANCES),
                            _equals("form", code))
                for code in FORM_CODES
            },
            "attacks_person": share("attacks_person", f"Share of {name} with attacks_person true",
                                    _everything, _equals("attacks_person", True)),
        }
        if name != "top_level_non_trivial":
            replies = _replies_non_trivial if name == "replies_non_trivial" else _replies
            section[name]["parent_stance_x_relation"] = {
                f"{parent}__{relation}": estimator.share(
                    f"descriptive.{name}.parent_stance_x_relation.{parent}.{relation}",
                    f"Share of replies in {name} with parent_stance {parent} and relation "
                    f"{relation}", replies, _everything,
                    lambda item, p=parent, r=relation: item["parent_stance"] == p
                    and item["relation"] == r,
                )
                for parent in STANCE_CODES
                for relation in RELATION_CODES
            }
    return section


# --- Human-confirmed MUSIC >= 2 and the regex baseline ---------------------


def _music_audit(estimator: _Estimator, audit: _Audit | None) -> dict:
    if audit is None:
        return {"available": False}
    confirmed = audit.confirmed
    section = {
        "available": True,
        "lower_bound": True,
        "note": "Only items the author confirmed (non-blind) count; everything else, including "
                "items with unresolved MUSIC, counts as not MUSIC >= 2.",
        "confirmed_items": len(confirmed),
    }
    for name, frame in DOMAINS.items():
        section[name] = estimator.share(
            f"music_audit.{name}", f"Share of {name} with consensus MUSIC 2 or 3 confirmed by "
            "the author (lower bound)", frame, _everything,
            lambda item: item["item_id"] in confirmed,
        )
    return section


def _regex_baseline(estimator: _Estimator) -> dict:
    """Addendum: precision per label and pooled over the critique labels; two pooled recalls."""
    critique = _regex_criterion("critique")
    formal = _regex_criterion("FORMAL_RESISTANCE")
    section = {"precision": {}, "recall": {}}
    for label in REGEX_LABELS:
        section["precision"][label] = estimator.share(
            f"regex_baseline.precision.{label}",
            f"Among comments matched by {label}: share meeting its criterion",
            _matched_by(label), _everything,
            formal if label == "FORMAL_RESISTANCE" else critique,
        )
    matched_critique = _matched_by(*CRITIQUE_LABELS)
    section["precision"]["critique_pooled"] = estimator.share(
        "regex_baseline.precision.critique_pooled",
        "Among comments matched by any of the five critique labels: share with OBJECT M or A "
        "and stance NEG or MIXED", matched_critique, _everything, critique,
    )
    section["recall"]["critique_pooled"] = estimator.share(
        "regex_baseline.recall.critique_pooled",
        "Among all comments with OBJECT M or A and stance NEG or MIXED: share matched by any of "
        "the five critique labels", _everything, critique, matched_critique,
        indicator_is_frame=True,
    )
    section["recall"]["FORMAL_RESISTANCE"] = estimator.share(
        "regex_baseline.recall.FORMAL_RESISTANCE",
        "Among all comments with MUSIC 2 or 3: share matched by FORMAL_RESISTANCE",
        _everything, _among("music", HIGH_MUSIC), _matched_by("FORMAL_RESISTANCE"),
        indicator_is_frame=True,
    )
    section["criteria"] = {
        "critique_precision_and_recall": "OBJECT M or A and stance NEG or MIXED",
        "FORMAL_RESISTANCE_precision": "OBJECT M or A and MUSIC 2 or 3",
        "FORMAL_RESISTANCE_recall_denominator": "MUSIC 2 or 3",
    }
    return section


def _matched_by(*labels: str) -> Predicate:
    """A frame test: the comment is in stratum R and matched by one of ``labels``."""
    return lambda item: item["stratum"] == REGEX_STRATUM and not item["regex_labels"].isdisjoint(
        labels
    )


def _regex_criterion(kind: str) -> Predicate:
    about_song = _among("object", ("M", "A"))
    if kind == "FORMAL_RESISTANCE":
        implied = _among("music", HIGH_MUSIC)
    else:
        implied = _among("stance", CRITICAL_STANCES)
    return lambda item: about_song(item) and implied(item)


# --- Agreement --------------------------------------------------------------


@dataclass(frozen=True)
class _Dimension:
    categories: tuple
    value: Callable[[dict], object]  # labels -> category; None = not applicable
    binary: bool = False
    ordinal: dict | None = None  # category -> score, for quadratic-weighted kappa
    family_level: bool = False  # below kappa 0.6, report at family level (MODE only)


def _field_value(field: str, transform: Callable = lambda value: value) -> Callable:
    def value(labels: dict):
        raw = labels[field]
        return raw if raw is UNRESOLVED or raw is None else transform(raw)

    return value


def _form_value(labels: dict):
    """FORM, applicable only when the rater coded stance NEG or MIXED."""
    stance = labels["stance"]
    if stance is UNRESOLVED:
        return UNRESOLVED
    return labels["form"] if stance in CRITICAL_STANCES else None


_YES_NO = (False, True)
DIMENSIONS = {
    "object": _Dimension(OBJECT_CODES, _field_value("object")),
    "mode": _Dimension(MODE_CODES, _field_value("mode"), family_level=True),
    "mode_family": _Dimension(FAMILY_NAMES, _field_value("mode", MODE_FAMILIES.get)),
    "music": _Dimension(
        MUSIC_LEVELS, _field_value("music"),
        ordinal={"0": 0, "1": 1, "1L": 1, "2": 2, "3": 3},
    ),
    "music_ge2": _Dimension(_YES_NO, _field_value("music", lambda v: v in HIGH_MUSIC), True),
    "stance": _Dimension(STANCE_CODES, _field_value("stance")),
    "stance_neg_or_mixed": _Dimension(
        _YES_NO, _field_value("stance", lambda v: v in CRITICAL_STANCES), True
    ),
    "form": _Dimension(FORM_CODES, _form_value),
    "attacks_person": _Dimension(_YES_NO, _field_value("attacks_person"), True),
    "parent_stance": _Dimension(STANCE_CODES, _field_value("parent_stance")),
    "relation": _Dimension(RELATION_CODES, _field_value("relation")),
    "relation_dismiss_or_both": _Dimension(
        _YES_NO, _field_value("relation", lambda v: v in ("DISMISS", "BOTH")), True
    ),
    **{
        f"element_{code}": _Dimension(_YES_NO, _field_value(f"el_{code}"), True)
        for code in ELEMENT_CODES
    },
}


def _agreement(inputs: _Inputs, labels: dict[str, dict], seed: int, replicates: int) -> dict:
    pass_a, pass_b = inputs.passes["pass_a"].records, inputs.passes["pass_b"].records
    both = sorted(set(pass_a) & set(pass_b))
    section = {
        "a_vs_b": _compare_set(
            "a_vs_b", [(flatten(pass_a[i]), flatten(pass_b[i])) for i in both],
            np.ones(len(both)), np.zeros(len(both), dtype=int), seed, replicates, human=False,
        ),
        "human_vs_consensus": {"available": inputs.human is not None},
    }
    if inputs.human is None:
        return section
    section["human_vs_consensus"].update(_human_vs_consensus(
        "human_vs_consensus", inputs.frame, inputs.human, labels, DIMENSIONS, seed, replicates
    ))
    section["human_vs_consensus"]["notes"] = _HUMAN_AGREEMENT_NOTES
    return section


_HUMAN_AGREEMENT_NOTES = (
    "Rows are the human, columns the consensus. 'probability' is the 110-item probability "
    "subsample (headline), 'probability_weighted' weights it by corpus weight / selection "
    "probability with a bootstrap stratified by design stratum, 'all' is the whole blind set."
)


def _human_vs_consensus(
    key_prefix: str, frame: pd.DataFrame, human: _Human, labels: dict[str, dict],
    dimensions: dict, seed: int, replicates: int,
) -> dict:
    """Human against consensus on the probability items (plain and weighted) and on all items."""
    weights = dict(zip(frame.item_id, frame.weight))
    key = human.key[human.key.item_id.isin(human.labels)]
    probability = key[key.group == "probability"]
    section = {}
    for set_name, rows, weighted in (
        ("probability", probability, False),
        ("probability_weighted", probability, True),
        ("all", key, False),
    ):
        item_ids = list(rows.item_id)
        pairs = [(human.labels[i], labels[i]) for i in item_ids]
        if weighted:
            design_weights = (
                np.array([weights[i] for i in item_ids]) / rows.selection_probability.to_numpy()
            )
            groups = pd.factorize(rows.stratum)[0]
        else:
            design_weights, groups = np.ones(len(item_ids)), np.zeros(len(item_ids), dtype=int)
        section[set_name] = _compare_set(
            f"{key_prefix}.{set_name}", pairs, np.asarray(design_weights, dtype=float),
            groups, seed, replicates, human=True, dimensions=dimensions,
        )
    return section


def _compare_set(
    key: str, pairs: list, weights: np.ndarray, groups: np.ndarray, seed: int,
    replicates: int, human: bool, dimensions: dict = DIMENSIONS,
) -> dict:
    return {
        name: _compare(dimension, pairs, weights, groups,
                       np.random.default_rng([seed, _stable_int(f"{key}.{name}")]),
                       replicates, human)
        for name, dimension in dimensions.items()
    }


def _compare(
    dimension: _Dimension, pairs: list, weights: np.ndarray, groups: np.ndarray,
    rng: np.random.Generator, replicates: int, human: bool,
) -> dict:
    """Agreement between rater 1 (rows) and rater 2 (columns) on one dimension."""
    values = [(dimension.value(first), dimension.value(second)) for first, second in pairs]
    unresolved = sum(UNRESOLVED in pair for pair in values)
    keep = [i for i, pair in enumerate(values) if None not in pair and UNRESOLVED not in pair]
    index = {category: k for k, category in enumerate(dimension.categories)}
    q = len(dimension.categories)
    codes = np.array([index[values[i][0]] * q + index[values[i][1]] for i in keep], dtype=int)
    kept_weights, kept_groups = weights[keep], groups[keep]

    counts = np.bincount(codes, minlength=q * q).reshape(q, q)
    observed = _statistics(
        np.bincount(codes, weights=kept_weights, minlength=q * q).reshape(1, q, q), dimension
    )
    samples = _bootstrap_matrices(codes, kept_weights, kept_groups, q, rng, replicates)
    boot = _statistics(samples, dimension) if len(codes) else {}
    entry = {"n_items": len(keep), "excluded_unresolved": unresolved}
    for stat, estimate in observed.items():
        draws = boot.get(stat, np.array([]))
        draws = draws[np.isfinite(draws)]
        lower, upper = np.percentile(draws, [2.5, 97.5]) if len(draws) else (None, None)
        entry[stat] = {"estimate": _num(estimate[0]), "lower": _num(lower), "upper": _num(upper)}
    names = [_category_name(c) for c in dimension.categories]
    entry["confusion_matrix"] = {
        row: {column: int(counts[i, j]) for j, column in enumerate(names)}
        for i, row in enumerate(names)
    }
    if human:
        entry.update(_human_extras(dimension, counts, entry["cohen_kappa"]["estimate"]))
    return entry


def _human_extras(dimension: _Dimension, counts: np.ndarray, kappa: float | None) -> dict:
    """Rarity, status and, for yes/no dimensions, model precision (Clopper-Pearson interval)."""
    human_counts = counts.sum(axis=1)
    if not dimension.binary:
        names = [_category_name(c) for c in dimension.categories]
        return {
            "human_category_counts": dict(zip(names, map(int, human_counts))),
            "categories_too_rare_for_agreement": [
                name for name, n in zip(names, human_counts) if n < RARE_POSITIVES
            ],
            "status": _status(kappa, family_level=dimension.family_level),
        }
    model_positives = int(counts[:, 1].sum())
    confirmed = int(counts[1, 1])
    lower, upper = _clopper_pearson(confirmed, model_positives)
    return {
        "human_positives": int(human_counts[1]),
        "model_positives": model_positives,
        "model_precision": {
            "estimate": _num(confirmed / model_positives) if model_positives else None,
            "lower": _num(lower),
            "upper": _num(upper),
            "human_positive_among_model_positive": confirmed,
            "method": "Clopper-Pearson 95%, unweighted counts",
        },
        "status": _status(kappa, int(human_counts[1])),
    }


def _status(
    kappa: float | None, human_positives: int | None = None, family_level: bool = False
) -> str:
    """kappa >= 0.6 report; 0.4-0.6 with a caveat (at family level for MODE); below 0.4 not."""
    if human_positives is not None and human_positives < RARE_POSITIVES:
        return "too rare for agreement"
    if kappa is None:
        return "undefined"
    if kappa >= 0.6:
        return "report"
    if kappa >= 0.4:
        return "family level with caveat" if family_level else "report with caveat"
    return "do not report"


def _statistics(matrices: np.ndarray, dimension: _Dimension) -> dict[str, np.ndarray]:
    """Agreement statistics for a stack of (weighted) confusion matrices, shape (B, q, q)."""
    q = matrices.shape[1]
    with np.errstate(invalid="ignore", divide="ignore"):
        p = matrices / matrices.sum(axis=(1, 2))[:, None, None]
        rows, columns = p.sum(axis=2), p.sum(axis=1)
        observed = np.trace(p, axis1=1, axis2=2)
        chance = (rows * columns).sum(axis=1)
        mean_marginal = (rows + columns) / 2
        chance_ac1 = (mean_marginal * (1 - mean_marginal)).sum(axis=1) / (q - 1)
        stats = {
            "raw_agreement": observed,
            "cohen_kappa": (observed - chance) / (1 - chance),
            "gwet_ac1": (observed - chance_ac1) / (1 - chance_ac1),
        }
        if dimension.binary:
            both, neither = p[:, 1, 1], p[:, 0, 0]
            discordant = p[:, 1, 0] + p[:, 0, 1]
            stats["positive_specific_agreement"] = 2 * both / (2 * both + discordant)
            stats["negative_specific_agreement"] = 2 * neither / (2 * neither + discordant)
        if dimension.ordinal is not None:
            stats["quadratic_weighted_kappa"] = _quadratic_kappa(p, dimension)
    return stats


def _quadratic_kappa(p: np.ndarray, dimension: _Dimension) -> np.ndarray:
    scores = np.array([dimension.ordinal[c] for c in dimension.categories])
    levels = np.unique(scores)
    collapse = (scores[:, None] == levels[None, :]).astype(float)  # (q, k)
    collapsed = np.einsum("qk,bqr,rl->bkl", collapse, p, collapse)
    distance = (levels[:, None] - levels[None, :]) ** 2 / (levels.max() - levels.min()) ** 2
    agreement_weights = 1 - distance
    expected = collapsed.sum(axis=2)[:, :, None] * collapsed.sum(axis=1)[:, None, :]
    observed = (agreement_weights * collapsed).sum(axis=(1, 2))
    chance = (agreement_weights * expected).sum(axis=(1, 2))
    return (observed - chance) / (1 - chance)


def _bootstrap_matrices(
    codes: np.ndarray, weights: np.ndarray, groups: np.ndarray, q: int,
    rng: np.random.Generator, replicates: int,
) -> np.ndarray:
    """Confusion matrices of item resamples, drawn with replacement within each group."""
    if not len(codes):
        return np.zeros((0, q, q))
    picks = []
    for group in np.unique(groups):
        members = np.flatnonzero(groups == group)
        picks.append(members[rng.integers(0, len(members), size=(replicates, len(members)))])
    picks = np.concatenate(picks, axis=1)
    offsets = (np.arange(replicates)[:, None] * q * q + codes[picks]).ravel()
    flat = np.bincount(offsets, weights=weights[picks].ravel(), minlength=replicates * q * q)
    return flat.reshape(replicates, q, q)


def _clopper_pearson(successes: int, trials: int) -> tuple:
    if trials == 0:
        return None, None
    lower = beta.ppf(0.025, successes, trials - successes + 1) if successes else 0.0
    upper = beta.ppf(0.975, successes + 1, trials - successes) if successes < trials else 1.0
    return float(lower), float(upper)


def _category_name(category) -> str:
    return str(category).lower() if isinstance(category, bool) else str(category)


# --- Supplement codes (docs/codebook_v2_supplement.md) ----------------------


@dataclass
class _SupplementInputs:
    passes: dict[str, PassLabels | None]
    batches_absent: dict[str, list[str]]  # pass -> rater batch files with no label file yet
    human: _Human | None


def _supplement_dimensions() -> dict[str, _Dimension]:
    """Each supplement field; a multi-category field also gets one yes/no dimension per value."""
    dimensions = {}
    for field, values in SUPPLEMENT_VALUES.items():
        if values == YES_NO:
            dimensions[field] = _Dimension(_YES_NO, _field_value(field), True)
            continue
        dimensions[field] = _Dimension(values, _field_value(field))
        for code in values:
            is_code = _field_value(field, lambda value, code=code: value == code)
            dimensions[f"{field}_{code}"] = _Dimension(_YES_NO, is_code, True)
    return dimensions


SUPPLEMENT_DIMENSIONS = _supplement_dimensions()


def _supplement_section(
    args: argparse.Namespace, inputs: _Inputs, labels: dict[str, dict]
) -> dict | None:
    """The ``supplement`` key of results.json, or None when there are no supplement labels."""
    supplement = _load_supplement(args.annotation_dir, inputs.frame)
    if supplement is None:
        return None
    validation = _supplement_validation(supplement, args.allow_invalid)
    records = {
        name: pass_labels.records if pass_labels else {}
        for name, pass_labels in supplement.passes.items()
    }
    item_ids = list(inputs.frame.item_id)
    codes, sources = supplement_consensus(
        item_ids, records["pass_a"], records["pass_b"], records["pass_c"]
    )
    candidates = _yardstick_candidates(inputs, item_ids, records)
    combined = {
        item: {**labels[item], **codes[item], "candidates": candidates[item]} for item in item_ids
    }
    estimator = _Estimator(
        _item_table(inputs.frame, combined), inputs.design, args.seed, args.draws
    )
    return {
        "inputs": _supplement_inputs(supplement),
        "validation": validation,
        "consensus": _supplement_consensus_summary(item_ids, sources, records),
        "distributions": _supplement_distributions(estimator),
        "agreement": _supplement_agreement(
            supplement, inputs.frame, records, codes, args.seed, args.bootstrap
        ),
        "concept_yardsticks": _concept_yardsticks(estimator),
    }


def _yardstick_candidates(
    inputs: _Inputs, item_ids: list, supplement_records: dict[str, dict]
) -> dict[str, dict]:
    """Per item, the values the raters gave on each unresolved v1 or supplement field."""
    v1_records = {
        name: pass_labels.records if pass_labels else {}
        for name, pass_labels in inputs.passes.items()
    }
    v1 = consensus_candidates(
        item_ids, v1_records["pass_a"], v1_records["pass_b"], v1_records["pass_c"]
    )
    supplement = supplement_candidates(
        item_ids, supplement_records["pass_a"], supplement_records["pass_b"],
        supplement_records["pass_c"],
    )
    return {item: {**v1[item], **supplement[item]} for item in item_ids}


def _load_supplement(annotation_dir: Path, frame: pd.DataFrame) -> _SupplementInputs | None:
    """Supplement passes A, B (required, complete) and C (optional), and the human's columns."""
    labels_dir = annotation_dir / "labels_v2"
    if not labels_dir.is_dir():
        return None
    is_reply = dict(zip(frame.item_id, frame.is_reply))
    rater_batches = _batch_names(annotation_dir / "batches" / "pass_a")
    expected = {
        "pass_a": rater_batches,
        "pass_b": rater_batches,
        "pass_c": _batch_names(annotation_dir / "batches_v2" / "pass_c"),
    }
    passes, absent = {}, {}
    for name, required in (("pass_a", True), ("pass_b", True), ("pass_c", False)):
        directory = labels_dir / name
        if directory.is_dir():
            passes[name] = load_supplement_pass(directory, is_reply, complete=required)
        elif required:
            passes[name] = PassLabels(violations=[f"labels_v2/{name}: directory not found"])
        else:
            passes[name] = None
        absent[name] = sorted(expected[name] - _batch_names(directory))
    human = _load_human_supplement(annotation_dir / "human", frame)
    return _SupplementInputs(passes=passes, batches_absent=absent, human=human)


def _batch_names(directory: Path) -> set[str]:
    return {path.name for path in directory.glob("*.jsonl")} if directory.is_dir() else set()


def _supplement_validation(supplement: _SupplementInputs, allow_invalid: bool) -> dict:
    notes = tuple(
        f"labels_v2/{name}: batches absent: {', '.join(batches)}"
        for name, batches in supplement.batches_absent.items()
        if batches and name != "pass_c"
    ) + ("Use --skip-supplement to compute the v1 results only.",)
    sheets = {"human_blind_labels": supplement.human}
    return _checked_report(supplement.passes, sheets, allow_invalid, notes)


def _supplement_inputs(supplement: _SupplementInputs) -> dict:
    return {
        "labels_read": {
            name: None if labels is None else {
                "files": labels.files,
                "records_read": labels.lines_read,
                "valid_records": len(labels.records),
            }
            for name, labels in supplement.passes.items()
        },
        "batches_absent": supplement.batches_absent,
        "pass_c": supplement.passes["pass_c"] is not None,
        "human_blind_labels": supplement.human is not None,
        "codebook_v2_supplement_sha256": _sha256(ROOT / "docs/codebook_v2_supplement.md"),
        "concepts_sha256": _sha256(ROOT / "docs/concepts.md"),
    }


def _supplement_consensus_summary(
    item_ids: list, sources: dict[str, dict], records: dict[str, dict]
) -> dict:
    disagreeing = supplement_disagreement_items(records["pass_a"], records["pass_b"], item_ids)
    third = set(records["pass_c"])
    return {
        "items": len(item_ids),
        "items_with_any_unresolved_field": sum(
            any(source == "unresolved" for source in sources[item].values()) for item in item_ids
        ),
        "fields": _resolution_by_field(sources, item_ids, SUPPLEMENT_FIELDS),
        "pass_c": {
            "items_where_a_and_b_disagree": len(disagreeing),
            "of_which_coded_in_pass_c": len(disagreeing & third),
            "pass_c_items_where_a_and_b_agree": len(third - disagreeing),
        },
    }


def _supplement_distributions(estimator: _Estimator) -> dict:
    """Per domain: the share true of each yes/no field, the share of each value otherwise."""
    section = {}
    for name, frame in DOMAINS.items():
        section[name] = {}
        for field, values in SUPPLEMENT_VALUES.items():
            shown = (True,) if values == YES_NO else values
            section[name][field] = {
                _category_name(value): estimator.share(
                    f"supplement.distributions.{name}.{field}.{_category_name(value)}",
                    f"Share of {name} with {field} = {_category_name(value)}",
                    frame, _everything, _equals(field, value),
                )
                for value in shown
            }
    return section


def _supplement_agreement(
    supplement: _SupplementInputs, frame: pd.DataFrame, records: dict[str, dict],
    codes: dict[str, dict], seed: int, replicates: int,
) -> dict:
    pass_a, pass_b = records["pass_a"], records["pass_b"]
    both = sorted(set(pass_a) & set(pass_b))
    pairs = [(supplement_codes(pass_a[i]), supplement_codes(pass_b[i])) for i in both]
    section = {
        "a_vs_b": _compare_set(
            "supplement.a_vs_b", pairs, np.ones(len(both)), np.zeros(len(both), dtype=int),
            seed, replicates, human=False, dimensions=SUPPLEMENT_DIMENSIONS,
        ),
        "human_vs_consensus": {"available": supplement.human is not None},
    }
    if supplement.human is None:
        return section
    section["human_vs_consensus"].update(_human_vs_consensus(
        "supplement.human_vs_consensus", frame, supplement.human, codes, SUPPLEMENT_DIMENSIONS,
        seed, replicates,
    ))
    section["human_vs_consensus"]["notes"] = _HUMAN_AGREEMENT_NOTES
    return section


def _concept_yardsticks(estimator: _Estimator) -> dict:
    """Weighted prevalence of each concept's yardstick (yardstick.py) in each domain.

    An unresolved field takes only the values its raters gave (yardstick.candidate_values).
    """
    concepts = {}
    for concept, predicate in yardstick.PREDICATES.items():
        concepts[concept] = {"yardstick": yardstick.DEFINITIONS[concept]}
        for name, frame in DOMAINS.items():
            concepts[concept][name] = estimator.share(
                f"supplement.concept_yardsticks.{concept}.{name}",
                f"Share of {name} meeting the yardstick of concept {concept}",
                frame, _everything, predicate,
                unresolved_values=yardstick.candidate_values,
            )
    return {
        "unresolved_rule": _YARDSTICK_UNRESOLVED_RULE,
        "concepts": concepts,
        "not_expressible": dict(yardstick.NOT_EXPRESSIBLE),
    }


_YARDSTICK_UNRESOLVED_RULE = (
    "An unresolved field takes only the values its raters gave (passes A, B and, if present, C); "
    "an item is uncertain for a concept only if those values give different answers "
    "(docs/detector_rules_addendum.md, 'Unresolved codes in yardsticks')."
)


# --- Summaries and output ---------------------------------------------------


def _consensus_summary(inputs: _Inputs, sources: dict[str, dict]) -> dict:
    item_ids = list(inputs.frame.item_id)
    total = len(item_ids)
    fields = _resolution_by_field(sources, item_ids, FLAT_FIELDS)
    pass_a, pass_b = inputs.passes["pass_a"].records, inputs.passes["pass_b"].records
    pass_c = inputs.passes["pass_c"]
    disagreeing = disagreement_items(pass_a, pass_b, item_ids)
    third = set(pass_c.records) if pass_c else set()
    return {
        "items": total,
        "items_with_any_unresolved_field": sum(
            any(source == "unresolved" for source in sources[item].values()) for item in item_ids
        ),
        "fields": fields,
        "pass_c": {
            "available": pass_c is not None,
            "items_where_a_and_b_disagree": len(disagreeing),
            "of_which_coded_in_pass_c": len(disagreeing & third),
            "pass_c_items_where_a_and_b_agree": len(third - disagreeing),
        },
    }


def _resolution_by_field(sources: dict[str, dict], item_ids: list, fields: tuple) -> dict:
    """How each field's consensus was reached: counts and shares over all items."""
    total = len(item_ids)
    resolution = {}
    for name in fields:
        counts = Counter(sources[item][name] for item in item_ids)
        resolution[name] = {
            **{kind: counts.get(kind, 0) for kind in ("agreement", "third_pass", "unresolved")},
            **{f"share_{kind}": _num(counts.get(kind, 0) / total)
               for kind in ("agreement", "third_pass", "unresolved")},
        }
    return resolution


def _meta(args: argparse.Namespace, inputs: _Inputs, audit: _Audit | None) -> dict:
    design = inputs.design
    meta = {
        "dataset_sha256": design["dataset"]["sha256"],
        "corpus_rows": design["dataset"]["rows"],
        "sample_items": len(inputs.frame),
        "seed": args.seed,
        "posterior_draws": args.draws,
        "bootstrap_replicates": args.bootstrap,
        "prior": f"Dirichlet, {JEFFREYS} per cell (Jeffreys), per sampled stratum; R is a census",
        "labels_read": {
            name: None if labels is None else {
                "files": labels.files,
                "records_read": labels.lines_read,
                "valid_records": len(labels.records),
            }
            for name, labels in inputs.passes.items()
        },
        "human_rows_read": inputs.human.rows_read if inputs.human else None,
        "music_audit_rows_read": audit.rows_read if audit else None,
        "inputs_present": {
            "pass_a": True,
            "pass_b": True,
            "pass_c": inputs.passes["pass_c"] is not None,
            "human_blind_labels": inputs.human is not None,
            "music_audit": audit is not None,
            "standardization": inputs.standardization is not None,
        },
        "codebook_sha256": _sha256(ROOT / "docs/codebook.md"),
        "decision_rules_sha256": _sha256(ROOT / "docs/decision_rules.md"),
        "decision_rules_addendum_sha256": _sha256(ROOT / "docs/decision_rules_addendum.md"),
        "interval_rule": "95% posterior interval per scenario; published interval is the "
                         "envelope of the unresolved_as_false and unresolved_as_true scenarios",
        "interpretations": list(INTERPRETATIONS),
    }
    if args.timestamp:
        meta["timestamp"] = args.timestamp
    return meta


def _num(value) -> float | None:
    if value is None:
        return None
    value = float(value)
    return round(value, 6) if math.isfinite(value) else None


def _stable_int(text: str) -> int:
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_default(value):
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return _num(value)
    raise TypeError(f"cannot serialise {type(value).__name__}")


if __name__ == "__main__":
    main()
