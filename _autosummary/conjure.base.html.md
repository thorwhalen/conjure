# conjure.base

The bundle on disk: its layout, its manifest, and the small helpers every stage shares.

A **bundle** is the agent `conjure` builds: one plain folder. Its machine layer,
`corpus/`, is the single source of truth; everything an agent reads (the skill,
`AGENTS.md`, the search index, the Claude plugin) is generated from it by
[`conjure.emit`](conjure.emit.html.md#conjure.emit) and may be deleted and rebuilt.

```default
<bundle>/
  conjure.json                 the manifest: sources, parts, targets, artifacts
  AGENTS.md  NOTICE.md         generated: portable entry point, rights notice
  corpus/<source>/
    map.md  map.json           the parts, with pages or lines
    text/<key>.md              the part's text (when the bundle carries text)
    extract/                   formulas, labelled blocks, references (level 0)
    gists.md  takeaways.md  notes/  positions.jsonl  glossary.md
    parts/                     agents' part files, folded in by ``conjure merge``
  author.md                    the author's reasoning moves and blind spots (agents)
  literature.jsonl  packages.jsonl  exam/items.jsonl   (agents)
  scripts/  tests/             formula implementations (agents)
  sources/<book>/              the files it was read from (``conjure gather``)
  skills/<slug>/               generated: the entry skill
  .claude/skills/<slug>        generated: a relative link to it, where Claude Code looks
  dist/claude/                 generated: the Claude Code plugin
```

### Module Attributes

| [`SCRIPTS_FILE`](#conjure.base.SCRIPTS_FILE)      | Records of the tested scripts agents wrote for the source's formulas.               |
|--------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| [`FORMULAS_FILE`](#conjure.base.FORMULAS_FILE)     | Formulas extracted from the text (`extract/`), not to be confused with the scripts. |
| [`ORIGINALS_DIR`](#conjure.base.ORIGINALS_DIR)     | The files the corpus was read from, when they were gathered.                        |
| [`CLAUDE_SKILLS_DIR`](#conjure.base.CLAUDE_SKILLS_DIR) | Where Claude Code looks for the skills of the folder it is opened in.               |

### Functions

| [`approx_tokens`](#conjure.base.approx_tokens)(text)             | A rough token count (four characters a token), for plans and estimates.   |
|----------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`known_sections`](#conjure.base.known_sections)(manifest)        | `{source id: set of part numbers}`, for anchor checks.                    |
| [`log_event`](#conjure.base.log_event)(manifest, what)       | Append a timestamped line to the manifest's log.                          |
| [`now`](#conjure.base.now)()                           | The current UTC time, ISO format, to the second.                          |
| [`parts_of`](#conjure.base.parts_of)(manifest[, source])    | `(source id, part record)` pairs in reading order, for one source or all. |
| [`read_jsonl`](#conjure.base.read_jsonl)(path)                | The records of a JSON-lines file; an absent file has none.                |
| [`sha256_file`](#conjure.base.sha256_file)(path)               | The SHA-256 of a file's bytes, read in chunks.                            |
| [`sha256_text`](#conjure.base.sha256_text)(text)               | The SHA-256 of `text` (UTF-8), as hex.                                    |
| [`slugify`](#conjure.base.slugify)(text, \*[, max_length]) | A lowercase, hyphenated, ASCII form of `text`, usable as a skill name.    |
| [`write_jsonl`](#conjure.base.write_jsonl)(path, records)      | Write `records` as JSON lines.                                            |
| [`write_text`](#conjure.base.write_text)(path, text)          | Write `text` to `path`, creating folders; returns the path.               |

### Classes

| [`Bundle`](#conjure.base.Bundle)(root)   | Paths into one bundle folder.   |
|-----------------------------------------------------------------|---------------------------------|

### Exceptions

| [`ConjureError`](#conjure.base.ConjureError)   | A problem the user can fix; the message says how.   |
|-----------------------------------------------------------------|-----------------------------------------------------|

### *class* conjure.base.Bundle(root)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Paths into one bundle folder. Holds no state beyond its root.

#### load()

The manifest, or a [`ConjureError`](#conjure.base.ConjureError) saying how to make one.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

#### save(manifest)

Write the manifest atomically, keys in a stable order.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### conjure.base.CLAUDE_SKILLS_DIR *= '.claude/skills'*

Where Claude Code looks for the skills of the folder it is opened in.

### *exception* conjure.base.ConjureError

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

A problem the user can fix; the message says how.

### conjure.base.FORMULAS_FILE *= 'formulas.jsonl'*

Formulas extracted from the text (`extract/`), not to be confused with the scripts.

### conjure.base.ORIGINALS_DIR *= 'sources'*

The files the corpus was read from, when they were gathered.

### conjure.base.SCRIPTS_FILE *= 'scripts.jsonl'*

Records of the tested scripts agents wrote for the source’s formulas.

### conjure.base.approx_tokens(text)

A rough token count (four characters a token), for plans and estimates.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### conjure.base.known_sections(manifest)

`{source id: set of part numbers}`, for anchor checks.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.base.log_event(manifest, what)

Append a timestamped line to the manifest’s log.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### conjure.base.now()

The current UTC time, ISO format, to the second.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### conjure.base.parts_of(manifest, source=None)

`(source id, part record)` pairs in reading order, for one source or all.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### conjure.base.read_jsonl(path)

The records of a JSON-lines file; an absent file has none.

Blank lines are skipped; a line that is not JSON raises a
[`ConjureError`](#conjure.base.ConjureError) naming the file and line.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### conjure.base.sha256_file(path)

The SHA-256 of a file’s bytes, read in chunks.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### conjure.base.sha256_text(text)

The SHA-256 of `text` (UTF-8), as hex.

```pycon
>>> sha256_text('abc')[:12]
'ba7816bf8f01'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### conjure.base.slugify(text, `*`, max_length=40)

A lowercase, hyphenated, ASCII form of `text`, usable as a skill name.

```pycon
>>> slugify("Thinking, Fast and Slow (2nd ed.)")
'thinking-fast-and-slow-2nd-ed'
>>> slugify("Élan vital")
'elan-vital'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### conjure.base.write_jsonl(path, records)

Write `records` as JSON lines.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### conjure.base.write_text(path, text)

Write `text` to `path`, creating folders; returns the path.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)
