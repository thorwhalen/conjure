# Facet: positions

Write `corpus/<source>/parts/<first>-<last>.positions.jsonl`: one position record per line (schema in `_formats.md`), for what the author **holds** in your range: claims they assert or deny, methods they recommend, views they reject.

How to tell a position from a passage:

- **voice**: is the author speaking for themselves (`own`), reporting someone else's view (`reporting-others`), quoting it to refute it (`quoting-to-refute`), or reasoning hypothetically (`hypothetical`)? Only `own` positions speak for the author; record the others too, marked, because an agent will otherwise attribute them to the author.
- **qualifier**: copy the hedge words verbatim ("in most cases", "we believe", "for convex problems"). Empty string only when the text states it flatly.
- **conditions**: when the position holds (scope, domain, population, period).
- **anchors**: at least one, with a `quote` of at most 25 words copied **exactly** from that part's text file; the lint checks it occurs there.
- **written**: the year of the work (or of the edition, when it changed the claim).

Conflicts: read `corpus/<source>/positions.jsonl` (positions already recorded). When a position in your range revises, narrows, contradicts or is in tension with one there or in your own file, add a `conflicts_with` entry with the `kind` (`revision` for the same author's later change, `scope` when conditions differ and there is no real conflict, `tension`, `contradiction`) and the `direction` (`later` if yours is the later one). Never merge two positions into one, and never resolve a conflict the author left open.

Aim for the positions a reader would want the author's view on; a dense argumentative chapter may hold ten, a technical one two or three.
