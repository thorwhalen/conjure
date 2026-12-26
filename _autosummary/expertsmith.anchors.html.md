# expertsmith.anchors

The line formats of anchored notes, and the pure checks that keep them honest.

This module is the single source of truth for the note formats shared by
`expertsmith` bundles and the layered knowledge bases that use the same layout. It
uses the standard library only (its few primitives shared with the bundle’s
search script, such as rendering an anchor and normalising a quote, are defined
once in [`expertsmith.runtime`](expertsmith.runtime.html.md#module-expertsmith.runtime)) and knows nothing about where the files live, so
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

| [`anchor`](#expertsmith.anchors.anchor)(seq, \*[, pages, source])               | Render an anchor.                                                               |
|-------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`anchors_in`](#expertsmith.anchors.anchors_in)(text)                               | Every anchor in `text` as `(source or None, section number)`.                   |
| [`check_anchors`](#expertsmith.anchors.check_anchors)(where, anchors, \*, home, known) | Problems with `anchors` given `known = {source: set of section numbers}`.       |
| [`check_quotes`](#expertsmith.anchors.check_quotes)(where, text, \*[, limit])         | A problem line per quotation over `limit` words.                                |
| [`locator`](#expertsmith.anchors.locator)(part)                                  | What follows the section number in an anchor: `p.12-14`, `l.3-9` or nothing.    |
| [`long_quotations`](#expertsmith.anchors.long_quotations)(text, \*[, limit])             | The quotations in `text` longer than `limit` words.                             |
| [`number_takeaways`](#expertsmith.anchors.number_takeaways)(lines, \*[, start])           | Give unnumbered takeaway lines (<br/><br/>```<br/>``<br/>```<br/><br/>- claim . |
| [`parse_gist`](#expertsmith.anchors.parse_gist)(line)                               | Parse one gist line; `None` when the line is not one.                           |
| [`parse_takeaway`](#expertsmith.anchors.parse_takeaway)(line)                           | Parse one numbered takeaway line; `None` when the line is not one.              |
| [`quotations`](#expertsmith.anchors.quotations)(text)                               | The quoted passages in `text`, code and math excluded.                          |
| [`quote_occurs`](#expertsmith.anchors.quote_occurs)(quote, text)                      | Whether `quote` occurs in `text`, ignoring case, quote style and whitespace.    |
| [`render_gists`](#expertsmith.anchors.render_gists)(gists, \*, title)                 | The `gists.md` file for `{seq: text}`.                                          |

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
