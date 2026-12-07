"""Tests for extract_critical_conversations.py."""

from __future__ import annotations

import json
import re
from pathlib import Path

import extract_critical_conversations as ecc

ROOT = Path(__file__).resolve().parent.parent


def test_deterministic_extraction_and_parity(tmp_path: Path) -> None:
    """Two runs into separate directories yield byte-for-byte identical outputs matching reports/*.json."""
    out_a = tmp_path / "run_a"
    out_b = tmp_path / "run_b"

    res_a = ecc.extract_all(out_dir=out_a, root=ROOT)
    res_b = ecc.extract_all(out_dir=out_b, root=ROOT)
    assert res_a["counts"] == res_b["counts"]

    for fname in (
        "critical_conversations.json",
        "critical_conversations.md",
        "critical_conversations.html",
    ):
        bytes_a = (out_a / fname).read_bytes()
        bytes_b = (out_b / fname).read_bytes()
        assert bytes_a == bytes_b, f"{fname} is not deterministic across runs"
        assert len(bytes_a) > 10_000

    # Verify exact parity with reports/exchange_results.json and reports/dialogue_results.json
    ex_results = json.loads((ROOT / "reports" / "exchange_results.json").read_text(encoding="utf-8"))
    dlg_results = json.loads((ROOT / "reports" / "dialogue_results.json").read_text(encoding="utf-8"))
    ind = ex_results["counts"]["indicators"]

    payload = json.loads((out_a / "critical_conversations.json").read_text(encoding="utf-8"))
    counts = payload["meta"]["counts"]

    assert counts["critical_exchanges_both_passes"] == 211
    assert counts["critical_exchanges_both_passes"] == ind["critical_exchange"]["exchanges_both_passes"]
    assert counts["system_critique_both_passes"] == 70
    assert counts["system_critique_both_passes"] == ind["system_critique"]["exchanges_both_passes"]
    assert counts["built_in_dialogue_both_passes"] == 46
    assert counts["built_in_dialogue_both_passes"] == ind["built_in_dialogue"]["exchanges_both_passes"]
    assert counts["solo_voice_both_passes"] == 148
    assert counts["solo_voice_both_passes"] == ind["critics_1"]["exchanges_both_passes"]
    assert counts["emergent_critique_both_passes"] == 0
    assert counts["emergent_critique_both_passes"] == ind["emergent"]["exchanges_both_passes"]
    assert counts["emergent_debates_both_passes"] == 7
    assert (
        counts["emergent_debates_both_passes"]
        == dlg_results["headline"]["estimates"]["emergent_argument"]["unresolved_as_false"]["numerator"]
    )


def test_json_schema_and_speaker_anonymity(tmp_path: Path) -> None:
    """JSON payload has complete schema for all 211 exchanges and 7 debates, preserving anonymity."""
    ecc.extract_all(out_dir=tmp_path, root=ROOT)
    payload = json.loads((tmp_path / "critical_conversations.json").read_text(encoding="utf-8"))

    assert set(payload.keys()) == {"meta", "critical_exchanges", "emergent_debates"}
    assert len(payload["critical_exchanges"]) == 211
    assert len(payload["emergent_debates"]) == 7

    required_ex_keys = {
        "exchange_id",
        "parent_cid",
        "song_title",
        "artists",
        "whole_thread",
        "is_conversation_thread",
        "critique_codes_both",
        "critique_codes_either",
        "is_system_critique",
        "built_in_dialogue",
        "built_in_dialogue_either",
        "solo_voice",
        "development_pass_a",
        "development_pass_b",
        "first_in",
        "response_pass_a",
        "response_pass_b",
        "response_agreed",
        "critics_pass_a",
        "critics_pass_b",
        "exchange_shape",
        "comments",
    }
    speaker_re = re.compile(r"^[A-Z]{1,3}$")

    for ex in payload["critical_exchanges"]:
        assert required_ex_keys.issubset(ex.keys())
        assert ex["comments"], f"{ex['exchange_id']} has no comments"
        for entry in ex["comments"]:
            if "omitted" in entry:
                assert isinstance(entry["omitted"], int) and entry["omitted"] > 0
            else:
                assert speaker_re.match(entry["speaker"]), f"Non-anonymous speaker: {entry['speaker']}"
                assert isinstance(entry["text"], str)

    assert sum(ex["is_system_critique"] for ex in payload["critical_exchanges"]) == 70
    assert sum(ex["built_in_dialogue"] for ex in payload["critical_exchanges"]) == 46
    assert sum(ex["built_in_dialogue_either"] for ex in payload["critical_exchanges"]) == 55
    assert sum(ex["solo_voice"] for ex in payload["critical_exchanges"]) == 148

    expected_debates = {"D094", "D111", "D124", "D158", "D183", "D186", "D190"}
    assert {d["thread_id"] for d in payload["emergent_debates"]} == expected_debates
    required_dlg_keys = {
        "thread_id",
        "parent_cid",
        "song_title",
        "artists",
        "topic",
        "pass_a",
        "pass_b",
        "comments",
    }
    for d in payload["emergent_debates"]:
        assert required_dlg_keys.issubset(d.keys())
        for entry in d["comments"]:
            assert speaker_re.match(entry["speaker"])


def test_markdown_showcase_verbatim_and_complete(tmp_path: Path) -> None:
    """Markdown includes all 14 featured IDs, verbatim batch quotes, English glosses, and all 46 BID IDs."""
    ecc.extract_all(out_dir=tmp_path, root=ROOT)
    payload = json.loads((tmp_path / "critical_conversations.json").read_text(encoding="utf-8"))
    md = (tmp_path / "critical_conversations.md").read_text(encoding="utf-8")

    ex_by_id = {x["exchange_id"]: x for x in payload["critical_exchanges"]}
    dlg_by_id = {d["thread_id"]: d for d in payload["emergent_debates"]}

    assert len(ecc.SHOWCASE_SPECS) == 14
    for spec in ecc.SHOWCASE_SPECS:
        assert f"`{spec.item_id}`" in md
        item = ex_by_id[spec.item_id] if spec.kind == "exchange" else dlg_by_id[spec.item_id]
        # Verify verbatim comments appear intact in the markdown
        check_indices = (
            range(len(item["comments"])) if spec.turn_indices is None else spec.turn_indices
        )
        for idx in check_indices:
            entry = item["comments"][idx]
            if "text" in entry:
                first_line = entry["text"].splitlines()[0]
                assert f"> **{entry['speaker']}:** {first_line}" in md

    # Non-English showcases must include an English gloss
    assert md.count("> **[English gloss]**") == 5

    # All 46 built-in-dialogue exchange IDs must appear in the index table
    bid_ids = [x["exchange_id"] for x in payload["critical_exchanges"] if x["built_in_dialogue"]]
    assert len(bid_ids) == 46
    for eid in bid_ids:
        assert f"| `{eid}` |" in md

    # All 7 emergent debates must appear in the summary table
    for d in payload["emergent_debates"]:
        assert f"| `{d['thread_id']}` |" in md


def test_html_structure_and_xss_safety(tmp_path: Path) -> None:
    """HTML is valid, self-contained, parses back its embedded JSON, and prevents script/XSS injection."""
    # Direct unit test of script-tag JSON escaping with adversarial payload
    adversarial = {"text": "</script><img src=x onerror=alert(1)><!-- & \u2028\u2029"}
    escaped = ecc._safe_json_for_script(adversarial)
    assert "</script>" not in escaped.lower()
    assert "<" not in escaped and ">" not in escaped
    assert json.loads(escaped) == adversarial

    ecc.extract_all(out_dir=tmp_path, root=ROOT)
    html_text = (tmp_path / "critical_conversations.html").read_text(encoding="utf-8")
    payload = json.loads((tmp_path / "critical_conversations.json").read_text(encoding="utf-8"))

    assert html_text.startswith("<!DOCTYPE html>")
    assert "</html>" in html_text
    assert "innerHTML" not in html_text

    # Extract embedded JSON script block and verify round-trip equality
    match = re.search(
        r'<script type="application/json" id="conversations-data">(.*?)</script>',
        html_text,
        re.DOTALL,
    )
    assert match is not None, "Missing embedded conversations-data JSON block"
    embedded_raw = match.group(1)
    assert "</script>" not in embedded_raw.lower()
    assert "<" not in embedded_raw
    assert json.loads(embedded_raw) == payload


def test_cli_out_dir(tmp_path: Path, capsys) -> None:
    """CLI --out-dir exits 0 and writes all three outputs."""
    out = tmp_path / "cli_out"
    rc = ecc.main(["--out-dir", str(out), "--root", str(ROOT)])
    assert rc == 0
    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    assert parsed["counts"]["critical_exchanges_both_passes"] == 211
    for fname in (
        "critical_conversations.json",
        "critical_conversations.md",
        "critical_conversations.html",
    ):
        assert (out / fname).is_file()
