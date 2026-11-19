"""The detector framework: normalisation, cue loader, context helpers, composite, runner.

Tests use their own small cue files (written to a temporary directory), so pattern
writers can replace the placeholder cues in detectors/cues/ without breaking them.
"""

import json
from pathlib import Path

import pytest
import regex

import make_detector_workspace
import run_detectors
import yardstick
from detectors.composites import REGISTRY, NotWrittenYet, ordered, register
from detectors.concepts_part1 import emotional_release
from detectors.context import (
    addresses_second_person,
    attribution_spans,
    exemption_spans,
    is_negated,
    is_short_reply,
    load_lexicon,
    parent_cid,
    second_person_tokens,
)
from detectors.cues import CueError, compile_pattern, find_hits, load_cues, opt_outs
from detectors.normalize import listed_songs, mask_table, normalize

ROOT = Path(__file__).resolve().parents[2]

WEEPING = """\
description: Test copy of the weeping cue.
en:
  - pattern: cr(y|ies|ied|ying)
    match: ["I cried"]
    no_match: ["crystal"]
es:
  - pattern: llor*
    match: ["lloré"]
    no_match: ["lluvia"]
pt:
  - pattern: chor(ar|ei|ando|ou|o)
    match: ["chorei"]
    no_match: ["chorus"]
ko:
  - pattern: 울(었|어|면서|컥|지)
    match: ["울었어요"]
    no_match: ["어울려요"]
  - pattern: 눈물
    match: ["눈물이 났어"]
    no_match: ["노래"]
"""
LAUGHTER = """\
description: Test copy of the laughter cue.
any:
  - pattern: <emoji_laugh>
    match: ["😂"]
    no_match: ["😭"]
en:
  - pattern: lo+l
    match: ["lol"]
    no_match: ["lollipop"]
"""


def _write_cue(directory: Path, name: str, body: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}.yaml"
    path.write_text(body, encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def cue_dir(tmp_path_factory) -> Path:
    directory = tmp_path_factory.mktemp("cues")
    _write_cue(directory, "weeping", WEEPING)
    _write_cue(directory, "laughter", LAUGHTER)
    return directory


@pytest.fixture(scope="module")
def cues(cue_dir):
    return load_cues(cue_dir)


def _hit(comment, cues, cue="weeping"):
    return next(hit for hit in find_hits(comment, cues) if hit.cue == cue)


def _span_texts(comment, spans):
    return [[token.text for token in comment.tokens[start:end]] for start, end in spans]


# --- Normalisation ----------------------------------------------------------------


def test_korean_jamo_runs_become_placeholders_and_syllables_survive():
    comment = normalize("ㅋㅋㅋ 진짜 좋다ㅠㅠ 노래 ㅜㅜ ㅎㅎ")
    assert comment.folded == "<laugh> 진짜 좋다 <cry> 노래 <cry> <laugh>"
    # NFKC would fuse ㅇ + ㅠ into 유; the cry run is replaced first, other jamo kept.
    assert normalize("ㄹㅇ ㅇㅠ").folded == "ㄹㅇ ㅇ <cry>"


def test_korean_syllables_unchanged_on_every_corpus_row_with_jamo():
    records = json.loads((ROOT / "data/comments_merged.json").read_text(encoding="utf-8"))
    syllables = regex.compile(r"[가-힣]")
    handles = regex.compile(r"@+[\p{L}\p{M}\p{N}._\-]+")
    rows = [r for r in records if regex.search(r"[ㄱ-ㆎ]", r["text"])]
    assert len(rows) > 300
    for record in rows:
        comment = normalize(record["text"])
        expected = syllables.findall(handles.sub(" ", record["text"]))
        assert syllables.findall(comment.plain) == expected
        assert syllables.findall(comment.folded) == expected


def test_leading_mention_with_hyphenated_handle():
    comment = normalize("@sunny-x7k1 thanks for this", is_reply=True)
    assert comment.folded == "thanks for this"
    assert comment.addressed


def test_leading_mention_after_invisible_character():
    comment = normalize("​\xa0@BrightonWilliams-d1s\xa0 where you live?", is_reply=True)
    assert comment.folded == "where you live?"


def test_leading_mention_glued_to_text_uses_thread_handles():
    text = "​@BrightonWilliams-d1sMe from Cuba"
    glued = normalize(text, is_reply=True, known_handles={"@BrightonWilliams-d1s"})
    assert glued.folded == "me from cuba"
    korean = normalize("@leeston7874님 감사합니다", is_reply=True, known_handles={"@leeston7874"})
    assert korean.folded == "님 감사합니다"


def test_mention_kept_on_top_level_and_masked_mid_text():
    assert not normalize("@taylorswift I love you").addressed
    assert normalize("great point @someone-12 really").folded == "great point <mention> really"


def test_accent_folding_keeps_enye_and_cedilla():
    comment = normalize("Canción NIÑO ação")
    assert comment.plain == "canción niño ação"
    assert comment.folded == "cancion niño açao"


def test_run_squeezing_and_zero_width_and_whitespace():
    comment = normalize("sooooo​   good!!!!\n\n  1000000 views")
    assert comment.plain == "sooooo good!!!!\n1000000 views"
    assert comment.folded == "soo good!!\n1000000 views"


def test_emoji_classes():
    folded = normalize("❤️🔥😍 👎 😭 😂💀 🇧🇷 🎉 ❤️‍🔥 👏🏽").folded
    assert folded.split() == [
        "<emoji_pos>", "<emoji_pos>", "<emoji_pos>", "<emoji_neg>", "<emoji_cry>",
        "<emoji_laugh>", "<emoji_laugh>", "<emoji_flag>", "<emoji_other>",
        "<emoji_pos>", "<emoji_pos>",
    ]


def test_timestamp_and_url_tokens():
    assert normalize("2:14 🔥 and 01:02:03").folded == "<time> <emoji_pos> and <time>"
    assert normalize("see https://youtu.be/x?t=3 now").folded == "see <url> now"


def test_title_and_artist_masking():
    golden = normalize("Golden by HUNTR/X, huntrx forever", "Golden", "HUNTR/X")
    assert golden.folded == "<title> by <artist> , <artist> forever"
    ophelia = normalize("The Fate of Ophelia is her best", "The Fate of Ophelia", "Taylor Swift")
    assert ophelia.folded == "<title> is her best"
    jin = normalize("dont say you love me is perfect", "Don't Say You Love Me", "Jin")
    assert jin.folded == "<title> is perfect"
    velda = normalize("velda es un temazo", "VeLDÁ", "Bad Bunny ft. Omar Courtz & Dei V")
    assert velda.folded == "<title> es un temazo"
    assert "title:golden" in golden.masked


def test_title_word_not_masked_under_another_song():
    assert normalize("her golden voice", "Ordinary", "Alex Warren").folded == "her golden voice"
    assert normalize("her golden voice", "Golden", "HUNTR/X").folded == "her <title> voice"


def test_mask_table_lists_titles_credits_and_aliases():
    rows = mask_table(listed_songs())
    terms = {(row["song_title"], row["kind"], row["term"]) for row in rows}
    assert ("Golden", "title", "golden") in terms
    assert ("VeLDÁ", "artist", "dei v") in terms
    assert ("VeLDÁ", "artist", "omar courtz") in terms
    assert ("La Plena", "artist", "westcol") in terms


def test_tokens_have_offsets_and_match_across_views():
    comment = normalize("Sooooo GOOD, canción 😭 2:14")
    for view in ("plain", "folded"):
        text = comment.view(view)
        assert all(text[t.start : t.end] == t.text for t in comment.tokens_of(view))
    assert [t.text for t in comment.tokens] == ["soo", "good", "cancion", "<emoji_cry>", "<time>"]
    assert len(comment.plain_tokens) == len(comment.tokens)


# --- Loader -------------------------------------------------------------------------


def _load_single(tmp_path, body, name="test_cue"):
    _write_cue(tmp_path, name, body)
    return load_cues(tmp_path)


def _entry(pattern, match="x", no_match="zzz", extra=""):
    return (
        "description: test\nen:\n"
        f"  - pattern: {pattern}\n    match: [{json.dumps(match)}]\n"
        f"    no_match: [{json.dumps(no_match)}]\n{extra}"
    )


@pytest.mark.parametrize(
    "body, message",
    [
        (_entry("'cr(y'", "cry"), "invalid regex"),
        (_entry("cry", "sad"), "does not match"),
        (_entry("cry", "cry", "I cry"), "matches"),
        (_entry("'(cry)?'", "cry"), "empty string"),
        (_entry("'\\bcry'", "cry"), "word boundaries"),
        (_entry("Cry", "cry"), "lower case"),
        (_entry("😭", "😭"), "class tokens"),
        (_entry("<emoji_sad>", "😭"), "unknown placeholder"),
        (_entry("sooo", "sooo"), "squeezes"),
        (_entry("'(?i)cry'", "cry"), "inline flags"),
        (_entry("cr*", "cry"), "shorter than"),
        (_entry("no", "no", "yes"), "booleans"),
        (_entry("cry", "cry", extra="    no_mach: [\"x\"]\n"), "unknown keys"),
        ("description: test\nen:\n  - pattern: cry\n    match: [\"cry\"]\n", "no_match"),
        (
            "description: test\nen:\n"
            "  - pattern: cry\n    match: [cry]\n    no_match: [sad]\n"
            "  - pattern: cry\n    match: [cry]\n    no_match: [sad]\n",
            "duplicate",
        ),
    ],
)
def test_loader_failures_name_the_file(tmp_path, body, message):
    with pytest.raises(CueError) as error:
        _load_single(tmp_path, body, name="broken_cue")
    assert "broken_cue.yaml" in str(error.value)
    assert message in str(error.value)


def test_boundary_wrapper_blocks_partial_words():
    basic = compile_pattern("basic", "en")
    assert not basic.search(normalize("the song basically is about leaving").folded)
    assert basic.search(normalize("so basic.").folded)
    art = compile_pattern("true art", "en")
    assert not art.search(normalize("a true artist").folded)
    assert art.search(normalize("this is true art").folded)
    assert not compile_pattern("cry", "en").search(normalize("ㅠㅠ").folded)  # not inside <cry>


def test_stems_and_spaces():
    stem = compile_pattern("llor*", "es")
    assert all(stem.search(normalize(t).folded) for t in ["lloré", "llorando", "LLORO"])
    assert not stem.search(normalize("allora").folded)
    assert compile_pattern("sounds like", "en").search("it sounds\nlike that")


def test_accented_pattern_matches_folded_text():
    pattern = compile_pattern("canción", "es")
    assert pattern.search(normalize("Cancion").folded) and pattern.search(normalize("canción").folded)


def test_korean_short_pattern_needs_context(tmp_path):
    body = "description: test\nko:\n  - pattern: 춤\n    match: [춤 추고 싶다]\n    no_match: [노래]\n"
    with pytest.raises(CueError, match="two syllables|2 syllables"):
        _load_single(tmp_path, body)
    with pytest.raises(CueError, match="syllables"):
        _load_single(tmp_path, body.replace("춤\n", "울었|춤\n"))
    with_context = body.replace("    no_match", "    context: 춤 is a whole noun (dance)\n    no_match")
    cues = _load_single(tmp_path, with_context)
    assert opt_outs(cues)[0]["kind"] == "context"


def test_boundary_opt_outs_need_a_reason_and_are_listed(tmp_path):
    body = _entry("ja(ja)+", "jajaja", "ja", extra="    no_boundary: glued laughter such as holajaja\n")
    rows = opt_outs(_load_single(tmp_path, body))
    assert rows == [
        {
            "file": str(tmp_path / "test_cue.yaml"),
            "language": "en",
            "index": 0,
            "pattern": "ja(ja)+",
            "kind": "no_boundary",
            "reason": "glued laughter such as holajaja",
        }
    ]
    with pytest.raises(CueError, match="written reason"):
        _load_single(tmp_path, _entry("ja(ja)+", "jajaja", "ja", extra="    no_boundary: ''\n"))


def test_find_hits_reports_cue_language_and_token_span(cues):
    comment = normalize("Honestly I cried so much")
    [hit] = find_hits(comment, cues)
    assert (hit.cue, hit.language, hit.index) == ("weeping", "en", 0)
    assert comment.tokens[hit.token_start].text == "cried"


def test_placeholder_cue_files_load():
    assert {"weeping", "laughter"} <= set(load_cues())


SPANISH_ENTRIES = """\
- pattern: llor*
  match: ["lloré"]
  no_match: ["lluvia"]
"""


def test_cue_split_into_language_files_merges(tmp_path):
    _write_cue(tmp_path, "weeping", "description: Crying.\nen:\n  - pattern: cry\n    match: [cry]\n    no_match: [sad]\n")
    _write_cue(tmp_path, "weeping.es", SPANISH_ENTRIES)
    _write_cue(tmp_path, "laughter", "description: Laughing, all in language files.\n")
    _write_cue(tmp_path, "laughter.any", "- pattern: <emoji_laugh>\n  match: [\"😂\"]\n  no_match: [\"😭\"]\n")
    cues = load_cues(tmp_path)
    assert [(p.language, p.source) for p in cues["weeping"].patterns] == [("en", "cry"), ("es", "llor*")]
    assert cues["weeping"].patterns[1].file.endswith("weeping.es.yaml")
    assert [p.language for p in cues["laughter"].patterns] == ["any"]
    assert [hit.cue for hit in find_hits(normalize("lloré 😂"), cues)] == ["laughter", "weeping"]


@pytest.mark.parametrize(
    "files, message",
    [
        ({"weeping": "description: Crying.\nes:\n" + "\n".join("  " + line for line in SPANISH_ENTRIES.splitlines()) + "\n",
          "weeping.es": SPANISH_ENTRIES}, "both define 'es'"),
        ({"weeping": "description: Crying.\n", "weeping.es": "es:\n" + SPANISH_ENTRIES}, "YAML list of entries at top level"),
        ({"weeping.es": SPANISH_ENTRIES}, "no weeping.yaml"),
        ({"weeping": "description: Crying.\n", "weeping.fr": SPANISH_ENTRIES}, "<cue>.<lang>.yaml"),
        ({"weeping": "description: Crying.\n"}, "no patterns"),
        ({"weeping": "description: Crying.\n", "weeping.es": SPANISH_ENTRIES.replace("lloré", "sad")}, "weeping.es.yaml, es[0]"),
    ],
)
def test_language_file_errors_name_the_files(tmp_path, files, message):
    for name, body in files.items():
        _write_cue(tmp_path, name, body)
    with pytest.raises(CueError) as error:
        load_cues(tmp_path)
    assert message in str(error.value)
    if message.startswith("both"):
        assert "weeping.yaml" in str(error.value) and "weeping.es.yaml" in str(error.value)


# --- Context ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text, negated",
    [
        ("I didn't cry", True),
        ("I did not cry at all", True),
        ("I didn’t care. I cried", False),
        ("I don't know why but I cried", False),
        ("I can't stop crying", False),
        ("No lloré", True),
        ("No sé por qué, pero lloré", False),
        ("No me canso de llorar", False),
        ("Não chorei", True),
        ("Não canso de chorar", False),
        ("울지 않았어", True),
        ("눈물이 안 나", True),
        ("이 노래 들으면서 펑펑 울었어요", False),
        ("눈물을 못 참았어", False),
    ],
)
def test_negation(cues, text, negated):
    comment = normalize(text)
    assert is_negated(comment, _hit(comment, cues)) is negated


def test_exemption_frames_return_governed_span():
    english = normalize("Unlike the trash on the radio, this is art")
    assert _span_texts(english, exemption_spans(english)) == [["the", "trash", "on", "the", "radio"]]
    spanish = normalize("A diferencia de otras canciones, esta es arte")
    assert _span_texts(spanish, exemption_spans(spanish)) == [["otras", "canciones"]]
    korean = normalize("다른 노래와 달리 이 노래는 달라")
    assert _span_texts(korean, exemption_spans(korean)) == [["다른", "노래와"]]


def test_attribution_frames_return_governed_span():
    english = normalize("People who call this generic are just jealous")
    assert _span_texts(english, attribution_spans(english)) == [
        ["this", "generic", "are", "just", "jealous"]
    ]
    portuguese = normalize("Quem diz que é genérico não ouviu")
    assert _span_texts(portuguese, attribution_spans(portuguese)) == [
        ["que", "e", "generico", "nao", "ouviu"]
    ]
    korean = normalize("울었다는 사람들 이해가 안 돼")
    assert _span_texts(korean, attribution_spans(korean)) == [["울었다는"]]


@pytest.mark.parametrize(
    "text, is_reply, expected",
    [
        ("you made me cry", False, True),
        ("tu voz es increíble", False, True),
        ("você é incrível", False, True),
        ("너는 최고야", False, True),
        ("너무 좋아", False, False),
        ("I cried", False, False),
        ("@someone same", True, True),
    ],
)
def test_second_person(text, is_reply, expected):
    assert addresses_second_person(normalize(text, is_reply=is_reply)) is expected


def test_second_person_tokens_give_positions():
    comment = normalize("Love you jin. Your fans are here")
    assert [comment.tokens[index].text for index in second_person_tokens(comment)] == ["you", "your"]
    assert second_person_tokens(normalize("@someone same", is_reply=True)) == []
    assert second_person_tokens(normalize("")) == []


def test_thread_helpers():
    assert parent_cid("Ugabc.xyz") == "Ugabc"
    assert parent_cid("Ugabc") is None
    assert is_short_reply(normalize("@a same 😭", is_reply=True))
    assert not is_short_reply(normalize("@a same?", is_reply=True))
    assert not is_short_reply(normalize("same", is_reply=False))
    assert not is_short_reply(normalize("I really do think the same", is_reply=True))


def test_lexicon_errors_name_the_file(tmp_path):
    (tmp_path / "en.yaml").write_text("negators: [not]\n", encoding="utf-8")
    with pytest.raises(ValueError, match="en.yaml"):
        load_lexicon("en", directory=tmp_path)


# --- Composite ------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "I cried through the whole thing",
        "Lloré con esta canción",
        "Chorei muito com essa música",
        "이 노래 들으면서 펑펑 울었어요",
    ],
)
def test_emotional_release_fires_in_each_language(cues, text):
    comment = normalize(text)
    assert emotional_release(comment, find_hits(comment, cues))


@pytest.mark.parametrize(
    "text",
    [
        "I didn't cry at all",
        "No lloré",
        "Não chorei",
        "울지 않았어",
        "People who say they cried at this are lying",
        "Los que dicen que lloraron exageran",
        "Quem diz que chorou está mentindo",
        "울었다는 사람들 이해가 안 돼",
        "I'm crying 💀 these comments",
        "crying lol",
        "😭😭😭",
        "",
    ],
)
def test_emotional_release_rejects_negated_attributed_and_wrong_target(cues, text):
    comment = normalize(text)
    assert not emotional_release(comment, find_hits(comment, cues))


def test_registry_keys_are_the_yardstick_keys_and_stubs_raise():
    assert set(REGISTRY) == set(yardstick.PREDICATES) | {"2_repeated_formulas"}
    assert [int(key.split("_")[0]) for key in ordered()] == sorted(int(key.split("_")[0]) for key in REGISTRY)
    assert [key for key in ordered() if key.startswith("17_")] == [
        f"17_element_{code}" for code in ("VOICE", "MELODY", "RHYTHM", "INSTR", "HARMONY", "FORM", "LYRICS")
    ]
    assert REGISTRY["4_emotional_release"] is emotional_release
    with pytest.raises(NotWrittenYet, match="not written yet"):
        REGISTRY["2_repeated_formulas"](normalize(""), [], None, ())


def test_registering_a_key_twice_fails():
    with pytest.raises(ValueError, match="registered twice"):
        register("4_emotional_release", emotional_release)
    assert REGISTRY["4_emotional_release"] is emotional_release


# --- Runner and workspace ------------------------------------------------------------------


def _fixture_records():
    def record(cid, text, author, song="Golden", artists="HUNTR/X"):
        return {
            "cid": cid, "text": text, "author": author, "channel": f"UC{author}",
            "reply": "." in cid, "song_title": song, "artists": artists,
            "youtube_url": "https://www.youtube.com/watch?v=x",
        }

    return [
        record("UgA", "Golden made me cry so hard", "@ana"),
        record("UgA.r1", "@ana same, I cried too", "@bo-x1"),
        record("UgA.r2", "@bo-x1I didn't cry lol", "@cy"),
        record("UgB", "Lloré con esta canción", "@di", song="La Song", artists="Someone"),
        record("UgB.r1", "jajaja 😂", "@ed", song="La Song", artists="Someone"),
    ]


def test_runner_is_deterministic_and_lists_dead_patterns(tmp_path, cue_dir):
    dataset = tmp_path / "comments.json"
    dataset.write_text(json.dumps(_fixture_records()), encoding="utf-8")
    outputs = [tmp_path / "run1", tmp_path / "run2"]
    for output in outputs:
        run_detectors.main(["--dataset", str(dataset), "--cues", str(cue_dir), "--output", str(output)])
    names = sorted(path.name for path in outputs[0].iterdir())
    assert names == ["comment_concepts.csv", "pattern_counts.csv", "summary.json", "title_artist_masks.csv"]
    for name in names:
        assert (outputs[0] / name).read_bytes() == (outputs[1] / name).read_bytes()

    counts = (outputs[0] / "pattern_counts.csv").read_text(encoding="utf-8").splitlines()
    assert len(counts) == 1 + 7  # header + every fixture pattern, zeros included
    assert any(line.startswith("weeping,,ko,0,") and line.endswith(",0,0,0") for line in counts)
    summary = json.loads((outputs[0] / "summary.json").read_text(encoding="utf-8"))
    concept = summary["concepts"]["4_emotional_release"]
    assert (concept["all"], concept["top_level"], concept["reply"]) == (3, 2, 1)
    assert "2_repeated_formulas" in summary["skipped_concepts"]
    assert summary["masking"]["Golden"]["comments_with_title_masked"] == 1


def test_workspace_has_corpus_docs_and_nothing_forbidden(tmp_path, monkeypatch):
    dataset = tmp_path / "comments.json"
    dataset.write_text(json.dumps(_fixture_records()), encoding="utf-8")
    output = tmp_path / "workspace"
    # The development items need the coded sample; test_evaluate_detectors covers them.
    monkeypatch.setattr(make_detector_workspace, "add_development_items", lambda *args: (0, 0))
    make_detector_workspace.main(["--dataset", str(dataset), "--output", str(output)])
    names = sorted(path.name for path in output.iterdir())
    assert names == [
        "README.md", "WRITING_PATTERNS.md", "codebook.md", "codebook_v2_supplement.md",
        "concepts.md", "corpus.jsonl", "title_artist_masks.csv",
    ]
    rows = [json.loads(line) for line in (output / "corpus.jsonl").read_text(encoding="utf-8").splitlines()]
    assert rows[1]["parent_text"] == "Golden made me cry so hard" and rows[0]["parent_text"] is None
    with pytest.raises(ValueError):
        make_detector_workspace._check_allowed("reports/findings.md")
