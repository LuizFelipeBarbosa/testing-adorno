"""Check the article draft against its sources.

Reads article/adorno-culture-industry-youtube.md and article/numbers.json and checks that
(a) every number in the article body is listed in numbers.json,
(b) every listed number matches its source after the article's rounding,
(c) every Adorno quotation occurs verbatim in docs/adorno_claims.md,
(d) every quoted comment occurs verbatim in the data under its recorded cid.
Exits non-zero if any check fails.
"""

import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTICLE = ROOT / "article" / "adorno-culture-industry-youtube.md"
NUMBERS = ROOT / "article" / "numbers.json"
LEDGER = ROOT / "docs" / "adorno_claims.md"
COMMENTS = ROOT / "data" / "comments_merged.json"

NUMBER_TOKEN = re.compile(r"(?<![\w.,])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?")

# Numbers that are not statistics: printed, then removed before tokens are collected.
IGNORED = {
    "page reference": re.compile(r"\b(?:pp?|n)\.\s?\d+(?:[–-]\d+)?"),
    "year": re.compile(r"\b(?:19|20)\d{2}\b"),
    "volume(issue)": re.compile(r"\b\d+\(\d+\)"),
    "list or section number": re.compile(r"(?m)^\d+\.(?=\s)"),
}


def main():
    spec = json.loads(NUMBERS.read_text(encoding="utf-8"))
    body = _article_body(ARTICLE.read_text(encoding="utf-8"))
    quoted = [q["text"] for q in spec["quotes"]] + [c["text"] for c in spec["comments"]]

    failures = []
    failures += check_numbers_listed(body, quoted, spec["numbers"])
    failures += check_numbers_match_sources(spec["numbers"])
    failures += check_adorno_quotes(body, spec["quotes"])
    failures += check_comment_quotes(body, spec["comments"])

    print()
    if failures:
        print(f"FAILED: {len(failures)} problem(s)")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("All checks passed.")
    return 0


def check_numbers_listed(body, quoted, numbers):
    print("(a) Every number in the article body is listed in numbers.json")
    tokens = _number_tokens(_strip_non_statistics(body, quoted))
    listed = {n["text"] for n in numbers}
    failures = [f"number {t!r} in the article is not listed" for t in sorted(set(tokens) - listed)]
    failures += [f"listed number {t!r} does not appear in the article" for t in sorted(listed - set(tokens))]
    print(f"    {len(tokens)} number tokens, {len(set(tokens))} distinct, {len(listed)} listed")
    return failures


def check_numbers_match_sources(numbers):
    print("(b) Every listed number matches its source value after rounding")
    failures = []
    for entry in numbers:
        problem = _check_number(entry)
        if problem:
            failures.append(f"{entry['text']!r} ({entry['source']}): {problem}")
    print(f"    {len(numbers) - len(failures)} of {len(numbers)} match")
    return failures


def check_adorno_quotes(body, quotes):
    print("(c) Every Adorno quotation occurs verbatim in docs/adorno_claims.md")
    ledger = LEDGER.read_text(encoding="utf-8")
    failures = []
    for quote in quotes:
        if quote["text"] not in ledger:
            failures.append(f"quotation not in the ledger: {quote['text'][:60]!r}")
        if quote["text"] not in body:
            failures.append(f"quotation not in the article: {quote['text'][:60]!r}")
    print(f"    {len(quotes)} quotations checked")
    return failures


def check_comment_quotes(body, comments):
    print("(d) Every quoted comment occurs verbatim in the data under its cid")
    texts = {c["cid"]: c["text"] for c in json.loads(COMMENTS.read_text(encoding="utf-8"))}
    failures = []
    for comment in comments:
        if comment["text"] not in texts.get(comment["cid"], ""):
            failures.append(f"comment {comment['cid']} does not contain {comment['text'][:60]!r}")
        if comment["text"] not in body:
            failures.append(f"comment {comment['cid']} is not quoted in the article")
    print(f"    {len(comments)} comments checked")
    return failures


def _article_body(text):
    """The Markdown after the frontmatter, without HTML comments (figure notes do not render)."""
    body = text.split("\n---\n", 1)[1]
    return re.sub(r"<!--.*?-->", "", body, flags=re.S)


def _strip_non_statistics(body, quoted):
    """Remove URLs, footnote markers, quoted text and the IGNORED patterns, printing what was ignored."""
    body = re.sub(r"https?://\S+", " ", body)
    body = re.sub(r"\[\^\d+\]:?", " ", body)
    for text in sorted(quoted, key=len, reverse=True):
        body = body.replace(text, " ")
    for label, pattern in IGNORED.items():
        found = pattern.findall(body)
        print(f"    ignored ({label}): {', '.join(sorted(set(found), key=found.index)) or 'none'}")
        body = pattern.sub(" ", body)
    return body


def _number_tokens(text):
    return NUMBER_TOKEN.findall(text)


def _check_number(entry):
    """Return a description of the mismatch, or None if the entry matches its source."""
    path = ROOT / entry["source"]
    if "key" in entry:
        actual = _lookup(json.loads(path.read_text(encoding="utf-8")), entry["key"])
        if actual != entry["value"]:
            return f"source holds {actual!r} at {entry['key']}, numbers.json says {entry['value']!r}"
        expected = _rounded(entry["value"], entry.get("scale", 1), entry.get("decimals", 0))
    else:
        line = path.read_text(encoding="utf-8").splitlines()[entry["line"] - 1]
        expected = _plain(str(entry["value"]))
        if expected not in {_plain(t) for t in _number_tokens(line)}:
            return f"line {entry['line']} does not contain {entry['value']!r}"
    shown = _plain(entry["text"])
    if shown != expected:
        return f"article shows {shown}, source rounds to {expected}"
    return None


def _plain(token):
    return token.replace(",", "").rstrip("%")


def _lookup(data, key):
    for part in key.split("."):
        data = data[int(part)] if isinstance(data, list) else data[part]
    return data


def _rounded(value, scale, decimals):
    exponent = Decimal(1).scaleb(-decimals)
    return str((Decimal(str(value)) * Decimal(scale)).quantize(exponent, rounding=ROUND_HALF_UP))


if __name__ == "__main__":
    sys.exit(main())
