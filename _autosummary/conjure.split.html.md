# conjure.split

Split a book’s PDF into one PDF per chapter, each under a size cap.

An expert’s repository stores its sources as one file per chapter, and no file
over the host’s limit (GitHub refuses files over 100 MB), so a whole book never
has to go through large-file storage. [`split_pdf()`](#conjure.split.split_pdf) cuts a PDF at its
chapter bookmarks (read by `dn`), writes `<NN>-<slug>.pdf` per chapter, and
splits any chapter still over `max_bytes` into `-partK` files by page range.
`by="size"` splits a whole book into parts under the cap instead.

Where the chapters come from, in order of preference:

- the PDF’s own bookmarks, at `level` (default: the shallowest level with at
  least two bookmarks, so a single bookmark wrapping the whole book is skipped);
- `outline_from`: another PDF with the same pages whose bookmarks to use (an
  OCR copy often loses them);
- `ranges`: page ranges given by the caller, such as the `pages` of the rows
  of a chapter table ([`ranges_from_table()`](#conjure.split.ranges_from_table)), for a PDF with no bookmarks.

Every run writes `parts.json` beside the files: for each file its title, page
range, size and SHA-256, the source’s page count and hash, and the pages no file
holds (`uncovered_pages`: gaps between given ranges), so a later step can map
chapters (`chapters.jsonl`) to files and nothing is lost unnoticed.

### Functions

| [`book_outline`](#conjure.split.book_outline)(pdf)                                  | The book's bookmarks as `(level, title, page)`; empty when it has none.      |
|-----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`capped`](#conjure.split.capped)(reader, first, last, \*, max_bytes[, keep]) | `[(first, last, bytes)]` covering the pages, each file at most `max_bytes`.  |
| [`chapter_ranges`](#conjure.split.chapter_ranges)(pdf, \*[, level, outline_from])     | `[{"title", "first", "last"}]` (1-based pages) for the bookmarks at `level`. |
| [`ranges_from_table`](#conjure.split.ranges_from_table)(rows, \*[, source, n_pages])     | Page ranges from chapter-table rows (`chapters.jsonl`) that give `pages`.    |
| [`split_pdf`](#conjure.split.split_pdf)(pdf, out_dir, \*[, by, level, ...])      | Write one PDF per chapter (`by="chapters"`) or per size part (`by="size"`).  |

### conjure.split.book_outline(pdf)

The book’s bookmarks as `(level, title, page)`; empty when it has none.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### conjure.split.capped(reader, first, last, `*`, max_bytes, keep=())

`[(first, last, bytes)]` covering the pages, each file at most `max_bytes`.

Writes the range whole when it fits, else halves it, recursively. A single
page over the cap raises a `ConjureError`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### conjure.split.chapter_ranges(pdf, `*`, level=0, outline_from=None)

`[{"title", "first", "last"}]` (1-based pages) for the bookmarks at `level`.

`level` 0 means the shallowest level holding at least two bookmarks.

Pages before the first bookmark become a front-matter range. Bookmarks that
start on the same page share it (their titles are joined); a bookmark that
goes backwards is dropped. Raises a `ConjureError` when the outline
has no bookmark at `level`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### conjure.split.ranges_from_table(rows, `*`, source='', n_pages=0)

Page ranges from chapter-table rows (`chapters.jsonl`) that give `pages`.

Keeps the rows of `source` (all rows if empty) whose `pages` read
`"first-last"` (physical, 1-based) or a single page, in order; ranges
beyond `n_pages` (when given) are clipped. Neighbouring ranges may share a
page, where one chapter ends and the next begins on it.

```pycon
>>> ranges_from_table([{"source": "b", "title": "One", "pages": "3-9"}, {"source": "c", "title": "x", "pages": "1-2"}], source="b")
[{'title': 'One', 'first': 3, 'last': 9, 'id': None}]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### conjure.split.split_pdf(pdf, out_dir, `*`, by='chapters', level=0, max_bytes=95000000, outline_from=None, ranges=None, stem=None)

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
    bookmarks (see [`ranges_from_table()`](#conjure.split.ranges_from_table)).
  * **stem** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – File-name stem for `by="size"` (default: the PDF’s stem).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

Returns the manifest written to `parts.json`.
