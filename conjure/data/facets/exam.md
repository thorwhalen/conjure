# Facet: exam

Write `exam/items.jsonl`: questions whose answers are in the corpus, to test the built agent (and every later version of it). Evidence: `docs/research/r6-depth-growth-evaluation.md`.

One JSON line per item: `{"id": "q001", "type": "detail|definition|formula|position|multi-hop|global|boundary", "question": "...", "answer": "short, paraphrase", "anchors": [{"source": "...", "seq": 12}], "difficulty": 1-3}`.

- About 15 items per type for a book, spread over the parts; fewer for a short corpus.
- **position** items ask what the author holds on a point with a recorded position; for a position with `conflicts_with`, the answer names both sides.
- **boundary** items ask about something after the corpus's date or outside its scope; the answer is "the corpus is silent", with `"anchors": []` (every other type needs at least one anchor).
- **multi-hop** items need two parts; **global** items need the whole work.
- Write the question as a user would ask it, without the source's wording, so the agent must find the part rather than match words.
