# expertsmith.tools

The verbs of `expertsmith`: the single list every surface is built from.

Each verb is a plain function taking JSON-able arguments and returning a JSON-able
dict; nothing here prints or exits. The command line (`cw` over
`_dispatch_funcs`), the shipped `expertsmith` skill, and the MCP server all use
these names and nothing else.

The one-command test of the whole path:

```default
expertsmith build book.pdf --out ./book-expert && expertsmith search ./book-expert "a question"
```

Building is two halves. `build` is deterministic: it reads the sources, stores
their parts, extracts formulas, numbered blocks and references, writes lead gists,
indexes everything and emits a working skill. `deepen` (or an agent following
the `expertsmith` skill, task by task from `plan`) does the judgement work the
depth asks for, then `merge`, `lint` and `emit` fold it in.

### Module Attributes

| [`QUERY_VERBS`](#expertsmith.tools.QUERY_VERBS)   | The query verbs over a bundle, made from [`expertsmith.runtime.VERBS`](expertsmith.runtime.html.md#expertsmith.runtime.VERBS) (the one list).   |
|----------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`add`](#expertsmith.tools.add)(bundle, source, \*[, title, author, ...])      | Add a source (a book, an article, a folder of them) to an existing bundle, then emit.                                                                    |
|-----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`brief`](#expertsmith.tools.brief)(bundle, task_id)                             | The prompt for one task of the plan: what an agent (or `deepen`'s executor) is told.                                                                     |
| [`build`](#expertsmith.tools.build)(sources, \*[, out, title, author, ...])      | Build an expert agent from a book, an author's articles, or a folder of papers.                                                                          |
| [`check_partition`](#expertsmith.tools.check_partition)(shelf)                             | Re-validate a plan after a person edited it; `ready` once every expert is accepted.                                                                      |
| [`check_release`](#expertsmith.tools.check_release)(bundle, \*[, allow_text, ...])       | Whether the bundle may be published (see [`expertsmith.rights`](expertsmith.rights.html.md#expertsmith.rights)).                        |
| [`consent`](#expertsmith.tools.consent)(bundle, value)                             | Record the author's consent to a first-person agent: `given` or `deceased`.                                                                              |
| [`deepen`](#expertsmith.tools.deepen)(bundle, \*[, depth, facets, executor, ...]) | Do the planned judgement work, then merge, lint and emit: "go deeper".                                                                                   |
| [`emit`](#expertsmith.tools.emit)(bundle, \*[, targets])                        | Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.                                                                             |
| [`gather`](#expertsmith.tools.gather)(bundle, sources, \*[, how])                 | Bring the files the bundle was read from into its `sources/` folder.                                                                                     |
| [`install_skills`](#expertsmith.tools.install_skills)(\*[, target])                       | Link the `expertsmith` skill and the `expertsmith-worker` subagent into Claude Code.                                                                     |
| [`label_chapters`](#expertsmith.tools.label_chapters)(shelf, \*[, second, executor, ...]) | Have an agent induce the label set and label every chapter (`labels.jsonl`).                                                                             |
| [`lint`](#expertsmith.tools.lint)(bundle)                                       | Check every agent-written layer against the text: anchors, quotes, positions, links.                                                                     |
| [`merge`](#expertsmith.tools.merge)(bundle, \*[, by])                            | Fold the part files agents wrote into the bundle's layers and record them.                                                                               |
| [`name_experts`](#expertsmith.tools.name_experts)(shelf, \*[, executor, model, ...])    | Have an agent name and scope each proposed expert (in `experts.json`) and record merge, split and move proposals; accepting stays the person's decision. |
| [`partition`](#expertsmith.tools.partition)(shelf, \*[, k, min_chapters, ...])       | Propose a set of experts from a shelf of chapter notes; writes `plan.json`.                                                                              |
| [`partition_prompt`](#expertsmith.tools.partition_prompt)(shelf, step, \*[, out, where])    | The brief for one agent step over a shelf: what to read, what to write, the rules.                                                                       |
| [`plan`](#expertsmith.tools.plan)(bundle, \*[, depth, facets])                  | The tasks that take the bundle to its target depth (or to `depth`/`facets`), with a cost estimate.                                                       |
| [`resolve`](#expertsmith.tools.resolve)(obj)                                       | A callable from itself or from a `"module:attribute"` string (how the CLI names a seam).                                                                 |
| [`rights`](#expertsmith.tools.rights)(bundle, source, value)                      | Declare a source's rights (`public-domain`, `cc-by`, `own-work`, .                                                                                       |
| [`roster`](#expertsmith.tools.roster)(shelf, \*[, out, title, bundles])           | Write the skill that says which of the accepted experts to ask.                                                                                          |
| [`route`](#expertsmith.tools.route)(shelf, \*[, seed, by_hand, executor, model]) | Test the experts' descriptions: an agent that sees only them says who answers each question.                                                             |
| [`routing_report`](#expertsmith.tools.routing_report)(shelf, \*[, routes])                | How well the experts' descriptions route: hit rates, coverage, and who is taken for whom.                                                                |
| [`serve`](#expertsmith.tools.serve)(bundle)                                      | Serve a built agent's corpus as an MCP server over stdio (needs `expertsmith[mcp]`).                                                                     |
| [`split_chapters`](#expertsmith.tools.split_chapters)(pdf, \*[, out, by, level, ...])     | Split a book's PDF into one PDF per chapter, each under a size cap.                                                                                      |
| [`status`](#expertsmith.tools.status)(bundle)                                     | What the bundle holds: sources, parts, depth target, coverage, and the work left.                                                                        |
| [`supplement`](#expertsmith.tools.supplement)(bundle, path, \*[, when, rights, ...])  | Point the agent at material beside its corpus: a report, a dataset, a folder of papers.                                                                  |
| [`task_prompt`](#expertsmith.tools.task_prompt)(b, task)                               | The brief for `task`: who, where, what to read, what to write, and the rules.                                                                            |
| [`write_questions`](#expertsmith.tools.write_questions)(shelf, \*[, executor, model, ...]) | Have an agent write test questions from each chapter (`routing/questions.jsonl`), for `route`.                                                           |

### expertsmith.tools.QUERY_VERBS *= [<function search>, <function open_part>, <function outline>, <function positions>, <function verify_quote>, <function info>]*

The query verbs over a bundle, made from [`expertsmith.runtime.VERBS`](expertsmith.runtime.html.md#expertsmith.runtime.VERBS) (the one list).

### expertsmith.tools.add(bundle, source, `*`, title='', author='', year='', edition='', identifier='', rights='unknown', source_id='', reader=None)

Add a source (a book, an article, a folder of them) to an existing bundle, then emit.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.brief(bundle, task_id)

The prompt for one task of the plan: what an agent (or `deepen`’s executor) is told.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.build(sources, `*`, out='', title='', author='', year='', edition='', identifier='', rights='unknown', depth='medium-deep', facets='', voice='reported', no_text=False, reader=None, targets='agents,claude', source_id='', source_title='', scope='', plan='', expert='')

Build an expert agent from a book, an author’s articles, or a folder of papers.

With `plan` and `expert`, build one accepted expert of a partition plan
instead: a source per chapter, home chapters first, from the files that
`split-chapters` wrote. The title and scope are the expert’s, and each
chapter keeps the author, year, edition, identifier and rights of its row in
`chapters.jsonl`. The arguments fill in what the rows of one book lack.

Reads and extracts every source (deterministic, no model calls), emits a
working skill, and returns the plan of the judgement work the depth asks for.

* **Parameters:**
  * **sources** – A file, a folder (one source per file) or a list of them. With
    `plan`: the folder under which the books were split.
  * **out** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The bundle folder. Default: `~/.local/share/expertsmith/bundles/<slug>`.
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
  * **source_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The id of the single source (default: from its title or file
    name); with `source_title`, lets the agent’s title differ from the
    first source’s, as when an expert is built source by source.
  * **source_title** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The source’s title, when it is not the agent’s.
  * **scope** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – One or two sentences on what the agent answers, in the third
    person (“Answers questions on …”): the opening of its skill
    description and of `AGENTS.md`, in place of the list of works.
    Use it for an expert built across works.
  * **plan** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A shelf folder, or its `plan.json`.
  * **expert** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The id of the plan’s expert to build.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.check_partition(shelf)

Re-validate a plan after a person edited it; `ready` once every expert is accepted.

An expert accepted since the last run gets its chapters and labels recorded in
`experts.json`, so a later `partition` cannot move them.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.check_release(bundle, `*`, allow_text=False, allow_first_person=False)

Whether the bundle may be published (see [`expertsmith.rights`](expertsmith.rights.html.md#expertsmith.rights)).

Holds source text whose rights are not declared open, a file in `sources/` that no
source names, a first-person voice
without recorded consent, and a link among the supplements or in `sources/` that
works only on this machine. Raises (the command line exits non-zero) when it holds.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.consent(bundle, value)

Record the author’s consent to a first-person agent: `given` or `deceased`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.deepen(bundle, `*`, depth='', facets='', executor=None, workers=2, limit=0, dry_run=False)

Do the planned judgement work, then merge, lint and emit: “go deeper”.

Tasks run in facet order (a facet may read what an earlier one wrote); each
facet’s tasks go to the executor as one batch.

* **Parameters:**
  * **depth** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A new target depth (default: the bundle’s).
  * **facets** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Facets to add or remove (`+formulas`).
  * **executor** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)]) – `(briefs, *, bundle, workers) -> [result]`, or
    `"module:function"` (see [`expertsmith.executors`](expertsmith.executors.html.md#module-expertsmith.executors)); default
    [`expertsmith.executors.claude_code()`](expertsmith.executors.html.md#expertsmith.executors.claude_code) (headless Claude Code).
  * **workers** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Parallel tasks (default 2; facets that call rate-limited
    public APIs run on one).
  * **limit** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Run at most this many tasks (0: all).
  * **dry_run** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Return the plan and its estimate only.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.emit(bundle, `*`, targets='')

Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.

Also links the skill where Claude Code looks when it is opened in the bundle
(`.claude/skills/`), or says in `notes` why not.
On a copy made without the `sources/` folder, they no longer speak of its files.

`targets`: comma-separated adapter names; default, those chosen at build time.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.gather(bundle, sources, `*`, how='copy')

Bring the files the bundle was read from into its `sources/` folder.

Finds them by name and hash, so a file that changed since the build is refused. Run
again after a stop, it goes on where it was.

* **Parameters:**
  * **bundle** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The bundle folder.
  * **sources** – Where the files are: a folder, a file, or a list of them. For an expert
    of a plan, the folder under which the books were split.
  * **how** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `copy` (default); `link`, to the files where they are; or `move`: the
    files of the expert’s home chapters come into the bundle, which then holds the
    only copy, and a link stays in their place, so the other experts still find
    them; the files of chapters it shares are linked.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.install_skills(`*`, target='~/.claude')

Link the `expertsmith` skill and the `expertsmith-worker` subagent into Claude Code.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.label_chapters(shelf, `*`, second=False, executor=None, model='', dry_run=False)

Have an agent induce the label set and label every chapter (`labels.jsonl`).

* **Parameters:**
  * **second** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Write an independent second run (`labels-2.jsonl`), which
    `partition` compares with the first to measure stability; use
    another model for it.
  * **executor** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)]) – As for `deepen`; default headless Claude Code.
  * **model** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Model tier for the agent (default sonnet).
  * **dry_run** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Return the agent’s brief only.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.lint(bundle)

Check every agent-written layer against the text: anchors, quotes, positions, links.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.merge(bundle, `*`, by='')

Fold the part files agents wrote into the bundle’s layers and record them.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.name_experts(shelf, `*`, executor=None, model='', dry_run=False)

Have an agent name and scope each proposed expert (in `experts.json`) and record
merge, split and move proposals; accepting stays the person’s decision.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.partition(shelf, `*`, k=0, min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0, group_by='chapters')

Propose a set of experts from a shelf of chapter notes; writes `plan.json`.

A shelf is a folder with `chapters.jsonl` (one row per chapter of several
books) and, once labelled, `labels.jsonl`. Labels are grouped into experts
(not one per book); the per-book and per-author cuts are scored as
baselines. Decisions in `experts.json` are kept, and the chapters of an
accepted expert stay with it. See
[`expertsmith.partitioning`](expertsmith.partitioning.html.md#module-expertsmith.partitioning); the knobs are [`expertsmith.partitioning.Params`](expertsmith.partitioning.html.md#expertsmith.partitioning.Params).

* **Parameters:**
  * **k** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The number of experts (0: the largest feasible number; once homes are decided,
    at most those experts plus the groups they have no part of).
  * **min_chapters** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Chapters an expert needs to be feasible.
  * **max_experts** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Largest number of experts tried.
  * **max_memberships** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Experts one chapter may belong to.
  * **min_label_support** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Labels on fewer chapters are left out of grouping.
  * **group_by** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – What makes two labels alike: `chapters` (the share of chapters they
    have in common) or `words` (how alike the titles and synopses of their
    chapters are), for a shelf whose labels seldom meet on a chapter.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.partition_prompt(shelf, step, `*`, out='', where='')

The brief for one agent step over a shelf: what to read, what to write, the rules.

`where` is the folder the agent works in (default: the shelf).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.tools.plan(bundle, `*`, depth='', facets='')

The tasks that take the bundle to its target depth (or to `depth`/`facets`), with a cost estimate.

Giving `depth` or `facets` changes the bundle’s target: that is “go deeper”.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.resolve(obj)

A callable from itself or from a `"module:attribute"` string (how the CLI names a seam).

### expertsmith.tools.rights(bundle, source, value)

Declare a source’s rights (`public-domain`, `cc-by`, `own-work`, … or a description).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.roster(shelf, `*`, out='', title='', bundles='')

Write the skill that says which of the accepted experts to ask.

It lists each expert’s name, scope, “not for” line and example questions, from
`experts.json`, and how to choose: one expert, or up to three when a question spans
them.

* **Parameters:**
  * **out** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The folder the skill’s own folder goes in (default: `skills/` in the shelf).
  * **title** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – What the experts are about (default: the shelf folder’s name).
  * **bundles** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The folder that holds the experts’ bundles, to name the skill of each.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.route(shelf, `*`, seed=0, by_hand=False, executor=None, model='')

Test the experts’ descriptions: an agent that sees only them says who answers each question.

Returns `routing-report`. The experts need a name and a scope, not to be accepted: a
confused pair is a reason to change them first.

* **Parameters:**
  * **seed** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Of the order the questions are given in.
  * **by_hand** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Run no agent: lay out the folder one works in, and return its brief. Then
    `expertsmith routing-report SHELF --routes FOLDER/routes.jsonl`.
  * **model** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Model tier for the agent (default sonnet).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.routing_report(shelf, `*`, routes='')

How well the experts’ descriptions route: hit rates, coverage, and who is taken for whom.

* **Parameters:**
  **routes** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The `routes.jsonl` written in the folder of `expertsmith route --by-hand`,
  to bring into the shelf first.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.serve(bundle)

Serve a built agent’s corpus as an MCP server over stdio (needs `expertsmith[mcp]`).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.split_chapters(pdf, `*`, out='', by='chapters', level=0, max_mb=95.0, outline_from='', chapters='', source='', first_page=0)

Split a book’s PDF into one PDF per chapter, each under a size cap.

Writes `<NN>-<slug>.pdf` per chapter (a chapter over the cap becomes
`-partK` files) and `parts.json`, the map from chapters and pages to
files. `by="size"` only cuts the whole book into parts under the cap.
See [`expertsmith.split`](expertsmith.split.html.md#module-expertsmith.split).

* **Parameters:**
  * **out** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Output folder (default: `<pdf stem>-chapters` beside the PDF).
  * **by** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `chapters` (at the bookmarks) or `size`.
  * **level** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Outline depth of a chapter (0: the shallowest level with two
    or more bookmarks, skipping one that wraps the whole book).
  * **max_mb** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – Largest file, in MB (default 95, under GitHub’s 100 MB limit).
  * **outline_from** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A PDF with the same pages whose bookmarks to use, for an
    OCR copy that lost them.
  * **chapters** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A chapter table (`chapters.jsonl`) whose rows give
    `pages` (the book’s page labels, as anchors cite them): cut there
    instead of at bookmarks (for a PDF with none).
  * **source** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The rows of `chapters` to use (their `source` id).
  * **first_page** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The physical page where the pages of `chapters` start, for a
    PDF whose page numbers restart (several works in one file).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.status(bundle)

What the bundle holds: sources, parts, depth target, coverage, and the work left.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.supplement(bundle, path, `*`, when='', rights='', remove=False)

Point the agent at material beside its corpus: a report, a dataset, a folder of papers.

The bundle’s `AGENTS.md` lists it with `when`, one line on when to read it,
and tells the agent to cite it apart from the authors. It is not read into the
corpus: search does not cover it, and a skill installed elsewhere does not see it.

* **Parameters:**
  * **bundle** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The bundle folder.
  * **path** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A file or folder, best inside the bundle. It is recorded relative to the
    bundle; with one outside, `check-release` holds the bundle.
  * **when** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – When to read it (“for results later than 2020”).
  * **rights** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Its rights, as for a source (default `unknown`). It is published with
    the bundle, so `check-release` holds it until they are declared open.
    For a path already listed, `when` and `rights` change only if given.
  * **remove** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Drop it from the list (the file stays).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.tools.task_prompt(b, task)

The brief for `task`: who, where, what to read, what to write, and the rules.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.tools.write_questions(shelf, `*`, executor=None, model='', dry_run=False)

Have an agent write test questions from each chapter (`routing/questions.jsonl`),
for `route`. Use another model than the one that named the experts, if you can.
Questions that are there already are kept: move their file away for new ones.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
