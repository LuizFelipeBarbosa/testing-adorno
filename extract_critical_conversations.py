"""Extract verified critical exchanges and emergent debates into JSON, Markdown, and HTML.

    python extract_critical_conversations.py
    python extract_critical_conversations.py --out-dir /tmp/out

Reads only small tracked files under ``annotation/exchange/``, ``annotation/dialogue/``,
and ``reports/`` (does not require Git LFS ``data/comments_merged.json``), verifies exact
count parity with ``reports/exchange_results.json`` and ``reports/dialogue_results.json``,
and deterministically writes:

  - ``critical_conversations.json`` — structured archive of all 211 agreed critical
    exchanges and all 7 agreed emergent-debate threads (speaker anonymity preserved)
  - ``critical_conversations.md`` — publication-ready reading guide with 14 curated
    multilingual showcases (verbatim quotes + English glosses) and the full index of all
    46 built-in-dialogue critical exchanges
  - ``critical_conversations.html`` — self-contained, zero-dependency interactive explorer
"""

from __future__ import annotations

import argparse
import csv
import html
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT_DIR = ROOT / "reports"

CRITIQUE_CODES: tuple[str, ...] = (
    "SAMENESS",
    "FALSE_DIFFERENCE",
    "PROMOTION",
    "COMMODITY",
    "CONTROL",
    "LABOUR",
    "DEPENDENCE",
)
SYSTEM_CODES: frozenset[str] = frozenset(
    {"PROMOTION", "COMMODITY", "CONTROL", "LABOUR", "DEPENDENCE"}
)
SYSTEM_CODES_EXCL_LABOUR: frozenset[str] = frozenset(
    {"PROMOTION", "COMMODITY", "CONTROL", "DEPENDENCE"}
)

SOURCE_FILES: tuple[str, ...] = (
    "annotation/exchange/exchanges_frame.csv",
    "annotation/exchange/batches/pass_a/*.jsonl",
    "annotation/exchange/labels/pass_a/*.jsonl",
    "annotation/exchange/labels/pass_b/*.jsonl",
    "reports/exchange_results.json",
    "annotation/dialogue/threads_frame.csv",
    "annotation/dialogue/batches/pass_a/*.jsonl",
    "annotation/dialogue/labels/pass_a/*.jsonl",
    "annotation/dialogue/labels/pass_b/*.jsonl",
    "reports/dialogue_results.json",
)

METHODOLOGICAL_CAVEATS: tuple[str, ...] = (
    "Dual-pass coding by one language-model family (pass_a and pass_b): neither the "
    "critical-exchange codings (exchanges-v1) nor the whole-conversation codings "
    "(dialogue-v1) have been audited by a human rater.",
    "Post hoc search floor: the 359 candidate exchanges were gathered by targeted search "
    "groups (a)-(d) across 84,816 comments, not a probability sample; counts are floors "
    "with unknown recall.",
    "Anonymized speakers: every author is replaced by a speaker letter (A, B, C, ...) in "
    "order of first appearance within the coded window, with leading participant handles "
    "rewritten as @A, @B, etc.",
    "Bounded windows on long threads: threads exceeding 40 stored replies in exchanges-v1 "
    "(or 25 in dialogue-v1) were coded as windows; omitted earlier replies are marked "
    "explicitly.",
)


@dataclass(frozen=True)
class ShowcaseSpec:
    """Curated conversation featured in critical_conversations.md."""

    theme_id: str
    theme_title: str
    kind: str  # "exchange" or "dialogue"
    item_id: str
    subtitle: str
    analytical_note: str
    turn_indices: tuple[int, ...] | None = None  # None = full verbatim transcript
    english_gloss: str | None = None


SHOWCASE_SPECS: tuple[ShowcaseSpec, ...] = (
    # Theme I. Label Control & Manufactured Persona
    ShowcaseSpec(
        theme_id="I",
        theme_title="I. Label Control & Manufactured Persona",
        kind="exchange",
        item_id="X156",
        subtitle="Unpacking 'astounding originality' into label direction and pop lineage",
        analytical_note=(
            "A top-level claim of 'astounding originality' triggers four independent critics "
            "who trace the video's imagery to Janet Jackson and Beyoncé while arguing that a "
            "major label crafts the star's persona. In Adorno's terms, the exchange directly "
            "exposes pseudo-individualization—the packaging of standardized formulas as "
            "unique originality."
        ),
        turn_indices=None,
    ),
    ShowcaseSpec(
        theme_id="I",
        theme_title="I. Label Control & Manufactured Persona",
        kind="exchange",
        item_id="X045",
        subtitle="Five-code sustained debate: budget, sponsorship, bots, and label takeover",
        analytical_note=(
            "The richest multi-code exchange in the corpus—agreed in both passes on five "
            "critique codes at once (COMMODITY, CONTROL, FALSE_DIFFERENCE, PROMOTION, "
            "SAMENESS) and coded SUSTAINED. Commenters pivot from debating styling budgets "
            "and directorial 'multidimensionality' to accusing the label of steering an "
            "authentic young dancer into a 'cliche hollywood sex symbol' purely for money, "
            "while fans push back with both arguments and personal jabs."
        ),
        turn_indices=(0, 8, 9, 10, 12, 13, 21, 22, 25, 26, 27, 29, 30, 31),
    ),
    ShowcaseSpec(
        theme_id="I",
        theme_title="I. Label Control & Manufactured Persona",
        kind="exchange",
        item_id="X222",
        subtitle="The 'replacement formula': how labels recycle proven star templates",
        analytical_note=(
            "Sparked by praise that Tate McRae is 'britney coded', speakers debate pop "
            "genealogy back to Janet Jackson before Speaker Y articulates an explicit "
            "political-economic theory of risk-averse standardization: labels reuse an older "
            "star's proven formula on younger acts so they 'don't have to break the bank on "
            "trying to bet on an artist with a sound that may or may not pop off.'"
        ),
        turn_indices=(0, 12, 25, 26, 27, 28, 32, 33),
    ),
    # Theme II. Artist Labour & Industry Exploitation
    ShowcaseSpec(
        theme_id="II",
        theme_title="II. Artist Labour & Industry Exploitation",
        kind="exchange",
        item_id="X184",
        subtitle="Can a parent on set protect a young pop star from the industry?",
        analytical_note=(
            "When Speaker A hopes a mother's presence on set will keep Tate McRae safe, "
            "commenters answer with a miniature history of pop-industry extraction—citing "
            "Debbie Gibson, Amy Winehouse, Britney Spears, Disney child stars, and Justin "
            "Bieber—while Speaker E counters with Taylor Swift and Miley Cyrus. Labour and "
            "exploitation sit outside Adorno's 1941/1945 texts, yet surface repeatedly when "
            "commenters examine who actually controls a star's career."
        ),
        turn_indices=None,
    ),
    ShowcaseSpec(
        theme_id="II",
        theme_title="II. Artist Labour & Industry Exploitation",
        kind="exchange",
        item_id="X214",
        subtitle="Financier vs. beatmaker and songwriter: who gets credit for the hit?",
        analytical_note=(
            "In a compact Spanish exchange, praising streamer-promoter Westcol's 'quality' "
            "draws an immediate labour critique comparing him to major labels (Sony, "
            "Universal) that capture credit for the work of producer Ovy On The Drums and "
            "writer-vocalist Beéle—met with defenders arguing the project would not exist "
            "without his platform and reach."
        ),
        turn_indices=None,
        english_gloss=(
            "A praises Westcol's quality and ideas. B replies that this is like giving all "
            "credit to Sony Music or Universal instead of the people who actually do the "
            "work—Ovy On The Drums and Beéle are the real talent while Westcol only put up "
            "the money and wants the credit. A jokes they only wanted the giveaway prize. "
            "C echoes B (Ovy makes the beat and Beéle writes the song, yet Westcol gets the "
            "praise) with crude mockery. D and E push back personally and with reasons: it "
            "is Westcol's project, and without him listeners would not even know Beéle."
        ),
    ),
    # Theme III. Commodity, Promotion & Commercialism
    ShowcaseSpec(
        theme_id="III",
        theme_title="III. Commodity, Promotion & Commercialism",
        kind="exchange",
        item_id="X172",
        subtitle="Arriving from Rick Beato: overprocessing, TikTok repetition, and E Dorian",
        analytical_note=(
            "Listeners drawn by YouTube music educator Rick Beato simultaneously dissect the "
            "song's harmonic structure (Speaker M works out the chords and E-Dorian inflection "
            "in real time) and indict its industrial promotion—calling it 'SO processed' and "
            "noting how relentlessly pushing clips on TikTok turns an 'ordinary' track into "
            "a hit."
        ),
        turn_indices=(0, 1, 2, 3, 8, 12, 14, 17, 31, 32),
    ),
    ShowcaseSpec(
        theme_id="III",
        theme_title="III. Commodity, Promotion & Commercialism",
        kind="exchange",
        item_id="X181",
        subtitle="'Scratches my brain just right' — Max Martin and data-driven TikTok hits",
        analytical_note=(
            "An ambivalent non-fan marvels at how the track hooks them; replies attribute "
            "the hook to Swedish hitmaker Max Martin, compare it to Modern Talking and Lana "
            "Del Rey, and summarize the business model in one line: 'Welcome to the era where "
            "they use data to make music and improve vizualizations on tiktok.'"
        ),
        turn_indices=(0, 3, 4, 10, 12, 28, 35, 36),
    ),
    # Theme IV. Cross-Cultural Multilingual Exchanges (Korean & Spanish)
    ShowcaseSpec(
        theme_id="IV",
        theme_title="IV. Cross-Cultural Multilingual Exchanges (Korean & Spanish)",
        kind="exchange",
        item_id="X257",
        subtitle="Breaking out of YG's agency mold—or riding its corporate brand? (Korean)",
        analytical_note=(
            "One of the rare critical exchanges that begins in the top-level comment "
            "(first_in: TOP). Korean commenters clash over whether Jennie escaped the rigid "
            "template of a major K-pop agency (YG) or whether her solo success still rests "
            "entirely on YG's training apparatus and corporate branding—intercut with a fan "
            "mobilizing physical album sales for the Hanteo chart."
        ),
        turn_indices=None,
        english_gloss=(
            "A argues Jennie is too versatile to be confined inside a typical Korean major "
            "agency's rigid mold, crediting YG for basic training but celebrating her break "
            "from its formula. B urges Koreans to buy physical albums for a Hanteo platinum "
            "record. C reprimands A for making Korea sound coercive. D agrees with A, citing "
            "higher Pitchfork scores and YG's mismanagement. F and G defend YG as the best "
            "training school that raised GD and Teddy. K, L, and N invert the critique: Jennie "
            "only gets listens because of YG's name value and idol branding—without that "
            "corporate backing, nobody would hear this song. B (citing 2NE1) and O counter "
            "that many big-agency idols fail without individual star power, while P attacks A "
            "personally for criticizing Korean companies."
        ),
    ),
    ShowcaseSpec(
        theme_id="IV",
        theme_title="IV. Cross-Cultural Multilingual Exchanges (Korean & Spanish)",
        kind="exchange",
        item_id="X081",
        subtitle="Formula since Un Verano Sin Ti, TikTok trends, and 'when the checks arrive' (Spanish)",
        analytical_note=(
            "A celebratory 'Hit del año!!!!' meets a sharp Spanish-language critique of "
            "recycled post-2022 formulas and TikTok trend-chasing, followed by personal "
            "dismissals—and then a second critic who turns Bad Bunny's own candor about "
            "commercial checks into an ironic coda on commodification."
        ),
        turn_indices=None,
        english_gloss=(
            "A cheers 'Hit of the year!!!!'. B and C brush it off. D writes that they had "
            "high hopes for the trio, but Bad Bunny is recycling the same formula since Un "
            "Verano Sin Ti—if you set fanaticism aside, everyone knows tracks like this only "
            "blow up on TikTok via a trend. E and F mock D personally ('rest, you pasted the "
            "same comment everywhere'). G adds wryly that D wants non-commercial tracks, "
            "whereas as Bad Bunny himself joked, he plans to sing about serious themes until "
            "the checks arrive and he gets confused."
        ),
    ),
    ShowcaseSpec(
        theme_id="IV",
        theme_title="IV. Cross-Cultural Multilingual Exchanges (Korean & Spanish)",
        kind="exchange",
        item_id="X211",
        subtitle="Immigrant solidarity or multinational marketing? Four-code Spanish debate",
        analytical_note=(
            "A top-level tribute to Bad Bunny's political message for immigrants splits "
            "Spanish-speaking commenters along a classic culture-industry fault line: "
            "defenders celebrate rare Latin American visibility, while critics point to "
            "ticket prices exceeding Mexico's minimum wage, multinational label backing, and "
            "a marketing team engineering anti-establishment credibility."
        ),
        turn_indices=(0, 12, 13, 14, 15, 18, 25, 26, 40, 42, 43, 56),
        english_gloss=(
            "A praises Benito for speaking up for immigrants and Latinos when few in the "
            "genre do. K calls him the product of the most ruthless marketing machine in "
            "music history; L agrees more talented peers exist. M points out his concert "
            "tickets cost more than a minimum wage in Mexico—pure marketing. N dismisses it "
            "as empty virtue signaling. Q notes many artists outside reggaeton have spoken "
            "out for years without multinational label backing. X and Y invoke profit and "
            "elite control; AM mocks 'pro-independence' stars profiting from US capitalism. "
            "When AO insists Bad Bunny is the only one who won't bow to Miami labels, AP "
            "laughs that making young fans believe that is literally what his marketing team "
            "is designed to achieve; BC concludes he only does business for the dollar."
        ),
    ),
    # Theme V. Listener Dependence & Standardization
    ShowcaseSpec(
        theme_id="V",
        theme_title="V. Listener Dependence & Standardization",
        kind="exchange",
        item_id="X246",
        subtitle="'Te ganó la masa': converting a former critic and diagnosing herd conformity (Spanish)",
        analytical_note=(
            "Speaker A recounts switching from hating Bad Bunny to admiring him after his "
            "public speech—a conversion that several commenters diagnose as managed PR and "
            "social conformity ('en la vida todo es un negocio deja de ser un borrego', "
            "'Te gano la masa'). The exchange echoes Adorno's claim that mass-mediated "
            "consensus absorbs even former skeptics."
        ),
        turn_indices=(0, 9, 12, 22, 23, 31, 34, 35, 44, 59),
        english_gloss=(
            "A confesses they used to despise Bad Bunny, but after hearing his speech "
            "defending Latinos, they take their hat off to him. H flags inconsistency "
            "(Latin American anti-colonial pride alongside thanking Zara). K retorts: 'That "
            "was the intention; in life everything is a business, stop being a sheep.' V "
            "argues the Super Bowl presentation was devised by the entertainment industry "
            "managing him, not spontaneously by him. AD ('It's called marketing') and AG "
            "('commercial strategy at the end of the day') reinforce the diagnosis, while "
            "AQ ('The crowd won you over') and BE ('You never hated him on your own judgment, "
            "you only followed what the majority said') turn the critique onto listener "
            "conformity itself."
        ),
    ),
    ShowcaseSpec(
        theme_id="V",
        theme_title="V. Listener Dependence & Standardization",
        kind="exchange",
        item_id="X301",
        subtitle="Corporate K-pop hype, FOMO, and moving on to the next trend",
        analytical_note=(
            "Under an effusive awards-sweep top comment ('Debut of the year / Artist of the "
            "year'), critics call the soundtrack 'generic pop bs', note 'it's all a "
            "corporation', compare it to NewJeans and IVE, and—in Speaker AT's punchline—"
            "describe trend-driven listener dependence almost verbatim as FOMO chasing the "
            "next disposable hit."
        ),
        turn_indices=(0, 12, 24, 43, 46, 47, 48),
    ),
    # Theme VI. Emergent Debates from the Whole-Conversation Sample (dialogue-v1)
    ShowcaseSpec(
        theme_id="VI",
        theme_title="VI. Emergent Debates from the Whole-Conversation Sample",
        kind="dialogue",
        item_id="D124",
        subtitle="Are the vocals real or synthetic? Reasoned two-sided debate with musical detail",
        analytical_note=(
            "One of the 7 agreed emergent BOTH_SIDES debates in the 200-thread stratified "
            "random sample (dialogue-v1)—and one of the rare threads reaching MUSIC = 2. "
            "Neither side holds both positions alone, yet together speakers weigh claims of "
            "auto-tuned synthetic K-pop production against concrete facts about trained "
            "vocalists and songwriter EJAE's training history."
        ),
        turn_indices=None,
    ),
    ShowcaseSpec(
        theme_id="VI",
        theme_title="VI. Emergent Debates from the Whole-Conversation Sample",
        kind="dialogue",
        item_id="D186",
        subtitle="'Unique persona' vs. 'everyday 2000s pop': emergent debate in a fan thread",
        analytical_note=(
            "Also drawn from the 200-thread random conversation sample (agreed emergent "
            "BOTH_SIDES debate + SAMENESS critique). Comparing Tate McRae's 'Sports car' to "
            "Sabrina Carpenter's 'Espresso', Speaker P claims Espresso is 'over generalized "
            "pop' while Sports car has a 'unique persona'—only for Speaker Q to deflate "
            "that distinction calmly from inside fandom: 'sports car is literally just your "
            "everyday 2000s inspired pop song. I love both...'"
        ),
        turn_indices=None,
    ),
)


def _load_jsonl_dir(directory: Path, id_key: str) -> dict[str, dict[str, Any]]:
    """Load every *.jsonl file in ``directory`` keyed by ``id_key``."""
    records: dict[str, dict[str, Any]] = {}
    for path in sorted(directory.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            records[record[id_key]] = record
    return records


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _as_bool(raw: str) -> bool:
    return raw.strip().lower() == "true"


def _is_emergent_exchange(label: dict[str, Any]) -> bool:
    return bool(set(label["critique"]) - set(label["single_critique"]))


def _is_built_in_dialogue(label: dict[str, Any]) -> bool:
    return _is_emergent_exchange(label) or label["development"] == "EXTENDED_OTHER"


def _is_system_critique(label: dict[str, Any]) -> bool:
    return bool(set(label["critique"]) & SYSTEM_CODES)


def _is_system_excl_labour(label: dict[str, Any]) -> bool:
    return bool(set(label["critique"]) & SYSTEM_CODES_EXCL_LABOUR)


def _agreed_value(val_a: str, val_b: str) -> str:
    return val_a if val_a == val_b else "UNRESOLVED"


def _sort_codes(codes: set[str] | list[str]) -> list[str]:
    order = {code: idx for idx, code in enumerate(CRITIQUE_CODES)}
    return sorted(codes, key=lambda code: order.get(code, len(order)))


def load_extracted_data(root: Path = ROOT) -> dict[str, Any]:
    """Load, join, and verify all 211 critical exchanges and 7 emergent debates."""
    ex_dir = root / "annotation" / "exchange"
    dlg_dir = root / "annotation" / "dialogue"
    ex_results = json.loads((root / "reports" / "exchange_results.json").read_text(encoding="utf-8"))
    dlg_results = json.loads((root / "reports" / "dialogue_results.json").read_text(encoding="utf-8"))

    ex_frame = _read_csv_rows(ex_dir / "exchanges_frame.csv")
    ex_batches = _load_jsonl_dir(ex_dir / "batches" / "pass_a", "exchange_id")
    ex_pass_a = _load_jsonl_dir(ex_dir / "labels" / "pass_a", "exchange_id")
    ex_pass_b = _load_jsonl_dir(ex_dir / "labels" / "pass_b", "exchange_id")

    # Compute full-frame counts over all 359 exchanges to verify parity with exchange_results.json
    all_ids = [row["exchange_id"] for row in ex_frame]
    code_counts_both = {
        code: sum(
            code in ex_pass_a[eid]["critique"] and code in ex_pass_b[eid]["critique"]
            for eid in all_ids
        )
        for code in CRITIQUE_CODES
    }
    counts = {
        "exchanges_in_frame": len(ex_frame),
        "exchanges_coded_both": sum(eid in ex_pass_a and eid in ex_pass_b for eid in all_ids),
        "critical_exchanges_both_passes": sum(
            bool(ex_pass_a[eid]["critique"]) and bool(ex_pass_b[eid]["critique"]) for eid in all_ids
        ),
        "critical_exchanges_either_pass": sum(
            bool(ex_pass_a[eid]["critique"]) or bool(ex_pass_b[eid]["critique"]) for eid in all_ids
        ),
        "system_critique_both_passes": sum(
            _is_system_critique(ex_pass_a[eid]) and _is_system_critique(ex_pass_b[eid])
            for eid in all_ids
        ),
        "system_critique_either_pass": sum(
            _is_system_critique(ex_pass_a[eid]) or _is_system_critique(ex_pass_b[eid])
            for eid in all_ids
        ),
        "system_critique_excluding_labour_both_passes": sum(
            _is_system_excl_labour(ex_pass_a[eid]) and _is_system_excl_labour(ex_pass_b[eid])
            for eid in all_ids
        ),
        "built_in_dialogue_both_passes": sum(
            _is_built_in_dialogue(ex_pass_a[eid]) and _is_built_in_dialogue(ex_pass_b[eid])
            for eid in all_ids
        ),
        "built_in_dialogue_either_pass": sum(
            _is_built_in_dialogue(ex_pass_a[eid]) or _is_built_in_dialogue(ex_pass_b[eid])
            for eid in all_ids
        ),
        "solo_voice_both_passes": sum(
            ex_pass_a[eid]["critics"] == "1" and ex_pass_b[eid]["critics"] == "1" for eid in all_ids
        ),
        "critics_2_both_passes": sum(
            ex_pass_a[eid]["critics"] == "2" and ex_pass_b[eid]["critics"] == "2" for eid in all_ids
        ),
        "critics_3_both_passes": sum(
            ex_pass_a[eid]["critics"] == "3" and ex_pass_b[eid]["critics"] == "3" for eid in all_ids
        ),
        "emergent_critique_both_passes": sum(
            _is_emergent_exchange(ex_pass_a[eid]) and _is_emergent_exchange(ex_pass_b[eid])
            for eid in all_ids
        ),
        "arises_in_reply_both_passes": sum(
            ex_pass_a[eid]["first_in"] == "REPLY" and ex_pass_b[eid]["first_in"] == "REPLY"
            for eid in all_ids
        ),
        "response_reasons_both_passes": sum(
            ex_pass_a[eid]["response"] == "REASONS" and ex_pass_b[eid]["response"] == "REASONS"
            for eid in all_ids
        ),
        "response_personal_both_passes": sum(
            ex_pass_a[eid]["response"] == "PERSONAL" and ex_pass_b[eid]["response"] == "PERSONAL"
            for eid in all_ids
        ),
        "response_both_both_passes": sum(
            ex_pass_a[eid]["response"] == "BOTH" and ex_pass_b[eid]["response"] == "BOTH"
            for eid in all_ids
        ),
        "critique_codes_both_passes": code_counts_both,
    }

    # Build the 211 agreed critical exchanges sorted by exchange_id
    critical_exchanges: list[dict[str, Any]] = []
    for row in sorted(ex_frame, key=lambda r: r["exchange_id"]):
        eid = row["exchange_id"]
        la, lb = ex_pass_a[eid], ex_pass_b[eid]
        if not (la["critique"] and lb["critique"]):
            continue
        batch = ex_batches[eid]
        codes_a = _sort_codes(la["critique"])
        codes_b = _sort_codes(lb["critique"])
        codes_both = _sort_codes(set(codes_a) & set(codes_b))
        codes_either = _sort_codes(set(codes_a) | set(codes_b))
        critical_exchanges.append(
            {
                "exchange_id": eid,
                "parent_cid": row["parent_cid"],
                "song_title": batch["song_title"],
                "artists": batch["artists"],
                "stored_replies": int(row["stored_replies"]),
                "window_start": int(row["window_start"]),
                "window_end": int(row["window_end"]),
                "replies_shown": int(row["replies_shown"]),
                "whole_thread": _as_bool(row["whole_thread"]),
                "is_conversation_thread": _as_bool(row["is_conversation_thread"]),
                "critique_codes_both": codes_both,
                "critique_codes_either": codes_either,
                "critique_pass_a": codes_a,
                "critique_pass_b": codes_b,
                "is_system_critique": _is_system_critique(la) and _is_system_critique(lb),
                "built_in_dialogue": _is_built_in_dialogue(la) and _is_built_in_dialogue(lb),
                "built_in_dialogue_either": _is_built_in_dialogue(la) or _is_built_in_dialogue(lb),
                "solo_voice": la["critics"] == "1" and lb["critics"] == "1",
                "development_pass_a": la["development"],
                "development_pass_b": lb["development"],
                "first_in": _agreed_value(la["first_in"], lb["first_in"]),
                "response_pass_a": la["response"],
                "response_pass_b": lb["response"],
                "response_agreed": _agreed_value(la["response"], lb["response"]),
                "critics_pass_a": la["critics"],
                "critics_pass_b": lb["critics"],
                "exchange_shape": _agreed_value(la["exchange"], lb["exchange"]),
                "exchange_shape_pass_a": la["exchange"],
                "exchange_shape_pass_b": lb["exchange"],
                "comments": batch["comments"],
            }
        )

    # Load dialogue threads and extract the 7 agreed emergent BOTH_SIDES debates
    dlg_frame = _read_csv_rows(dlg_dir / "threads_frame.csv")
    dlg_batches = _load_jsonl_dir(dlg_dir / "batches" / "pass_a", "thread_id")
    dlg_pass_a = _load_jsonl_dir(dlg_dir / "labels" / "pass_a", "thread_id")
    dlg_pass_b = _load_jsonl_dir(dlg_dir / "labels" / "pass_b", "thread_id")

    emergent_debates: list[dict[str, Any]] = []
    for row in sorted(dlg_frame, key=lambda r: r["thread_id"]):
        tid = row["thread_id"]
        la, lb = dlg_pass_a[tid], dlg_pass_b[tid]
        is_emergent_a = la["thread_reasons"] == "BOTH_SIDES" and la["single_reasons"] != "BOTH_SIDES"
        is_emergent_b = lb["thread_reasons"] == "BOTH_SIDES" and lb["single_reasons"] != "BOTH_SIDES"
        if not (is_emergent_a and is_emergent_b):
            continue
        batch = dlg_batches[tid]
        emergent_debates.append(
            {
                "thread_id": tid,
                "parent_cid": row["parent_cid"],
                "song_title": batch["song_title"],
                "artists": batch["artists"],
                "stratum": row["stratum"],
                "stored_replies": int(row["stored_replies"]),
                "replies_shown": int(row["replies_shown"]),
                "truncated": _as_bool(row["truncated"]),
                "topic": _agreed_value(la["topic"], lb["topic"]),
                "pass_a": {k: v for k, v in la.items() if k != "thread_id"},
                "pass_b": {k: v for k, v in lb.items() if k != "thread_id"},
                "comments": batch["comments"],
            }
        )

    counts["dialogue_threads_sampled"] = len(dlg_frame)
    counts["emergent_debates_both_passes"] = len(emergent_debates)

    # Strict parity verification against stored official report JSONs
    _verify_count_parity(counts, critical_exchanges, emergent_debates, ex_results, dlg_results)

    return {
        "meta": {
            "title": "Testing Adorno — Critical Conversations Archive",
            "source_files": list(SOURCE_FILES),
            "counts": counts,
            "methodological_caveats": list(METHODOLOGICAL_CAVEATS),
        },
        "critical_exchanges": critical_exchanges,
        "emergent_debates": emergent_debates,
    }


def _verify_count_parity(
    counts: dict[str, Any],
    critical_exchanges: list[dict[str, Any]],
    emergent_debates: list[dict[str, Any]],
    ex_results: dict[str, Any],
    dlg_results: dict[str, Any],
) -> None:
    """Assert exact parity between extracted counts and stored reports/*.json."""
    ind = ex_results["counts"]["indicators"]
    checks = [
        ("critical_exchanges_both_passes", counts["critical_exchanges_both_passes"], ind["critical_exchange"]["exchanges_both_passes"]),
        ("critical_exchanges list length", len(critical_exchanges), ind["critical_exchange"]["exchanges_both_passes"]),
        ("critical_exchanges_either_pass", counts["critical_exchanges_either_pass"], ind["critical_exchange"]["exchanges_either_pass"]),
        ("system_critique_both_passes", counts["system_critique_both_passes"], ind["system_critique"]["exchanges_both_passes"]),
        ("system_critique in list", sum(x["is_system_critique"] for x in critical_exchanges), ind["system_critique"]["exchanges_both_passes"]),
        ("system_critique_excluding_labour_both_passes", counts["system_critique_excluding_labour_both_passes"], ind["system_critique_excluding_labour"]["exchanges_both_passes"]),
        ("built_in_dialogue_both_passes", counts["built_in_dialogue_both_passes"], ind["built_in_dialogue"]["exchanges_both_passes"]),
        ("built_in_dialogue in list", sum(x["built_in_dialogue"] for x in critical_exchanges), ind["built_in_dialogue"]["exchanges_both_passes"]),
        ("built_in_dialogue_either_pass", counts["built_in_dialogue_either_pass"], ind["built_in_dialogue"]["exchanges_either_pass"]),
        ("built_in_dialogue_either in list", sum(x["built_in_dialogue_either"] for x in critical_exchanges), ind["built_in_dialogue"]["exchanges_either_pass"]),
        ("solo_voice_both_passes", counts["solo_voice_both_passes"], ind["critics_1"]["exchanges_both_passes"]),
        ("solo_voice in list", sum(x["solo_voice"] for x in critical_exchanges), ind["critics_1"]["exchanges_both_passes"]),
        ("emergent_critique_both_passes", counts["emergent_critique_both_passes"], ind["emergent"]["exchanges_both_passes"]),
        ("arises_in_reply_both_passes", counts["arises_in_reply_both_passes"], ind["arises_in_reply"]["exchanges_both_passes"]),
        ("response_reasons_both_passes", counts["response_reasons_both_passes"], ind["response_REASONS"]["exchanges_both_passes"]),
        ("response_personal_both_passes", counts["response_personal_both_passes"], ind["response_PERSONAL"]["exchanges_both_passes"]),
        ("response_both_both_passes", counts["response_both_both_passes"], ind["response_BOTH"]["exchanges_both_passes"]),
        ("emergent_debates_both_passes", len(emergent_debates), dlg_results["headline"]["estimates"]["emergent_argument"]["unresolved_as_false"]["numerator"]),
    ]
    for code in CRITIQUE_CODES:
        checks.append(
            (
                f"critique_{code}",
                counts["critique_codes_both_passes"][code],
                ind[f"critique_{code}"]["exchanges_both_passes"],
            )
        )
    mismatches = [f"{name}: extracted {got} != report {exp}" for name, got, exp in checks if got != exp]
    if mismatches:
        raise ValueError("Count parity mismatch against reports/*.json:\n  " + "\n  ".join(mismatches))


# --- Markdown Reading Guide ----------------------------------------------------


def _fmt_pair(val_a: str, val_b: str) -> str:
    return val_a if val_a == val_b else f"{val_a} / {val_b}"


def _format_comment_blockquote(speaker: str, text: str) -> list[str]:
    """Render one comment verbatim inside a Markdown blockquote without altering any text."""
    raw_lines = text.splitlines() if text else [""]
    lines = [f"> **{speaker}:** {raw_lines[0]}"]
    for extra in raw_lines[1:]:
        lines.append(f"> {extra}" if extra else ">")
    return lines


def _render_verbatim_turns(
    comments: list[dict[str, Any]], turn_indices: tuple[int, ...] | None
) -> list[str]:
    """Render either the full verbatim transcript or selected verbatim turns with gap notes."""
    out: list[str] = []
    if turn_indices is None:
        for entry in comments:
            if "omitted" in entry:
                out.append(f"> *[… {entry['omitted']} earlier replies omitted in coded window …]*")
            else:
                out.extend(_format_comment_blockquote(entry["speaker"], entry["text"]))
            out.append(">")
        if out and out[-1] == ">":
            out.pop()
        return out

    prev_idx: int | None = None
    for idx in turn_indices:
        if prev_idx is not None and idx > prev_idx + 1:
            skipped_entries = comments[prev_idx + 1 : idx]
            omitted_count = sum(e["omitted"] if "omitted" in e else 1 for e in skipped_entries)
            noun = "reply" if omitted_count == 1 else "replies"
            out.append(f"> *[… {omitted_count} {noun} skipped in excerpt …]*")
            out.append(">")
        entry = comments[idx]
        if "omitted" in entry:
            out.append(f"> *[… {entry['omitted']} earlier replies omitted in coded window …]*")
        else:
            out.extend(_format_comment_blockquote(entry["speaker"], entry["text"]))
        out.append(">")
        prev_idx = idx
    if prev_idx is not None and prev_idx < len(comments) - 1:
        remaining = len(comments) - 1 - prev_idx
        noun = "reply" if remaining == 1 else "replies"
        out.append(f"> *[… {remaining} further {noun} in coded window; see full transcript in `critical_conversations.html` …]*")
    elif out and out[-1] == ">":
        out.pop()
    return out


def _count_comments(entries: list[dict[str, Any]]) -> int:
    return sum("text" in entry for entry in entries)


def render_markdown(payload: dict[str, Any]) -> str:
    """Build the publication-ready Markdown reading guide."""
    counts = payload["meta"]["counts"]
    by_eid = {item["exchange_id"]: item for item in payload["critical_exchanges"]}
    by_tid = {item["thread_id"]: item for item in payload["emergent_debates"]}

    lines: list[str] = [
        "# Critical Conversations in the Corpus",
        "",
        "Numbers show how rarely YouTube commenters challenge the music industry; reading the "
        "actual exchanges shows what that critique sounds like when it does appear across "
        "English, Spanish, and Korean comment sections.",
        "",
        "This reading guide curates **14 standout verbatim conversations** drawn directly from "
        "the dual-pass coded batches—12 from the post hoc critical-exchanges follow-up "
        "(`exchanges-v1`, 211 agreed critical exchanges out of 359 candidate exchanges) and 2 "
        "from the pre-specified whole-conversation sample (`dialogue-v1`, 7 agreed emergent "
        "two-sided debates out of 200 stratified conversation threads)—followed by the complete "
        "index of all **46** built-in-dialogue critical exchanges.",
        "",
        "- **Interactive browser (all 211 exchanges + 7 emergent debates):** "
        "[`reports/critical_conversations.html`](critical_conversations.html)",
        "- **Machine-readable full archive:** "
        "[`reports/critical_conversations.json`](critical_conversations.json)",
        "- **Full quantitative verdicts & methodology:** "
        "[`reports/findings.md`](findings.md) · [`article/adorno-culture-industry-youtube.md`](../article/adorno-culture-industry-youtube.md)",
        "",
        "> **Methodological Caveat**",
        "> - **Dual-pass LLM coding, no human check:** Both the critical-exchange (`exchanges-v1`) "
        "and whole-conversation (`dialogue-v1`) labels were produced by two independent passes of "
        "one language-model family (`pass_a`, `pass_b`). Unlike the main sample, MUSIC audit, "
        "circularity check, and rare-concept floors, these conversation codings have **not** been "
        "audited by a human rater.",
        "> - **Search floor with unknown recall:** The 359 candidate exchanges come from a post "
        "hoc targeted search across 84,816 comments (groups a–d), not a probability sample; "
        "counts are lower-bound search floors.",
        "> - **Anonymized speakers & bounded windows:** Every speaker is anonymized to a "
        "speaker letter (`A`, `B`, `C`, …) in order of first appearance within the coded window, "
        "with leading in-window mentions rewritten as `@A`, `@B`, etc. (handles of users who speak "
        "only outside the coded window remain untouched inside the quoted text). "
        "Every transcript below is printed **verbatim** from the coded batch files without "
        "altering spelling, punctuation, or emojis.",
        "",
        "---",
        "",
        "## Summary Metrics",
        "",
        "Exact counts matching [`reports/exchange_results.json`](exchange_results.json) and "
        "[`reports/dialogue_results.json`](dialogue_results.json):",
        "",
        "| Study & Indicator | Both Passes | Either Pass | Definition |",
        "|---|---:|---:|---|",
        f"| **Candidate exchanges coded (`exchanges-v1`)** | {counts['exchanges_coded_both']} | {counts['exchanges_coded_both']} | Targeted candidate exchanges across 288 threads |",
        f"| **Critical exchanges** | **{counts['critical_exchanges_both_passes']}** | {counts['critical_exchanges_either_pass']} | `critique` non-empty |",
        f"| — System critique | **{counts['system_critique_both_passes']}** | {counts['system_critique_either_pass']} | `PROMOTION`, `COMMODITY`, `CONTROL`, `LABOUR`, or `DEPENDENCE` (`{counts['system_critique_excluding_labour_both_passes']}` excluding `LABOUR`) |",
        f"| — Built in dialogue | **{counts['built_in_dialogue_both_passes']}** | {counts['built_in_dialogue_either_pass']} | Emergent critique (`0`) or `development = EXTENDED_OTHER` (`46` both / `55` either) |",
        f"| — Solo critic (`critics = 1`) | **{counts['solo_voice_both_passes']}** | 165 | Exactly one speaker voices critique (`2` critics: {counts['critics_2_both_passes']}; `3+` critics: {counts['critics_3_both_passes']}) |",
        f"| — Arises inside a reply (`first_in = REPLY`) | **{counts['arises_in_reply_both_passes']}** | 206 | First critique appears in a reply rather than the top-level comment (`TOP`: 15) |",
        f"| — Emergent critique | **{counts['emergent_critique_both_passes']}** | 0 | Exchange-level code not present in any single comment |",
        f"| — Rejected: Personal / Both / Reasons only | **{counts['response_personal_both_passes']} / {counts['response_both_both_passes']} / {counts['response_reasons_both_passes']}** | 31 / 30 / 25 | ≥ 45 personal or mixed rejections vs. ≥ 16 reasons-only rejections |",
        f"| **Conversation threads sampled (`dialogue-v1`)** | {counts['dialogue_threads_sampled']} | {counts['dialogue_threads_sampled']} | Stratified sample of 939 conversation threads (≥ 3 replies, ≥ 2 reply authors, ≥ 1 repeat speaker) |",
        f"| — Emergent two-sided debates (`BOTH_SIDES`) | **{counts['emergent_debates_both_passes']}** | 8 | `thread_reasons = BOTH_SIDES` and `single_reasons != BOTH_SIDES` |",
        "",
        "**Critique codes inside the 211 agreed critical exchanges (both passes):** "
        + ", ".join(
            f"`{code}` ({counts['critique_codes_both_passes'][code]})" for code in CRITIQUE_CODES
        )
        + ".",
        "",
        "---",
        "",
        "## Curated Showcase (14 Conversations)",
        "",
    ]

    current_theme: str | None = None
    for idx, spec in enumerate(SHOWCASE_SPECS, start=1):
        if spec.theme_title != current_theme:
            current_theme = spec.theme_title
            lines.extend([f"### {spec.theme_title}", ""])

        if spec.kind == "exchange":
            item = by_eid[spec.item_id]
            codes_both = item["critique_codes_both"]
            extra_one_pass = [c for c in item["critique_codes_either"] if c not in codes_both]
            codes_str = ", ".join(f"`{c}`" for c in codes_both)
            if extra_one_pass:
                codes_str += " *(1 pass only: " + ", ".join(f"`{c}`" for c in extra_one_pass) + ")*"
            n_comments = _count_comments(item["comments"])
            scope = (
                f"Full verbatim thread, {n_comments} comments"
                if spec.turn_indices is None and item["whole_thread"]
                else (
                    f"Verbatim key excerpt: {len(spec.turn_indices)} of {n_comments} comments shown; "
                    + (
                        "whole thread"
                        if item["whole_thread"]
                        else f"window replies {item['window_start']}–{item['window_end']} of {item['stored_replies']}"
                    )
                    if spec.turn_indices is not None
                    else f"Full coded window, {n_comments} comments"
                )
            )
            dev_str = _fmt_pair(item["development_pass_a"], item["development_pass_b"])
            resp_str = _fmt_pair(item["response_pass_a"], item["response_pass_b"])
            critics_str = _fmt_pair(item["critics_pass_a"], item["critics_pass_b"])
            shape_str = _fmt_pair(item["exchange_shape_pass_a"], item["exchange_shape_pass_b"])
            meta_line = (
                f"**Codes:** {codes_str} · **Development:** `{dev_str}` · "
                f"**First in:** `{item['first_in']}` · **Response:** `{resp_str}` · "
                f"**Critics:** `{critics_str}` · **Shape:** `{shape_str}`"
            )
            title_song = f"*{item['song_title']}* — {item['artists']}"
            comments = item["comments"]
        else:
            item = by_tid[spec.item_id]
            pa, pb = item["pass_a"], item["pass_b"]
            scope = f"Full verbatim thread, {_count_comments(item['comments'])} comments"
            topic_str = _fmt_pair(pa["topic"], pb["topic"])
            manner_str = _fmt_pair(pa["manner"], pb["manner"])
            music_str = _fmt_pair(pa["thread_music"], pb["thread_music"])
            shape_str = _fmt_pair(pa["exchange"], pb["exchange"])
            crit_codes = sorted(set(pa["thread_critique"]) & set(pb["thread_critique"]))
            crit_str = ", ".join(f"`{c}`" for c in crit_codes) if crit_codes else "`NONE`"
            meta_line = (
                f"**Emergent debate (`BOTH_SIDES`):** `single_reasons = {_fmt_pair(pa['single_reasons'], pb['single_reasons'])}` · "
                f"**Topic:** `{topic_str}` · **Manner:** `{manner_str}` · "
                f"**Music:** `{music_str}` · **Critique:** {crit_str} · **Shape:** `{shape_str}`"
            )
            title_song = f"*{item['song_title']}* — {item['artists']}"
            comments = item["comments"]

        lines.extend(
            [
                f"#### {idx}. `{spec.item_id}` — {title_song}",
                f"*{spec.subtitle}* — {scope}",
                "",
                meta_line,
                "",
                spec.analytical_note,
                "",
            ]
        )
        lines.extend(_render_verbatim_turns(comments, spec.turn_indices))
        lines.append("")
        if spec.english_gloss:
            lines.extend([f"> **[English gloss]** {spec.english_gloss}", ""])

    # Section: All 7 Agreed Emergent Debates
    lines.extend(
        [
            "---",
            "",
            "## All 7 Agreed Emergent Debates (`dialogue-v1`)",
            "",
            "In the 200-thread stratified conversation sample, **0** threads showed emergent "
            "critique, **0** agreed threads showed emergent musical specificity, and **7** agreed "
            "threads reached two-sided reasoned debate (`thread_reasons = BOTH_SIDES` while no "
            "single comment argued both sides):",
            "",
            "| Thread ID | Song | Topic | Manner | Thread Music | Thread Critique | Shape | Comments |",
            "|---|---|---|---|---|---|---|---:|",
        ]
    )
    for item in payload["emergent_debates"]:
        pa, pb = item["pass_a"], item["pass_b"]
        crit_codes = sorted(set(pa["thread_critique"]) & set(pb["thread_critique"]))
        crit_cell = ", ".join(f"`{c}`" for c in crit_codes) if crit_codes else "—"
        lines.append(
            f"| `{item['thread_id']}` | {item['song_title']} | "
            f"`{_fmt_pair(pa['topic'], pb['topic'])}` | "
            f"`{_fmt_pair(pa['manner'], pb['manner'])}` | "
            f"`{_fmt_pair(pa['thread_music'], pb['thread_music'])}` | "
            f"{crit_cell} | `{_fmt_pair(pa['exchange'], pb['exchange'])}` | "
            f"{_count_comments(item['comments'])} |"
        )

    # Section: Complete Index Table of all 46 Built-in-Dialogue Critical Exchanges
    bid_items = [item for item in payload["critical_exchanges"] if item["built_in_dialogue"]]
    lines.extend(
        [
            "",
            "---",
            "",
            f"## Complete Index of All {len(bid_items)} Built-in-Dialogue Critical Exchanges",
            "",
            "Every exchange where both coding passes agreed that a second speaker developed or "
            "extended an earlier critique (`development = EXTENDED_OTHER` in both passes). Full "
            "speaker-lettered transcripts for all 46—and all 211 critical exchanges—are "
            "searchable in [`critical_conversations.html`](critical_conversations.html) and "
            "[`critical_conversations.json`](critical_conversations.json).",
            "",
            "| ID | Song | Critique Codes (Both Passes) | Response | Scope | First In | Critics |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    for item in bid_items:
        codes_cell = ", ".join(f"`{c}`" for c in item["critique_codes_both"])
        extra = [c for c in item["critique_codes_either"] if c not in item["critique_codes_both"]]
        if extra:
            codes_cell += " *(+" + ", ".join(f"`{c}`" for c in extra) + " 1p)*"
        resp_cell = _fmt_pair(item["response_pass_a"], item["response_pass_b"])
        scope_cell = (
            "Whole"
            if item["whole_thread"]
            else f"Window ({item['window_start']}–{item['window_end']}/{item['stored_replies']})"
        )
        critics_cell = _fmt_pair(item["critics_pass_a"], item["critics_pass_b"])
        lines.append(
            f"| `{item['exchange_id']}` | {item['song_title']} | {codes_cell} | "
            f"`{resp_cell}` | {scope_cell} | `{item['first_in']}` | `{critics_cell}` |"
        )

    lines.append("")
    return "\n".join(lines)


# --- Self-Contained Interactive HTML Explorer ----------------------------------


def _safe_json_for_script(data: Any) -> str:
    """Serialize JSON safe to embed inside an HTML <script> tag (zero XSS)."""
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return (
        raw.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def render_html(payload: dict[str, Any]) -> str:
    """Render a sleek, zero-dependency single-file interactive HTML explorer."""
    counts = payload["meta"]["counts"]
    safe_data = _safe_json_for_script(payload)

    stat_chips = (
        (str(counts["critical_exchanges_both_passes"]), "Critical exchanges"),
        (str(counts["built_in_dialogue_both_passes"]), "Built in dialogue"),
        (str(counts["system_critique_both_passes"]), "System critique"),
        (str(counts["solo_voice_both_passes"]), "Solo critic"),
        (str(counts["emergent_debates_both_passes"]), "Emergent debates"),
    )
    stats_html = "\n".join(
        f'      <div class="stat-chip"><span class="stat-num">{html.escape(num)}</span>'
        f'<span class="stat-label">{html.escape(lbl)}</span></div>'
        for num, lbl in stat_chips
    )

    code_pills_html = "\n".join(
        f'          <button type="button" class="code-pill{" is-system" if code in SYSTEM_CODES else ""}" '
        f'data-code="{html.escape(code)}" aria-pressed="false">'
        f'{html.escape(code)} <span class="pill-count">{counts["critique_codes_both_passes"][code]}</span></button>'
        for code in CRITIQUE_CODES
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Testing Adorno — Critical Conversations Explorer</title>
<style>
  :root {{
    --bg: #fafafa;
    --card: #ffffff;
    --ink: #0b0b0b;
    --secondary: #52514e;
    --hairline: #e4e3df;
    --muted: #b7b5ae;
    --blue: #2a78d6;
    --blue-soft: #edf4fc;
    --orange: #eb6834;
    --orange-soft: #fdf1eb;
    --neutral-soft: #f2f1ed;
    --radius: 10px;
    --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-sans);
    line-height: 1.55;
    -webkit-font-smoothing: antialiased;
  }}
  .page {{
    max-width: 1040px;
    margin: 0 auto;
    padding: 32px 20px 64px;
  }}
  header.hero {{
    border-bottom: 1px solid var(--hairline);
    padding-bottom: 24px;
    margin-bottom: 20px;
  }}
  .eyebrow {{
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--blue);
    margin: 0 0 8px;
  }}
  h1 {{
    font-size: clamp(26px, 4vw, 34px);
    line-height: 1.15;
    letter-spacing: -0.02em;
    margin: 0 0 10px;
  }}
  .subtitle {{
    color: var(--secondary);
    font-size: 15px;
    max-width: 760px;
    margin: 0 0 18px;
  }}
  .stats-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
  }}
  .stat-chip {{
    background: var(--card);
    border: 1px solid var(--hairline);
    border-radius: 8px;
    padding: 8px 14px;
    display: inline-flex;
    align-items: baseline;
    gap: 8px;
  }}
  .stat-num {{
    font-weight: 700;
    font-size: 18px;
    font-variant-numeric: tabular-nums;
    color: var(--ink);
  }}
  .stat-label {{
    font-size: 12.5px;
    color: var(--secondary);
  }}
  .caveat-box {{
    background: var(--orange-soft);
    border: 1px solid #f5cdb9;
    border-left: 4px solid var(--orange);
    border-radius: 8px;
    padding: 13px 16px;
    margin: 0 0 22px;
    font-size: 13.5px;
    color: #3d2419;
  }}
  .caveat-box strong {{ color: var(--ink); }}
  .controls-panel {{
    background: var(--card);
    border: 1px solid var(--hairline);
    border-radius: var(--radius);
    padding: 16px;
    margin-bottom: 18px;
    position: sticky;
    top: 10px;
    z-index: 10;
    box-shadow: 0 2px 10px rgba(11, 11, 11, 0.04);
  }}
  .tabs {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    border-bottom: 1px solid var(--hairline);
    padding-bottom: 12px;
    margin-bottom: 12px;
  }}
  .tab-btn {{
    appearance: none;
    background: transparent;
    border: 1px solid var(--hairline);
    border-radius: 999px;
    padding: 6px 13px;
    font-size: 13px;
    font-weight: 600;
    color: var(--secondary);
    cursor: pointer;
    transition: background 0.15s, color 0.15s, border-color 0.15s;
  }}
  .tab-btn:hover {{
    border-color: var(--ink);
    color: var(--ink);
  }}
  .tab-btn.active {{
    background: var(--ink);
    border-color: var(--ink);
    color: #ffffff;
  }}
  .filter-row {{
    display: grid;
    grid-template-columns: minmax(200px, 1.5fr) minmax(160px, 1fr) minmax(150px, 0.9fr) auto;
    gap: 10px;
    align-items: center;
    margin-bottom: 12px;
  }}
  @media (max-width: 760px) {{
    .controls-panel {{ position: static; }}
    .filter-row {{ grid-template-columns: 1fr; }}
  }}
  input[type="search"], select {{
    width: 100%;
    font-family: inherit;
    font-size: 13.5px;
    padding: 8px 11px;
    border: 1px solid var(--hairline);
    border-radius: 7px;
    background: var(--bg);
    color: var(--ink);
  }}
  input[type="search"]:focus, select:focus {{
    outline: 2px solid var(--blue);
    outline-offset: 1px;
    background: #ffffff;
  }}
  .reset-btn {{
    appearance: none;
    background: var(--neutral-soft);
    border: 1px solid var(--hairline);
    border-radius: 7px;
    padding: 8px 12px;
    font-size: 13px;
    font-weight: 600;
    color: var(--secondary);
    cursor: pointer;
    white-space: nowrap;
  }}
  .reset-btn:hover {{ color: var(--ink); border-color: var(--muted); }}
  .code-pills-wrap {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
  }}
  .pills-label {{
    font-size: 12px;
    font-weight: 600;
    color: var(--secondary);
    margin-right: 4px;
  }}
  .code-pill {{
    appearance: none;
    background: var(--bg);
    border: 1px solid var(--hairline);
    border-radius: 999px;
    padding: 4px 10px;
    font-family: var(--font-mono);
    font-size: 11.5px;
    font-weight: 600;
    color: var(--secondary);
    cursor: pointer;
    transition: all 0.12s;
  }}
  .code-pill:hover {{ border-color: var(--blue); color: var(--blue); }}
  .code-pill.is-system:hover {{ border-color: var(--orange); color: var(--orange); }}
  .code-pill.active {{
    background: var(--blue);
    border-color: var(--blue);
    color: #ffffff;
  }}
  .code-pill.is-system.active {{
    background: var(--orange);
    border-color: var(--orange);
    color: #ffffff;
  }}
  .pill-count {{ opacity: 0.75; font-weight: 500; }}
  .results-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin: 0 0 14px;
    font-size: 13.5px;
    color: var(--secondary);
  }}
  .results-count strong {{ color: var(--ink); font-variant-numeric: tabular-nums; }}
  .cards {{
    display: flex;
    flex-direction: column;
    gap: 16px;
  }}
  .card {{
    background: var(--card);
    border: 1px solid var(--hairline);
    border-radius: var(--radius);
    padding: 18px 20px;
  }}
  .card-head {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px 14px;
    margin-bottom: 10px;
  }}
  .card-title-group {{
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 8px;
  }}
  .id-tag {{
    font-family: var(--font-mono);
    font-size: 12.5px;
    font-weight: 700;
    background: var(--ink);
    color: #ffffff;
    padding: 2px 7px;
    border-radius: 5px;
  }}
  .id-tag.is-debate {{ background: var(--blue); }}
  .song-title {{
    font-size: 16px;
    font-weight: 700;
    color: var(--ink);
  }}
  .artist-name {{
    font-size: 14px;
    color: var(--secondary);
  }}
  .scope-note {{
    font-size: 12px;
    color: var(--secondary);
    font-variant-numeric: tabular-nums;
  }}
  .badge-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 14px;
  }}
  .badge {{
    display: inline-flex;
    align-items: center;
    font-size: 11.5px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 999px;
    border: 1px solid var(--hairline);
    background: var(--neutral-soft);
    color: var(--secondary);
  }}
  .badge.code-blue {{
    font-family: var(--font-mono);
    background: var(--blue-soft);
    border-color: #c5dcf7;
    color: #1955a3;
  }}
  .badge.code-orange {{
    font-family: var(--font-mono);
    background: var(--orange-soft);
    border-color: #f6c9b4;
    color: #b84214;
  }}
  .badge.code-onepass {{
    font-family: var(--font-mono);
    background: transparent;
    border-style: dashed;
    color: var(--secondary);
  }}
  .badge.highlight-dialogue {{
    background: var(--blue);
    border-color: var(--blue);
    color: #ffffff;
  }}
  .badge.highlight-personal {{
    background: #fef2f2;
    border-color: #f5c2c2;
    color: #9e2a2b;
  }}
  .turns {{
    display: flex;
    flex-direction: column;
    gap: 8px;
    border-top: 1px solid var(--hairline);
    padding-top: 12px;
  }}
  .turn {{
    display: grid;
    grid-template-columns: 34px 1fr;
    gap: 10px;
    align-items: start;
  }}
  .turn.is-parent {{
    background: #f6f8fb;
    border: 1px solid #e2eaf4;
    border-radius: 8px;
    padding: 10px 12px;
    margin-bottom: 2px;
  }}
  .speaker-pill {{
    font-family: var(--font-mono);
    font-size: 11.5px;
    font-weight: 700;
    min-width: 28px;
    height: 24px;
    border-radius: 6px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: var(--neutral-soft);
    color: var(--ink);
    border: 1px solid var(--hairline);
  }}
  .turn.is-parent .speaker-pill {{
    background: var(--blue);
    color: #ffffff;
    border-color: var(--blue);
  }}
  .turn-text {{
    font-size: 14px;
    white-space: pre-wrap;
    word-break: break-word;
    color: var(--ink);
  }}
  .omitted-bar {{
    text-align: center;
    font-size: 12px;
    color: var(--secondary);
    padding: 6px 0;
    border-top: 1px dashed var(--hairline);
    border-bottom: 1px dashed var(--hairline);
    margin: 2px 0;
  }}
  .expand-btn {{
    appearance: none;
    margin-top: 10px;
    background: var(--bg);
    border: 1px solid var(--hairline);
    border-radius: 7px;
    padding: 6px 12px;
    font-size: 12.5px;
    font-weight: 600;
    color: var(--blue);
    cursor: pointer;
    align-self: flex-start;
  }}
  .expand-btn:hover {{ background: var(--blue-soft); border-color: var(--blue); }}
  .empty-state {{
    background: var(--card);
    border: 1px dashed var(--muted);
    border-radius: var(--radius);
    padding: 36px 20px;
    text-align: center;
    color: var(--secondary);
  }}
  footer {{
    margin-top: 40px;
    padding-top: 18px;
    border-top: 1px solid var(--hairline);
    font-size: 12.5px;
    color: var(--secondary);
  }}
</style>
</head>
<body>
<div class="page">
  <header class="hero">
    <p class="eyebrow">Testing Adorno · Interactive Corpus Explorer</p>
    <h1>Critical Conversations &amp; Emergent Debates</h1>
    <p class="subtitle">
      Explore all <strong>{counts["critical_exchanges_both_passes"]}</strong> dual-pass agreed critical exchanges
      (<code>exchanges-v1</code>) and all <strong>{counts["emergent_debates_both_passes"]}</strong> agreed emergent
      two-sided debates (<code>dialogue-v1</code>) from 84,816 YouTube comments across 15 hit songs of 2025.
    </p>
    <div class="stats-row">
{stats_html}
    </div>
  </header>

  <aside class="caveat-box" role="note">
    <strong>Methodological caveat:</strong> Every label shown here comes from two independent passes
    of one language-model family (<code>pass_a</code>, <code>pass_b</code>) with <strong>no human audit</strong>
    on either the critical exchanges or the whole-conversation sample. Critical exchanges are a post hoc
    targeted search floor with unknown recall, not a probability sample. Commenters are anonymized to
    <code>A</code>, <code>B</code>, <code>C</code>, &hellip; in order of appearance within each coded window.
  </aside>

  <section class="controls-panel" aria-label="Filters">
    <div class="tabs" role="tablist">
      <button type="button" class="tab-btn active" data-tab="all" role="tab" aria-selected="true">All Critical ({counts["critical_exchanges_both_passes"]})</button>
      <button type="button" class="tab-btn" data-tab="dialogue" role="tab" aria-selected="false">Built in Dialogue ({counts["built_in_dialogue_both_passes"]})</button>
      <button type="button" class="tab-btn" data-tab="system" role="tab" aria-selected="false">System Critique ({counts["system_critique_both_passes"]})</button>
      <button type="button" class="tab-btn" data-tab="solo" role="tab" aria-selected="false">Solo Voice ({counts["solo_voice_both_passes"]})</button>
      <button type="button" class="tab-btn" data-tab="emergent" role="tab" aria-selected="false">Emergent Debates ({counts["emergent_debates_both_passes"]})</button>
    </div>

    <div class="filter-row">
      <input type="search" id="search-input" placeholder="Search comments, IDs (e.g. X156), songs, or artists…" aria-label="Search conversations">
      <select id="song-select" aria-label="Filter by song">
        <option value="">All songs</option>
      </select>
      <select id="response-select" aria-label="Filter by response type">
        <option value="">Response: All</option>
        <option value="PERSONAL">Personal</option>
        <option value="BOTH">Both (personal + reasons)</option>
        <option value="REASONS">Reasons only</option>
        <option value="NONE">None</option>
        <option value="UNRESOLVED">Unresolved (passes differ)</option>
      </select>
      <button type="button" class="reset-btn" id="reset-btn">Reset filters</button>
    </div>

    <div class="code-pills-wrap" id="code-pills-wrap">
      <span class="pills-label">Critique codes:</span>
{code_pills_html}
    </div>
  </section>

  <div class="results-bar">
    <div class="results-count" id="results-count"></div>
    <button type="button" class="reset-btn" id="toggle-all-btn">Expand long threads</button>
  </div>

  <main class="cards" id="cards-container"></main>

  <footer>
    Generated deterministically by <code>extract_critical_conversations.py</code> from tracked files under
    <code>annotation/exchange/</code>, <code>annotation/dialogue/</code>, and <code>reports/</code>.
    All transcripts are rendered verbatim from the coded batch files with safe DOM text escaping.
  </footer>
</div>

<script type="application/json" id="conversations-data">{safe_data}</script>
<script>
(function () {{
  "use strict";
  const SYSTEM_CODES = new Set(["PROMOTION", "COMMODITY", "CONTROL", "LABOUR", "DEPENDENCE"]);
  const PREVIEW_LIMIT = 10;
  const payload = JSON.parse(document.getElementById("conversations-data").textContent);
  const exchanges = payload.critical_exchanges;
  const debates = payload.emergent_debates;

  const state = {{
    tab: "all",
    query: "",
    song: "",
    response: "",
    codes: new Set(),
    expandAll: false,
    expandedIds: new Set()
  }};

  const searchInput = document.getElementById("search-input");
  const songSelect = document.getElementById("song-select");
  const responseSelect = document.getElementById("response-select");
  const resetBtn = document.getElementById("reset-btn");
  const toggleAllBtn = document.getElementById("toggle-all-btn");
  const pillsWrap = document.getElementById("code-pills-wrap");
  const resultsCount = document.getElementById("results-count");
  const cardsContainer = document.getElementById("cards-container");
  const tabBtns = Array.from(document.querySelectorAll(".tab-btn"));
  const codeBtns = Array.from(document.querySelectorAll(".code-pill"));

  // Populate song dropdown across exchanges + debates
  const songCounts = new Map();
  for (const item of exchanges.concat(debates)) {{
    songCounts.set(item.song_title, (songCounts.get(item.song_title) || 0) + 1);
  }}
  Array.from(songCounts.entries())
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .forEach(([title, count]) => {{
      const opt = document.createElement("option");
      opt.value = title;
      opt.textContent = title + " (" + count + ")";
      songSelect.appendChild(opt);
    }});

  function fmtPair(a, b) {{
    return a === b ? a : a + " / " + b;
  }}

  function makeBadge(text, className) {{
    const span = document.createElement("span");
    span.className = "badge" + (className ? " " + className : "");
    span.textContent = text;
    return span;
  }}

  function matchesQuery(item, q, isDebate) {{
    if (!q) return true;
    const id = (isDebate ? item.thread_id : item.exchange_id).toLowerCase();
    if (id.includes(q)) return true;
    if (item.song_title.toLowerCase().includes(q)) return true;
    if (item.artists.toLowerCase().includes(q)) return true;
    if (!isDebate) {{
      for (const c of item.critique_codes_either) {{
        if (c.toLowerCase().includes(q)) return true;
      }}
    }} else if (item.topic.toLowerCase().includes(q)) {{
      return true;
    }}
    for (const c of item.comments) {{
      if (c.text && c.text.toLowerCase().includes(q)) return true;
    }}
    return false;
  }}

  function getFilteredItems() {{
    const q = state.query.trim().toLowerCase();
    if (state.tab === "emergent") {{
      return debates.filter((d) => {{
        if (state.song && d.song_title !== state.song) return false;
        if (state.response) {{
          const mannerAgreed = d.pass_a.manner === d.pass_b.manner ? d.pass_a.manner : "UNRESOLVED";
          if (mannerAgreed !== state.response) return false;
        }}
        return matchesQuery(d, q, true);
      }});
    }}

    return exchanges.filter((x) => {{
      if (state.tab === "dialogue" && !x.built_in_dialogue) return false;
      if (state.tab === "system" && !x.is_system_critique) return false;
      if (state.tab === "solo" && !x.solo_voice) return false;
      if (state.song && x.song_title !== state.song) return false;
      if (state.response && x.response_agreed !== state.response) return false;
      if (state.codes.size > 0) {{
        for (const code of state.codes) {{
          if (!x.critique_codes_both.includes(code)) return false;
        }}
      }}
      return matchesQuery(x, q, false);
    }});
  }}

  function renderTurnList(container, comments, itemId, forceFull) {{
    const isExpanded = forceFull || state.expandAll || state.expandedIds.has(itemId) || comments.length <= PREVIEW_LIMIT;
    const shown = isExpanded ? comments : comments.slice(0, PREVIEW_LIMIT);

    shown.forEach((entry, idx) => {{
      if (Object.prototype.hasOwnProperty.call(entry, "omitted")) {{
        const bar = document.createElement("div");
        bar.className = "omitted-bar";
        bar.textContent = "··· " + entry.omitted + " earlier replies omitted in coded window ···";
        container.appendChild(bar);
        return;
      }}
      const row = document.createElement("div");
      row.className = "turn" + (idx === 0 ? " is-parent" : "");

      const pill = document.createElement("span");
      pill.className = "speaker-pill";
      pill.textContent = entry.speaker;

      const body = document.createElement("div");
      body.className = "turn-text";
      body.textContent = entry.text;

      row.appendChild(pill);
      row.appendChild(body);
      container.appendChild(row);
    }});

    if (!isExpanded && comments.length > PREVIEW_LIMIT) {{
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "expand-btn";
      btn.textContent = "Show all " + comments.length + " entries (" + (comments.length - PREVIEW_LIMIT) + " more)";
      btn.addEventListener("click", () => {{
        state.expandedIds.add(itemId);
        render();
      }});
      container.appendChild(btn);
    }} else if (!forceFull && !state.expandAll && state.expandedIds.has(itemId) && comments.length > PREVIEW_LIMIT) {{
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "expand-btn";
      btn.textContent = "Collapse thread";
      btn.addEventListener("click", () => {{
        state.expandedIds.delete(itemId);
        render();
      }});
      container.appendChild(btn);
    }}
  }}

  function renderExchangeCard(x, forceFull) {{
    const card = document.createElement("article");
    card.className = "card";

    const head = document.createElement("div");
    head.className = "card-head";

    const titleGroup = document.createElement("div");
    titleGroup.className = "card-title-group";

    const idTag = document.createElement("span");
    idTag.className = "id-tag";
    idTag.textContent = x.exchange_id;

    const song = document.createElement("span");
    song.className = "song-title";
    song.textContent = x.song_title;

    const artist = document.createElement("span");
    artist.className = "artist-name";
    artist.textContent = "— " + x.artists;

    titleGroup.appendChild(idTag);
    titleGroup.appendChild(song);
    titleGroup.appendChild(artist);

    const scope = document.createElement("span");
    scope.className = "scope-note";
    scope.textContent = x.whole_thread
      ? "Whole thread · " + x.comments.filter((c) => Object.prototype.hasOwnProperty.call(c, "text")).length + " comments"
      : "Window replies " + x.window_start + "–" + x.window_end + " of " + x.stored_replies;

    head.appendChild(titleGroup);
    head.appendChild(scope);
    card.appendChild(head);

    const badges = document.createElement("div");
    badges.className = "badge-row";

    for (const code of x.critique_codes_both) {{
      badges.appendChild(makeBadge(code, SYSTEM_CODES.has(code) ? "code-orange" : "code-blue"));
    }}
    for (const code of x.critique_codes_either) {{
      if (!x.critique_codes_both.includes(code)) {{
        badges.appendChild(makeBadge(code + " (1 pass)", "code-onepass"));
      }}
    }}
    if (x.built_in_dialogue) {{
      badges.appendChild(makeBadge("Built in dialogue", "highlight-dialogue"));
    }} else if (x.solo_voice) {{
      badges.appendChild(makeBadge("Solo critic"));
    }}
    badges.appendChild(makeBadge("Dev: " + fmtPair(x.development_pass_a, x.development_pass_b)));
    badges.appendChild(makeBadge("First in: " + x.first_in));
    const respLabel = fmtPair(x.response_pass_a, x.response_pass_b);
    const isPersonal = x.response_agreed === "PERSONAL" || x.response_agreed === "BOTH";
    badges.appendChild(makeBadge("Response: " + respLabel, isPersonal ? "highlight-personal" : ""));
    badges.appendChild(makeBadge("Critics: " + fmtPair(x.critics_pass_a, x.critics_pass_b)));
    badges.appendChild(makeBadge("Shape: " + fmtPair(x.exchange_shape_pass_a, x.exchange_shape_pass_b)));
    card.appendChild(badges);

    const turns = document.createElement("div");
    turns.className = "turns";
    renderTurnList(turns, x.comments, x.exchange_id, forceFull);
    card.appendChild(turns);
    return card;
  }}

  function renderDebateCard(d, forceFull) {{
    const card = document.createElement("article");
    card.className = "card";

    const head = document.createElement("div");
    head.className = "card-head";

    const titleGroup = document.createElement("div");
    titleGroup.className = "card-title-group";

    const idTag = document.createElement("span");
    idTag.className = "id-tag is-debate";
    idTag.textContent = d.thread_id;

    const song = document.createElement("span");
    song.className = "song-title";
    song.textContent = d.song_title;

    const artist = document.createElement("span");
    artist.className = "artist-name";
    artist.textContent = "— " + d.artists;

    titleGroup.appendChild(idTag);
    titleGroup.appendChild(song);
    titleGroup.appendChild(artist);

    const scope = document.createElement("span");
    scope.className = "scope-note";
    scope.textContent = (d.truncated ? "First " + d.replies_shown + " of " + d.stored_replies + " replies" : "Whole thread · " + d.comments.length + " comments");

    head.appendChild(titleGroup);
    head.appendChild(scope);
    card.appendChild(head);

    const badges = document.createElement("div");
    badges.className = "badge-row";
    badges.appendChild(makeBadge("Emergent debate (BOTH_SIDES)", "highlight-dialogue"));
    badges.appendChild(makeBadge("Topic: " + fmtPair(d.pass_a.topic, d.pass_b.topic)));
    badges.appendChild(makeBadge("Manner: " + fmtPair(d.pass_a.manner, d.pass_b.manner)));
    badges.appendChild(makeBadge("Music: " + fmtPair(d.pass_a.thread_music, d.pass_b.thread_music)));
    badges.appendChild(makeBadge("Shape: " + fmtPair(d.pass_a.exchange, d.pass_b.exchange)));
    const critBoth = d.pass_a.thread_critique.filter((c) => d.pass_b.thread_critique.includes(c));
    for (const c of critBoth) {{
      badges.appendChild(makeBadge(c, "code-blue"));
    }}
    card.appendChild(badges);

    const turns = document.createElement("div");
    turns.className = "turns";
    renderTurnList(turns, d.comments, d.thread_id, forceFull);
    card.appendChild(turns);
    return card;
  }}

  function render() {{
    const isDebateTab = state.tab === "emergent";
    pillsWrap.style.display = isDebateTab ? "none" : "flex";
    const items = getFilteredItems();
    const poolSize = isDebateTab ? debates.length : exchanges.length;
    const forceFull = state.query.trim().length > 0;

    resultsCount.textContent = "";
    const prefix = document.createTextNode("Showing ");
    const strongNum = document.createElement("strong");
    strongNum.textContent = String(items.length);
    const suffix = document.createTextNode(
      " of " + poolSize + (isDebateTab ? " emergent debates" : " agreed critical exchanges")
    );
    resultsCount.appendChild(prefix);
    resultsCount.appendChild(strongNum);
    resultsCount.appendChild(suffix);

    cardsContainer.textContent = "";
    if (items.length === 0) {{
      const empty = document.createElement("div");
      empty.className = "empty-state";
      empty.textContent = "No conversations match the current filters. Try clearing one or more filters.";
      cardsContainer.appendChild(empty);
      return;
    }}

    const frag = document.createDocumentFragment();
    for (const item of items) {{
      frag.appendChild(isDebateTab ? renderDebateCard(item, forceFull) : renderExchangeCard(item, forceFull));
    }}
    cardsContainer.appendChild(frag);
  }}

  tabBtns.forEach((btn) => {{
    btn.addEventListener("click", () => {{
      state.tab = btn.dataset.tab;
      tabBtns.forEach((b) => {{
        const active = b === btn;
        b.classList.toggle("active", active);
        b.setAttribute("aria-selected", String(active));
      }});
      render();
    }});
  }});

  codeBtns.forEach((btn) => {{
    btn.addEventListener("click", () => {{
      const code = btn.dataset.code;
      if (state.codes.has(code)) {{
        state.codes.delete(code);
        btn.classList.remove("active");
        btn.setAttribute("aria-pressed", "false");
      }} else {{
        state.codes.add(code);
        btn.classList.add("active");
        btn.setAttribute("aria-pressed", "true");
      }}
      render();
    }});
  }});

  searchInput.addEventListener("input", () => {{
    state.query = searchInput.value;
    render();
  }});

  songSelect.addEventListener("change", () => {{
    state.song = songSelect.value;
    render();
  }});

  responseSelect.addEventListener("change", () => {{
    state.response = responseSelect.value;
    render();
  }});

  resetBtn.addEventListener("click", () => {{
    state.query = "";
    state.song = "";
    state.response = "";
    state.codes.clear();
    searchInput.value = "";
    songSelect.value = "";
    responseSelect.value = "";
    codeBtns.forEach((b) => {{
      b.classList.remove("active");
      b.setAttribute("aria-pressed", "false");
    }});
    render();
  }});

  toggleAllBtn.addEventListener("click", () => {{
    state.expandAll = !state.expandAll;
    toggleAllBtn.textContent = state.expandAll ? "Collapse long threads" : "Expand long threads";
    render();
  }});

  render();
}})();
</script>
</body>
</html>
"""


def extract_all(out_dir: Path = DEFAULT_OUT_DIR, root: Path = ROOT) -> dict[str, Any]:
    """Extract conversations and deterministically write JSON, Markdown, and HTML outputs."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    payload = load_extracted_data(root=Path(root))

    json_path = out_path / "critical_conversations.json"
    md_path = out_path / "critical_conversations.md"
    html_path = out_path / "critical_conversations.html"

    json_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    md_path.write_text(render_markdown(payload), encoding="utf-8")
    html_path.write_text(render_html(payload), encoding="utf-8")

    return {
        "counts": payload["meta"]["counts"],
        "outputs": {
            "json": str(json_path),
            "md": str(md_path),
            "html": str(html_path),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract critical exchanges and emergent debates into JSON, Markdown, and HTML."
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="directory where critical_conversations.{json,md,html} will be written",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="repository root directory",
    )
    args = parser.parse_args(argv)
    result = extract_all(out_dir=args.out_dir, root=args.root)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
