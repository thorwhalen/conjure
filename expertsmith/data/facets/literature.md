# Facet: literature

Give the agent the wider literature: what the source cites and why. Evidence behind this procedure: `docs/research/r5-literature-and-packages.md` in the expertsmith repository.

Input: `corpus/<source>/extract/references.jsonl` (bibliography entries and DOIs, arXiv ids and URLs found in the text, each with the part it came from).

1. **Resolve, do not parse.** For each entry: by DOI or arXiv id when present; otherwise search the whole string against Crossref (`https://api.crossref.org/works?query.bibliographic=<string>&rows=3`) or OpenAlex (`https://api.openalex.org/works?search=<string>`). Accept a hit only if the title, first author and year agree with the string.
2. **Append** one JSON line per resolved work to `literature.jsonl` at the bundle root: `{"id", "title", "authors", "year", "doi", "url", "cited_in": [seq, ...], "why": "what the source uses it for, one line, from the citing part", "verified_by": "crossref|openalex|arxiv|doi.org"}`. Unresolved entries get `"verified_by": "unresolved"` and keep their string as `title`.
3. **One step outward, capped**: for at most the 10 most-cited works, add OpenAlex `related_works` only if they are directly relevant; mark them `"cited_in": []` and `"why": "related (OpenAlex)"`.

Never write a field from memory: every field comes from the source text or the API response. Pause at least one second between Crossref or OpenAlex calls and three seconds between arXiv calls, one call at a time (their terms of use); this facet runs on one worker.
