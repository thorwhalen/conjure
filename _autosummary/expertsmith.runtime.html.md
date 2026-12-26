# expertsmith.runtime

The built agent’s corpus tools: search, open, outline, positions, quote check.

**Standard library only, on purpose.** This one file is copied verbatim into every
built skill as `scripts/corpus.py`, where it runs in any agent that can run
Python (including sandboxes with no network and no packages). The `expertsmith` CLI
and its MCP server call the same functions, so the three surfaces cannot drift.

Everything reads one SQLite file (`assets/index.sqlite` in the skill) that
[`build_index()`](#expertsmith.runtime.build_index) writes: a `records` table (parts, gists, takeaways,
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

| [`VERBS`](#expertsmith.runtime.VERBS)   | this script's commands, the MCP tools (`corpus_<name>`) and the `expertsmith` verbs over a bundle are all made from it.   |
|----------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`build_index`](#expertsmith.runtime.build_index)(db, records, meta)               | Write the index file from `records` (dicts) and `meta`; returns its path.               |
|-----------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`info`](#expertsmith.runtime.info)(db)                                     | What this corpus is: sources, editions, rights, build, coverage, framing.               |
| [`normalise_for_match`](#expertsmith.runtime.normalise_for_match)(text)                    | Lowercase, straight quotes, no soft hyphens, collapsed whitespace: for finding a quote. |
| [`open_part`](#expertsmith.runtime.open_part)(db, part, \*[, start, max_chars])  | The text of one part, `<source>:<number>`, in pages of `max_chars` characters.          |
| [`outline`](#expertsmith.runtime.outline)(db, \*[, source])                    | The parts, in order, each with its anchor and gist.                                     |
| [`positions`](#expertsmith.runtime.positions)(db[, topic, limit])                | The author's recorded positions, each with its anchors, hedge and conflicts.            |
| [`render_anchor`](#expertsmith.runtime.render_anchor)(seq, \*[, locator, source])    | `[source §NNNN p.x-y]`: the one rendering of an anchor (`expertsmith.anchors` uses it). |
| [`search`](#expertsmith.runtime.search)(db, query, \*[, kind, source, limit]) | Find what the corpus says about `query`: best matches first, each with its anchor.      |
| [`split_part`](#expertsmith.runtime.split_part)(part)                             | `'book:12'` -> `('book', 12)`; `'12'` -> `('', 12)`.                                    |
| [`verify_quote`](#expertsmith.runtime.verify_quote)(db, quote)                      | Where an exact quote occurs (case, quote style and spacing ignored), if anywhere.       |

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
