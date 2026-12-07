"""Tests for check_article.py helpers, failure detection, and repo documents."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import check_article


def test_plain_strips_commas_and_percent():
    assert check_article._plain("84,816") == "84816"
    assert check_article._plain("49.2%") == "49.2"
    assert check_article._plain("1,234.5%") == "1234.5"


def test_rounded_uses_half_up():
    # Banker's rounding would round 0.025 to 0.02; ROUND_HALF_UP gives 0.03.
    assert check_article._rounded(0.025, 1, 2) == "0.03"
    assert check_article._rounded(0.4915, 100, 1) == "49.2"
    assert check_article._rounded(112.55, 1, 0) == "113"


def test_combine_modes_and_invalid():
    assert check_article._combine("sum", [10, 20, 5]) == 35
    assert check_article._combine("product", [2, 3, 4]) == 24
    assert check_article._combine("ratio", [15, 3]) == 5.0
    with pytest.raises(ValueError, match="unknown combine"):
        check_article._combine("diff", [5, 2])


def test_lookup_nested_dicts_and_lists():
    data = {"a": [{"b": 42}, {"b": 99}]}
    assert check_article._lookup(data, "a.0.b") == 42
    assert check_article._lookup(data, "a.1.b") == 99


def test_document_body_strips_frontmatter_and_comments():
    raw = "---\ntitle: Test\n---\nHello <!-- 999 hidden --> world.\n"
    assert check_article._document_body(raw) == "Hello  world.\n"
    assert check_article._document_body("No frontmatter <!-- 123 --> ok") == "No frontmatter  ok"


def test_strip_non_statistics_and_number_tokens():
    body = (
        "1. In 1941 (p. 28 n. 1; pp. 40–42; 9(1)) see https://example.com/123 "
        'and [link](img/01_chart.png)[^1]. Quoted: "100% pure". '
        "Actual stats: 49.2% of 84,816 comments."
    )
    stripped = check_article._strip_non_statistics(body, ["100% pure"])
    tokens = check_article._number_tokens(stripped)
    assert tokens == ["49.2%", "84,816"]


def test_check_numbers_listed_passes_and_catches_mismatches():
    body = "Share is 49.2% of 100 comments."
    numbers = [{"text": "49.2%"}, {"text": "100"}]
    assert check_article.check_numbers_listed(body, [], numbers) == []

    missing_in_spec = check_article.check_numbers_listed(body, [], [{"text": "100"}])
    assert any("49.2%" in msg and "not listed" in msg for msg in missing_in_spec)

    extra_in_spec = check_article.check_numbers_listed(
        body, [], [{"text": "49.2%"}, {"text": "100"}, {"text": "77"}]
    )
    assert any("77" in msg and "does not appear" in msg for msg in extra_in_spec)


def test_check_numbers_match_sources_json_combine_and_line(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(check_article, "ROOT", tmp_path)
    (tmp_path / "stats.json").write_text(
        json.dumps({"share": 0.4916, "counts": [10, 30], "total": 80}),
        encoding="utf-8",
    )
    (tmp_path / "rules.md").write_text("Line 1\nThreshold is 0.80 here.\n", encoding="utf-8")

    good_entries = [
        {
            "text": "49.2%",
            "source": "stats.json",
            "key": "share",
            "scale": 100,
            "decimals": 1,
            "value": 0.4916,
        },
        {
            "text": "40",
            "source": "stats.json",
            "keys": ["counts.0", "counts.1"],
            "combine": "sum",
            "value": [10, 30],
        },
        {
            "text": "0.50",
            "source": "stats.json",
            "keys": ["counts.0", "total"],
            "combine": "ratio",
            "scale": 4,
            "decimals": 2,
            "value": [10, 80],
        },
        {"text": "0.80", "source": "rules.md", "line": 2, "value": "0.80"},
    ]
    assert check_article.check_numbers_match_sources(good_entries) == []

    bad_entries = [
        # Recorded value disagrees with source
        {
            "text": "49.2%",
            "source": "stats.json",
            "key": "share",
            "scale": 100,
            "decimals": 1,
            "value": 0.50,
        },
        # Rounding disagrees with shown text
        {
            "text": "49.1%",
            "source": "stats.json",
            "key": "share",
            "scale": 100,
            "decimals": 1,
            "value": 0.4916,
        },
        # Combined keys mismatch
        {
            "text": "40",
            "source": "stats.json",
            "keys": ["counts.0", "counts.1"],
            "combine": "sum",
            "value": [10, 29],
        },
        # Line does not contain token
        {"text": "0.90", "source": "rules.md", "line": 2, "value": "0.90"},
    ]
    failures = check_article.check_numbers_match_sources(bad_entries)
    assert len(failures) == 4


def test_check_adorno_quotes_and_comment_quotes(tmp_path: Path, monkeypatch):
    quote = "Music today is largely a social cement."
    comment_text = "Every song literally sounds the same."
    ledger = tmp_path / "adorno_claims.md"
    ledger.write_text(f'Quote: "{quote}" (p. 39)\n', encoding="utf-8")
    comments = tmp_path / "comments.json"
    comments.write_text(
        json.dumps([{"cid": "c1", "text": comment_text}]),
        encoding="utf-8",
    )
    monkeypatch.setattr(check_article, "LEDGER", ledger)
    monkeypatch.setattr(check_article, "COMMENTS", comments)

    body = f'Adorno wrote "{quote}" User said "{comment_text}"'
    assert check_article.check_adorno_quotes(body, [{"text": quote}]) == []
    assert check_article.check_comment_quotes(body, [{"cid": "c1", "text": comment_text}]) == []

    # Failures on fabricated quote / wrong cid / absent from body
    q_fail = check_article.check_adorno_quotes(body, [{"text": "Not in ledger or body"}])
    assert len(q_fail) == 2

    c_fail = check_article.check_comment_quotes(
        body, [{"cid": "missing_cid", "text": comment_text}]
    )
    assert len(c_fail) == 1 and "missing_cid" in c_fail[0]

    c_absent = check_article.check_comment_quotes(
        "Empty body", [{"cid": "c1", "text": comment_text}]
    )
    assert len(c_absent) == 1 and "not quoted" in c_absent[0]


@pytest.mark.parametrize(
    ("doc", "numbers"),
    [
        ("article/adorno-culture-industry-youtube.md", "article/numbers.json"),
        ("article/full-version.md", "article/full-version-numbers.json"),
        ("reports/findings.md", "reports/findings_numbers.json"),
    ],
)
def test_repo_documents_pass_check_article(doc: str, numbers: str):
    root = check_article.ROOT
    rc = check_article.main([str(root / doc), str(root / numbers)])
    assert rc == 0
