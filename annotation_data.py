"""Load the annotation sample frame and rater labels, validate them, and form consensus codes.

Shared by ``blind_set.py`` and ``estimates.py``. The allowed values below are
those of ``docs/codebook.md`` (codebook-v1) and of the five supplement codes in
``docs/codebook_v2_supplement.md``; a label record that departs from them in
any way is reported, never repaired.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import pandas as pd

ROOT = Path(__file__).resolve().parent
ANNOTATION_DIR = ROOT / "annotation"
REGEX_STRATUM = "R"

OBJECT_CODES = ("M", "V", "A", "S", "C", "I", "N")
MODE_CODES = (
    "ARGUE", "EMO", "BODY", "SOCIAL", "FAN", "RESEMBLE", "QUOTE", "REACT", "JOKE", "TALK", "OTHER",
)
MUSIC_LEVELS = ("0", "1", "1L", "2", "3")
ELEMENT_CODES = ("VOICE", "MELODY", "RHYTHM", "INSTR", "HARMONY", "FORM", "LYRICS")
STANCE_CODES = ("POS", "NEG", "MIXED", "NONE")
FORM_CODES = ("BARE", "COPY", "DATED", "INDUSTRY", "CRAFT", "FATIGUE", "MORAL")
RELATION_CODES = ("AGREE", "COUNTER", "DISMISS", "BOTH", "OTHER")
CRITICAL_STANCES = ("NEG", "MIXED")
# docs/decision_rules.md, "Mode families"; rules use the primary mode.
MODE_FAMILIES = {
    "ARGUE": "Argument",
    "EMO": "Release",
    "BODY": "Release",
    "SOCIAL": "Belonging",
    "FAN": "Belonging",
    "RESEMBLE": "Immediate",
    "QUOTE": "Immediate",
    "REACT": "Immediate",
    "JOKE": "Other",
    "TALK": "Other",
    "OTHER": "Other",
}
FAMILY_NAMES = ("Argument", "Release", "Belonging", "Immediate", "Other")

# Keys of one rater output line, exactly as in the codebook's output format.
LABEL_KEYS = (
    "item_id", "language", "unsure", "object", "mode", "mode2", "music", "elements",
    "stance", "form", "attacks_person", "parent_stance", "relation",
)
# Fields on which consensus is formed. ``elements`` is split into one yes/no
# field per code (``el_VOICE`` ...) so each element is resolved separately.
CODED_FIELDS = (
    "object", "mode", "mode2", "music", "stance", "form", "attacks_person",
    "parent_stance", "relation",
)
ELEMENT_FIELDS = tuple(f"el_{code}" for code in ELEMENT_CODES)
FLAT_FIELDS = CODED_FIELDS + ELEMENT_FIELDS

# The supplement codes of docs/codebook_v2_supplement.md. Their labels live in
# ``annotation/labels_v2`` and use the same item_ids and batches as v1.
SOCIAL_KIND_CODES = (
    "ROLLCALL_PROMPT", "ROLLCALL_ANSWER", "ORIGIN", "CAMPAIGN", "FANDOM", "NONE",
)
INDUSTRY_TALK_CODES = (
    "CRITIQUE_THIS", "CRITIQUE_OTHER", "CRITIQUE_GENERAL", "NEUTRAL", "NONE",
)
FORM_TALK_CODES = ("SECTION", "STRUCTURE", "HARMONY", "NONE")
YES_NO = (False, True)
# Allowed values per supplement field; every field is coded for every item.
SUPPLEMENT_VALUES = {
    "distinct": YES_NO,
    "social_kind": SOCIAL_KIND_CODES,
    "industry_talk": INDUSTRY_TALK_CODES,
    "form_talk": FORM_TALK_CODES,
    "voices_pseudo": YES_NO,
}
SUPPLEMENT_FIELDS = tuple(SUPPLEMENT_VALUES)
# Keys of one supplement rater output line, exactly as in the supplement's output format.
SUPPLEMENT_KEYS = ("item_id", "unsure", *SUPPLEMENT_FIELDS)


class _Unresolved:
    """Marker for a field whose consensus could not be formed."""

    def __repr__(self) -> str:
        return "UNRESOLVED"


UNRESOLVED = _Unresolved()


@dataclass
class PassLabels:
    """The valid records of one rater pass, keyed by item_id, and what was wrong with the rest."""

    records: dict[str, dict] = field(default_factory=dict)
    violations: list[str] = field(default_factory=list)
    lines_read: int = 0
    files: int = 0


def load_frame(annotation_dir: Path = ANNOTATION_DIR) -> pd.DataFrame:
    """The sample frame with ``is_reply`` and ``is_trivial`` (no letters in any script) added."""
    frame = pd.read_csv(annotation_dir / "sample_frame.csv", dtype=str, keep_default_na=False)
    frame["weight"] = frame.weight.astype(float)
    frame["is_reply"] = frame.level == "reply"
    frame["is_trivial"] = frame.script_group == "none"
    return frame


def load_strata(annotation_dir: Path = ANNOTATION_DIR) -> dict:
    return json.loads((annotation_dir / "strata.json").read_text(encoding="utf-8"))


def load_items(annotation_dir: Path = ANNOTATION_DIR) -> dict[str, dict]:
    """The rater-facing records (text, parent text, song) keyed by item_id."""
    items = {}
    for path in sorted((annotation_dir / "batches" / "pass_a").glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                items[record["item_id"]] = record
    return items


def load_pass(directory: Path, is_reply: dict[str, bool], complete: bool) -> PassLabels:
    """Read every ``*.jsonl`` file in a pass directory and validate each record.

    ``is_reply`` maps every sampled item_id to its level. Invalid lines and all
    copies of an item coded more than once are left out of ``records``. With
    ``complete`` every sampled item must be coded.
    """
    return _load_jsonl_pass(directory, is_reply, complete, LABEL_KEYS, label_errors)


def load_supplement_pass(directory: Path, is_reply: dict[str, bool], complete: bool) -> PassLabels:
    """``load_pass`` for supplement labels (``docs/codebook_v2_supplement.md``)."""
    return _load_jsonl_pass(directory, is_reply, complete, SUPPLEMENT_KEYS, supplement_label_errors)


def _load_jsonl_pass(
    directory: Path, is_reply: dict[str, bool], complete: bool, keys: tuple,
    errors_of: Callable[[dict, bool], list[str]],
) -> PassLabels:
    result = PassLabels()
    by_item: dict[str, list[tuple[str, dict]]] = {}
    mentioned = set()  # item_ids on any line, valid or not
    for path in sorted(directory.glob("*.jsonl")):
        result.files += 1
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            result.lines_read += 1
            location = f"{directory.name}/{path.name}:{number}"
            problems, record = _parse_line(line, is_reply, keys, errors_of)
            if isinstance(record, dict):
                mentioned.add(record.get("item_id"))
            if problems:
                result.violations += [f"{location}: {problem}" for problem in problems]
            else:
                by_item.setdefault(record["item_id"], []).append((location, record))
    for item_id, copies in by_item.items():
        if len(copies) > 1:
            where = ", ".join(location for location, _ in copies)
            result.violations.append(f"item {item_id} coded {len(copies)} times ({where})")
        else:
            result.records[item_id] = copies[0][1]
    if complete:
        missing = sorted(set(is_reply) - mentioned)
        result.violations += [f"{directory.name}: item {item_id} not coded" for item_id in missing]
    return result


def label_errors(record: dict, is_reply: bool) -> list[str]:
    """Departures from the codebook's allowed values, including its conditional rules.

    Only the coding fields present in ``record`` are checked, so the human
    sheet (which has no ``mode2``, ``language`` or ``unsure``) uses the same rules.
    """
    errors = []

    def check(name: str, value, allowed) -> None:
        if value not in allowed:
            errors.append(f"{name}={value!r} not in {list(allowed)}")

    check("object", record.get("object"), OBJECT_CODES)
    check("mode", record.get("mode"), MODE_CODES)
    if "mode2" in record:
        check("mode2", record["mode2"], (None, *MODE_CODES))
    check("music", record.get("music"), MUSIC_LEVELS)
    elements = record.get("elements")
    if not isinstance(elements, list) or any(e not in ELEMENT_CODES for e in elements):
        errors.append(f"elements={elements!r} is not a list of {list(ELEMENT_CODES)}")
    elif len(set(elements)) != len(elements):
        errors.append(f"elements={elements!r} repeats a code")
    elif record.get("music") == "0" and elements:
        errors.append("elements must be empty when music is '0'")
    stance = record.get("stance")
    check("stance", stance, STANCE_CODES)
    if stance in CRITICAL_STANCES:
        check("form", record.get("form"), FORM_CODES)
    elif record.get("form") is not None:
        errors.append(f"form={record.get('form')!r} must be null unless stance is NEG or MIXED")
    if not isinstance(record.get("attacks_person"), bool):
        errors.append(f"attacks_person={record.get('attacks_person')!r} is not true/false")
    for name, codes in (("parent_stance", STANCE_CODES), ("relation", RELATION_CODES)):
        if is_reply:
            check(name, record.get(name), codes)
        elif record.get(name) is not None:
            errors.append(f"{name}={record.get(name)!r} must be null for a top-level comment")
    if "language" in record:
        language = record["language"]
        if not (language == "und" or (isinstance(language, str) and len(language) == 2
                                      and language.isascii() and language.islower()
                                      and language.isalpha())):
            errors.append(f"language={language!r} is not an ISO 639-1 code or 'und'")
    if "unsure" in record and not isinstance(record["unsure"], bool):
        errors.append(f"unsure={record['unsure']!r} is not true/false")
    return errors


def supplement_label_errors(record: dict, is_reply: bool) -> list[str]:
    """Departures from the supplement's allowed values.

    Every supplement field must be present with an allowed value; the yes/no
    fields must be JSON booleans. ROLLCALL_ANSWER is defined as "a reply under
    such a prompt", so a top-level comment cannot have it. ``unsure`` is checked
    only when present (the human sheet has none).
    """
    errors = []
    for name, allowed in SUPPLEMENT_VALUES.items():
        value = record.get(name)
        if allowed == YES_NO:
            if not isinstance(value, bool):
                errors.append(f"{name}={value!r} is not true/false")
        elif not isinstance(value, str) or value not in allowed:
            errors.append(f"{name}={value!r} not in {list(allowed)}")
    if not is_reply and record.get("social_kind") == "ROLLCALL_ANSWER":
        errors.append("social_kind='ROLLCALL_ANSWER' is only for replies")
    if "unsure" in record and not isinstance(record["unsure"], bool):
        errors.append(f"unsure={record['unsure']!r} is not true/false")
    return errors


def allowed_values(field: str, is_reply: bool) -> tuple:
    """Every value a consensus field (v1 flat field or supplement field) may take for an item."""
    if field.startswith("el_") or field == "attacks_person":
        return (False, True)
    if field in ("parent_stance", "relation") and not is_reply:
        return (None,)
    if field in SUPPLEMENT_VALUES:
        return SUPPLEMENT_VALUES[field]
    return {
        "object": OBJECT_CODES,
        "mode": MODE_CODES,
        "mode2": (None, *MODE_CODES),
        "music": MUSIC_LEVELS,
        "stance": STANCE_CODES,
        "form": (None, *FORM_CODES),
        "parent_stance": STANCE_CODES,
        "relation": RELATION_CODES,
    }[field]


def flatten(record: dict) -> dict:
    """One value per consensus field; each element code becomes a yes/no field."""
    flat = {name: record.get(name) for name in CODED_FIELDS}
    elements = set(record["elements"])
    flat.update({f"el_{code}": code in elements for code in ELEMENT_CODES})
    return flat


def consensus(
    item_ids, pass_a: dict, pass_b: dict, pass_c: dict
) -> tuple[dict[str, dict], dict[str, dict]]:
    """Consensus value and its source for every item and field.

    A = B gives that value ("agreement"). Otherwise a pass C coding that agrees
    with A or B gives that value ("third_pass"). Otherwise the field is
    ``UNRESOLVED``. A pass missing for an item never agrees with anything.
    """
    values, sources, _ = _consensus(item_ids, (pass_a, pass_b, pass_c), flatten, FLAT_FIELDS)
    return values, sources


def consensus_candidates(item_ids, pass_a: dict, pass_b: dict, pass_c: dict) -> dict[str, dict]:
    """The values the passes gave on each field ``consensus`` leaves unresolved.

    ``{item_id: {field: (value, ...)}}``: the distinct values of passes A, B and
    (if it coded the item) C, in that order. Only fields that are unresolved
    appear, and only for items both A and B coded; for an item a pass is missing
    from, nothing is recorded (``yardstick.candidate_values`` then allows every
    value).
    """
    return _consensus(item_ids, (pass_a, pass_b, pass_c), flatten, FLAT_FIELDS)[2]


def supplement_codes(record: dict) -> dict:
    """The five supplement fields of a supplement record (``unsure`` is not a code)."""
    return {name: record[name] for name in SUPPLEMENT_FIELDS}


def supplement_consensus(
    item_ids, pass_a: dict, pass_b: dict, pass_c: dict
) -> tuple[dict[str, dict], dict[str, dict]]:
    """``consensus`` for the supplement fields, by the same rule."""
    passes = (pass_a, pass_b, pass_c)
    values, sources, _ = _consensus(item_ids, passes, supplement_codes, SUPPLEMENT_FIELDS)
    return values, sources


def supplement_candidates(item_ids, pass_a: dict, pass_b: dict, pass_c: dict) -> dict[str, dict]:
    """``consensus_candidates`` for the supplement fields."""
    passes = (pass_a, pass_b, pass_c)
    return _consensus(item_ids, passes, supplement_codes, SUPPLEMENT_FIELDS)[2]


def supplement_disagreement_items(pass_a: dict, pass_b: dict, item_ids) -> set[str]:
    """Items where the supplement passes A and B differ on any field (or either is missing)."""
    return {
        item_id
        for item_id in item_ids
        if item_id not in pass_a
        or item_id not in pass_b
        or supplement_codes(pass_a[item_id]) != supplement_codes(pass_b[item_id])
    }


def _consensus(
    item_ids, passes: tuple[dict, dict, dict], codes_of: Callable[[dict], dict], fields: tuple
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """Consensus values, their sources, and the candidate values of unresolved fields."""
    values, sources, candidates = {}, {}, {}
    for item_id in item_ids:
        codings = [codes_of(p[item_id]) if item_id in p else None for p in passes]
        item_values, item_sources, item_candidates = {}, {}, {}
        for name in fields:
            a, b, c = (coding[name] if coding else _MISSING for coding in codings)
            if a is not _MISSING and a == b:
                item_values[name], item_sources[name] = a, "agreement"
            elif c is not _MISSING and (c == a or c == b):
                item_values[name], item_sources[name] = c, "third_pass"
            else:
                item_values[name], item_sources[name] = UNRESOLVED, "unresolved"
                if a is not _MISSING and b is not _MISSING:
                    item_candidates[name] = _distinct_given(a, b, c)
        values[item_id], sources[item_id] = item_values, item_sources
        candidates[item_id] = item_candidates
    return values, sources, candidates


def _distinct_given(*given) -> tuple:
    """The distinct values among the passes' codings, in pass order (a missing pass gave none)."""
    distinct = []
    for value in given:
        if value is not _MISSING and value not in distinct:
            distinct.append(value)
    return tuple(distinct)


def disagreement_items(pass_a: dict, pass_b: dict, item_ids) -> set[str]:
    """Items where A and B differ on any consensus field (or either pass is missing)."""
    return {
        item_id
        for item_id in item_ids
        if item_id not in pass_a
        or item_id not in pass_b
        or flatten(pass_a[item_id]) != flatten(pass_b[item_id])
    }


_MISSING = object()


def _parse_line(
    line: str, is_reply: dict[str, bool], expected_keys: tuple,
    errors_of: Callable[[dict, bool], list[str]],
) -> tuple[list[str], dict | None]:
    try:
        record = json.loads(line)
    except json.JSONDecodeError as error:
        return [f"not valid JSON ({error.msg})"], None
    if not isinstance(record, dict):
        return ["not a JSON object"], None
    keys = set(record)
    if keys != set(expected_keys):
        missing, extra = sorted(set(expected_keys) - keys), sorted(keys - set(expected_keys))
        return [f"keys differ from the codebook (missing {missing}, unexpected {extra})"], record
    item_id = record["item_id"]
    if item_id not in is_reply:
        return [f"item_id {item_id!r} is not in the sample"], None
    errors = errors_of(record, is_reply[item_id])
    return [f"item {item_id}: {error}" for error in errors], record
