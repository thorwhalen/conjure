# expertsmith.split

Split a book’s PDF into one PDF per chapter, each under a size cap.

An expert’s repository stores its sources as one file per chapter, and no file
over the host’s limit (GitHub refuses files over 100 MB), so a whole book never
has to go through large-file storage. [`split_pdf()`](#expertsmith.split.split_pdf) cuts a PDF at its
chapter bookmarks (read by `dn`), writes `<NN>-<slug>.pdf` per chapter, and
splits any chapter still over `max_bytes` into `-partK` files by page range.
`by="size"` splits a whole book into parts under the cap instead.

Where the chapters come from, in order of preference:

- the PDF’s own bookmarks, at `level` (default: the shallowest level with at
  least two bookmarks, so a single bookmark wrapping the whole book is skipped);
- `outline_from`: another PDF with the same pages whose bookmarks to use (an
  OCR copy often loses them);
- `ranges`: page ranges given by the caller, such as the `pages` of the rows
  of a chapter table ([`ranges_from_table()`](#expertsmith.split.ranges_from_table)), for a PDF with no bookmarks.

Every run writes `parts.json` beside the files: for each file its title, page
range, size and SHA-256, the source’s page count and hash, and the pages no file
holds (`uncovered_pages`: gaps between given ranges), so a later step can map
chapters (`chapters.jsonl`) to files and nothing is lost unnoticed.

### Functions

| [`book_outline`](#expertsmith.split.book_outline)(pdf)                                  | The book's bookmarks as `(level, title, page)`; empty when it has none.            |
|-----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------|
| [`capped`](#expertsmith.split.capped)(reader, first, last, \*, max_bytes[, keep]) | `[(first, last, bytes)]` covering the pages, each file at most `max_bytes`.        |
| [`chapter_ranges`](#expertsmith.split.chapter_ranges)(pdf, \*[, level, outline_from])     | `[{"title", "first", "last"}]` (1-based pages) for the bookmarks at `level`.       |
| [`page_labels`](#expertsmith.split.page_labels)(pdf)                                   | The page labels of a PDF, one string per physical page (physical numbers if none). |
| [`ranges_from_table`](#expertsmith.split.ranges_from_table)(rows, \*[, source, labels, ...]) | Page ranges from chapter-table rows (`chapters.jsonl`) that give `pages`.          |
| [`split_pdf`](#expertsmith.split.split_pdf)(pdf, out_dir, \*[, by, level, ...])      | Write one PDF per chapter (`by="chapters"`) or per size part (`by="size"`).        |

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
`labels` ([`page_labels()`](#expertsmith.split.page_labels)) to turn them into physical pages. Without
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
    bookmarks (see [`ranges_from_table()`](#expertsmith.split.ranges_from_table)).
  * **stem** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – File-name stem for `by="size"` (default: the PDF’s stem).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

Returns the manifest written to `parts.json`.
