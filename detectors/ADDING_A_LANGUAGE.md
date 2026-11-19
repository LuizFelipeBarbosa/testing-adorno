# Adding a language to existing cues

For writers who add Spanish, Portuguese or Korean patterns to cues whose English version already exists.

## What this is for

The study measures how often kinds of YouTube comment occur under 15 pop songs. Each kind (a "concept") is defined in `docs/concepts.md` and detected by a function that combines atomic cues. The English cues and the concept functions are written. Your job is to make the same cues work in your language, so that a comment in your language is detected on the same terms as an English one.

Detectors are scored once on a held-out set of coded comments that nobody writing patterns has seen. You work with development items only. Patterns that memorise development comments will fail on the held-out set, and that failure is what gets published. Write the general ways your language expresses each cue, as a fluent speaker would list them, and use the development items and the corpus to check them.

## What you may read and run

Read: everything in `detector_workspace/` (start with `README.md`), the `detectors/` package (`WRITING_PATTERNS.md` first, then the English cue files you are extending and the concept functions that use them), `docs/concepts.md`, `docs/codebook.md`, `docs/codebook_v2_supplement.md`, `docs/detector_rules.md`, `run_detectors.py`.

Run: `.venv/bin/python run_detectors.py`; `.venv/bin/python evaluate_detectors.py --half development` (writes `reports/generated/detector_eval_development.json` and error lists under `reports/generated/detector_errors_development/`); the tests.

Do not open `annotation/`, anything else under `reports/`, `article/`, or other files under `docs/`. Do not run held-out scoring.

`detector_workspace/corpus.jsonl` is the whole unlabelled corpus. Use it to see what a pattern catches at scale: read a sample of its hits in your language. This is the best check on a pattern, because the development set has few items in any one language.

## Where your language's coded items are

- Spanish: `detector_workspace/development_items.jsonl` has several hundred Spanish items. Development scoring reports a `spanish` group per concept.
- Portuguese and Korean: `detector_workspace/supplement_development_items.jsonl` (150 items each). Development scoring reports them under `supplement.frames.pt` and `supplement.frames.ko`. These are small: use them as a check, and rely on your knowledge of the language and on corpus samples for coverage.

## What to write

For each cue you were assigned:

1. Read `<cue>.yaml` (its description) and `<cue>.en.yaml` (what the English patterns cover and exclude), and how the concept functions use the cue.
2. Create `detectors/cues/<cue>.<lang>.yaml`: a YAML list of entries, each with `pattern`, `match` and `no_match` examples that you write. Cover the same meaning as the English cue, in the ways your language actually says it, including informal spellings, missing accents, abbreviations and slang common in YouTube comments. Do not translate the English patterns word for word.
3. Skip a cue only if English loanwords already cover your language or the cue is language-independent (files named `<cue>.any.yaml`); say which you skipped and why.
4. Add what the context helpers need for your language to `detectors/lexicons/<lang>.yaml`: negators, clause-break conjunctions, positive idioms that contain a negator, exemption and attribution frames, second-person address. Re-read the file before each edit; another writer may be editing it.

Do not change the English files, the concept functions, or the framework. If a concept function cannot work for your language as written (word order, a token window that is too short, a helper that assumes spaces between words), do not patch around it: describe the problem precisely in your report with an example.

Korean: patterns match as substrings, and the loader requires at least two syllables unless the entry declares a context. Read the Korean section of `WRITING_PATTERNS.md`.

If a run fails on a file you do not own, wait a little and rerun; others are writing at the same time.

## Report back

In your final message, from development scoring only:

- per concept that uses your cues: precision and recall in your language's group or frame, with counts;
- the cue files you wrote, with the number of patterns in each, and any cue you skipped with the reason;
- corpus-wide hit counts per concept after your additions, and how many of your patterns never matched in the corpus;
- anything in a concept function that does not work for your language;
- where you expect your patterns to fail on unseen comments.

Do not paste more comment text than a few words needed to make a point. Do not commit.
