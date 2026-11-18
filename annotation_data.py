"""Load the annotation sample frame and rater labels, validate them, and form consensus codes.

Shared by ``blind_set.py`` and ``estimates.py``. The allowed values below are
those of ``docs/codebook.md`` (codebook-v1); a label record that departs from
them in any way is reported, never repaired.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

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
            problems, record = _parse_line(line, is_reply)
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
    values, sources = {}, {}
    for item_id in item_ids:
        codings = [flatten(p[item_id]) if item_id in p else None for p in (pass_a, pass_b, pass_c)]
        item_values, item_sources = {}, {}
        for name in FLAT_FIELDS:
            a, b, c = (coding[name] if coding else _MISSING for coding in codings)
            if a is not _MISSING and a == b:
                item_values[name], item_sources[name] = a, "agreement"
            elif c is not _MISSING and (c == a or c == b):
                item_values[name], item_sources[name] = c, "third_pass"
            else:
                item_values[name], item_sources[name] = UNRESOLVED, "unresolved"
        values[item_id], sources[item_id] = item_values, item_sources
    return values, sources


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


def _parse_line(line: str, is_reply: dict[str, bool]) -> tuple[list[str], dict | None]:
    try:
        record = json.loads(line)
    except json.JSONDecodeError as error:
        return [f"not valid JSON ({error.msg})"], None
    if not isinstance(record, dict):
        return ["not a JSON object"], None
    keys = set(record)
    if keys != set(LABEL_KEYS):
        missing, extra = sorted(set(LABEL_KEYS) - keys), sorted(keys - set(LABEL_KEYS))
        return [f"keys differ from the codebook (missing {missing}, unexpected {extra})"], record
    item_id = record["item_id"]
    if item_id not in is_reply:
        return [f"item_id {item_id!r} is not in the sample"], None
    errors = label_errors(record, is_reply[item_id])
    return [f"item {item_id}: {error}" for error in errors], record
