"""Tests for article_figures.py."""

from __future__ import annotations

from pathlib import Path

import article_figures

EXPECTED_PNGS = [
    "01_what_comments_do.png",
    "02_parts_of_the_music.png",
    "03_replies_to_critics.png",
    "04_critical_exchanges.png",
    "05_regex_scores.png",
    "06_toplevel_vs_replies.png",
    "07_rollcalls_by_song.png",
    "08_exchange_critique_anatomy.png",
]

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def test_generate_all_writes_valid_pngs_to_custom_dir(tmp_path: Path) -> None:
    """generate_all(out_dir=...) writes all 8 non-empty valid PNGs into out_dir only."""
    written = article_figures.generate_all(out_dir=tmp_path)
    assert [p.name for p in written] == EXPECTED_PNGS
    for path in written:
        assert path.parent == tmp_path
        assert path.is_file()
        data = path.read_bytes()
        assert len(data) > 5_000, f"{path.name} is unexpectedly small ({len(data)} bytes)"
        assert data.startswith(PNG_MAGIC), f"{path.name} does not have a valid PNG signature"


def test_main_cli_out_dir(tmp_path: Path, capsys) -> None:
    """CLI --out-dir renders all 8 figures into the requested directory."""
    out = tmp_path / "figs"
    article_figures.main(["--out-dir", str(out)])
    captured = capsys.readouterr()
    for name in EXPECTED_PNGS:
        path = out / name
        assert path.is_file()
        assert name in captured.out
