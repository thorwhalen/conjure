# Facet: topics (level 4: synthesis across parts and sources)

Write `topics/<name>.md` at the bundle root for ideas that several parts or sources treat: one page per idea, each paragraph anchored `[<source> §NNNN]`.

- Present each source's or part's view separately, in date order, with its anchor; then the relation between them. No consensus line: if they disagree, the page says so and stops there.
- Record links between positions of different sources or distant chapters in `corpus/links.jsonl`: `{"a": "<position id>", "b": "<position id>", "kind": "disagrees-with|tension|contradiction|scope|revision", "direction": "", "note": "one line"}`. Merge applies them to both sides.
