"""Regex comment detectors. One comment flows through the modules in this order:

normalize.normalize(text, song, artists, is_reply)  -> Comment (views + tokens)
cues.find_hits(comment, cues.load_cues())           -> [CueHit, ...]
composites.REGISTRY[concept](comment, hits, parent, parent_hits) -> bool
    (detectors in concepts_part1.py / concepts_part2.py),
    using context.is_negated / attribution_spans / inside / same_clause ...

run_detectors.py applies this to the whole corpus; WRITING_PATTERNS.md explains
how to add patterns.
"""
