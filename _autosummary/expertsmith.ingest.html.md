# expertsmith.ingest

Read a source into parts: the `reader` seam and its default, built on `dn`.

A **reader** is any callable `path -> list of dn.Section`: the source’s text as
Markdown, cut into addressable parts in reading order, each with a `seq`, a
title, its heading path and a locator (pages for a PDF, lines for Markdown). The
default, [`dflt_reader()`](#expertsmith.ingest.dflt_reader), uses `dn`:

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

| [`dflt_reader`](#expertsmith.ingest.dflt_reader)(path, \*[, max_level])   | The parts of the source at `path`, as `dn.Section` records.                  |
|---------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`expand_sources`](#expertsmith.ingest.expand_sources)(sources)              | The files a list of paths names: a folder stands for its readable files.     |
| [`locator`](#expertsmith.ingest.locator)(part)                        | What follows the section number in an anchor: `p.12-14`, `l.3-9` or nothing. |
| [`part_record`](#expertsmith.ingest.part_record)(section)                 | The manifest's record of one part (everything but its text).                 |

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
