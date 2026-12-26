# expertsmith.assemble

From one expert of a partition plan to the sources of its bundle.

A plan ([`expertsmith.partitioning`](expertsmith.partitioning.html.md#module-expertsmith.partitioning)) names chapters; a bundle is built from files.
[`expert_sources()`](#expertsmith.assemble.expert_sources) joins the two: for one accepted expert, the file of each of
its chapters, home chapters first, with the chapter’s own author, year and rights,
so an expert across books still attributes every view to who holds it.

The files are the ones [`expertsmith.split.split_pdf()`](expertsmith.split.html.md#expertsmith.split.split_pdf) wrote: a `parts.json`
beside them says which chapter each holds. A chapter cut into several files
under the size cap gives one source per file, in order.

### Module Attributes

| [`BOOK_FIELDS`](#expertsmith.assemble.BOOK_FIELDS)   | What a chapter row may say of its book, passed on to the source built from it.   |
|----------------------------------------------------------------|----------------------------------------------------------------------------------|

### Functions

| [`chapter_files`](#expertsmith.assemble.chapter_files)(folders, rows, \*[, notes])         | `{chapter id: [its files, in order]}` from every `parts.json` under `folders`.                    |
|----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------|
| [`expert_sources`](#expertsmith.assemble.expert_sources)(shelf, expert, folders, \*[, ...]) | `(expert, sources)`: the plan's entry with its `notes`, and one record per file to build it from. |
| [`ready_expert`](#expertsmith.assemble.ready_expert)(shelf, expert)                       | The accepted `expert` of a shelf's plan, as decided; an `ExpertsmithError` says what is missing.  |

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
(`home` or `ref`) and the [`BOOK_FIELDS`](#expertsmith.assemble.BOOK_FIELDS) of its row. `given` holds
values for the fields rows lack: of one book only, since one author, year or
licence is not true of two.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.assemble.ready_expert(shelf, expert)

The accepted `expert` of a shelf’s plan, as decided; an `ExpertsmithError` says what is missing.

Only what concerns this expert holds it back: the others may still be in review.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
