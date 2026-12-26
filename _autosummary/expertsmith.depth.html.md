# expertsmith.depth

How deep a build goes, and the plan that takes a bundle deeper.

Depth has two axes (see `docs/research/r6-depth-growth-evaluation.md`):

- a **level**, how many layers of derived work exist for a part: 0 extract,
  1 map and gists, 2 anchored claims, positions and glossary, 3 expanded notes,
  4 synthesis across parts and sources;
- a set of **facets**, which kinds of work are done: [`FACETS`](#expertsmith.depth.FACETS).

A **preset** names a common combination (`PRESETS`); `medium-deep` is the
default. The manifest records, per part and facet, what was done from which input
text and which instructions, so [`plan()`](#expertsmith.depth.plan) is a build-system diff: the work the
target asks for, minus what is fresh. Going deeper only ever adds work; a lower
layer is redone only when its input changed.

A **task** is plain data: one facet over one range of parts (a chapter) or over
the whole bundle, with the instructions file to follow, the files to write, and
the model tier and effort it needs. Who runs it is the caller’s choice
([`expertsmith.tools.deepen()`](expertsmith.tools.html.md#expertsmith.tools.deepen) takes an `executor`).

### Module Attributes

| [`FACETS`](#expertsmith.depth.FACETS)          | facet -> (minimum level, scope, model tier, effort)                              |
|------------------------------------------------------------------|----------------------------------------------------------------------------------|
| [`ORDER`](#expertsmith.depth.ORDER)           | a facet may read what an earlier one wrote.                                      |
| [`SERIAL_FACETS`](#expertsmith.depth.SERIAL_FACETS)   | one worker.                                                                      |
| [`MAX_TASK_TOKENS`](#expertsmith.depth.MAX_TASK_TOKENS) | A chapter larger than this is split into several tasks.                          |
| [`CORE_SHARE`](#expertsmith.depth.CORE_SHARE)      | The share of chapters (largest first) treated as core, deepened to `core_level`. |

### Functions

| [`bundle_sha`](#expertsmith.depth.bundle_sha)(manifest)                         | A hash of every part's text: what a bundle-wide task read.                                                                      |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| [`chapters`](#expertsmith.depth.chapters)(manifest, \*[, max_tokens])         | Group each source's parts into chapters (same top-level heading), split when large.                                             |
| [`estimate`](#expertsmith.depth.estimate)(tasks)                              | A rough token estimate for a plan: each task reads its text about twice and writes a fifth of it.                               |
| [`inputs_sha`](#expertsmith.depth.inputs_sha)(manifest, source, first, last)    | A hash of the texts of parts `first..last` of `source`: what a chapter task read.                                               |
| [`plan`](#expertsmith.depth.plan)(manifest, wanted, \*, instructions_dir) | The tasks that take `manifest` to the `wanted` state (see [`target()`](#expertsmith.depth.target)), in order. |
| [`target`](#expertsmith.depth.target)([depth, facets])                      | The desired state for a preset, with facets added (`+x`), removed (`-x`) or replaced.                                           |
| [`text_tokens`](#expertsmith.depth.text_tokens)(text)                            | Tokens of a part's text, for chapter sizing.                                                                                    |

### Classes

| [`Chapter`](#expertsmith.depth.Chapter)(source, first, last, title, tokens)   | A run of consecutive parts of one source, worked on by one task.   |
|------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|

### expertsmith.depth.CORE_SHARE *= 0.3333333333333333*

The share of chapters (largest first) treated as core, deepened to `core_level`.

### *class* expertsmith.depth.Chapter(source, first, last, title, tokens, core=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A run of consecutive parts of one source, worked on by one task.

### expertsmith.depth.FACETS *= {'claims': (2, 'chapter', 'sonnet', 'medium'), 'exam': (2, 'bundle', 'sonnet', 'medium'), 'extract': (0, 'part', '', ''), 'formulas': (2, 'chapter', 'sonnet', 'high'), 'glossary': (2, 'chapter', 'sonnet', 'low'), 'literature': (2, 'source', 'sonnet', 'medium'), 'packages': (2, 'bundle', 'sonnet', 'medium'), 'persona': (2, 'bundle', 'opus', 'high'), 'positions': (2, 'chapter', 'opus', 'high'), 'synopses': (1, 'chapter', 'haiku', 'low'), 'topics': (4, 'bundle', 'opus', 'high')}*

facet -> (minimum level, scope, model tier, effort)

### expertsmith.depth.MAX_TASK_TOKENS *= 30000*

A chapter larger than this is split into several tasks.

### expertsmith.depth.ORDER *= ('extract', 'synopses', 'claims', 'positions', 'glossary', 'formulas', 'literature', 'packages', 'persona', 'topics', 'exam')*

a facet may read what an earlier one wrote.

* **Type:**
  The order tasks run in

### expertsmith.depth.SERIAL_FACETS *= frozenset({'literature', 'packages'})*

one worker.

* **Type:**
  Facets whose agents call rate-limited public APIs (Crossref, arXiv, registries)

### expertsmith.depth.bundle_sha(manifest)

A hash of every part’s text: what a bundle-wide task read.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.depth.chapters(manifest, `*`, max_tokens=30000)

Group each source’s parts into chapters (same top-level heading), split when large.

The largest third of chapters (by text) are marked `core`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.depth.estimate(tasks)

A rough token estimate for a plan: each task reads its text about twice and writes a fifth of it.

A rough estimate (see docs/research/r6 section 4.2), not a quote.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.depth.inputs_sha(manifest, source, first, last)

A hash of the texts of parts `first..last` of `source`: what a chapter task read.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.depth.plan(manifest, wanted, `*`, instructions_dir)

The tasks that take `manifest` to the `wanted` state (see [`target()`](#expertsmith.depth.target)), in order.

Each task is a dict: `id`, `facet`, `level`, `scope`, `source`,
`first`, `last`, `title`, `model`, `effort`, `instructions` (a
file path), `tokens` (the text it reads, an estimate).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.depth.target(depth='medium-deep', facets=None)

The desired state for a preset, with facets added (`+x`), removed (`-x`) or replaced.

```pycon
>>> t = target('medium', ['+formulas', '-glossary'])
>>> t['level'], sorted(t['facets'])
(2, ['claims', 'extract', 'formulas', 'persona', 'positions', 'synopses'])
>>> sorted(target('light', ['positions'])['facets'])
['extract', 'positions']
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.depth.text_tokens(text)

Tokens of a part’s text, for chapter sizing.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)
