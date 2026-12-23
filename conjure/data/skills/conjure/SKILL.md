---
name: conjure
description: >-
  Build an expert agent from a corpus with the `conjure` command: a book (PDF, EPUB, Markdown), an author's articles or a folder of papers becomes a skill that answers from the text with anchored citations, the author's positions with their hedges and conflicts, tested scripts for its formulas, its literature and the packages that implement its methods. Use on "make an expert agent from this book", "bring the author to the table", "turn these papers into a skill", "build a persona agent of X from their writing", "go deeper on the <book> agent", "add this article to the agent", and to answer from a bundle already built.
---

# conjure: corpus in, expert agent out

A **bundle** is one folder: `corpus/` (the text cut into parts, extraction sidecars, the layers agents write) is the source of truth; `skills/<slug>/` (the entry skill, portable to any agent that reads Agent Skills), `AGENTS.md`, `NOTICE.md` and `dist/claude/` (a Claude Code plugin) are generated from it.

## Build

```bash
conjure build book.pdf --out ~/agents/book-expert --author "A. Author" --year 2009 --rights unknown
conjure build ./papers/ --out ~/agents/topic-expert --title "Topic X" --depth medium
```

`build` is deterministic and quick: parts, formulas, numbered blocks, references, lead gists, a search index, a working skill. It prints the **plan** of judgement work the depth asks for (`extract`, `light`, `medium`, `medium-deep` default, `deep`; add facets with `--facets +formulas,+literature,+packages`).

Voice: `--voice reported` (default; the agent attributes every view to the author) or `--voice first` (first person, always with a simulation banner). Text: carried by default; `--no-text` keeps only paraphrase and short quotes.

## Go deeper

Either let conjure run the plan with headless Claude Code (two workers, your subscription):

```bash
conjure deepen ~/agents/book-expert                    # the bundle's target
conjure deepen ~/agents/book-expert --depth deep --facets +formulas --dry-run   # see the plan and its estimate first
```

or run it yourself, task by task, with subagents:

1. `conjure plan <bundle>` lists tasks (`id`, `facet`, range, `model`, `effort`).
2. For each task, `conjure brief <bundle> <task-id>` prints its prompt; give it to a `conjure-worker` subagent (model from the task). Run a facet's tasks in parallel; finish one facet before the next (positions before persona, everything before exam).
3. `conjure merge <bundle>`, then `conjure lint <bundle>`. Fix what the lint names (usually a quote that does not occur in its part, or a missing hedge), then `conjure emit <bundle>`.

## Several books: decide the experts first

When the user has several books on overlapping subjects, do not build one expert per book by default. Put one row per chapter in `<shelf>/chapters.jsonl` (`source`, `chapter`, `title`, `synopsis`, and `author`, `book`, `year`, `edition`, `identifier`, `rights`, `kind`, draft `themes` when known), then:

```bash
conjure label-chapters <shelf>     # agent: labels.jsonl (add --second, on another model, for a stability check)
conjure partition <shelf>          # code: plan.json, with the per-book and per-author baselines
conjure name-experts <shelf>       # agent: experts.json with names, scopes, merge and split proposals
conjure check-partition <shelf>    # after the user edits experts.json and accepts each expert
conjure write-questions <shelf>    # agent: routing/questions.jsonl, two or three per chapter
conjure route <shelf>              # agent: who answers each question, from the experts' lines alone; prints the scores
conjure build <books> --plan <shelf> --expert <id> --out <bundle>   # one bundle per accepted expert
conjure roster <shelf> --bundles <folder of bundles>   # the skill that says which expert to ask
```

If the experts in `plan.json` join subjects that have nothing to do with each other, look at how many labels share a chapter: labels that share none are joined by size. Try `conjure partition <shelf> --group-by words`, which compares the titles and synopses, and keep the cut whose experts read better; it only helps when the synopses say what is in the chapter.

Read `route`'s result before the user accepts: a pair high in `confused` needs scopes and "not for" lines written further apart (edit `experts.json`, then `conjure route` again), or a merge; `top_1` near `by_chance` means that the lines do not tell the experts apart. No threshold is proven: compare one set of descriptions, or one cut, with another. To route with a subagent of yours instead: `conjure route <shelf> --by-hand` lays out a folder and returns the brief to give a fresh one (whoever has read the plan is not a fair router), then `conjure routing-report <shelf> --routes <folder>/routes.jsonl`.

Show the user the plan (experts, their chapters, the baselines, the review proposals). Accepting an expert is the user's decision; never set `"status": "accepted"` in `experts.json` yourself. `build --plan` finds the chapter files through the `parts.json` that `split-chapters --chapters <shelf>/chapters.jsonl --source <book id>` writes. When its result has `notes`, look at what they ask you to check before you go on.

To have the files themselves in a bundle: `conjure gather <bundle> <books folder>` copies them into its `sources/`. `--how move` leaves the bundle with the only copy: use it only when the user asks for it, and never delete a bundle that has files moved into it.

Reports, datasets or newer papers that belong beside an expert: `conjure supplement <bundle> <path> --when "<when to read it>"` lists them in its `AGENTS.md`, outside the corpus.

To store sources as one PDF per chapter under a size cap: `conjure split-chapters <pdf> --out <dir>` (add `--outline-from <original.pdf>` for an OCR copy, or `--chapters <chapters.jsonl> --source <id>` for a PDF without bookmarks). If it stops because a page is in several places (a PDF of several works), open the PDF at the pages it names and pass `--first-page` with the one where this book starts. A PDF without page labels (most scans) needs physical pages in the table. Check `uncovered_pages` and `notes` in the result, and open the first page of a chapter or two.

## Use a built agent

```bash
conjure search <bundle> "question"          # passages, claims, positions, each anchored
conjure open-part <bundle> <source>:<n>     # one part's text
conjure positions <bundle> "topic"          # the author's positions, both sides of each conflict
conjure verify-quote <bundle> "exact words" # before quoting
```

Claude Code opened in the bundle finds the skill by itself, through the link `.claude/skills/<slug>`. Elsewhere, install the generated plugin from `<bundle>/dist/claude/`, or copy `<bundle>/skills/<slug>/` into a skills folder; in any agent, point it at `<bundle>/AGENTS.md`. `conjure serve <bundle>` serves the corpus over MCP (`pip install 'conjure[mcp]'`).

## Before publishing a bundle

`conjure check-release <bundle>` refuses a bundle that carries source text whose rights are not declared open. Declare them (`conjure rights <bundle> <source> public-domain`), rebuild with `--no-text`, or pass `--allow-text` to take responsibility. Publishing is the user's decision; never publish a bundle yourself.
