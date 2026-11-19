"""Apply the cue detectors and concept composites to every comment in the corpus.

Writes under reports/generated/detectors/ (deterministic; run time is printed only):

* comment_concepts.csv: one row per comment, a 0/1 column per written concept.
* pattern_counts.csv: one row per (cue, language, pattern) with the comments it
  matched, zeros included, so dead patterns are visible.
* title_artist_masks.csv: every masked title/artist term per song, with the
  number of comments in which it was masked.
* summary.json: hits per concept, by top-level/reply and by song; skipped
  concepts; cue statuses; boundary opt-outs; masking per song.

Each comment is normalised once and its cues matched once. Comments are handled
one thread at a time so a reply's parent is at hand without keeping the whole
normalised corpus in memory.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

from detectors.composites import NotWrittenYet, ordered
from detectors.context import parent_cid
from detectors.cues import CUES_DIR, load_cues, find_hits, opt_outs
from detectors.normalize import listed_songs, mask_table, normalize

ROOT = Path(__file__).resolve().parent
SCOPES = ("all", "top_level", "reply")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/comments_merged.json")
    parser.add_argument("--cues", type=Path, default=CUES_DIR)
    parser.add_argument("--output", type=Path, default=ROOT / "reports/generated/detectors")
    args = parser.parse_args(argv)
    started = time.perf_counter()

    records = json.loads(args.dataset.read_text(encoding="utf-8"))
    cues = load_cues(args.cues)
    concepts, skipped = _written_concepts()

    flags = {}  # cid -> {concept: bool}
    pattern_hits = Counter()  # (cue, language, index, scope) -> comments matched
    masked_terms = Counter()  # (song, "kind:term") -> comments masked
    masked_kinds = Counter()  # (song, "title" | "artist") -> comments with any such mask
    for members in _threads(records).values():
        handles = {record["author"] for record in members}
        normalized = {
            record["cid"]: normalize(
                record["text"], record["song_title"], record["artists"], record["reply"], handles
            )
            for record in members
        }
        hits = {cid: find_hits(comment, cues) for cid, comment in normalized.items()}
        for record in members:
            cid = record["cid"]
            parent = parent_cid(cid)
            scope = "reply" if record["reply"] else "top_level"
            for key in {(hit.cue, hit.language, hit.index) for hit in hits[cid]}:
                pattern_hits[(*key, scope)] += 1
            for term in normalized[cid].masked:
                masked_terms[(record["song_title"], term)] += 1
            for kind in {term.split(":", 1)[0] for term in normalized[cid].masked}:
                masked_kinds[(record["song_title"], kind)] += 1
            flags[cid] = {
                key: bool(
                    detector(normalized[cid], hits[cid], normalized.get(parent), hits.get(parent, ()))
                )
                for key, detector in concepts.items()
            }

    args.output.mkdir(parents=True, exist_ok=True)
    _write_concepts(args.output / "comment_concepts.csv", records, flags, list(concepts))
    pattern_rows = _pattern_rows(cues, pattern_hits)
    _write_csv(args.output / "pattern_counts.csv", pattern_rows)
    _write_csv(args.output / "title_artist_masks.csv", _mask_rows(records, masked_terms))
    summary = {
        "dataset": {
            "path": _display(args.dataset),
            "sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
            "rows": len(records),
            "top_level_rows": sum(not record["reply"] for record in records),
            "reply_rows": sum(bool(record["reply"]) for record in records),
        },
        "cue_files_sha256": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for cue in cues.values()
            for path in cue.paths
        },
        "cues": {
            cue.name: {
                "status": cue.status,
                "patterns": len(cue.patterns),
                "dead_patterns": sum(
                    row["comments"] == 0 for row in pattern_rows if row["cue"] == cue.name
                ),
            }
            for cue in cues.values()
        },
        "boundary_opt_outs": opt_outs(cues),
        "concepts": {key: _concept_counts(records, flags, key) for key in concepts},
        "skipped_concepts": skipped,
        "masking": _masking_summary(records, masked_kinds, masked_terms),
    }
    (args.output / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
    )

    dead = sum(row["comments"] == 0 for row in pattern_rows)
    print(f"{len(records)} comments, {len(pattern_rows)} patterns ({dead} never match)")
    for key, counts in summary["concepts"].items():
        print(f"  {key}: {counts['all']} (top-level {counts['top_level']}, replies {counts['reply']})")
    print(f"skipped {len(skipped)} concepts without detectors; {len(summary['boundary_opt_outs'])} boundary opt-outs")
    print(f"wrote {args.output}; finished in {time.perf_counter() - started:.1f}s")


def _written_concepts() -> tuple[dict, dict]:
    """Split the registry into written detectors and skipped stubs (with their message)."""
    empty = normalize("")
    written, skipped = {}, {}
    for key, detector in ordered().items():
        try:
            detector(empty, [], None, ())
        except NotWrittenYet as error:
            skipped[key] = str(error)
            continue
        written[key] = detector
    return written, skipped


def _threads(records: list[dict]) -> dict[str, list[dict]]:
    """Records grouped by thread (the top-level cid), parent first, corpus order kept."""
    threads = defaultdict(list)
    for record in records:
        threads[parent_cid(record["cid"]) or record["cid"]].append(record)
    for key, members in threads.items():
        members.sort(key=lambda record: record["cid"] != key)
    return threads


def _write_concepts(path: Path, records: list[dict], flags: dict, keys: list[str]) -> None:
    rows = [
        {
            "cid": record["cid"],
            "song_title": record["song_title"],
            "is_reply": int(bool(record["reply"])),
            **{key: int(flags[record["cid"]][key]) for key in keys},
        }
        for record in records
    ]
    _write_csv(path, rows, ["cid", "song_title", "is_reply", *keys])


def _pattern_rows(cues: dict, pattern_hits: Counter) -> list[dict]:
    rows = []
    for cue in cues.values():
        for pattern in cue.patterns:
            key = (cue.name, pattern.language, pattern.index)
            top, reply = pattern_hits[(*key, "top_level")], pattern_hits[(*key, "reply")]
            rows.append(
                {
                    "cue": cue.name,
                    "status": cue.status,
                    "language": pattern.language,
                    "index": pattern.index,
                    "view": pattern.view,
                    "pattern": pattern.source,
                    "no_boundary": pattern.no_boundary or "",
                    "comments": top + reply,
                    "top_level": top,
                    "reply": reply,
                }
            )
    return rows


def _mask_rows(records: list[dict], masked_terms: Counter) -> list[dict]:
    """The reviewable mask table for the songs in data/youtube_urls.csv (plus any
    song found only in the dataset, as in test fixtures), with corpus counts."""
    songs = listed_songs()
    listed = {title for title, _ in songs}
    songs += sorted({(r["song_title"], r["artists"]) for r in records if r["song_title"] not in listed})
    return [
        {**row, "comments_masked": masked_terms[(row["song_title"], f"{row['kind']}:{row['term']}")]}
        for row in mask_table(songs)
    ]


def _concept_counts(records: list[dict], flags: dict, key: str) -> dict:
    counts = {"all": 0, "top_level": 0, "reply": 0, "by_song": {}}
    for record in records:
        if not flags[record["cid"]][key]:
            continue
        scope = "reply" if record["reply"] else "top_level"
        song = counts["by_song"].setdefault(record["song_title"], dict.fromkeys(SCOPES, 0))
        for bucket in (counts, song):
            bucket["all"] += 1
            bucket[scope] += 1
    return counts


def _masking_summary(records: list[dict], masked_kinds: Counter, masked_terms: Counter) -> dict:
    comments = Counter(record["song_title"] for record in records)
    return {
        song: {
            "comments": comments[song],
            "comments_with_title_masked": masked_kinds[(song, "title")],
            "comments_with_artist_masked": masked_kinds[(song, "artist")],
            "comments_masked_by_term": dict(
                sorted((term, n) for (title, term), n in masked_terms.items() if title == song)
            ),
        }
        for song in sorted(comments)
    }


def _write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    fields = fields or (list(rows[0]) if rows else [])
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _display(path: Path) -> str:
    path = path.resolve()
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name


if __name__ == "__main__":
    main()
