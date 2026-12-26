> built 2026-12-26 12:34 UTC from 52f564c (main) · expertsmith 0.0.1. Details: build_info.json

# index.html.md

# expertsmith

Build expert agents from a corpus. A book, an author’s articles or a set of papers become one folder that is at once an [Agent Skill](https://agentskills.io) (usable by any agent that reads skills), a corpus servable over MCP, and a Claude Code plugin.

```bash
pip install expertsmith
expertsmith build book.pdf --out book-expert --author "A. Author" --year 2009
expertsmith search book-expert "what does the author say about regularisation"
```

`build` is quick and makes no model calls: it cuts the source into parts (at its bookmarks or headings), extracts the formulas, numbered definitions, theorems and algorithms, and the references, writes a one-line gist per part, indexes everything, and emits a working skill. Every answer the built agent gives is anchored to a part: `[book §0012 p.20-21]`.

## Go deeper

The judgement work (synopses, anchored claims, the author’s positions with their hedges and conflicts, a glossary, tested scripts for the formulas, the literature, the packages that implement the methods, an exam) is planned as tasks and done by agents:

```bash
expertsmith plan book-expert                                 # the tasks, their model tier, a token estimate
expertsmith deepen book-expert                               # runs them with headless Claude Code, two at a time
expertsmith deepen book-expert --depth deep --facets +formulas,+literature
```

Depth has presets (`extract`, `light`, `medium`, `medium-deep` by default, `deep`) and facets you add or remove. A manifest records what exists for each part, so going deeper adds the missing work and never redoes what is there. Every agent-written line is checked by `expertsmith lint` before it is folded in: anchors resolve, quotations are short and occur in the text they cite, every position keeps the source’s own hedge, and every conflict link is returned by the other side.

To drive the work from your own agent instead, install the builder skill (`expertsmith install-skills`) and ask Claude Code to “go deeper on the book-expert agent”: it runs `expertsmith plan`, gives each task (`expertsmith brief`) to a worker subagent, then merges, lints and emits.

## Use a built agent

- **Claude Code, opened in the bundle’s folder:** nothing to install. `.claude/skills/<slug>` links to the skill (relative, so commit it with the rest, also where `.claude/` is ignored; where links cannot be made, `build` says so: copy the skill as below). For a bundle built by an earlier version, run `expertsmith emit` once.
- **Claude Code, anywhere else:** install the plugin in `book-expert/dist/claude/`, or copy `book-expert/skills/<slug>/` into `~/.claude/skills/`.
- **Any agent that reads skills or AGENTS.md:** point it at `book-expert/skills/<slug>/` or `book-expert/AGENTS.md`. The skill’s `scripts/corpus.py` searches the corpus with the Python standard library only.
- **MCP:** `pip install 'expertsmith[mcp]'`, then `expertsmith serve book-expert` (tools: `corpus_search`, `corpus_open_part`, `corpus_outline`, `corpus_positions`, `corpus_verify_quote`, `corpus_info`).

The built agent reports the author’s views in the third person by default and attributes every claim; `--voice first` makes it speak as the author, always opening with a line saying it is a simulation. When positions conflict (across works, or across authors), it presents them side by side with dates rather than averaging them.

## Several sources

```bash
expertsmith build ./papers/ --out topic-expert --title "Topic X"     # one source per file
expertsmith add topic-expert later-article.pdf --year 2021
```

Each source keeps its own anchors (`[paper-a §0003]`), and positions are linked across sources (`disagrees-with`), never merged.

An agent also needs what came after its sources, or beside them. `expertsmith supplement` lists a report, a dataset or a folder of papers in the bundle’s `AGENTS.md`, with when to read it; it stays out of the corpus and is cited apart from the authors. Keep it inside the bundle’s folder if you will share the bundle:

```bash
expertsmith supplement topic-expert topic-expert/reports/since-2021.md --when "for results later than 2021"
```

## Several books: experts by subject, not by book

When a corpus holds several books on overlapping subjects, one expert per book gives near-duplicates. The partition step proposes experts from the chapters’ subjects instead, in a **shelf** folder holding `chapters.jsonl` (one row per chapter: `source`, `chapter`, `title`, `synopsis`, and optionally `author`, `book`, `year`, `edition`, `identifier`, `rights`, `kind`, `sections` and draft `themes`):

```bash
expertsmith label-chapters ./shelf             # an agent induces the labels and labels every chapter
expertsmith partition ./shelf                  # code groups the labels into experts: plan.json
expertsmith name-experts ./shelf               # an agent names and scopes each expert in experts.json, proposes merges and splits
expertsmith check-partition ./shelf            # after you edit experts.json and accept each expert
expertsmith build ./books --plan ./shelf --expert bread-baking --out ./experts/bread-baking   # one bundle per accepted expert
```

Two labels are put in one expert when they share chapters. On a shelf where most chapters have one subject, few labels do, and the rest are joined by size alone: `expertsmith partition ./shelf --group-by words` compares what the titles and synopses say instead. It uses no model, and is only as good as the synopses: where they say little, keep the default. `plan.json` records which was used, and the decisions you made stay. In Python, `propose(shelf, similarity=text_similarity(read_chapters(shelf), vectorize=...))` takes the vectors of an embedding model (`text_similarity` is in `expertsmith.similarity`, `propose` and `read_chapters` in `expertsmith.partitioning`).

Before you accept them, test whether the experts can be told apart; once they are built, write the skill that says which one to ask:

```bash
expertsmith write-questions ./shelf            # an agent writes questions from each chapter
expertsmith route ./shelf                      # an agent that sees only the experts' names and scopes says who answers each
expertsmith roster ./shelf --bundles ./experts # a skill that lists the accepted experts and how to choose
```

`route` reports how often the first expert named, or one of three, holds the chapter the question came from, next to what a blind pick would score, and which experts are taken for each other. The skill gives, expert by expert, the lines the router chose by.

`expertsmith build --plan` needs each book split into chapter files that carry the shelf’s chapter ids: `expertsmith split-chapters book.pdf --out ./books/book-chapters --chapters ./shelf/chapters.jsonl --source <book id>`. The bundle has one source per chapter, the expert’s own chapters first and then the shared ones, and every source keeps the author, year, edition, identifier and rights its row in `chapters.jsonl` gives.

A build reads the files where they are. To have them in the bundle, for a figure or a page the text renders badly:

```bash
expertsmith gather ./bread-expert ./books --how copy
```

| `--how`   | The expert’s own chapters                                                    | The chapters it shares              |
|-----------|------------------------------------------------------------------------------|-------------------------------------|
| `copy`    | copied                                                                       | copied                              |
| `link`    | linked                                                                       | linked                              |
| `move`    | moved, with a link left in their place, so the other experts still find them | linked: their own expert moves them |

After a `move` the bundle holds the only copy of those files: do not delete, rename or move the bundle, or the links lead nowhere until it is back. `expertsmith check-release` holds a bundle with files whose rights are not open, or with links that work only on your machine: publish a copy of it, made without `sources/`.

A chapter has one home expert and may be shared with up to two more. `plan.json` is computed and rewritten on every run; your decisions (names, moves, `"status": "accepted"`) live in `experts.json`. The code never overwrites them; when you accept an expert it adds that expert’s chapters there, so a rerun after new books cannot move them. A `home` is the expert’s full list of chapters: to move, split or merge, copy the list from `plan.json`, edit it, and run `expertsmith partition` again (for a split, write the list of both halves). A new chapter that joins an accepted expert is reported as `unreviewed` until you add it to a `home`; acceptance does not cover the chapters an expert only shares (`ref`), which follow the labels. To let an expert be regrouped, delete its `home` and `labels` and set its status back. The plan also scores the per-book and per-author cuts as baselines, so you can see whether the subject cut is worth it. The method is in [docs/research/r7-partition-synthesis.md]().

## One file per chapter

To store a book’s sources as one PDF per chapter, each under a size cap (GitHub refuses files over 100 MB):

```bash
expertsmith split-chapters book.pdf --out book-chapters                    # at the bookmarks
expertsmith split-chapters scan-ocr.pdf --outline-from book.pdf            # an OCR copy that lost them
expertsmith split-chapters scan.pdf --chapters chapters.jsonl --source b1  # no bookmarks: pages from a chapter table
expertsmith split-chapters book.pdf --by size --max-mb 95                  # whole book in parts under the cap
```

When one PDF binds several works and each starts again at page 1, a table’s pages alone do not say which work is meant. The command then stops and names both places; `--first-page N` (the physical page where this work’s pages start) settles it. When a later chapter may be in the wrong work, it cuts and says so under `notes`: open those pages. This works from the PDF’s page labels. A scan often has none: its pages are only counted, so the table must give physical pages, and nothing can be noticed for you.

A chapter over the cap becomes `-part1`, `-part2` files; `parts.json` maps chapters and pages to files and lists any pages no file holds.

## Rights

A bundle carries the source’s text unless you build it with `--no-text`. Before you share one, run `expertsmith check-release book-expert`: it refuses a bundle that carries text whose rights are not declared open, and says how to proceed (`expertsmith rights book-expert <source> public-domain`, a rebuild with `--no-text`, or `--allow-text` to take responsibility). It also holds a bundle built with `--voice first` until you record the author’s consent (`expertsmith consent book-expert given`). Whether you may share a bundle built from someone else’s book is your call; expertsmith does not strip text silently.

## Design

The design and the research behind it, with references: [docs/design.md]() and [docs/research/](). In short:

- `corpus/` is the source of truth; the skill, `AGENTS.md`, `NOTICE.md`, the search index and `dist/claude/` are generated from it and rewritten by every `expertsmith emit`.
- Code does what code can check (reading, extraction, indexing, planning, linting, emitting); agents do the judgement work through instruction files shipped in `expertsmith/data/facets/`, one per facet.
- Seams: `reader=` (how a source becomes parts; default `dn`), `executor=` (who runs a batch of tasks; default headless Claude Code), `targets=` (which adapters to write).

Formats PDF, EPUB, Markdown, HTML and Office files are read through [`dn`](https://github.com/thorwhalen/dn); scanned PDFs need its OCR extra (`pip install 'expertsmith[ocr]'`). The `ocr` and `ebook` extras pull in AGPL-3.0 libraries (PyMuPDF, EbookLib); the core does not.


# api.html.md

# API reference

| [`expertsmith`](_autosummary/expertsmith.html.md#module-expertsmith)   | Build expert agents from a corpus.   |
|-----------------------------------------------------------------------------------|--------------------------------------|


# _autosummary/expertsmith.html.md

# expertsmith

Build expert agents from a corpus.

`expertsmith` turns a book, an author’s articles or a set of papers into a
**bundle**: a folder that is an Agent Skill (portable across agents), a corpus
servable over MCP, and, through a generated adapter, a Claude Code plugin.

```pycon
>>> from expertsmith import build, search
>>> build('book.pdf', out='book-expert', author='A. Author', year='2009')
>>> search('book-expert', 'what is a convex set')
```

The deterministic half (reading, extracting, indexing, emitting) runs in code; the
judgement half (synopses, claims, positions, scripts, literature, the exam) is
planned as tasks (`plan`) and done by agents (`deepen`, or the shipped
`expertsmith` skill), then checked by `lint` before `emit` folds it in.

Imports are light: the line formats in [`expertsmith.anchors`](_autosummary/expertsmith.anchors.html.md#module-expertsmith.anchors) and the runtime in
[`expertsmith.runtime`](_autosummary/expertsmith.runtime.html.md#module-expertsmith.runtime) use the standard library only.

### Modules

| [`anchors`](_autosummary/expertsmith.anchors.html.md#module-expertsmith.anchors)               | The line formats of anchored notes, and the pure checks that keep them honest.                    |
|---------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------|
| [`assemble`](_autosummary/expertsmith.assemble.html.md#module-expertsmith.assemble)             | From one expert of a partition plan to the sources of its bundle.                                 |
| [`base`](_autosummary/expertsmith.base.html.md#module-expertsmith.base)                     | The bundle on disk: its layout, its manifest, and the small helpers every stage shares.           |
| [`corpus`](_autosummary/expertsmith.corpus.html.md#module-expertsmith.corpus)                 | Put a source into a bundle: read it, store its parts, extract level 0, record it.                 |
| [`depth`](_autosummary/expertsmith.depth.html.md#module-expertsmith.depth)                   | How deep a build goes, and the plan that takes a bundle deeper.                                   |
| [`emit`](_autosummary/expertsmith.emit.html.md#expertsmith.emit)(bundle, \*[, targets])     | Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.                      |
| [`executors`](_autosummary/expertsmith.executors.html.md#module-expertsmith.executors)           | Who does the judgement work of a plan: the `executor=` seam of `expertsmith deepen`.              |
| [`extract`](_autosummary/expertsmith.extract.html.md#module-expertsmith.extract)               | Level 0: what can be extracted from a part's Markdown without judgement.                          |
| [`ingest`](_autosummary/expertsmith.ingest.html.md#module-expertsmith.ingest)                 | Read a source into parts: the `reader` seam and its default, built on `dn`.                       |
| [`lint`](_autosummary/expertsmith.lint.html.md#expertsmith.lint)(bundle)                    | Check every agent-written layer against the text: anchors, quotes, positions, links.              |
| [`mcp`](_autosummary/expertsmith.mcp.html.md#module-expertsmith.mcp)                       | A built agent's corpus as an MCP server (`expertsmith serve <bundle>`; needs `expertsmith[mcp]`). |
| [`merge`](_autosummary/expertsmith.merge.html.md#expertsmith.merge)(bundle, \*[, by])        | Fold the part files agents wrote into the bundle's layers and record them.                        |
| [`originals`](_autosummary/expertsmith.originals.html.md#module-expertsmith.originals)           | The files a bundle was read from, brought into its `sources/` folder.                             |
| [`partitioning`](_autosummary/expertsmith.partitioning.html.md#module-expertsmith.partitioning)     | Propose a set of experts from the chapter notes of several books: the partition step.             |
| [`rights`](_autosummary/expertsmith.rights.html.md#expertsmith.rights)(bundle, source, value) | Declare a source's rights (`public-domain`, `cc-by`, `own-work`, .                                |
| [`routing`](_autosummary/expertsmith.routing.html.md#module-expertsmith.routing)               | Which expert to ask: the roster of a partition, and the test of routing by it.                    |
| [`runtime`](_autosummary/expertsmith.runtime.html.md#module-expertsmith.runtime)               | The built agent's corpus tools: search, open, outline, positions, quote check.                    |
| [`similarity`](_autosummary/expertsmith.similarity.html.md#module-expertsmith.similarity)         | How alike two subjects are: what the partition step groups labels by.                             |
| [`split`](_autosummary/expertsmith.split.html.md#module-expertsmith.split)                   | Split a book's PDF into one PDF per chapter, each under a size cap.                               |
| [`tools`](_autosummary/expertsmith.tools.html.md#module-expertsmith.tools)                   | The verbs of `expertsmith`: the single list every surface is built from.                          |


# _autosummary/expertsmith.anchors.html.md

# expertsmith.anchors

The line formats of anchored notes, and the pure checks that keep them honest.

This module is the single source of truth for the note formats shared by
`expertsmith` bundles and the layered knowledge bases that use the same layout. It
uses the standard library only (its few primitives shared with the bundle’s
search script, such as rendering an anchor and normalising a quote, are defined
once in [`expertsmith.runtime`](_autosummary/expertsmith.runtime.html.md#module-expertsmith.runtime)) and knows nothing about where the files live, so
any tool can parse and check these lines.

Three layers sit above a part’s text, all plain markdown, written in the
builder’s own words, every line anchored to the sections it rests on.

A **gist**, one line per section, says what is in it and when to read it:

```default
- [§0063] When inheriting is right: specialising a type, never borrowing methods.
```

A **takeaway**, one line per principle or claim:

```default
- [t012] Reuse behaviour by composition; inherit only for a true "is a". #inheritance (note: composition) [§0063 p.99-100]
```

A **note**, `notes/<name>.md`, is the expanded form of a takeaway: free
markdown starting with a `# Title` line, citing sections as `[§0063]`.

An **anchor** is `[§NNNN ...]` inside a source’s own files and
`[<source-id> §NNNN ...]` anywhere else. What follows the number (pages) is
for the reader and is not checked. A quotation is at most `MAX_QUOTE_WORDS`
words: notes are paraphrase.

### Functions

| [`anchor`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.anchor)(seq, \*[, pages, source])               | Render an anchor.                                                               |
|-------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`anchors_in`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.anchors_in)(text)                               | Every anchor in `text` as `(source or None, section number)`.                   |
| [`check_anchors`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.check_anchors)(where, anchors, \*, home, known) | Problems with `anchors` given `known = {source: set of section numbers}`.       |
| [`check_quotes`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.check_quotes)(where, text, \*[, limit])         | A problem line per quotation over `limit` words.                                |
| [`locator`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.locator)(part)                                  | What follows the section number in an anchor: `p.12-14`, `l.3-9` or nothing.    |
| [`long_quotations`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.long_quotations)(text, \*[, limit])             | The quotations in `text` longer than `limit` words.                             |
| [`number_takeaways`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.number_takeaways)(lines, \*[, start])           | Give unnumbered takeaway lines (<br/><br/>```<br/>``<br/>```<br/><br/>- claim . |
| [`parse_gist`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.parse_gist)(line)                               | Parse one gist line; `None` when the line is not one.                           |
| [`parse_takeaway`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.parse_takeaway)(line)                           | Parse one numbered takeaway line; `None` when the line is not one.              |
| [`quotations`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.quotations)(text)                               | The quoted passages in `text`, code and math excluded.                          |
| [`quote_occurs`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.quote_occurs)(quote, text)                      | Whether `quote` occurs in `text`, ignoring case, quote style and whitespace.    |
| [`render_gists`](_autosummary/expertsmith.anchors.html.md#expertsmith.anchors.render_gists)(gists, \*, title)                 | The `gists.md` file for `{seq: text}`.                                          |

### expertsmith.anchors.anchor(seq, `*`, pages='', source=None)

Render an anchor.

```pycon
>>> anchor(64, pages='99-100')
'[§0064 p.99-100]'
>>> anchor(7, source='other-book')
'[other-book §0007]'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.anchors.anchors_in(text)

Every anchor in `text` as `(source or None, section number)`.

```pycon
>>> anchors_in('see [§0045 p.61-63] and [other-book §7] and [§1 ; §2]')
[(None, 45), ('other-book', 7), (None, 1), (None, 2)]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.anchors.check_anchors(where, anchors, `*`, home, known)

Problems with `anchors` given `known = {source: set of section numbers}`.

```pycon
>>> check_anchors('x', [(None, 3), ('b', 9)], home='a', known={'a': {3}, 'b': {1}})
['x: b has no section 9']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.anchors.check_quotes(where, text, `*`, limit=25)

A problem line per quotation over `limit` words.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.anchors.locator(part)

What follows the section number in an anchor: `p.12-14`, `l.3-9` or nothing.

```pycon
>>> locator({'pages': '12-14'}), locator({'lines': '3'}), locator({})
('p.12-14', 'l.3', '')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.anchors.long_quotations(text, `*`, limit=25)

The quotations in `text` longer than `limit` words.

```pycon
>>> long_quotations('He said "' + 'word ' * 30 + '".')[0].count('word')
30
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.anchors.number_takeaways(lines, `*`, start=1)

Give unnumbered takeaway lines (`- claim ... [§N]`) the next free ids.

```pycon
>>> number_takeaways(['- A claim. [§0001]', 'not a takeaway', '- [t9] kept'], start=4)
['- [t004] A claim. [§0001]']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.anchors.parse_gist(line)

Parse one gist line; `None` when the line is not one.

```pycon
>>> parse_gist('- [§0063] When inheriting is right.')
{'seq': 63, 'text': 'When inheriting is right.'}
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### expertsmith.anchors.parse_takeaway(line)

Parse one numbered takeaway line; `None` when the line is not one.

```pycon
>>> t = parse_takeaway('- [t3] Keep interfaces narrow. #design (note: deep-modules) [§0012 p.20]')
>>> t['id'], t['claim'], t['tags'], t['note'], t['anchors']
('t3', 'Keep interfaces narrow.', ['design'], 'deep-modules', [(None, 12)])
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### expertsmith.anchors.quotations(text)

The quoted passages in `text`, code and math excluded.

Straight quotes are paired in order within a paragraph (first with second,
third with fourth), so the prose *between* two short quoted terms is not
mistaken for a quotation.

```pycon
>>> quotations('An "is a" link, a long way from a "has a" link. “Curly too.”')
['is a', 'has a', 'Curly too.']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.anchors.quote_occurs(quote, text)

Whether `quote` occurs in `text`, ignoring case, quote style and whitespace.

```pycon
>>> quote_occurs('the  Quick fox', 'See: The quick\nfox jumps.')
True
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### expertsmith.anchors.render_gists(gists, `*`, title)

The `gists.md` file for `{seq: text}`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/expertsmith.assemble.html.md

# expertsmith.assemble

From one expert of a partition plan to the sources of its bundle.

A plan ([`expertsmith.partitioning`](_autosummary/expertsmith.partitioning.html.md#module-expertsmith.partitioning)) names chapters; a bundle is built from files.
[`expert_sources()`](_autosummary/expertsmith.assemble.html.md#expertsmith.assemble.expert_sources) joins the two: for one accepted expert, the file of each of
its chapters, home chapters first, with the chapter’s own author, year and rights,
so an expert across books still attributes every view to who holds it.

The files are the ones [`expertsmith.split.split_pdf()`](_autosummary/expertsmith.split.html.md#expertsmith.split.split_pdf) wrote: a `parts.json`
beside them says which chapter each holds. A chapter cut into several files
under the size cap gives one source per file, in order.

### Module Attributes

| [`BOOK_FIELDS`](_autosummary/expertsmith.assemble.html.md#expertsmith.assemble.BOOK_FIELDS)   | What a chapter row may say of its book, passed on to the source built from it.   |
|----------------------------------------------------------------|----------------------------------------------------------------------------------|

### Functions

| [`chapter_files`](_autosummary/expertsmith.assemble.html.md#expertsmith.assemble.chapter_files)(folders, rows, \*[, notes])         | `{chapter id: [its files, in order]}` from every `parts.json` under `folders`.                    |
|----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------|
| [`expert_sources`](_autosummary/expertsmith.assemble.html.md#expertsmith.assemble.expert_sources)(shelf, expert, folders, \*[, ...]) | `(expert, sources)`: the plan's entry with its `notes`, and one record per file to build it from. |
| [`ready_expert`](_autosummary/expertsmith.assemble.html.md#expertsmith.assemble.ready_expert)(shelf, expert)                       | The accepted `expert` of a shelf's plan, as decided; an `ExpertsmithError` says what is missing.  |

### expertsmith.assemble.BOOK_FIELDS *= ('author', 'year', 'edition', 'identifier', 'rights')*

What a chapter row may say of its book, passed on to the source built from it.

### expertsmith.assemble.chapter_files(folders, rows, `*`, notes=None)

`{chapter id: [its files, in order]}` from every `parts.json` under `folders`.

`rows` are the shelf’s chapters by id. What would put one author’s text under
another’s name is an error: a chapter that two manifests hold, a manifest (one
PDF) holding chapters of several books, the same pages of one PDF given to two
books, and a file whose title or pages are not its chapter’s, as when the table
was corrected after the split.

Two books cut from separate pages of one PDF are right when it binds two works, and
wrong when the second was split from the first one’s file. The files cannot tell, so
`(the books, a line about it)` is added to `notes`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.assemble.expert_sources(shelf, expert, folders, `*`, given=None)

`(expert, sources)`: the plan’s entry with its `notes`, and one record per file to build it from.

A record holds `path`, `source_id`, `title`, `chapter` (its id), `book`, `role`
(`home` or `ref`) and the [`BOOK_FIELDS`](_autosummary/expertsmith.assemble.html.md#expertsmith.assemble.BOOK_FIELDS) of its row. `given` holds
values for the fields rows lack: of one book only, since one author, year or
licence is not true of two.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.assemble.ready_expert(shelf, expert)

The accepted `expert` of a shelf’s plan, as decided; an `ExpertsmithError` says what is missing.

Only what concerns this expert holds it back: the others may still be in review.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/expertsmith.base.html.md

# expertsmith.base

The bundle on disk: its layout, its manifest, and the small helpers every stage shares.

A **bundle** is the agent `expertsmith` builds: one plain folder. Its machine layer,
`corpus/`, is the single source of truth; everything an agent reads (the skill,
`AGENTS.md`, the search index, the Claude plugin) is generated from it by
[`expertsmith.emit`](_autosummary/expertsmith.emit.html.md#expertsmith.emit) and may be deleted and rebuilt.

```default
<bundle>/
  expertsmith.json             the manifest: sources, parts, targets, artifacts
  AGENTS.md  NOTICE.md         generated: portable entry point, rights notice
  corpus/<source>/
    map.md  map.json           the parts, with pages or lines
    text/<key>.md              the part's text (when the bundle carries text)
    extract/                   formulas, labelled blocks, references (level 0)
    gists.md  takeaways.md  notes/  positions.jsonl  glossary.md
    parts/                     agents' part files, folded in by ``expertsmith merge``
  author.md                    the author's reasoning moves and blind spots (agents)
  literature.jsonl  packages.jsonl  exam/items.jsonl   (agents)
  scripts/  tests/             formula implementations (agents)
  sources/<book>/              the files it was read from (``expertsmith gather``)
  skills/<slug>/               generated: the entry skill
  .claude/skills/<slug>        generated: a relative link to it, where Claude Code looks
  dist/claude/                 generated: the Claude Code plugin
```

### Module Attributes

| [`OLD_MANIFEST_FILE`](_autosummary/expertsmith.base.html.md#expertsmith.base.OLD_MANIFEST_FILE)   | What the manifest was called while the package was named `conjure` (never released under that name): such a bundle is read as it is, and its next save writes the new file.   |
|----------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`VERSION_KEY`](_autosummary/expertsmith.base.html.md#expertsmith.base.VERSION_KEY)         | The key of a manifest that holds its version, now and then.                                                                                                                   |
| [`OLD_VERSION_KEY`](_autosummary/expertsmith.base.html.md#expertsmith.base.OLD_VERSION_KEY)     | The key of a manifest that holds its version, now and then.                                                                                                                   |
| [`SCRIPTS_FILE`](_autosummary/expertsmith.base.html.md#expertsmith.base.SCRIPTS_FILE)        | Records of the tested scripts agents wrote for the source's formulas.                                                                                                         |
| [`FORMULAS_FILE`](_autosummary/expertsmith.base.html.md#expertsmith.base.FORMULAS_FILE)       | Formulas extracted from the text (`extract/`), not to be confused with the scripts.                                                                                           |
| [`ORIGINALS_DIR`](_autosummary/expertsmith.base.html.md#expertsmith.base.ORIGINALS_DIR)       | The files the corpus was read from, when they were gathered.                                                                                                                  |
| [`CLAUDE_SKILLS_DIR`](_autosummary/expertsmith.base.html.md#expertsmith.base.CLAUDE_SKILLS_DIR)   | Where Claude Code looks for the skills of the folder it is opened in.                                                                                                         |

### Functions

| [`approx_tokens`](_autosummary/expertsmith.base.html.md#expertsmith.base.approx_tokens)(text)             | A rough token count (four characters a token), for plans and estimates.                                          |
|----------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------|
| [`known_sections`](_autosummary/expertsmith.base.html.md#expertsmith.base.known_sections)(manifest)        | `{source id: set of part numbers}`, for anchor checks.                                                           |
| [`log_event`](_autosummary/expertsmith.base.html.md#expertsmith.base.log_event)(manifest, what)       | Append a timestamped line to the manifest's log.                                                                 |
| [`manifest_in`](_autosummary/expertsmith.base.html.md#expertsmith.base.manifest_in)(folder)             | The manifest file of the bundle at `folder` (its old name counts), or `None`.                                    |
| [`now`](_autosummary/expertsmith.base.html.md#expertsmith.base.now)()                           | The current UTC time, ISO format, to the second.                                                                 |
| [`parts_of`](_autosummary/expertsmith.base.html.md#expertsmith.base.parts_of)(manifest[, source])    | `(source id, part record)` pairs in reading order, for one source or all.                                        |
| [`read_jsonl`](_autosummary/expertsmith.base.html.md#expertsmith.base.read_jsonl)(path)                | The records of a JSON-lines file; an absent file has none.                                                       |
| [`read_manifest`](_autosummary/expertsmith.base.html.md#expertsmith.base.read_manifest)(path)             | The manifest in the file `path`, its version under [`VERSION_KEY`](_autosummary/expertsmith.base.html.md#expertsmith.base.VERSION_KEY). |
| [`sha256_file`](_autosummary/expertsmith.base.html.md#expertsmith.base.sha256_file)(path)               | The SHA-256 of a file's bytes, read in chunks.                                                                   |
| [`sha256_text`](_autosummary/expertsmith.base.html.md#expertsmith.base.sha256_text)(text)               | The SHA-256 of `text` (UTF-8), as hex.                                                                           |
| [`slugify`](_autosummary/expertsmith.base.html.md#expertsmith.base.slugify)(text, \*[, max_length]) | A lowercase, hyphenated, ASCII form of `text`, usable as a skill name.                                           |
| [`write_jsonl`](_autosummary/expertsmith.base.html.md#expertsmith.base.write_jsonl)(path, records)      | Write `records` as JSON lines.                                                                                   |
| [`write_text`](_autosummary/expertsmith.base.html.md#expertsmith.base.write_text)(path, text)          | Write `text` to `path`, creating folders; returns the path.                                                      |

### Classes

| [`Bundle`](_autosummary/expertsmith.base.html.md#expertsmith.base.Bundle)(root)   | Paths into one bundle folder.   |
|-----------------------------------------------------------------|---------------------------------|

### Exceptions

| [`ExpertsmithError`](_autosummary/expertsmith.base.html.md#expertsmith.base.ExpertsmithError)   | A problem the user can fix; the message says how.   |
|---------------------------------------------------------------------|-----------------------------------------------------|

### *class* expertsmith.base.Bundle(root)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Paths into one bundle folder. Holds no state beyond its root.

#### load()

The manifest, or an [`ExpertsmithError`](_autosummary/expertsmith.base.html.md#expertsmith.base.ExpertsmithError) saying how to make one.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

#### save(manifest)

Write the manifest atomically, keys in a stable order; one under the old name goes.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### expertsmith.base.CLAUDE_SKILLS_DIR *= '.claude/skills'*

Where Claude Code looks for the skills of the folder it is opened in.

### *exception* expertsmith.base.ExpertsmithError

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

A problem the user can fix; the message says how.

### expertsmith.base.FORMULAS_FILE *= 'formulas.jsonl'*

Formulas extracted from the text (`extract/`), not to be confused with the scripts.

### expertsmith.base.OLD_MANIFEST_FILE *= 'conjure.json'*

What the manifest was called while the package was named `conjure` (never released
under that name): such a bundle is read as it is, and its next save writes the new file.

### expertsmith.base.OLD_VERSION_KEY *= 'conjure'*

The key of a manifest that holds its version, now and then.

### expertsmith.base.ORIGINALS_DIR *= 'sources'*

The files the corpus was read from, when they were gathered.

### expertsmith.base.SCRIPTS_FILE *= 'scripts.jsonl'*

Records of the tested scripts agents wrote for the source’s formulas.

### expertsmith.base.VERSION_KEY *= 'expertsmith'*

The key of a manifest that holds its version, now and then.

### expertsmith.base.approx_tokens(text)

A rough token count (four characters a token), for plans and estimates.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### expertsmith.base.known_sections(manifest)

`{source id: set of part numbers}`, for anchor checks.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.base.log_event(manifest, what)

Append a timestamped line to the manifest’s log.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### expertsmith.base.manifest_in(folder)

The manifest file of the bundle at `folder` (its old name counts), or `None`.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### expertsmith.base.now()

The current UTC time, ISO format, to the second.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.base.parts_of(manifest, source=None)

`(source id, part record)` pairs in reading order, for one source or all.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.base.read_jsonl(path)

The records of a JSON-lines file; an absent file has none.

Blank lines are skipped; a line that is not JSON raises an
[`ExpertsmithError`](_autosummary/expertsmith.base.html.md#expertsmith.base.ExpertsmithError) naming the file and line.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.base.read_manifest(path)

The manifest in the file `path`, its version under [`VERSION_KEY`](_autosummary/expertsmith.base.html.md#expertsmith.base.VERSION_KEY).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.base.sha256_file(path)

The SHA-256 of a file’s bytes, read in chunks.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.base.sha256_text(text)

The SHA-256 of `text` (UTF-8), as hex.

```pycon
>>> sha256_text('abc')[:12]
'ba7816bf8f01'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.base.slugify(text, `*`, max_length=40)

A lowercase, hyphenated, ASCII form of `text`, usable as a skill name.

```pycon
>>> slugify("Thinking, Fast and Slow (2nd ed.)")
'thinking-fast-and-slow-2nd-ed'
>>> slugify("Élan vital")
'elan-vital'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.base.write_jsonl(path, records)

Write `records` as JSON lines.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### expertsmith.base.write_text(path, text)

Write `text` to `path`, creating folders; returns the path.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)


# _autosummary/expertsmith.corpus.html.md

# expertsmith.corpus

Put a source into a bundle: read it, store its parts, extract level 0, record it.

[`add_source()`](_autosummary/expertsmith.corpus.html.md#expertsmith.corpus.add_source) is the deterministic half of a build: after it, the source is
searchable, citable and outlined, with lead-sentence gists, and every later layer
has text to anchor to.

### Functions

| [`add_source`](_autosummary/expertsmith.corpus.html.md#expertsmith.corpus.add_source)(bundle, manifest, path, \*[, ...])   | Read `path` into `bundle` as a source; returns its id.   |
|--------------------------------------------------------------------------------------------------|----------------------------------------------------------|
| [`new_manifest`](_autosummary/expertsmith.corpus.html.md#expertsmith.corpus.new_manifest)(\*, title, slug[, author, ...])    | An empty manifest.                                       |

### expertsmith.corpus.add_source(bundle, manifest, path, `*`, source_id=None, title='', authors='', year='', edition='', identifier='', rights='unknown', reader=None)

Read `path` into `bundle` as a source; returns its id. Mutates `manifest`.

Writes `corpus/<id>/text/<key>.md` per part, `map.md` and `map.json`,
`extract/{formulas,blocks,references}.jsonl` and the lead `gists.md`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.corpus.new_manifest(`*`, title, slug, author='', voice='reported', scope='')

An empty manifest.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/expertsmith.depth.html.md

# expertsmith.depth

How deep a build goes, and the plan that takes a bundle deeper.

Depth has two axes (see `docs/research/r6-depth-growth-evaluation.md`):

- a **level**, how many layers of derived work exist for a part: 0 extract,
  1 map and gists, 2 anchored claims, positions and glossary, 3 expanded notes,
  4 synthesis across parts and sources;
- a set of **facets**, which kinds of work are done: [`FACETS`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.FACETS).

A **preset** names a common combination (`PRESETS`); `medium-deep` is the
default. The manifest records, per part and facet, what was done from which input
text and which instructions, so [`plan()`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.plan) is a build-system diff: the work the
target asks for, minus what is fresh. Going deeper only ever adds work; a lower
layer is redone only when its input changed.

A **task** is plain data: one facet over one range of parts (a chapter) or over
the whole bundle, with the instructions file to follow, the files to write, and
the model tier and effort it needs. Who runs it is the caller’s choice
([`expertsmith.tools.deepen()`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.deepen) takes an `executor`).

### Module Attributes

| [`FACETS`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.FACETS)          | facet -> (minimum level, scope, model tier, effort)                              |
|------------------------------------------------------------------|----------------------------------------------------------------------------------|
| [`ORDER`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.ORDER)           | a facet may read what an earlier one wrote.                                      |
| [`SERIAL_FACETS`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.SERIAL_FACETS)   | one worker.                                                                      |
| [`MAX_TASK_TOKENS`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.MAX_TASK_TOKENS) | A chapter larger than this is split into several tasks.                          |
| [`CORE_SHARE`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.CORE_SHARE)      | The share of chapters (largest first) treated as core, deepened to `core_level`. |

### Functions

| [`bundle_sha`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.bundle_sha)(manifest)                         | A hash of every part's text: what a bundle-wide task read.                                                                      |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| [`chapters`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.chapters)(manifest, \*[, max_tokens])         | Group each source's parts into chapters (same top-level heading), split when large.                                             |
| [`estimate`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.estimate)(tasks)                              | A rough token estimate for a plan: each task reads its text about twice and writes a fifth of it.                               |
| [`inputs_sha`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.inputs_sha)(manifest, source, first, last)    | A hash of the texts of parts `first..last` of `source`: what a chapter task read.                                               |
| [`plan`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.plan)(manifest, wanted, \*, instructions_dir) | The tasks that take `manifest` to the `wanted` state (see [`target()`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.target)), in order. |
| [`target`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.target)([depth, facets])                      | The desired state for a preset, with facets added (`+x`), removed (`-x`) or replaced.                                           |
| [`text_tokens`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.text_tokens)(text)                            | Tokens of a part's text, for chapter sizing.                                                                                    |

### Classes

| [`Chapter`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.Chapter)(source, first, last, title, tokens)   | A run of consecutive parts of one source, worked on by one task.   |
|------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|

### expertsmith.depth.CORE_SHARE *= 0.3333333333333333*

The share of chapters (largest first) treated as core, deepened to `core_level`.

### *class* expertsmith.depth.Chapter(source, first, last, title, tokens, core=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A run of consecutive parts of one source, worked on by one task.

### expertsmith.depth.FACETS *= {'claims': (2, 'chapter', 'sonnet', 'medium'), 'exam': (2, 'bundle', 'sonnet', 'medium'), 'extract': (0, 'part', '', ''), 'formulas': (2, 'chapter', 'sonnet', 'high'), 'glossary': (2, 'chapter', 'sonnet', 'low'), 'literature': (2, 'source', 'sonnet', 'medium'), 'packages': (2, 'bundle', 'sonnet', 'medium'), 'persona': (2, 'bundle', 'opus', 'high'), 'positions': (2, 'chapter', 'opus', 'high'), 'synopses': (1, 'chapter', 'haiku', 'low'), 'topics': (4, 'bundle', 'opus', 'high')}*

facet -> (minimum level, scope, model tier, effort)

### expertsmith.depth.MAX_TASK_TOKENS *= 30000*

A chapter larger than this is split into several tasks.

### expertsmith.depth.ORDER *= ('extract', 'synopses', 'claims', 'positions', 'glossary', 'formulas', 'literature', 'packages', 'persona', 'topics', 'exam')*

a facet may read what an earlier one wrote.

* **Type:**
  The order tasks run in

### expertsmith.depth.SERIAL_FACETS *= frozenset({'literature', 'packages'})*

one worker.

* **Type:**
  Facets whose agents call rate-limited public APIs (Crossref, arXiv, registries)

### expertsmith.depth.bundle_sha(manifest)

A hash of every part’s text: what a bundle-wide task read.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.depth.chapters(manifest, `*`, max_tokens=30000)

Group each source’s parts into chapters (same top-level heading), split when large.

The largest third of chapters (by text) are marked `core`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.depth.estimate(tasks)

A rough token estimate for a plan: each task reads its text about twice and writes a fifth of it.

A rough estimate (see docs/research/r6 section 4.2), not a quote.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.depth.inputs_sha(manifest, source, first, last)

A hash of the texts of parts `first..last` of `source`: what a chapter task read.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.depth.plan(manifest, wanted, `*`, instructions_dir)

The tasks that take `manifest` to the `wanted` state (see [`target()`](_autosummary/expertsmith.depth.html.md#expertsmith.depth.target)), in order.

Each task is a dict: `id`, `facet`, `level`, `scope`, `source`,
`first`, `last`, `title`, `model`, `effort`, `instructions` (a
file path), `tokens` (the text it reads, an estimate).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.depth.target(depth='medium-deep', facets=None)

The desired state for a preset, with facets added (`+x`), removed (`-x`) or replaced.

```pycon
>>> t = target('medium', ['+formulas', '-glossary'])
>>> t['level'], sorted(t['facets'])
(2, ['claims', 'extract', 'formulas', 'persona', 'positions', 'synopses'])
>>> sorted(target('light', ['positions'])['facets'])
['extract', 'positions']
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.depth.text_tokens(text)

Tokens of a part’s text, for chapter sizing.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)


# _autosummary/expertsmith.emit.html.md

# expertsmith.emit

### expertsmith.emit(bundle, `*`, targets='')

Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.

Also links the skill where Claude Code looks when it is opened in the bundle
(`.claude/skills/`), or says in `notes` why not.
On a copy made without the `sources/` folder, they no longer speak of its files.

`targets`: comma-separated adapter names; default, those chosen at build time.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/expertsmith.executors.html.md

# expertsmith.executors

Who does the judgement work of a plan: the `executor=` seam of `expertsmith deepen`.

An executor takes a **batch** of briefs (`[{"task": task, "prompt": text}]`, all
of one facet or step) and `bundle`, any object whose `root` is the folder the
agents work in (a [`Bundle`](_autosummary/expertsmith.base.html.md#expertsmith.base.Bundle), or a shelf for the partition
steps; an executor must use nothing else of it), and returns one result per brief
(`{"task": id, "returncode": int, "reply": text}`). Its job is to make the part
files each brief names exist in the bundle; `deepen` then merges, lints and
emits. Taking a whole batch lets an executor submit it at once (a batch API, a
queue) rather than one task at a time.

The default, [`claude_code()`](_autosummary/expertsmith.executors.html.md#expertsmith.executors.claude_code), runs each brief with headless Claude Code on the
user’s own subscription, `workers` at a time.

### Functions

| [`claude_code`](_autosummary/expertsmith.executors.html.md#expertsmith.executors.claude_code)(briefs, \*, bundle[, workers])   | Run each brief with `claude -p` in the bundle folder, `workers` at a time.   |
|-----------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|

### expertsmith.executors.claude_code(briefs, `*`, bundle, workers=2)

Run each brief with `claude -p` in the bundle folder, `workers` at a time.

Uses the task’s model tier, accepts file edits, allows only file and Python
tools, and removes `ANTHROPIC_API_KEY` from the child’s environment so the
run uses the logged-in subscription.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)


# _autosummary/expertsmith.extract.html.md

# expertsmith.extract

Level 0: what can be extracted from a part’s Markdown without judgement.

Extract-first: every later layer (gists, claims, positions, scripts, literature)
is checked against what is extracted here, so it is extracted faithfully and
kept apart from analysis. All functions are pure: Markdown in, records out.

- [`formulas()`](_autosummary/expertsmith.extract.html.md#expertsmith.extract.formulas): display math (`$$ ... $$`, `\[ ... \]`, `equation` and
  friends), with the equation’s own number or label when it has one.
- [`labelled_blocks()`](_autosummary/expertsmith.extract.html.md#expertsmith.extract.labelled_blocks): numbered definitions, theorems, lemmas, algorithms,
  examples and exercises: the anchors a reader cites, and the candidates for
  scripts and exam items.
- [`references()`](_autosummary/expertsmith.extract.html.md#expertsmith.extract.references): the entries of a bibliography part, and the DOIs, arXiv
  ids and URLs cited anywhere, as strings to be resolved later (not parsed).
- [`lead_gist()`](_autosummary/expertsmith.extract.html.md#expertsmith.extract.lead_gist): the level-1 default gist, the part’s opening sentence
  (a lead baseline), until an agent writes a better one.

### Functions

| [`extract_part`](_autosummary/expertsmith.extract.html.md#expertsmith.extract.extract_part)(markdown, \*[, title])   | Everything level 0 extracts from one part.                                          |
|----------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| [`formulas`](_autosummary/expertsmith.extract.html.md#expertsmith.extract.formulas)(markdown)                    | The display formulas of `markdown`, in order, with their labels.                    |
| [`is_reference_part`](_autosummary/expertsmith.extract.html.md#expertsmith.extract.is_reference_part)(title)              | Whether a part's title says it is a bibliography.                                   |
| [`labelled_blocks`](_autosummary/expertsmith.extract.html.md#expertsmith.extract.labelled_blocks)(markdown)             | Numbered definitions, theorems, algorithms, examples.                               |
| [`lead_gist`](_autosummary/expertsmith.extract.html.md#expertsmith.extract.lead_gist)(markdown, \*[, max_words])  | The opening sentence of `markdown`, cut to `max_words` words, markup removed.       |
| [`references`](_autosummary/expertsmith.extract.html.md#expertsmith.extract.references)(markdown, \*[, title])     | Reference strings to resolve: bibliography entries, and identifiers cited anywhere. |

### expertsmith.extract.extract_part(markdown, `*`, title='')

Everything level 0 extracts from one part.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.extract.formulas(markdown)

The display formulas of `markdown`, in order, with their labels.

Each record is `{'latex', 'label', 'line'}`; code blocks are skipped, and
a dollar sign in prose is not taken for math.

```pycon
>>> md = 'Costs $5 and $10.\n\n$$\nE = mc^2\n$$ (1.2)\n\n\\[ a^2+b^2=c^2 \\]\n'
>>> [(f['latex'], f['label']) for f in formulas(md)]
[('E = mc^2', '1.2'), ('a^2+b^2=c^2', '')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.extract.is_reference_part(title)

Whether a part’s title says it is a bibliography.

```pycon
>>> is_reference_part('References'), is_reference_part('Referencing styles in Python')
(True, False)
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### expertsmith.extract.labelled_blocks(markdown)

Numbered definitions, theorems, algorithms, examples… as `{kind, number, title, line}`.

```pycon
>>> md = '**Definition 2.1** (Convex set). A set is convex if...\n\nAlgorithm 3 Gradient descent\n'
>>> [(b['kind'], b['number'], b['title']) for b in labelled_blocks(md)]
[('definition', '2.1', 'Convex set'), ('algorithm', '3', 'Gradient descent')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.extract.lead_gist(markdown, `*`, max_words=25)

The opening sentence of `markdown`, cut to `max_words` words, markup removed.

The level-1 default: a lead baseline, honest about what it is (the
manifest records its method as `lead`), until an agent writes a gist.

```pycon
>>> lead_gist('# Title\n\nConvex sets are closed under intersection. More text.')
'Convex sets are closed under intersection.'
>>> lead_gist('Small examples in **C#** call `read_all`, see [the guide](http://x.org). More.')
'Small examples in C# call read_all, see the guide.'
>>> lead_gist('> A quoted _opening_ line [3](#ref-3). More.')
'A quoted opening line.'
>>> lead_gist('')
''
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.extract.references(markdown, `*`, title='')

Reference strings to resolve: bibliography entries, and identifiers cited anywhere.

In a part titled like a bibliography, every entry is kept whole (a string to
resolve against a catalogue, not to parse). Elsewhere only DOIs, arXiv ids
and URLs are kept. Each record is `{'text', 'doi', 'arxiv', 'url', 'line'}`.

```pycon
>>> md = '[1] A. Author. A paper. 2020. doi:10.1000/xyz123\n[2] B. Writer. arXiv:2101.00001\n'
>>> [(r['doi'], r['arxiv']) for r in references(md, title='References')]
[('10.1000/xyz123', ''), ('', '2101.00001')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)


# _autosummary/expertsmith.ingest.html.md

# expertsmith.ingest

Read a source into parts: the `reader` seam and its default, built on `dn`.

A **reader** is any callable `path -> list of dn.Section`: the source’s text as
Markdown, cut into addressable parts in reading order, each with a `seq`, a
title, its heading path and a locator (pages for a PDF, lines for Markdown). The
default, [`dflt_reader()`](_autosummary/expertsmith.ingest.html.md#expertsmith.ingest.dflt_reader), uses `dn`:

- a PDF is cut at its bookmarks (`dn.pdf_sections`); with none, its text is
  converted page by page (`dn.pdf_to_markdown`) and cut at the page headings;
- an EPUB is cut at its own table of contents (`dn.ebook_sections`);
- other ebooks, HTML, Word and notebooks are converted by `dn` and cut at their
  headings;
- Markdown and plain text are cut at their headings.

To keep formulas from a PDF, pass a reader that reads math (a structured source,
Docling with formula enrichment, or a vision model on flagged pages): see the
ingestion research in `docs/research/`.

### Functions

| [`dflt_reader`](_autosummary/expertsmith.ingest.html.md#expertsmith.ingest.dflt_reader)(path, \*[, max_level])   | The parts of the source at `path`, as `dn.Section` records.                  |
|---------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`expand_sources`](_autosummary/expertsmith.ingest.html.md#expertsmith.ingest.expand_sources)(sources)              | The files a list of paths names: a folder stands for its readable files.     |
| [`locator`](_autosummary/expertsmith.ingest.html.md#expertsmith.ingest.locator)(part)                        | What follows the section number in an anchor: `p.12-14`, `l.3-9` or nothing. |
| [`part_record`](_autosummary/expertsmith.ingest.html.md#expertsmith.ingest.part_record)(section)                 | The manifest's record of one part (everything but its text).                 |

### expertsmith.ingest.dflt_reader(path, `*`, max_level=3)

The parts of the source at `path`, as `dn.Section` records.

```pycon
>>> import tempfile, pathlib
>>> p = pathlib.Path(tempfile.mkdtemp()) / 'g.md'
>>> _ = p.write_text('# Guide\nIntro.\n## Setup\nInstall it.\n')
>>> [(s.seq, s.title) for s in dflt_reader(p)]
[(0, 'Guide'), (1, 'Setup')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.ingest.expand_sources(sources)

The files a list of paths names: a folder stands for its readable files.

A folder of articles becomes one source per file, in name order.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.ingest.locator(part)

What follows the section number in an anchor: `p.12-14`, `l.3-9` or nothing.

```pycon
>>> locator({'pages': '12-14'}), locator({'lines': '3'}), locator({})
('p.12-14', 'l.3', '')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.ingest.part_record(section)

The manifest’s record of one part (everything but its text).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/expertsmith.lint.html.md

# expertsmith.lint

### expertsmith.lint(bundle)

Check every agent-written layer against the text: anchors, quotes, positions, links.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/expertsmith.mcp.html.md

# expertsmith.mcp

A built agent’s corpus as an MCP server (`expertsmith serve <bundle>`; needs `expertsmith[mcp]`).

The tools are the query verbs of [`expertsmith.runtime`](_autosummary/expertsmith.runtime.html.md#module-expertsmith.runtime) (the same functions as the
skill’s `scripts/corpus.py`), over one index, with a shared `corpus_` prefix
so they stay recognisable among the other servers a client has connected.

### Module Attributes

| [`TOOLS`](_autosummary/expertsmith.mcp.html.md#expertsmith.mcp.TOOLS)   | [`expertsmith.runtime.VERBS`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.VERBS) (the one list), prefixed.   |
|----------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`serve`](_autosummary/expertsmith.mcp.html.md#expertsmith.mcp.serve)(index)     | Run the MCP server over stdio for the corpus index at `index`.   |
|-------------------------------------------------------------------|------------------------------------------------------------------|
| [`tools_for`](_autosummary/expertsmith.mcp.html.md#expertsmith.mcp.tools_for)(index) | The tool functions, bound to one index file and renamed for MCP. |

### expertsmith.mcp.TOOLS *= {'corpus_info': <function info>, 'corpus_open_part': <function open_part>, 'corpus_outline': <function outline>, 'corpus_positions': <function positions>, 'corpus_search': <function search>, 'corpus_verify_quote': <function verify_quote>}*

[`expertsmith.runtime.VERBS`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.VERBS) (the one list), prefixed.

* **Type:**
  The MCP tools

### expertsmith.mcp.serve(index)

Run the MCP server over stdio for the corpus index at `index`.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### expertsmith.mcp.tools_for(index)

The tool functions, bound to one index file and renamed for MCP.

Each is a plain function whose signature is the runtime function’s minus its
first argument (the index), which MCP turns into the tool’s input schema.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)


# _autosummary/expertsmith.merge.html.md

# expertsmith.merge

### expertsmith.merge(bundle, `*`, by='')

Fold the part files agents wrote into the bundle’s layers and record them.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/expertsmith.originals.html.md

# expertsmith.originals

The files a bundle was read from, brought into its `sources/` folder.

`expertsmith build` reads files where they are and records, per source, the name and the
hash of its file. [`gather()`](_autosummary/expertsmith.originals.html.md#expertsmith.originals.gather) finds those files again by name and hash, so what it
brings in is what was read, and puts each under `sources/<book>/` as a copy, a link, or
the file itself, moved.

A move may leave the only copy in the bundle, so losing a file is the error everything here
avoids: a file is made only where there is none, in a folder of the bundle’s own; the
original gives way to a link in one rename, once its copy is on the disk and has the right
hash, and only if it is still as it was read; and a run that stopped leaves every file
readable where it was, for the next run to go on from. (Killed in the middle of a copy, it
also leaves that part of a copy, which nothing uses.)

### Functions

| [`carried`](_autosummary/expertsmith.originals.html.md#expertsmith.originals.carried)(root, manifest)                        | `(files, unnamed)`: the files under the bundle's `sources/`, and those of them that no source of `manifest` names.   |
|-------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------|
| [`forget`](_autosummary/expertsmith.originals.html.md#expertsmith.originals.forget)(root, manifest)                         | Drop every `original` when there is no `sources/` folder; whether there was any.                                     |
| [`gather`](_autosummary/expertsmith.originals.html.md#expertsmith.originals.gather)(root, manifest, folders, \*, how, save) | Bring the file of every source of `manifest` into `root`; returns notes for the user.                                |

### expertsmith.originals.carried(root, manifest)

`(files, unnamed)`: the files under the bundle’s `sources/`, and those of them that no
source of `manifest` names. Not the links, nor what a system hides there.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.originals.forget(root, manifest)

Drop every `original` when there is no `sources/` folder; whether there was any.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### expertsmith.originals.gather(root, manifest, folders, `*`, how, save)

Bring the file of every source of `manifest` into `root`; returns notes for the user.

Each source gets `original`: the `path` of its file in the bundle, whether it is a
`link`, and whether it was `moved` there, so that no other copy may exist. `also` are
the paths of files moved there for it before and edited since, which stay. `how` is one of:

- `copy`;
- `link`: to the file where it is;
- `move`: the file comes here and leaves a link in its place, so that `parts.json`
  stays true and an expert that shares the chapter still finds it. A chapter this
  expert only shares (its `role` is `ref`) is linked: it is its own expert’s to
  move. So is a file that is a link already, as one moved into another bundle is.

A file the bundle holds already stays as it is. `save()` writes `manifest`: it is called
after each file, and before a moved one gives way, so what is on the disk always says
what the bundle holds.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)


# _autosummary/expertsmith.partitioning.html.md

# expertsmith.partitioning

Propose a set of experts from the chapter notes of several books: the partition step.

When a corpus holds several books on overlapping subjects, one expert per book
gives near-duplicate experts. This step proposes experts from **chapter-level
multi-label themes** instead, and always computes the per-book and per-author cuts
as baselines. The method and its evidence are in
`docs/research/r7-partition-synthesis.md`.

Everything lives in a **shelf** folder, before any expert exists:

- `chapters.jsonl`: one row per chapter (`CHAPTER_FIELDS`), written by
  whatever took the chapter notes; draft `themes` are optional, primary first.
- `labels.jsonl` (and `labels-2.jsonl` for a second, independent run): one row
  per chapter, `{"id", "labels": [primary, secondary...], "evidence": {...}}`,
  written by an agent (`expertsmith label-chapters`).
- `plan.json`: computed, rewritten by every run: the proposed experts, the
  sweep over their number, the label report and the baselines.
- `experts.json`: decided: each expert’s name, scope, examples, any chapter
  moves and its status (`expertsmith name-experts`, then the person), plus the
  review proposals. [`read_plan()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.read_plan) lays it over `plan.json`, keyed by stable
  expert ids ([`expert_id()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.expert_id)). The code adds one thing to it: when a person
  accepts an expert, the chapters and labels they accepted
  ([`freeze_accepted()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.freeze_accepted)), because the next run rewrites `plan.json`.

A chapter listed in an expert’s `home` in `experts.json` is **pinned**
([`Pins`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.Pins)): it stays there, and only the other chapters are grouped, into
the pinned experts or into new ones.

This module is the deterministic half: it groups **labels** (not chapters) by
average-link agglomeration on the Jaccard overlap of their chapter sets (or on what
the chapters say: `similarity=`, [`expertsmith.similarity`](_autosummary/expertsmith.similarity.html.md#module-expertsmith.similarity)), sweeps
the number of experts under constraints (the largest feasible number wins),
reports stability under bootstrap resampling, gives each chapter one home and
references elsewhere, and checks the plan as decided. Standard library only.
The agent steps are verbs in [`expertsmith.tools`](_autosummary/expertsmith.tools.html.md#module-expertsmith.tools).

### Module Attributes

| [`label_similarity`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.label_similarity)(members)   | `{(a, b): Jaccard of their chapter sets}` for every pair of labels, `a < b`.   |
|------------------------------------------------------------------------------|--------------------------------------------------------------------------------|

### Functions

| [`agglomerate`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.agglomerate)(labels, similarity, \*[, apart])       | Average-link agglomeration of `labels`; returns the merges in order.                                                                       |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------|
| [`anchors`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.anchors)(labels[, pins])                            | The labels that get grouped: those that are the primary label of some chapter.                                                             |
| [`assign`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.assign)(groups, labels, \*, max_memberships[, ...]) | Experts from label groups: each chapter's home is the group of its primary label.                                                          |
| [`baseline`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.baseline)(chapters, labels, key)                    | The metrics of one expert per value of `key` (`source` or `author`).                                                                       |
| [`chapter_id`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.chapter_id)(row)                                    | The id of a chapter row: `<source>:<chapter>`.                                                                                             |
| [`chapters_of`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.chapters_of)(labels)                                | `{label: set of chapter ids}`, inverted from `{chapter id: [labels]}`.                                                                     |
| [`check`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.check)(shelf)                                       | Re-validate the plan as it now stands: what blocks building the experts.                                                                   |
| [`choose_k`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.choose_k)(rows, \*[, limit])                        | The largest feasible k: the most specific experts that still cover every chapter and each have enough material.                            |
| [`co_membership_agreement`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.co_membership_agreement)(a, b)                      | How often two labellings agree on whether a pair of chapters shares a label.                                                               |
| [`cut`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.cut)(labels, merges, k)                             | The `k` groups of labels left after replaying merges until `k` remain.                                                                     |
| [`dendrogram`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.dendrogram)(labels, \*[, similarity, pins])         | `(label names, merges)`: the agglomeration of the [`anchors()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.anchors), computed once per labelling. |
| [`expert_id`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.expert_id)(labels, support)                         | A stable id for a group of labels: its best-supported label (ties: alphabetical).                                                          |
| [`experts_at`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.experts_at)(k, labels, tree, \*, params[, pins])    | `k` experts, the pinned ones included, each with a home chapter.                                                                           |
| [`foundations`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.foundations)(experts, labels, \*[, params])         | Labels whose chapters sit in `foundations_span` experts or more, with enough material.                                                     |
| [`freeze_accepted`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.freeze_accepted)(shelf)                             | Record in `experts.json` what was accepted: the home chapters and labels of each accepted expert.                                          |
| [`is_feasible`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.is_feasible)(experts, measured, \*, params)         | Whether experts cover every chapter, are enough, and each has enough material.                                                             |
| [`label_groups`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.label_groups)(k, labels, tree, \*[, pins])          | The `k` groups of labels that `tree` gives, every label in one of them.                                                                    |
| [`label_report`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.label_report)(chapters, labels, \*[, second, ...])  | The mechanical checks of a labelling: what a person or the labeller fixes first.                                                           |
| [`labelled`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.labelled)(chapters)                                 | The chapters that take part in labelling (front and back matter are left out).                                                             |
| [`metrics`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.metrics)(experts, chapter_ids)                      | Coverage, sizes, memberships and distinctness of a set of experts.                                                                         |
| [`most_groups`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.most_groups)(names[, pins])                         | How many groups the anchors `names` can make: a pinned expert's labels stay together.                                                      |
| [`normalise_label`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.normalise_label)(label)                             | A label in its canonical form: lower case, words joined by hyphens.                                                                        |
| [`pins_from`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.pins_from)(decided, labels, \*, known)              | The pins that `experts.json` asks for: every chapter in an entry's `home`.                                                                 |
| [`propose`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.propose)(shelf, \*[, k, params, similarity])        | Group the labels into experts and write the computed `plan.json`.                                                                          |
| [`read_chapters`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.read_chapters)(shelf)                               | The validated chapter rows of a shelf, each with its `id`.                                                                                 |
| [`read_decisions`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.read_decisions)(shelf)                              | The shelf's `experts.json`: `{"experts": {id: {field: value}}, "review": [...]}`.                                                          |
| [`read_labels`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.read_labels)(shelf, chapters, \*[, file])           | `{chapter id: [primary, secondary, ...]}` from a labels file.                                                                              |
| [`read_plan`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.read_plan)(shelf)                                   | The plan as it now stands: `plan.json` with `experts.json` laid over it.                                                                   |
| [`stability`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.stability)(labels, k, \*[, params, ...])            | How well the `k` label groups survive bootstrap resampling of the chapters.                                                                |
| [`supported`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.supported)(labels, \*[, params])                    | The labelling without rare labels (fewer than `min_label_support` chapters).                                                               |
| [`sweep`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.sweep)(labels, \*[, params, similarity, tree, ...]) | One row per candidate number of experts, with its metrics and feasibility.                                                                 |
| [`write_decisions`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.write_decisions)(shelf, decisions)                  | Write `experts.json`, indented so a person can edit and diff it.                                                                           |

### Classes

| [`Params`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.Params)([min_chapters, min_experts, ...])   | The knobs of the grouping step; every default is a placeholder to tune on real builds.       |
|---------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------|
| [`Pins`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.Pins)([homes, labels])                      | What is decided before grouping: the home of some chapters, and the labels of those experts. |

### *class* expertsmith.partitioning.Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

The knobs of the grouping step; every default is a placeholder to tune on real builds.

### *class* expertsmith.partitioning.Pins(homes=dict(), labels=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What is decided before grouping: the home of some chapters, and the labels of those experts.

#### *property* groups *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)*

The label groups of the pinned experts that hold labels.

#### *property* unlabelled *: [int](https://docs.python.org/3/builtins/functions.html#int)*

How many pinned experts hold no label, so that no grouping shows them.

### expertsmith.partitioning.agglomerate(labels, similarity, `*`, apart=())

Average-link agglomeration of `labels`; returns the merges in order.

Each merge is `(i, j)`, the indices of the two clusters joined, where the
clusters are numbered as in scipy: the labels are `0..n-1` and the cluster
made by merge `m` is `n + m`. Ties (often at similarity 0, joining
unrelated groups to reach a small `k`) go to the smaller pair, then the
smaller indices, so the result is balanced and deterministic. `similarity`
maps a sorted label pair to a number (absent pairs count as 0).

`apart` lists groups of labels that are given: each is put together first,
whatever its similarity, and no two of them are ever joined. At a tie they are
joined last: an unrelated label never goes to a given group for its small size.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.anchors(labels, pins=Pins(homes={}, labels={}))

The labels that get grouped: those that are the primary label of some chapter.

Each brings its group a home chapter. Any other label is only ever a second
subject (safety, say) and follows the chapters that have it ([`label_groups()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.label_groups)),
unless a pinned expert has no better one.

```pycon
>>> anchors({"c1": ["bread", "safety"], "c2": ["soup", "bread"]})
['bread', 'soup']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.assign(groups, labels, `*`, max_memberships, pins=Pins(homes={}, labels={}))

Experts from label groups: each chapter’s home is the group of its primary label.

A chapter is referenced by every other group that holds one of its labels, up
to `max_memberships` experts in all, in the order of its labels. A pinned
chapter’s home is its pinned expert, and its labels’ groups are references.
Pinned experts carry their `id`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.baseline(chapters, labels, key)

The metrics of one expert per value of `key` (`source` or `author`).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.chapter_id(row)

The id of a chapter row: `<source>:<chapter>`.

Rows without a chapter number (front matter, an unnumbered appendix) use
their section range, `<source>:§<sections>`.

```pycon
>>> chapter_id({"source": "b", "chapter": "3"}), chapter_id({"source": "b", "chapter": "", "sections": "0001-0002"})
('b:3', 'b:§0001-0002')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.partitioning.chapters_of(labels)

`{label: set of chapter ids}`, inverted from `{chapter id: [labels]}`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.check(shelf)

Re-validate the plan as it now stands: what blocks building the experts.

Recomputes the metrics from the experts with their decisions applied, and
lists errors (unknown chapter ids, a chapter homed twice, a body chapter in
no expert, an unknown status, a missing name or scope, decisions for an
expert the plan no longer has) and what is not yet accepted: whole experts,
and chapters that joined an accepted expert later (`unreviewed`; add them to
a `home` in `experts.json` to accept or move them). Acceptance covers an
expert’s home chapters: its references follow the labels on every run, and a
changed reference is not reported.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.choose_k(rows, `*`, limit=None)

The largest feasible k: the most specific experts that still cover every chapter
and each have enough material.

Constraints first (r7b). Stability is reported in the sweep, not used to
choose: on small shelves it favours too few experts, as r7b warns; the namer
and the person merge experts from the sweep when it says a smaller k holds
better. With nothing feasible, the k with the best coverage and minimum size,
so the person sees the nearest proposal and the plan says it is infeasible.

With a `limit`, the largest feasible k up to it, or else the smallest above.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### expertsmith.partitioning.co_membership_agreement(a, b)

How often two labellings agree on whether a pair of chapters shares a label.

Compares which chapters go together, not the label wording, which drifts
between runs while the themes hold (r7a). 1.0 is full agreement.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### expertsmith.partitioning.cut(labels, merges, k)

The `k` groups of labels left after replaying merges until `k` remain.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.dendrogram(labels, `*`, similarity=None, pins=Pins(homes={}, labels={}))

`(label names, merges)`: the agglomeration of the [`anchors()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.anchors), computed once per labelling.

`similarity` maps `{label: chapter set}` to `{(a, b): number}`; the
default is [`chapter_overlap()`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.chapter_overlap) (Jaccard of chapter sets). The labels of
each pinned expert are together from the start and no two of them ever join.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.partitioning.expert_id(labels, support)

A stable id for a group of labels: its best-supported label (ties: alphabetical).

Stable across reruns as long as that label stays in the group, which is what
lets the decisions in `experts.json` find their expert again.

```pycon
>>> expert_id(["b", "a", "c"], {"a": 3, "b": 5, "c": 5})
'b'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.partitioning.experts_at(k, labels, tree, `*`, params, pins=Pins(homes={}, labels={}))

`k` experts, the pinned ones included, each with a home chapter.

Never fewer than are pinned, nor more than there are [`anchors()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.anchors) for.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.foundations(experts, labels, `*`, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0))

Labels whose chapters sit in `foundations_span` experts or more, with enough material.

These are candidates for a shared foundations expert; the namer and the person
decide (r7b, r7c: a shared core, by analogy with shared experts in MoE models).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.freeze_accepted(shelf)

Record in `experts.json` what was accepted: the home chapters and labels of each accepted expert.

Both come from the plan the person accepted, which the next [`propose()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.propose)
rewrites. Only an accepted entry that lacks one of them is completed; a list
already there stays as it is. A chapter another entry has as its `home` was
moved there, so it is left out; an expert left with none is not completed.
Returns the ids completed.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.is_feasible(experts, measured, `*`, params)

Whether experts cover every chapter, are enough, and each has enough material.

A pinned expert (one with an `id`) may be small: a person decided it.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### expertsmith.partitioning.label_groups(k, labels, tree, `*`, pins=Pins(homes={}, labels={}))

The `k` groups of labels that `tree` gives, every label in one of them.

A label that is no anchor joins the pinned expert that holds it, or else the
group that is home to most of its chapters (ties: the first group). Never fewer groups than pinned experts with labels,
nor more than [`most_groups()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.most_groups).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.label_report(chapters, labels, `*`, second=None, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0))

The mechanical checks of a labelling: what a person or the labeller fixes first.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.label_similarity(members)

The earlier name of [`expertsmith.similarity.chapter_overlap()`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.chapter_overlap).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.labelled(chapters)

The chapters that take part in labelling (front and back matter are left out).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.metrics(experts, chapter_ids)

Coverage, sizes, memberships and distinctness of a set of experts.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.most_groups(names, pins=Pins(homes={}, labels={}))

How many groups the anchors `names` can make: a pinned expert’s labels stay together.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### expertsmith.partitioning.normalise_label(label)

A label in its canonical form: lower case, words joined by hyphens.

```pycon
>>> normalise_label(' Bread  Baking ')
'bread-baking'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.partitioning.pins_from(decided, labels, `*`, known)

The pins that `experts.json` asks for: every chapter in an entry’s `home`.

`decided` is the `experts` table of the decisions, `labels` the
labelling to group and `known` the chapters of the shelf. A label belongs to
the pinned expert with most of the chapters whose primary label it is, at a
tie to one accepted with it. An expert that was not accepted with it needs as
many of those chapters as are pinned nowhere: moving one chapter does not move
its subject. A label an expert was accepted with but which is the primary
label of none of its chapters is left free (it means something else now, or a
new book is about it), unless it is the primary label of no chapter at all.

Returns `(pins, report)`, `report` being `{"pinned": number of chapters,
"carried_over": [experts left with no label], "pins_dropped": [chapters the
shelf no longer has], "dropped": [experts left with no chapter]}`.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.partitioning.propose(shelf, `*`, k=0, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0), similarity=None)

Group the labels into experts and write the computed `plan.json`.

The home chapters decided in `experts.json` stay where they are
([`pins_from()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.pins_from)), those of experts accepted since the last run included
([`freeze_accepted()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.freeze_accepted)). A chapter that joins such an expert is listed
under its `added`: nobody has reviewed it there. Returns the plan with the
decisions laid over it, as [`read_plan()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.read_plan) does.

* **Parameters:**
  * **k** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The number of experts, the pinned ones included (0: the largest
    feasible, [`choose_k()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.choose_k); with decided homes, at most those experts plus
    the groups they have no part of). Fewer are made when there are not enough
    primary labels for `k`, and never fewer than are pinned. With a `k` of
    your own, accepting one expert can still change how the rest are grouped.
  * **params** ([`Params`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.Params)) – The grouping knobs ([`Params`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.Params)).
  * **similarity** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable), [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – What two labels are grouped by: a name of
    [`expertsmith.similarity.SIMILARITIES`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.SIMILARITIES) (`chapters`, the default, or
    `words`), or a function `{label: chapter set} -> {(a, b): number}`.
    The plan records its name.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.read_chapters(shelf)

The validated chapter rows of a shelf, each with its `id`.

Raises an `ExpertsmithError` naming the first row that lacks a required
field, has an unknown `kind`, or repeats an id. A chapter without a
synopsis is accepted; the label report lists it among the unlabelled.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.read_decisions(shelf)

The shelf’s `experts.json`: `{"experts": {id: {field: value}}, "review": [...]}`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.read_labels(shelf, chapters, `*`, file='labels.jsonl')

`{chapter id: [primary, secondary, ...]}` from a labels file.

With no labels file, the chapters’ draft `themes` stand in, so the step can
run on a first draft. Unknown chapter ids raise an `ExpertsmithError`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.read_plan(shelf)

The plan as it now stands: `plan.json` with `experts.json` laid over it.

Each expert gets the decided fields (`DECIDED_FIELDS`) from its entry
in `experts.json`, `status` defaulting to `proposed`. A decided `home`
(an empty one decides nothing) replaces the computed one, except that chapters `added` to it since stay
until some entry places them, and chapters the shelf no longer has go.
Decisions for an id the computed plan no longer has are listed under
`stale_decisions`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.stability(labels, k, `*`, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0), similarity=None, pins=Pins(homes={}, labels={}))

How well the `k` label groups survive bootstrap resampling of the chapters.

For each resample the labels are regrouped from the resampled chapters; the
score is the Jaccard overlap of the label pairs grouped together in the
original and in the resample (over the labels both contain), averaged over
resamples. Pairs, not best-matching groups, so the score does not rise just
because `k` does. Pairs that `pins` puts together are not counted.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### expertsmith.partitioning.supported(labels, `*`, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0))

The labelling without rare labels (fewer than `min_label_support` chapters).

Chapters left with no label drop out; [`propose()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.propose) lists them as
`orphans` for the namer and the person to place.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.sweep(labels, `*`, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0), similarity=None, tree=(), pins=Pins(homes={}, labels={}))

One row per candidate number of experts, with its metrics and feasibility.

The rows describe the experts that would be built, the pinned ones included.
[`is_feasible()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.is_feasible) says which could be used as they are. `tree` is a precomputed [`dendrogram()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.dendrogram) of `labels`
(computed if empty).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.write_decisions(shelf, decisions)

Write `experts.json`, indented so a person can edit and diff it.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)


# _autosummary/expertsmith.rights.html.md

# expertsmith.rights

### expertsmith.rights(bundle, source, value)

Declare a source’s rights (`public-domain`, `cc-by`, `own-work`, … or a description).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/expertsmith.routing.html.md

# expertsmith.routing

Which expert to ask: the roster of a partition, and the test of routing by it.

An agent that has several experts at hand chooses between them from a few lines about
each: name, scope, “not for” and example questions, as decided in the shelf’s
`experts.json`. [`roster_text()`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.roster_text) is those lines. It is the body of the roster skill
([`write_skill()`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.write_skill)) **and** all that the router sees in the test, so the test measures
what is shipped. The reasons are in `docs/research/r7c-specialist-agents-routing.md`.

The test asks, for questions written from each chapter, whether the router names an expert
that holds the chapter. Its files are in the shelf’s `routing/` folder:

- `questions.jsonl`: `{"chapters": [chapter id...], "question"}`, written by an agent
  from the chapter notes and not from the experts’ lines; most have one chapter, some two;
- `router/`: the last run, with the `roster.md` the router chose from,
  `asked.jsonl` (the questions, shuffled, without their chapters) and the
  `routes.jsonl` it wrote: `{"id", "experts": [best first, at most three]}`. The router
  works on a copy, in a folder away from the shelf, which holds the answers.

[`report()`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.report) scores them. Standard library only, but for the skill’s front matter.

### Module Attributes

| [`MOST_EXPERTS`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.MOST_EXPERTS)    | How many experts a question goes to at most.                         |
|------------------------------------------------------------------|----------------------------------------------------------------------|
| [`MOST_EXAMPLES`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.MOST_EXAMPLES)   | How many of an expert's example questions the roster shows.          |
| [`MAX_DESCRIPTION`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.MAX_DESCRIPTION) | The longest description a skill may have.                            |
| [`MADE_BY`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.MADE_BY)         | The last line of a roster skill; one without it is not written over. |
| [`OLD_MADE_BY`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.OLD_MADE_BY)     | The same line as written while the package was named `conjure`.      |

### Functions

| [`built_experts`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.built_experts)(folder, \*, ids)              | `{expert id: its bundle's manifest}` for the bundles of `ids` right under `folder`.   |
|----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`describe`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.describe)(title, experts)                    | The roster skill's description, with as many names as fit.                            |
| [`named`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.named)(plan)                                 | The plan's experts that have the lines to be chosen by: a name and a scope.           |
| [`prepare_router`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.prepare_router)(shelf, folder, \*, seed)     | Lay out a run in the shelf, and in `folder` the copy the router works on.             |
| [`read_questions`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.read_questions)(shelf)                       | The shelf's test questions, checked: `[{"chapters", "question"}]`.                    |
| [`report`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.report)(shelf)                               | How well the roster routes: what the router chose against who holds each chapter.     |
| [`roster_text`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.roster_text)(experts, \*[, skills])          | What an agent chooses from.                                                           |
| [`take_routes`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.take_routes)(shelf, path)                    | Bring the `routes.jsonl` a router wrote elsewhere into the shelf, once it is checked. |
| [`write_skill`](_autosummary/expertsmith.routing.html.md#expertsmith.routing.write_skill)(shelf, out, \*, title, bundles) | Write the roster skill of the accepted experts as `out/<name>/SKILL.md`.              |

### expertsmith.routing.MADE_BY *= '<!-- Written by \`expertsmith roster\`, which replaces it. Take this line out to keep your edits. -->'*

The last line of a roster skill; one without it is not written over.

### expertsmith.routing.MAX_DESCRIPTION *= 1024*

The longest description a skill may have.

### expertsmith.routing.MOST_EXAMPLES *= 5*

How many of an expert’s example questions the roster shows.

### expertsmith.routing.MOST_EXPERTS *= 3*

How many experts a question goes to at most.

### expertsmith.routing.OLD_MADE_BY *= '<!-- Written by \`conjure roster\`, which replaces it. Take this line out to keep your edits. -->'*

The same line as written while the package was named `conjure`.

### expertsmith.routing.built_experts(folder, `*`, ids)

`{expert id: its bundle's manifest}` for the bundles of `ids` right under `folder`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.routing.describe(title, experts)

The roster skill’s description, with as many names as fit.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.routing.named(plan)

The plan’s experts that have the lines to be chosen by: a name and a scope.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.routing.prepare_router(shelf, folder, `*`, seed)

Lay out a run in the shelf, and in `folder` the copy the router works on.

The routes in the shelf are of the run before, and go.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### expertsmith.routing.read_questions(shelf)

The shelf’s test questions, checked: `[{"chapters", "question"}]`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.routing.report(shelf)

How well the roster routes: what the router chose against who holds each chapter.

- `top_1`, `top_3`: of the questions with one chapter, the share whose first
  expert, or any chosen one, holds it, be it at home there or shared.
  `by_chance` and `by_chance_3` are the same for a router that picks one, or
  three, blindly;
- `coverage`: of the questions that need several chapters, the share for which the
  chosen experts together hold them all;
- `shared`: the share of one-chapter questions whose chapter several experts hold, so
  that more than one first choice is right;
- `confused`: which expert was named first instead of which, most often first: two
  descriptions to write further apart;
- `missed`: each question whose first expert was wrong, to read;
- `unheld`: chapters asked about that no expert of the roster holds (an orphan, or the
  expert has no name or scope yet). No choice is right for their questions, which are
  left out of the shares;
- `untested`: body chapters that no question asks about.

A question the router left out, or for which it named no one, counts as missed. The
shares are `None` when there is no such question.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.routing.roster_text(experts, `*`, skills={})

What an agent chooses from. `skills` maps an expert’s id to the skill that answers for it.

```pycon
>>> e = {"id": "bread", "name": "Bread", "scope": "Dough and ovens.", "examples": ["Why rye?"]}
>>> print(roster_text([e], skills={"bread": "bread-expert"}))
## Bread (`bread`)

- Ask it by the skill `bread-expert`.
- Scope: Dough and ovens.
- For example: "Why rye?"
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.routing.take_routes(shelf, path)

Bring the `routes.jsonl` a router wrote elsewhere into the shelf, once it is checked.

The files it worked on have to be beside it, the same as in the last run laid out:
routes chosen by other lines, or for other questions, say nothing of these.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### expertsmith.routing.write_skill(shelf, out, `*`, title, bundles)

Write the roster skill of the accepted experts as `out/<name>/SKILL.md`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/expertsmith.runtime.html.md

# expertsmith.runtime

The built agent’s corpus tools: search, open, outline, positions, quote check.

**Standard library only, on purpose.** This one file is copied verbatim into every
built skill as `scripts/corpus.py`, where it runs in any agent that can run
Python (including sandboxes with no network and no packages). The `expertsmith` CLI
and its MCP server call the same functions, so the three surfaces cannot drift.

Everything reads one SQLite file (`assets/index.sqlite` in the skill) that
[`build_index()`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.build_index) writes: a `records` table (parts, gists, takeaways,
positions, formulas, labelled blocks, glossary entries), a full-text index over
it (SQLite FTS5, BM25 ranking; a plain scan when FTS5 is missing), and a `meta`
table describing the corpus.

Command line (inside a built skill):

```default
python scripts/corpus.py search "what does the author say about X"
python scripts/corpus.py open-part <source>:<seq>
python scripts/corpus.py outline [--source S]
python scripts/corpus.py positions [topic]
python scripts/corpus.py verify-quote "an exact quote"
python scripts/corpus.py info
```

### Module Attributes

| [`VERBS`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.VERBS)   | this script's commands, the MCP tools (`corpus_<name>`) and the `expertsmith` verbs over a bundle are all made from it.   |
|----------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`build_index`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.build_index)(db, records, meta)               | Write the index file from `records` (dicts) and `meta`; returns its path.               |
|-----------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`info`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.info)(db)                                     | What this corpus is: sources, editions, rights, build, coverage, framing.               |
| [`normalise_for_match`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.normalise_for_match)(text)                    | Lowercase, straight quotes, no soft hyphens, collapsed whitespace: for finding a quote. |
| [`open_part`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.open_part)(db, part, \*[, start, max_chars])  | The text of one part, `<source>:<number>`, in pages of `max_chars` characters.          |
| [`outline`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.outline)(db, \*[, source])                    | The parts, in order, each with its anchor and gist.                                     |
| [`positions`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.positions)(db[, topic, limit])                | The author's recorded positions, each with its anchors, hedge and conflicts.            |
| [`render_anchor`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.render_anchor)(seq, \*[, locator, source])    | `[source §NNNN p.x-y]`: the one rendering of an anchor (`expertsmith.anchors` uses it). |
| [`search`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.search)(db, query, \*[, kind, source, limit]) | Find what the corpus says about `query`: best matches first, each with its anchor.      |
| [`split_part`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.split_part)(part)                             | `'book:12'` -> `('book', 12)`; `'12'` -> `('', 12)`.                                    |
| [`verify_quote`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.verify_quote)(db, quote)                      | Where an exact quote occurs (case, quote style and spacing ignored), if anywhere.       |

### expertsmith.runtime.VERBS *= {'info': <function info>, 'open_part': <function open_part>, 'outline': <function outline>, 'positions': <function positions>, 'search': <function search>, 'verify_quote': <function verify_quote>}*

this script’s commands, the MCP tools
(`corpus_<name>`) and the `expertsmith` verbs over a bundle are all made from it.

* **Type:**
  The query verbs, the one list

### expertsmith.runtime.build_index(db, records, meta)

Write the index file from `records` (dicts) and `meta`; returns its path.

A record has `id`, `kind` (one of `KINDS`), `source`, `seq`,
`key`, `title`, `locator`, `text` and, for a position, `data` (the
full record).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.runtime.info(db)

What this corpus is: sources, editions, rights, build, coverage, framing.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.runtime.normalise_for_match(text)

Lowercase, straight quotes, no soft hyphens, collapsed whitespace: for finding a quote.

```pycon
>>> normalise_for_match('A  \u201cquoted\u201d\nline')
'a "quoted" line'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.runtime.open_part(db, part, `*`, start=0, max_chars=12000)

The text of one part, `<source>:<number>`, in pages of `max_chars` characters.

Returns the text with its anchor; `next` is the `start` of the following
page, or `None` at the end.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.runtime.outline(db, `*`, source='')

The parts, in order, each with its anchor and gist.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.runtime.positions(db, topic='', `*`, limit=20)

The author’s recorded positions, each with its anchors, hedge and conflicts.

With `topic`, only positions whose topic tags or claim mention one of its
words; conflicting positions are always returned together.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.runtime.render_anchor(seq, `*`, locator='', source='')

`[source §NNNN p.x-y]`: the one rendering of an anchor (`expertsmith.anchors` uses it).

```pycon
>>> render_anchor(12, locator='p.20-21', source='book')
'[book §0012 p.20-21]'
>>> render_anchor(3)
'[§0003]'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.runtime.search(db, query, `*`, kind='', source='', limit=8)

Find what the corpus says about `query`: best matches first, each with its anchor.

* **Parameters:**
  * **db** – The index file.
  * **query** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Words or a question.
  * **kind** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Only this kind of record (`position`, `takeaway`, `gist`,
    `block`, `formula`, `glossary`, `part`).
  * **source** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Only this source id.
  * **limit** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – How many results.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.runtime.split_part(part)

`'book:12'` -> `('book', 12)`; `'12'` -> `('', 12)`.

```pycon
>>> split_part('book:12')
('book', 12)
```

### expertsmith.runtime.verify_quote(db, quote)

Where an exact quote occurs (case, quote style and spacing ignored), if anywhere.

Use it before presenting any words as the author’s own.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/expertsmith.similarity.html.md

# expertsmith.similarity

How alike two subjects are: what the partition step groups labels by.

[`expertsmith.partitioning.propose()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.propose) takes `similarity=`: a function from
`{label: its chapter ids}` to `{(a, b): number}`, one number per pair of labels
(`a < b`), larger when they belong together. [`SIMILARITIES`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.SIMILARITIES) names the two that
need nothing installed:

- `chapters` (the default): the share of chapters the two labels have in common
  ([`chapter_overlap()`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.chapter_overlap)). It knows nothing of two labels that never meet on a chapter,
  which a shelf with one subject per chapter is full of: they are joined by size.
- `words`: how alike the titles and synopses of their chapters are ([`text_similarity()`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.text_similarity)).
  It also tells such labels apart, and depends on how the synopses are written.

A model has its place in the second one: `text_similarity(chapters, vectorize=...)` takes
any function from texts to vectors, such as one that calls an embedding model. Standard
library only.

### Module Attributes

| [`Vector`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.Vector)       | `{dimension: weight}` or a sequence of numbers.        |
|---------------------------------------------------------------|--------------------------------------------------------|
| [`TEXT_FIELDS`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.TEXT_FIELDS)  | The fields of a chapter row that say what it is about. |
| [`SIMILARITIES`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.SIMILARITIES) | `{name: chapter rows -> similarity}`.                  |

### Functions

| [`chapter_overlap`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.chapter_overlap)(members)                   | `{(a, b): Jaccard of their chapter sets}` for every pair of labels, `a < b`.    |
|---------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`jaccard`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.jaccard)(a, b)                              | The Jaccard overlap of two sets (0 when both are empty).                        |
| [`similarity_of`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.similarity_of)(asked, chapters)             | `(name, function)` of a similarity given by its name, or as a function.         |
| [`text_similarity`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.text_similarity)(chapters, \*[, vectorize]) | A `similarity=` that compares what the chapters of two labels say.              |
| [`tfidf`](_autosummary/expertsmith.similarity.html.md#expertsmith.similarity.tfidf)(texts)                               | A vector per text: its words, each weighing less the more of the texts have it. |

### expertsmith.similarity.SIMILARITIES *= {'chapters': <function <lambda>>, 'words': <function text_similarity>}*

`{name: chapter rows -> similarity}`.

### expertsmith.similarity.TEXT_FIELDS *= ('title', 'synopsis')*

The fields of a chapter row that say what it is about.

### expertsmith.similarity.Vector

`{dimension: weight}` or a sequence of numbers.

* **Type:**
  A vector

alias of [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping) | [`Sequence`](https://docs.python.org/3/library/typing.html#typing.Sequence)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

### expertsmith.similarity.chapter_overlap(members)

`{(a, b): Jaccard of their chapter sets}` for every pair of labels, `a < b`.

```pycon
>>> chapter_overlap({"bread": {"c1", "c2"}, "yeast": {"c2"}})
{('bread', 'yeast'): 0.5}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.similarity.jaccard(a, b)

The Jaccard overlap of two sets (0 when both are empty).

```pycon
>>> jaccard({1, 2}, {2, 3})
0.3333333333333333
```

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### expertsmith.similarity.similarity_of(asked, chapters)

`(name, function)` of a similarity given by its name, or as a function.

```pycon
>>> similarity_of("words", [])[0], similarity_of(None, [])[0]
('words', 'chapters')
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.similarity.text_similarity(chapters, \*, vectorize=<function tfidf>)

A `similarity=` that compares what the chapters of two labels say.

Each chapter’s title and synopsis become a vector, once; a label is the mean of its
chapters, each of the same weight whatever its length; two labels are as alike as the
cosine of these. Below 0, which only another `vectorize` can give, counts as 0.

`chapters` are rows with an `id`, as [`expertsmith.partitioning.read_chapters()`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.read_chapters) gives
them. The arithmetic is plain Python: vectors of a thousand numbers make a sweep over a
shelf of 500 chapters take minutes, so ask the model for short ones.

```pycon
>>> rows = [
...     {"id": "a:1", "title": "Baking rye loaves", "synopsis": "Oven heat and crust."},
...     {"id": "b:1", "title": "Oven care", "synopsis": "Heat, crust and steam."},
...     {"id": "b:2", "title": "Pruning", "synopsis": "When to cut pear trees."},
... ]
>>> alike = text_similarity(rows)({"baking": {"a:1"}, "ovens": {"b:1"}, "trees": {"b:2"}})
>>> max(alike, key=alike.get), alike["baking", "trees"]
(('baking', 'ovens'), 0.0)
```

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### expertsmith.similarity.tfidf(texts)

A vector per text: its words, each weighing less the more of the texts have it.

A word that all the texts have weighs nothing, whatever the language, so no list of
common words is needed. Words are compared as they are written, case aside: “loaf” and
“loaves” are two, and a script without spaces between words gives few to compare.

```pycon
>>> [sorted(v) for v in tfidf(["The rye loaf", "The rye field", "The barn"])]
[['loaf', 'rye'], ['field', 'rye'], ['barn']]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)


# _autosummary/expertsmith.split.html.md

# expertsmith.split

Split a book’s PDF into one PDF per chapter, each under a size cap.

An expert’s repository stores its sources as one file per chapter, and no file
over the host’s limit (GitHub refuses files over 100 MB), so a whole book never
has to go through large-file storage. [`split_pdf()`](_autosummary/expertsmith.split.html.md#expertsmith.split.split_pdf) cuts a PDF at its
chapter bookmarks (read by `dn`), writes `<NN>-<slug>.pdf` per chapter, and
splits any chapter still over `max_bytes` into `-partK` files by page range.
`by="size"` splits a whole book into parts under the cap instead.

Where the chapters come from, in order of preference:

- the PDF’s own bookmarks, at `level` (default: the shallowest level with at
  least two bookmarks, so a single bookmark wrapping the whole book is skipped);
- `outline_from`: another PDF with the same pages whose bookmarks to use (an
  OCR copy often loses them);
- `ranges`: page ranges given by the caller, such as the `pages` of the rows
  of a chapter table ([`ranges_from_table()`](_autosummary/expertsmith.split.html.md#expertsmith.split.ranges_from_table)), for a PDF with no bookmarks.

Every run writes `parts.json` beside the files: for each file its title, page
range, size and SHA-256, the source’s page count and hash, and the pages no file
holds (`uncovered_pages`: gaps between given ranges), so a later step can map
chapters (`chapters.jsonl`) to files and nothing is lost unnoticed.

### Functions

| [`book_outline`](_autosummary/expertsmith.split.html.md#expertsmith.split.book_outline)(pdf)                                  | The book's bookmarks as `(level, title, page)`; empty when it has none.            |
|-----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------|
| [`capped`](_autosummary/expertsmith.split.html.md#expertsmith.split.capped)(reader, first, last, \*, max_bytes[, keep]) | `[(first, last, bytes)]` covering the pages, each file at most `max_bytes`.        |
| [`chapter_ranges`](_autosummary/expertsmith.split.html.md#expertsmith.split.chapter_ranges)(pdf, \*[, level, outline_from])     | `[{"title", "first", "last"}]` (1-based pages) for the bookmarks at `level`.       |
| [`page_labels`](_autosummary/expertsmith.split.html.md#expertsmith.split.page_labels)(pdf)                                   | The page labels of a PDF, one string per physical page (physical numbers if none). |
| [`ranges_from_table`](_autosummary/expertsmith.split.html.md#expertsmith.split.ranges_from_table)(rows, \*[, source, labels, ...]) | Page ranges from chapter-table rows (`chapters.jsonl`) that give `pages`.          |
| [`split_pdf`](_autosummary/expertsmith.split.html.md#expertsmith.split.split_pdf)(pdf, out_dir, \*[, by, level, ...])      | Write one PDF per chapter (`by="chapters"`) or per size part (`by="size"`).        |

### expertsmith.split.book_outline(pdf)

The book’s bookmarks as `(level, title, page)`; empty when it has none.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.split.capped(reader, first, last, `*`, max_bytes, keep=())

`[(first, last, bytes)]` covering the pages, each file at most `max_bytes`.

Writes the range whole when it fits, else halves it, recursively. A single
page over the cap raises an `ExpertsmithError`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.split.chapter_ranges(pdf, `*`, level=0, outline_from=None)

`[{"title", "first", "last"}]` (1-based pages) for the bookmarks at `level`.

`level` 0 means the shallowest level holding at least two bookmarks.

Pages before the first bookmark become a front-matter range. Bookmarks that
start on the same page share it (their titles are joined); a bookmark that
goes backwards is dropped. Raises an `ExpertsmithError` when the outline
has no bookmark at `level`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.split.page_labels(pdf)

The page labels of a PDF, one string per physical page (physical numbers if none).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.split.ranges_from_table(rows, `*`, source='', labels=None, first_page=0, notes=None)

Page ranges from chapter-table rows (`chapters.jsonl`) that give `pages`.

Keeps the rows of `source` (may be left out when the table is of one book) whose `pages` read
`"first-last"` or a single page, in order. Pages are the book’s page labels
(`"vii-xi"`, `"143-162"`), as anchors cite them: give the PDF’s
`labels` ([`page_labels()`](_autosummary/expertsmith.split.html.md#expertsmith.split.page_labels)) to turn them into physical pages. Without
`labels`, or for a number the labels lack, a number is a physical page.
Neighbouring ranges may share a page, where one chapter ends and the next
begins on it.

When the page the first row starts on is in several places of the PDF (two works
bound together, front matter numbered like the body), the table alone does not say
where to cut: that is refused, until `first_page` gives the physical page where
this table’s pages start. A chapter that would hold its own page range twice runs into
another work, and is refused too. Any other row that may be in the wrong work is cut at
the next place that fits, and a line about it is added to `notes`: one cut beyond a
point where the numbers restart, or one whose first page is in several places.

```pycon
>>> ranges_from_table([{"source": "b", "title": "One", "pages": "3-9"}, {"source": "c", "title": "x", "pages": "1-2"}], source="b")
[{'title': 'One', 'first': 3, 'last': 9, 'id': None, 'table_pages': '3-9'}]
>>> [(r["first"], r["last"]) for r in ranges_from_table([{"title": "Preface", "pages": "ii-iii"}, {"title": "One", "pages": "1-2"}], labels=["Cover", "i", "ii", "iii", "1", "2"])]
[(3, 4), (5, 6)]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.split.split_pdf(pdf, out_dir, `*`, by='chapters', level=0, max_bytes=95000000, outline_from=None, ranges=None, stem=None)

Write one PDF per chapter (`by="chapters"`) or per size part (`by="size"`).

* **Parameters:**
  * **pdf** – The book’s PDF.
  * **out_dir** – Folder for the files and `parts.json` (created).
  * **by** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `"chapters"` cuts at the bookmarks of `level`; `"size"` only
    keeps each file under the cap.
  * **level** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Outline depth of a chapter (0: the shallowest with two or more).
  * **max_bytes** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The largest file written (default 95 MB, under GitHub’s 100 MB).
  * **outline_from** – A PDF with the same pages whose bookmarks to use (for an
    OCR copy that lost them).
  * **ranges** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)]) – `[{"title", "first", "last"}]` to cut at instead of
    bookmarks (see [`ranges_from_table()`](_autosummary/expertsmith.split.html.md#expertsmith.split.ranges_from_table)).
  * **stem** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – File-name stem for `by="size"` (default: the PDF’s stem).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

Returns the manifest written to `parts.json`.


# _autosummary/expertsmith.tools.html.md

# expertsmith.tools

The verbs of `expertsmith`: the single list every surface is built from.

Each verb is a plain function taking JSON-able arguments and returning a JSON-able
dict; nothing here prints or exits. The command line (`cw` over
`_dispatch_funcs`), the shipped `expertsmith` skill, and the MCP server all use
these names and nothing else.

The one-command test of the whole path:

```default
expertsmith build book.pdf --out ./book-expert && expertsmith search ./book-expert "a question"
```

Building is two halves. `build` is deterministic: it reads the sources, stores
their parts, extracts formulas, numbered blocks and references, writes lead gists,
indexes everything and emits a working skill. `deepen` (or an agent following
the `expertsmith` skill, task by task from `plan`) does the judgement work the
depth asks for, then `merge`, `lint` and `emit` fold it in.

### Module Attributes

| [`QUERY_VERBS`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.QUERY_VERBS)   | The query verbs over a bundle, made from [`expertsmith.runtime.VERBS`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.VERBS) (the one list).   |
|----------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`add`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.add)(bundle, source, \*[, title, author, ...])      | Add a source (a book, an article, a folder of them) to an existing bundle, then emit.                                                                    |
|-----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`brief`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.brief)(bundle, task_id)                             | The prompt for one task of the plan: what an agent (or `deepen`'s executor) is told.                                                                     |
| [`build`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.build)(sources, \*[, out, title, author, ...])      | Build an expert agent from a book, an author's articles, or a folder of papers.                                                                          |
| [`check_partition`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.check_partition)(shelf)                             | Re-validate a plan after a person edited it; `ready` once every expert is accepted.                                                                      |
| [`check_release`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.check_release)(bundle, \*[, allow_text, ...])       | Whether the bundle may be published (see [`expertsmith.rights`](_autosummary/expertsmith.rights.html.md#expertsmith.rights)).                        |
| [`consent`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.consent)(bundle, value)                             | Record the author's consent to a first-person agent: `given` or `deceased`.                                                                              |
| [`deepen`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.deepen)(bundle, \*[, depth, facets, executor, ...]) | Do the planned judgement work, then merge, lint and emit: "go deeper".                                                                                   |
| [`emit`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.emit)(bundle, \*[, targets])                        | Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.                                                                             |
| [`gather`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.gather)(bundle, sources, \*[, how])                 | Bring the files the bundle was read from into its `sources/` folder.                                                                                     |
| [`install_skills`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.install_skills)(\*[, target])                       | Link the `expertsmith` skill and the `expertsmith-worker` subagent into Claude Code.                                                                     |
| [`label_chapters`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.label_chapters)(shelf, \*[, second, executor, ...]) | Have an agent induce the label set and label every chapter (`labels.jsonl`).                                                                             |
| [`lint`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.lint)(bundle)                                       | Check every agent-written layer against the text: anchors, quotes, positions, links.                                                                     |
| [`merge`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.merge)(bundle, \*[, by])                            | Fold the part files agents wrote into the bundle's layers and record them.                                                                               |
| [`name_experts`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.name_experts)(shelf, \*[, executor, model, ...])    | Have an agent name and scope each proposed expert (in `experts.json`) and record merge, split and move proposals; accepting stays the person's decision. |
| [`partition`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.partition)(shelf, \*[, k, min_chapters, ...])       | Propose a set of experts from a shelf of chapter notes; writes `plan.json`.                                                                              |
| [`partition_prompt`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.partition_prompt)(shelf, step, \*[, out, where])    | The brief for one agent step over a shelf: what to read, what to write, the rules.                                                                       |
| [`plan`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.plan)(bundle, \*[, depth, facets])                  | The tasks that take the bundle to its target depth (or to `depth`/`facets`), with a cost estimate.                                                       |
| [`resolve`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.resolve)(obj)                                       | A callable from itself or from a `"module:attribute"` string (how the CLI names a seam).                                                                 |
| [`rights`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.rights)(bundle, source, value)                      | Declare a source's rights (`public-domain`, `cc-by`, `own-work`, .                                                                                       |
| [`roster`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.roster)(shelf, \*[, out, title, bundles])           | Write the skill that says which of the accepted experts to ask.                                                                                          |
| [`route`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.route)(shelf, \*[, seed, by_hand, executor, model]) | Test the experts' descriptions: an agent that sees only them says who answers each question.                                                             |
| [`routing_report`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.routing_report)(shelf, \*[, routes])                | How well the experts' descriptions route: hit rates, coverage, and who is taken for whom.                                                                |
| [`serve`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.serve)(bundle)                                      | Serve a built agent's corpus as an MCP server over stdio (needs `expertsmith[mcp]`).                                                                     |
| [`split_chapters`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.split_chapters)(pdf, \*[, out, by, level, ...])     | Split a book's PDF into one PDF per chapter, each under a size cap.                                                                                      |
| [`status`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.status)(bundle)                                     | What the bundle holds: sources, parts, depth target, coverage, and the work left.                                                                        |
| [`supplement`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.supplement)(bundle, path, \*[, when, rights, ...])  | Point the agent at material beside its corpus: a report, a dataset, a folder of papers.                                                                  |
| [`task_prompt`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.task_prompt)(b, task)                               | The brief for `task`: who, where, what to read, what to write, and the rules.                                                                            |
| [`write_questions`](_autosummary/expertsmith.tools.html.md#expertsmith.tools.write_questions)(shelf, \*[, executor, model, ...]) | Have an agent write test questions from each chapter (`routing/questions.jsonl`), for `route`.                                                           |

### expertsmith.tools.QUERY_VERBS *= [<function search>, <function open_part>, <function outline>, <function positions>, <function verify_quote>, <function info>]*

The query verbs over a bundle, made from [`expertsmith.runtime.VERBS`](_autosummary/expertsmith.runtime.html.md#expertsmith.runtime.VERBS) (the one list).

### expertsmith.tools.add(bundle, source, `*`, title='', author='', year='', edition='', identifier='', rights='unknown', source_id='', reader=None)

Add a source (a book, an article, a folder of them) to an existing bundle, then emit.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.brief(bundle, task_id)

The prompt for one task of the plan: what an agent (or `deepen`’s executor) is told.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.build(sources, `*`, out='', title='', author='', year='', edition='', identifier='', rights='unknown', depth='medium-deep', facets='', voice='reported', no_text=False, reader=None, targets='agents,claude', source_id='', source_title='', scope='', plan='', expert='')

Build an expert agent from a book, an author’s articles, or a folder of papers.

With `plan` and `expert`, build one accepted expert of a partition plan
instead: a source per chapter, home chapters first, from the files that
`split-chapters` wrote. The title and scope are the expert’s, and each
chapter keeps the author, year, edition, identifier and rights of its row in
`chapters.jsonl`. The arguments fill in what the rows of one book lack.

Reads and extracts every source (deterministic, no model calls), emits a
working skill, and returns the plan of the judgement work the depth asks for.

* **Parameters:**
  * **sources** – A file, a folder (one source per file) or a list of them. With
    `plan`: the folder under which the books were split.
  * **out** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The bundle folder. Default: `~/.local/share/expertsmith/bundles/<slug>`.
  * **title** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The agent’s title (default: the single source’s file name).
  * **author** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The author, for the voice and the knowledge boundary.
  * **year** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The source’s year (sets the knowledge boundary).
  * **edition** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The edition.
  * **identifier** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A DOI, ISBN or URL.
  * **rights** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `unknown` (default), or one of `public-domain`, `cc0`,
    `cc-by`, `cc-by-sa`, `own-work`, `open`, or a free description.
  * **depth** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `extract`, `light`, `medium`, `medium-deep` (default), `deep`.
  * **facets** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Facets to add or remove, comma-separated (`+formulas,-glossary`).
  * **voice** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `reported` (default: the author in the third person) or `first`
    (first person, always with a simulation banner).
  * **no_text** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Carry no source text in the bundle (paraphrase and short quotes only).
  * **reader** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)]) – A callable `path -> [dn.Section]` replacing the default reader.
  * **targets** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Adapters to emit, comma-separated (`agents`, `claude`).
  * **source_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The id of the single source (default: from its title or file
    name); with `source_title`, lets the agent’s title differ from the
    first source’s, as when an expert is built source by source.
  * **source_title** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The source’s title, when it is not the agent’s.
  * **scope** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – One or two sentences on what the agent answers, in the third
    person (“Answers questions on …”): the opening of its skill
    description and of `AGENTS.md`, in place of the list of works.
    Use it for an expert built across works.
  * **plan** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A shelf folder, or its `plan.json`.
  * **expert** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The id of the plan’s expert to build.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.check_partition(shelf)

Re-validate a plan after a person edited it; `ready` once every expert is accepted.

An expert accepted since the last run gets its chapters and labels recorded in
`experts.json`, so a later `partition` cannot move them.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.check_release(bundle, `*`, allow_text=False, allow_first_person=False)

Whether the bundle may be published (see [`expertsmith.rights`](_autosummary/expertsmith.rights.html.md#expertsmith.rights)).

Holds source text whose rights are not declared open, a file in `sources/` that no
source names, a first-person voice
without recorded consent, and a link among the supplements or in `sources/` that
works only on this machine. Raises (the command line exits non-zero) when it holds.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.consent(bundle, value)

Record the author’s consent to a first-person agent: `given` or `deceased`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.deepen(bundle, `*`, depth='', facets='', executor=None, workers=2, limit=0, dry_run=False)

Do the planned judgement work, then merge, lint and emit: “go deeper”.

Tasks run in facet order (a facet may read what an earlier one wrote); each
facet’s tasks go to the executor as one batch.

* **Parameters:**
  * **depth** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A new target depth (default: the bundle’s).
  * **facets** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Facets to add or remove (`+formulas`).
  * **executor** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)]) – `(briefs, *, bundle, workers) -> [result]`, or
    `"module:function"` (see [`expertsmith.executors`](_autosummary/expertsmith.executors.html.md#module-expertsmith.executors)); default
    [`expertsmith.executors.claude_code()`](_autosummary/expertsmith.executors.html.md#expertsmith.executors.claude_code) (headless Claude Code).
  * **workers** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Parallel tasks (default 2; facets that call rate-limited
    public APIs run on one).
  * **limit** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Run at most this many tasks (0: all).
  * **dry_run** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Return the plan and its estimate only.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.emit(bundle, `*`, targets='')

Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.

Also links the skill where Claude Code looks when it is opened in the bundle
(`.claude/skills/`), or says in `notes` why not.
On a copy made without the `sources/` folder, they no longer speak of its files.

`targets`: comma-separated adapter names; default, those chosen at build time.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.gather(bundle, sources, `*`, how='copy')

Bring the files the bundle was read from into its `sources/` folder.

Finds them by name and hash, so a file that changed since the build is refused. Run
again after a stop, it goes on where it was.

* **Parameters:**
  * **bundle** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The bundle folder.
  * **sources** – Where the files are: a folder, a file, or a list of them. For an expert
    of a plan, the folder under which the books were split.
  * **how** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `copy` (default); `link`, to the files where they are; or `move`: the
    files of the expert’s home chapters come into the bundle, which then holds the
    only copy, and a link stays in their place, so the other experts still find
    them; the files of chapters it shares are linked.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.install_skills(`*`, target='~/.claude')

Link the `expertsmith` skill and the `expertsmith-worker` subagent into Claude Code.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.label_chapters(shelf, `*`, second=False, executor=None, model='', dry_run=False)

Have an agent induce the label set and label every chapter (`labels.jsonl`).

* **Parameters:**
  * **second** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Write an independent second run (`labels-2.jsonl`), which
    `partition` compares with the first to measure stability; use
    another model for it.
  * **executor** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)]) – As for `deepen`; default headless Claude Code.
  * **model** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Model tier for the agent (default sonnet).
  * **dry_run** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Return the agent’s brief only.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.lint(bundle)

Check every agent-written layer against the text: anchors, quotes, positions, links.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.merge(bundle, `*`, by='')

Fold the part files agents wrote into the bundle’s layers and record them.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.name_experts(shelf, `*`, executor=None, model='', dry_run=False)

Have an agent name and scope each proposed expert (in `experts.json`) and record
merge, split and move proposals; accepting stays the person’s decision.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.partition(shelf, `*`, k=0, min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0, group_by='chapters')

Propose a set of experts from a shelf of chapter notes; writes `plan.json`.

A shelf is a folder with `chapters.jsonl` (one row per chapter of several
books) and, once labelled, `labels.jsonl`. Labels are grouped into experts
(not one per book); the per-book and per-author cuts are scored as
baselines. Decisions in `experts.json` are kept, and the chapters of an
accepted expert stay with it. See
[`expertsmith.partitioning`](_autosummary/expertsmith.partitioning.html.md#module-expertsmith.partitioning); the knobs are [`expertsmith.partitioning.Params`](_autosummary/expertsmith.partitioning.html.md#expertsmith.partitioning.Params).

* **Parameters:**
  * **k** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The number of experts (0: the largest feasible number; once homes are decided,
    at most those experts plus the groups they have no part of).
  * **min_chapters** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Chapters an expert needs to be feasible.
  * **max_experts** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Largest number of experts tried.
  * **max_memberships** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Experts one chapter may belong to.
  * **min_label_support** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Labels on fewer chapters are left out of grouping.
  * **group_by** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – What makes two labels alike: `chapters` (the share of chapters they
    have in common) or `words` (how alike the titles and synopses of their
    chapters are), for a shelf whose labels seldom meet on a chapter.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.partition_prompt(shelf, step, `*`, out='', where='')

The brief for one agent step over a shelf: what to read, what to write, the rules.

`where` is the folder the agent works in (default: the shelf).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.tools.plan(bundle, `*`, depth='', facets='')

The tasks that take the bundle to its target depth (or to `depth`/`facets`), with a cost estimate.

Giving `depth` or `facets` changes the bundle’s target: that is “go deeper”.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.resolve(obj)

A callable from itself or from a `"module:attribute"` string (how the CLI names a seam).

### expertsmith.tools.rights(bundle, source, value)

Declare a source’s rights (`public-domain`, `cc-by`, `own-work`, … or a description).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.roster(shelf, `*`, out='', title='', bundles='')

Write the skill that says which of the accepted experts to ask.

It lists each expert’s name, scope, “not for” line and example questions, from
`experts.json`, and how to choose: one expert, or up to three when a question spans
them.

* **Parameters:**
  * **out** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The folder the skill’s own folder goes in (default: `skills/` in the shelf).
  * **title** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – What the experts are about (default: the shelf folder’s name).
  * **bundles** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The folder that holds the experts’ bundles, to name the skill of each.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.route(shelf, `*`, seed=0, by_hand=False, executor=None, model='')

Test the experts’ descriptions: an agent that sees only them says who answers each question.

Returns `routing-report`. The experts need a name and a scope, not to be accepted: a
confused pair is a reason to change them first.

* **Parameters:**
  * **seed** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Of the order the questions are given in.
  * **by_hand** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Run no agent: lay out the folder one works in, and return its brief. Then
    `expertsmith routing-report SHELF --routes FOLDER/routes.jsonl`.
  * **model** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Model tier for the agent (default sonnet).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.routing_report(shelf, `*`, routes='')

How well the experts’ descriptions route: hit rates, coverage, and who is taken for whom.

* **Parameters:**
  **routes** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The `routes.jsonl` written in the folder of `expertsmith route --by-hand`,
  to bring into the shelf first.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.serve(bundle)

Serve a built agent’s corpus as an MCP server over stdio (needs `expertsmith[mcp]`).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.split_chapters(pdf, `*`, out='', by='chapters', level=0, max_mb=95.0, outline_from='', chapters='', source='', first_page=0)

Split a book’s PDF into one PDF per chapter, each under a size cap.

Writes `<NN>-<slug>.pdf` per chapter (a chapter over the cap becomes
`-partK` files) and `parts.json`, the map from chapters and pages to
files. `by="size"` only cuts the whole book into parts under the cap.
See [`expertsmith.split`](_autosummary/expertsmith.split.html.md#module-expertsmith.split).

* **Parameters:**
  * **out** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Output folder (default: `<pdf stem>-chapters` beside the PDF).
  * **by** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `chapters` (at the bookmarks) or `size`.
  * **level** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Outline depth of a chapter (0: the shallowest level with two
    or more bookmarks, skipping one that wraps the whole book).
  * **max_mb** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – Largest file, in MB (default 95, under GitHub’s 100 MB limit).
  * **outline_from** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A PDF with the same pages whose bookmarks to use, for an
    OCR copy that lost them.
  * **chapters** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A chapter table (`chapters.jsonl`) whose rows give
    `pages` (the book’s page labels, as anchors cite them): cut there
    instead of at bookmarks (for a PDF with none).
  * **source** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The rows of `chapters` to use (their `source` id).
  * **first_page** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The physical page where the pages of `chapters` start, for a
    PDF whose page numbers restart (several works in one file).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.status(bundle)

What the bundle holds: sources, parts, depth target, coverage, and the work left.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.supplement(bundle, path, `*`, when='', rights='', remove=False)

Point the agent at material beside its corpus: a report, a dataset, a folder of papers.

The bundle’s `AGENTS.md` lists it with `when`, one line on when to read it,
and tells the agent to cite it apart from the authors. It is not read into the
corpus: search does not cover it, and a skill installed elsewhere does not see it.

* **Parameters:**
  * **bundle** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The bundle folder.
  * **path** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A file or folder, best inside the bundle. It is recorded relative to the
    bundle; with one outside, `check-release` holds the bundle.
  * **when** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – When to read it (“for results later than 2020”).
  * **rights** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Its rights, as for a source (default `unknown`). It is published with
    the bundle, so `check-release` holds it until they are declared open.
    For a path already listed, `when` and `rights` change only if given.
  * **remove** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Drop it from the list (the file stays).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.task_prompt(b, task)

The brief for `task`: who, where, what to read, what to write, and the rules.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.tools.write_questions(shelf, `*`, executor=None, model='', dry_run=False)

Have an agent write test questions from each chapter (`routing/questions.jsonl`),
for `route`. Use another model than the one that named the experts, if you can.
Questions that are there already are kept: move their file away for new ones.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# ai-agents.html.md

# For AI agents

`expertsmith` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `expertsmith`

Build an expert agent from a corpus with the `expertsmith` command: a book (PDF, EPUB, Markdown), an author’s articles or a folder of papers becomes a skill that answers from the text with anchored citations, the author’s positions with their hedges and conflicts, tested scripts for its formulas, its literature and the packages that implement its methods. Use on “make an expert agent from this book”, “bring the author to the table”, “turn these papers into a skill”, “build a persona agent of X from their writing”, “go deeper on the  agent”, “add this article to the agent”, and to answer from a bundle already built.

```bash
gh skill install thorwhalen/expertsmith expertsmith --agent claude-code
```

Source: [`expertsmith/data/skills/expertsmith`](https://github.com/thorwhalen/expertsmith/tree/HEAD/expertsmith/data/skills/expertsmith) (bundled with the pip package).

The bundled skills are also on disk after `pip install expertsmith`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Subagents

Subagents are Markdown files with a frontmatter (`name`, `description`, `tools`) and a system prompt as the body. Copy one into your project’s `.claude/agents/` (or your agent host’s equivalent) to delegate the task it describes.

### `expertsmith-worker`

Does one task of an expertsmith build (gists, claims, positions, glossary, formula scripts, literature, packages, persona or exam for one range of parts of a corpus), following the facet instructions named in its brief, and writes only the files that task names. Spawned by the `expertsmith` skill, one per task, several at once; give it the prompt `expertsmith brief <bundle> <task-id>` prints.

Source: [`expertsmith/data/agents/expertsmith-worker.md`](https://github.com/thorwhalen/expertsmith/tree/HEAD/expertsmith/data/agents/expertsmith-worker.md); tools: `Bash, Read, Write, Edit, Glob, Grep`.

## Instruction files

Files agents read before working in this repository.

- [`.claude/CLAUDE.md`](https://github.com/thorwhalen/expertsmith/tree/HEAD/.claude/CLAUDE.md): read by Claude Code

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/expertsmith/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`expertsmith.md`](https://thorwhalen.github.io/expertsmith/expertsmith.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/expertsmith/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-26 12:34 UTC** from commit 52f564c on branch main, for **expertsmith 0.0.1** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.1) is behind the latest release on PyPI (0.0.2): `pip install expertsmith` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 52f564c5371018a8ee9a0c149ea93a4fbc38f4a5 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/conjure    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/conjure                                                            |
| Run          | 51948206085                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 52f564c5371018a8ee9a0c149ea93a4fbc38f4a5 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme sphinxawesome_theme) |
| accent        | #55499c                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.0.2, newer than the documented version (0.0.1).

## Reproduce

```bash
git clone https://github.com/thorwhalen/conjure && cd conjure
git checkout 52f564c5371018a8ee9a0c149ea93a4fbc38f4a5
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


