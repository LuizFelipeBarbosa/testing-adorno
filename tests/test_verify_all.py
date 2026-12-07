"""Tests for verify_all.py invariant guards, SHA-256 checks, and summary formatting."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import verify_all


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )


def _init_tagged_repo(repo: Path) -> Path:
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    detectors_dir = repo / "detectors"
    detectors_dir.mkdir()
    target = detectors_dir / "sample.py"
    target.write_text("VALUE = 1\n", encoding="utf-8")
    _git(repo, "add", "detectors/sample.py")
    _git(repo, "commit", "-m", "initial")
    _git(repo, "tag", "detectors-v1")
    return target


def test_sha256_file_matches_hashlib(tmp_path: Path):
    sample = tmp_path / "payload.bin"
    payload = b"testing-adorno-provenance" * 100
    sample.write_bytes(payload)
    assert verify_all.sha256_file(sample) == hashlib.sha256(payload).hexdigest()


def test_check_detectors_frozen_clean_and_dirty_states(tmp_path: Path):
    target = _init_tagged_repo(tmp_path)
    res_clean = verify_all.check_detectors_frozen(tmp_path)
    assert res_clean.status == "PASS"

    # Unstaged modification
    target.write_text("VALUE = 2\n", encoding="utf-8")
    res_unstaged = verify_all.check_detectors_frozen(tmp_path)
    assert res_unstaged.status == "FAIL"
    assert "unstaged diff" in res_unstaged.detail

    # Staged modification
    _git(tmp_path, "add", "detectors/sample.py")
    res_staged = verify_all.check_detectors_frozen(tmp_path)
    assert res_staged.status == "FAIL"
    assert "staged diff" in res_staged.detail

    # Committed modification after detectors-v1
    _git(tmp_path, "commit", "-m", "break freeze")
    res_committed = verify_all.check_detectors_frozen(tmp_path)
    assert res_committed.status == "FAIL"
    assert "committed diff" in res_committed.detail


def test_check_detectors_frozen_missing_git_repo(tmp_path: Path):
    res = verify_all.check_detectors_frozen(tmp_path)
    assert res.status == "FAIL"


def test_check_corpus_provenance(tmp_path: Path):
    (tmp_path / "data").mkdir()
    (tmp_path / "reports").mkdir()
    corpus = tmp_path / "data" / "comments_merged.json"
    corpus.write_text("[]\n", encoding="utf-8")
    digest = hashlib.sha256(b"[]\n").hexdigest()

    results = tmp_path / "reports" / "results.json"
    results.write_text(json.dumps({"meta": {"dataset_sha256": digest}}), encoding="utf-8")
    assert verify_all.check_corpus_provenance(tmp_path).status == "PASS"

    # Mismatch
    results.write_text(json.dumps({"meta": {"dataset_sha256": "0" * 64}}), encoding="utf-8")
    bad = verify_all.check_corpus_provenance(tmp_path)
    assert bad.status == "FAIL"
    assert "mismatch" in bad.detail

    # Missing key
    results.write_text(json.dumps({"meta": {}}), encoding="utf-8")
    assert verify_all.check_corpus_provenance(tmp_path).status == "FAIL"

    # Missing file
    corpus.unlink()
    assert verify_all.check_corpus_provenance(tmp_path).status == "FAIL"


def test_check_sealed_eval_provenance(tmp_path: Path):
    (tmp_path / "reports").mkdir()
    eval_file = tmp_path / "reports" / "detector_eval.json"
    eval_file.write_text('{"sealed": true}\n', encoding="utf-8")
    digest = hashlib.sha256(b'{"sealed": true}\n').hexdigest()

    record = tmp_path / "reports" / "detector_eval_record.json"
    record.write_text(
        json.dumps({"output": "reports/detector_eval.json", "output_sha256": digest}),
        encoding="utf-8",
    )
    assert verify_all.check_sealed_eval_provenance(tmp_path).status == "PASS"

    # Tampered eval file
    eval_file.write_text('{"sealed": false}\n', encoding="utf-8")
    bad = verify_all.check_sealed_eval_provenance(tmp_path)
    assert bad.status == "FAIL"
    assert "mismatch" in bad.detail

    # Unexpected output path
    record.write_text(
        json.dumps({"output": "reports/other.json", "output_sha256": digest}),
        encoding="utf-8",
    )
    assert verify_all.check_sealed_eval_provenance(tmp_path).status == "FAIL"


def test_format_summary_table():
    rows = [
        verify_all.CheckResult("check a", "PASS", 0.12, "ok"),
        verify_all.CheckResult("check b", "SKIP", 0.0, "skipped"),
        verify_all.CheckResult("check c", "FAIL", 1.5, "broken"),
    ]
    out = verify_all.format_summary(rows)
    assert "check a" in out
    assert "Total: 1 passed, 1 failed, 1 skipped in 1.62s" in out


def test_check_critical_conversations_pass_and_fail(tmp_path: Path):
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "critical_conversations.md").write_text("# guide\n", encoding="utf-8")
    (reports / "critical_conversations.html").write_text("<!DOCTYPE html>\n", encoding="utf-8")
    (reports / "exchange_results.json").write_text(
        json.dumps(
            {
                "counts": {
                    "indicators": {
                        "critical_exchange": {"exchanges_both_passes": 2},
                        "system_critique": {"exchanges_both_passes": 1},
                        "built_in_dialogue": {"exchanges_both_passes": 1},
                        "critics_1": {"exchanges_both_passes": 1},
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    (reports / "dialogue_results.json").write_text(
        json.dumps(
            {
                "headline": {
                    "estimates": {"emergent_argument": {"unresolved_as_false": {"numerator": 1}}}
                }
            }
        ),
        encoding="utf-8",
    )
    conv_path = reports / "critical_conversations.json"
    conv_path.write_text(
        json.dumps(
            {
                "critical_exchanges": [
                    {"is_system_critique": True, "built_in_dialogue": True, "solo_voice": False},
                    {"is_system_critique": False, "built_in_dialogue": False, "solo_voice": True},
                ],
                "emergent_debates": [{"thread_id": "D094"}],
            }
        ),
        encoding="utf-8",
    )
    assert verify_all.check_critical_conversations(tmp_path).status == "PASS"

    # Count drift fails
    conv_path.write_text(
        json.dumps({"critical_exchanges": [], "emergent_debates": []}),
        encoding="utf-8",
    )
    bad = verify_all.check_critical_conversations(tmp_path)
    assert bad.status == "FAIL"
    assert "mismatch" in bad.detail

    # Missing HTML fails
    (reports / "critical_conversations.html").unlink()
    assert verify_all.check_critical_conversations(tmp_path).status == "FAIL"


def test_run_all_fast_passes_on_repo():
    results = verify_all.run_all(root=verify_all.ROOT, fast=True)
    by_name = {r.name: r for r in results}
    assert by_name["pytest tests/"].status == "SKIP"
    assert by_name["notebook (read-only)"].status == "SKIP"
    assert all(r.ok for r in results), [(r.name, r.status, r.detail) for r in results if not r.ok]
