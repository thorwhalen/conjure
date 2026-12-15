# conjure.tools

The verbs of `conjure`: the single list every surface is built from.

Each verb is a plain function taking JSON-able arguments and returning a JSON-able
dict; nothing here prints or exits. The command line (`cw` over
`_dispatch_funcs`), the shipped `conjure` skill, and the MCP server all use
these names and nothing else.

The one-command test of the whole path:

```default
conjure build book.pdf --out ./book-expert && conjure search ./book-expert "a question"
```

Building is two halves. `build` is deterministic: it reads the sources, stores
their parts, extracts formulas, numbered blocks and references, writes lead gists,
indexes everything and emits a working skill. `deepen` (or an agent following
the `conjure` skill, task by task from `plan`) does the judgement work the
depth asks for, then `merge`, `lint` and `emit` fold it in.

### Module Attributes

| [`QUERY_VERBS`](#conjure.tools.QUERY_VERBS)   | The query verbs over a bundle, made from [`conjure.runtime.VERBS`](conjure.runtime.html.md#conjure.runtime.VERBS) (the one list).   |
|----------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`add`](#conjure.tools.add)(bundle, source, \*[, title, author, ...])      | Add a source (a book, an article, a folder of them) to an existing bundle, then emit.                                     |
|-----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------|
| [`brief`](#conjure.tools.brief)(bundle, task_id)                             | The prompt for one task of the plan: what an agent (or `deepen`'s executor) is told.                                      |
| [`build`](#conjure.tools.build)(sources, \*[, out, title, author, ...])      | Build an expert agent from a book, an author's articles, or a folder of papers.                                           |
| [`check_release`](#conjure.tools.check_release)(bundle, \*[, allow_text, ...])       | Whether the bundle may be published (see [`conjure.rights`](conjure.rights.html.md#conjure.rights)). |
| [`consent`](#conjure.tools.consent)(bundle, value)                             | Record the author's consent to a first-person agent: `given` or `deceased`.                                               |
| [`deepen`](#conjure.tools.deepen)(bundle, \*[, depth, facets, executor, ...]) | Do the planned judgement work, then merge, lint and emit: "go deeper".                                                    |
| [`emit`](#conjure.tools.emit)(bundle, \*[, targets])                        | Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.                                              |
| [`install_skills`](#conjure.tools.install_skills)(\*[, target])                       | Link the `conjure` skill and the `conjure-worker` subagent into Claude Code.                                              |
| [`lint`](#conjure.tools.lint)(bundle)                                       | Check every agent-written layer against the text: anchors, quotes, positions, links.                                      |
| [`merge`](#conjure.tools.merge)(bundle, \*[, by])                            | Fold the part files agents wrote into the bundle's layers and record them.                                                |
| [`plan`](#conjure.tools.plan)(bundle, \*[, depth, facets])                  | The tasks that take the bundle to its target depth (or to `depth`/`facets`), with a cost estimate.                        |
| [`resolve`](#conjure.tools.resolve)(obj)                                       | A callable from itself or from a `"module:attribute"` string (how the CLI names a seam).                                  |
| [`rights`](#conjure.tools.rights)(bundle, source, value)                      | Declare a source's rights (`public-domain`, `cc-by`, `own-work`, .                                                        |
| [`serve`](#conjure.tools.serve)(bundle)                                      | Serve a built agent's corpus as an MCP server over stdio (needs `conjure[mcp]`).                                          |
| [`status`](#conjure.tools.status)(bundle)                                     | What the bundle holds: sources, parts, depth target, coverage, and the work left.                                         |
| [`task_prompt`](#conjure.tools.task_prompt)(b, task)                               | The brief for `task`: who, where, what to read, what to write, and the rules.                                             |

### conjure.tools.QUERY_VERBS *= [<function search>, <function open_part>, <function outline>, <function positions>, <function verify_quote>, <function info>]*

The query verbs over a bundle, made from [`conjure.runtime.VERBS`](conjure.runtime.html.md#conjure.runtime.VERBS) (the one list).

### conjure.tools.add(bundle, source, `*`, title='', author='', year='', edition='', identifier='', rights='unknown', source_id='', reader=None)

Add a source (a book, an article, a folder of them) to an existing bundle, then emit.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.brief(bundle, task_id)

The prompt for one task of the plan: what an agent (or `deepen`’s executor) is told.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.build(sources, `*`, out='', title='', author='', year='', edition='', identifier='', rights='unknown', depth='medium-deep', facets='', voice='reported', no_text=False, reader=None, targets='agents,claude')

Build an expert agent from a book, an author’s articles, or a folder of papers.

Reads and extracts every source (deterministic, no model calls), emits a
working skill, and returns the plan of the judgement work the depth asks for.

* **Parameters:**
  * **sources** – A file, a folder (one source per file) or a list of them.
  * **out** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The bundle folder. Default: `~/.local/share/conjure/bundles/<slug>`.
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
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.check_release(bundle, `*`, allow_text=False, allow_first_person=False)

Whether the bundle may be published (see [`conjure.rights`](conjure.rights.html.md#conjure.rights)).

Holds source text whose rights are not declared open, and a first-person
voice without recorded consent. Raises (the command line exits non-zero) when
it holds.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.consent(bundle, value)

Record the author’s consent to a first-person agent: `given` or `deceased`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.deepen(bundle, `*`, depth='', facets='', executor=None, workers=2, limit=0, dry_run=False)

Do the planned judgement work, then merge, lint and emit: “go deeper”.

Tasks run in facet order (a facet may read what an earlier one wrote); each
facet’s tasks go to the executor as one batch.

* **Parameters:**
  * **depth** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A new target depth (default: the bundle’s).
  * **facets** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Facets to add or remove (`+formulas`).
  * **executor** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)]) – `(briefs, *, bundle, workers) -> [result]`, or
    `"module:function"` (see [`conjure.executors`](conjure.executors.html.md#module-conjure.executors)); default
    [`conjure.executors.claude_code()`](conjure.executors.html.md#conjure.executors.claude_code) (headless Claude Code).
  * **workers** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Parallel tasks (default 2; facets that call rate-limited
    public APIs run on one).
  * **limit** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Run at most this many tasks (0: all).
  * **dry_run** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Return the plan and its estimate only.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.emit(bundle, `*`, targets='')

Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.

`targets`: comma-separated adapter names; default, those chosen at build time.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.install_skills(`*`, target='~/.claude')

Link the `conjure` skill and the `conjure-worker` subagent into Claude Code.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.lint(bundle)

Check every agent-written layer against the text: anchors, quotes, positions, links.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.merge(bundle, `*`, by='')

Fold the part files agents wrote into the bundle’s layers and record them.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.plan(bundle, `*`, depth='', facets='')

The tasks that take the bundle to its target depth (or to `depth`/`facets`), with a cost estimate.

Giving `depth` or `facets` changes the bundle’s target: that is “go deeper”.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.resolve(obj)

A callable from itself or from a `"module:attribute"` string (how the CLI names a seam).

### conjure.tools.rights(bundle, source, value)

Declare a source’s rights (`public-domain`, `cc-by`, `own-work`, … or a description).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.serve(bundle)

Serve a built agent’s corpus as an MCP server over stdio (needs `conjure[mcp]`).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.status(bundle)

What the bundle holds: sources, parts, depth target, coverage, and the work left.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### conjure.tools.task_prompt(b, task)

The brief for `task`: who, where, what to read, what to write, and the rules.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
