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
