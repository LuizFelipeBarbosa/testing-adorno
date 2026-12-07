"""One-command verification harness for the testing-adorno repository.

    python verify_all.py          # run every check (guards, hashes, docs, pytest, notebook)
    python verify_all.py --fast   # skip pytest and notebook execution

Checks performed (in order):
  1. Frozen detectors/ guard: git diff against tag `detectors-v1` and working tree are empty.
  2. Corpus provenance: SHA-256 of data/comments_merged.json matches reports/results.json.
  3. Sealed evaluation provenance: SHA-256 of reports/detector_eval.json matches its record.
  4. Document integrity: check_article.py passes on all three prose documents.
  5. Critical conversations archive: reports/critical_conversations.{json,md,html} exist and
     match reports/exchange_results.json and reports/dialogue_results.json counts.
  6. Unit test suite: pytest tests/ -q passes (skipped with --fast).
  7. Notebook execution: testing-adorno.ipynb executes read-only via nbconvert (skipped --fast).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEAL_TAG = "detectors-v1"
DOCS: tuple[tuple[str, str, str], ...] = (
    ("doc: short article", "article/adorno-culture-industry-youtube.md", "article/numbers.json"),
    ("doc: full article", "article/full-version.md", "article/full-version-numbers.json"),
    ("doc: findings", "reports/findings.md", "reports/findings_numbers.json"),
)


@dataclass(frozen=True)
class CheckResult:
    """Outcome of a single verification step."""

    name: str
    status: str  # "PASS", "FAIL", or "SKIP"
    elapsed_s: float
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status != "FAIL"


def sha256_file(path: Path) -> str:
    """Return the hex SHA-256 digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_detectors_frozen(root: Path, seal_tag: str = SEAL_TAG) -> CheckResult:
    """Verify detectors/ has no committed, staged, or unstaged diff from `seal_tag`."""
    t0 = time.monotonic()
    name = f"detectors/ frozen ({seal_tag})"
    commands = (
        ("committed diff", ["git", "-C", str(root), "diff", seal_tag, "HEAD", "--", "detectors"]),
        ("unstaged diff", ["git", "-C", str(root), "diff", "--", "detectors"]),
        ("staged diff", ["git", "-C", str(root), "diff", "--cached", "--", "detectors"]),
    )
    for label, cmd in commands:
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout).strip().splitlines()
            msg = err[0] if err else f"git exited {proc.returncode}"
            return CheckResult(name, "FAIL", time.monotonic() - t0, f"{label}: {msg}")
        if proc.stdout.strip():
            first_line = proc.stdout.strip().splitlines()[0]
            return CheckResult(
                name, "FAIL", time.monotonic() - t0, f"{label} non-empty: {first_line}"
            )
    return CheckResult(
        name, "PASS", time.monotonic() - t0, "no committed, staged, or unstaged diff"
    )


def check_corpus_provenance(root: Path) -> CheckResult:
    """Verify data/comments_merged.json SHA-256 matches reports/results.json."""
    t0 = time.monotonic()
    name = "corpus SHA-256"
    corpus = root / "data" / "comments_merged.json"
    results = root / "reports" / "results.json"
    for path in (corpus, results):
        if not path.is_file():
            rel = path.relative_to(root)
            return CheckResult(name, "FAIL", time.monotonic() - t0, f"missing {rel}")
    meta = json.loads(results.read_text(encoding="utf-8")).get("meta", {})
    expected = meta.get("dataset_sha256")
    if not expected:
        return CheckResult(
            name, "FAIL", time.monotonic() - t0, "meta.dataset_sha256 missing in results.json"
        )
    actual = sha256_file(corpus)
    if actual != expected:
        return CheckResult(
            name,
            "FAIL",
            time.monotonic() - t0,
            f"mismatch: actual {actual[:12]} != recorded {expected[:12]}",
        )
    return CheckResult(name, "PASS", time.monotonic() - t0, f"sha256 {actual[:12]}...")


def check_sealed_eval_provenance(root: Path) -> CheckResult:
    """Verify reports/detector_eval.json SHA-256 matches reports/detector_eval_record.json."""
    t0 = time.monotonic()
    name = "sealed detector_eval SHA-256"
    record_path = root / "reports" / "detector_eval_record.json"
    if not record_path.is_file():
        return CheckResult(
            name, "FAIL", time.monotonic() - t0, "missing reports/detector_eval_record.json"
        )
    record = json.loads(record_path.read_text(encoding="utf-8"))
    rel_output = record.get("output")
    expected = record.get("output_sha256")
    if rel_output != "reports/detector_eval.json" or not expected:
        return CheckResult(
            name, "FAIL", time.monotonic() - t0, "unexpected detector_eval_record.json schema"
        )
    eval_path = root / rel_output
    if not eval_path.is_file():
        return CheckResult(name, "FAIL", time.monotonic() - t0, f"missing {rel_output}")
    actual = sha256_file(eval_path)
    if actual != expected:
        return CheckResult(
            name,
            "FAIL",
            time.monotonic() - t0,
            f"mismatch: actual {actual[:12]} != recorded {expected[:12]}",
        )
    return CheckResult(name, "PASS", time.monotonic() - t0, f"sha256 {actual[:12]}...")


def check_critical_conversations(root: Path) -> CheckResult:
    """Verify reports/critical_conversations.{json,md,html} exist and match report counts."""
    t0 = time.monotonic()
    name = "critical conversations archive"
    reports_dir = root / "reports"
    required = (
        reports_dir / "critical_conversations.json",
        reports_dir / "critical_conversations.md",
        reports_dir / "critical_conversations.html",
        reports_dir / "exchange_results.json",
        reports_dir / "dialogue_results.json",
    )
    for path in required:
        if not path.is_file():
            rel = path.relative_to(root)
            return CheckResult(name, "FAIL", time.monotonic() - t0, f"missing {rel}")

    conv = json.loads((reports_dir / "critical_conversations.json").read_text(encoding="utf-8"))
    ex_res = json.loads((reports_dir / "exchange_results.json").read_text(encoding="utf-8"))
    dlg_res = json.loads((reports_dir / "dialogue_results.json").read_text(encoding="utf-8"))

    ind = ex_res["counts"]["indicators"]
    exchanges = conv.get("critical_exchanges", [])
    debates = conv.get("emergent_debates", [])
    sys_n = sum(bool(x.get("is_system_critique")) for x in exchanges)
    bid_n = sum(bool(x.get("built_in_dialogue")) for x in exchanges)
    solo_n = sum(bool(x.get("solo_voice")) for x in exchanges)
    expected_checks = (
        ("critical_exchanges", len(exchanges), ind["critical_exchange"]["exchanges_both_passes"]),
        ("system_critique", sys_n, ind["system_critique"]["exchanges_both_passes"]),
        ("built_in_dialogue", bid_n, ind["built_in_dialogue"]["exchanges_both_passes"]),
        ("solo_voice", solo_n, ind["critics_1"]["exchanges_both_passes"]),
        (
            "emergent_debates",
            len(debates),
            dlg_res["headline"]["estimates"]["emergent_argument"]["unresolved_as_false"][
                "numerator"
            ],
        ),
    )
    for label, actual, expected in expected_checks:
        if actual != expected:
            return CheckResult(
                name,
                "FAIL",
                time.monotonic() - t0,
                f"{label} mismatch: {actual} != {expected}",
            )
    return CheckResult(
        name,
        "PASS",
        time.monotonic() - t0,
        f"{len(exchanges)} exchanges ({bid_n} dialogue, {sys_n} system, {solo_n} solo) + {len(debates)} debates",
    )


def check_document(
    root: Path, label: str, doc_rel: str, numbers_rel: str, python: str = sys.executable
) -> CheckResult:
    """Run check_article.py on a single document and its numbers JSON."""
    t0 = time.monotonic()
    cmd = [python, str(root / "check_article.py"), str(root / doc_rel), str(root / numbers_rel)]
    proc = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True)
    if proc.returncode != 0:
        combined = proc.stdout + "\n" + proc.stderr
        lines = [line.strip() for line in combined.splitlines() if line.strip()]
        fallback = lines[-1] if lines else "failed"
        summary = next((line for line in lines if line.startswith("FAILED:")), fallback)
        return CheckResult(label, "FAIL", time.monotonic() - t0, summary)
    return CheckResult(label, "PASS", time.monotonic() - t0, "All checks passed.")


def check_pytest(root: Path, python: str = sys.executable) -> CheckResult:
    """Run the unit test suite via pytest."""
    t0 = time.monotonic()
    name = "pytest tests/"
    cmd = [python, "-m", "pytest", "tests/", "-p", "no:cacheprovider", "-q"]
    proc = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True)
    combined = proc.stdout + "\n" + proc.stderr
    lines = [line.strip() for line in combined.splitlines() if line.strip()]
    tail = lines[-1] if lines else f"exit {proc.returncode}"
    status = "PASS" if proc.returncode == 0 else "FAIL"
    return CheckResult(name, status, time.monotonic() - t0, tail)


def check_notebook(root: Path, python: str = sys.executable) -> CheckResult:
    """Execute testing-adorno.ipynb read-only via jupyter nbconvert to stdout -> devnull."""
    t0 = time.monotonic()
    name = "notebook (read-only)"
    notebook = root / "testing-adorno.ipynb"
    if not notebook.is_file():
        return CheckResult(name, "FAIL", time.monotonic() - t0, "missing testing-adorno.ipynb")
    cmd = [
        python,
        "-m",
        "jupyter",
        "nbconvert",
        "--to",
        "notebook",
        "--execute",
        "--stdout",
        str(notebook),
    ]
    proc = subprocess.run(
        cmd, cwd=str(root), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True
    )
    if proc.returncode != 0:
        err_lines = [line.strip() for line in proc.stderr.splitlines() if line.strip()]
        tail = err_lines[-1] if err_lines else f"exit {proc.returncode}"
        return CheckResult(name, "FAIL", time.monotonic() - t0, tail)
    return CheckResult(
        name, "PASS", time.monotonic() - t0, "executed cleanly (working tree untouched)"
    )


def run_all(
    root: Path = ROOT, fast: bool = False, python: str = sys.executable
) -> list[CheckResult]:
    """Execute the full verification suite and return every CheckResult."""
    results = [
        check_detectors_frozen(root),
        check_corpus_provenance(root),
        check_sealed_eval_provenance(root),
    ]
    for label, doc_rel, numbers_rel in DOCS:
        results.append(check_document(root, label, doc_rel, numbers_rel, python=python))
    results.append(check_critical_conversations(root))
    if fast:
        results.append(CheckResult("pytest tests/", "SKIP", 0.0, "skipped (--fast)"))
        results.append(CheckResult("notebook (read-only)", "SKIP", 0.0, "skipped (--fast)"))
    else:
        results.append(check_pytest(root, python=python))
        results.append(check_notebook(root, python=python))
    return results


def format_summary(results: list[CheckResult]) -> str:
    """Format verification results as a clean fixed-width summary table."""
    name_w = max(len("Check"), *(len(r.name) for r in results))
    status_w = max(len("Status"), *(len(r.status) for r in results))
    elapsed_w = max(len("Elapsed"), *(len(f"{r.elapsed_s:.2f}s") for r in results))
    header = f"{'Check':<{name_w}}  {'Status':<{status_w}}  {'Elapsed':>{elapsed_w}}  Detail"
    rule = "-" * len(header)
    lines = [header, rule]
    for res in results:
        elapsed = f"{res.elapsed_s:.2f}s"
        lines.append(
            f"{res.name:<{name_w}}  {res.status:<{status_w}}  {elapsed:>{elapsed_w}}  {res.detail}"
        )
    total_s = sum(r.elapsed_s for r in results)
    passed = sum(r.status == "PASS" for r in results)
    failed = sum(r.status == "FAIL" for r in results)
    skipped = sum(r.status == "SKIP" for r in results)
    lines.append(rule)
    lines.append(f"Total: {passed} passed, {failed} failed, {skipped} skipped in {total_s:.2f}s")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify repository invariants, provenance, docs, tests, and notebook."
    )
    parser.add_argument("--fast", action="store_true", help="skip pytest and notebook execution")
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root directory")
    args = parser.parse_args(argv)

    results = run_all(root=args.root, fast=args.fast)
    print(format_summary(results))
    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
