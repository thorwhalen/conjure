# Line formats and anchors (all facets)

An **anchor** names the part a line rests on: `[§0063 p.99-100]` inside a source's own files (`corpus/<source>/...`), `[<source-id> §0063]` anywhere else. The number is the part's `seq` from `corpus/<source>/map.md`; copy the pages from the map.

A **quotation** is at most 25 words. Everything else is paraphrase, in your own words.

| File | One line looks like |
|---|---|
| `<first>-<last>.gists.md` | `- [§0063] When inheriting is right: specialising a type; never to borrow methods.` |
| `<first>-<last>.takeaways.md` | `- Reuse behaviour by composition; inherit only for a true "is a", because ... #inheritance (note: composition) [§0063 p.99-100]` (no id: merge numbers them) |
| `<first>-<last>.glossary.md` | `- **convex set**: a set containing every segment between two of its points [§0012 p.20]` |
| `<first>-<last>.positions.jsonl` | one JSON object per line, the position record below |
| `<first>-<last>.formulas.jsonl` | `{"function": "...", "path": "scripts/<module>.py", "seq": 12, "label": "(3.2)", "status": "verified", "oracle": "source", "tests": "tests/test_<module>.py"}` |

Part files go in `corpus/<source>/parts/`, named with the `first` and `last` numbers of your task.

## The position record

```json
{"id": "a1", "author": "A. Author", "topic": ["regularisation"],
 "claim": "One sentence, paraphrase.",
 "qualifier": "the source's own hedge words, verbatim, e.g. 'in most practical cases' ('' if none)",
 "stance": "asserts|denies|doubts|proposes|recommends",
 "voice": "own|reporting-others|quoting-to-refute|hypothetical",
 "conditions": "scope, domain, population, time",
 "basis": "argument|example|data|authority|experience",
 "anchors": [{"seq": 12, "quote": "at most 25 words, copied exactly from that part"}],
 "written": "2009", "status": "current|revised|retracted|uncertain",
 "conflicts_with": [{"id": "a3", "kind": "revision|scope|tension|contradiction|disagrees-with", "direction": "earlier|later|"}]}
```

`id` is yours to choose within the file (merge renames it); a `conflicts_with` entry may name an id in your own file or an existing id from `corpus/<source>/positions.jsonl`. `qualifier` and at least one anchor are required; the anchor's `quote` must occur in that part's text, or the lint rejects the record.
