# expertsmith.routing

Which expert to ask: the roster of a partition, and the test of routing by it.

An agent that has several experts at hand chooses between them from a few lines about
each: name, scope, “not for” and example questions, as decided in the shelf’s
`experts.json`. [`roster_text()`](#expertsmith.routing.roster_text) is those lines. It is the body of the roster skill
([`write_skill()`](#expertsmith.routing.write_skill)) **and** all that the router sees in the test, so the test measures
what is shipped. The reasons are in `docs/research/r7c-specialist-agents-routing.md`.

The test asks, for questions written from each chapter, whether the router names an expert
that holds the chapter. Its files are in the shelf’s `routing/` folder:

- `questions.jsonl`: `{"chapters": [chapter id...], "question"}`, written by an agent
  from the chapter notes and not from the experts’ lines; most have one chapter, some two;
- `router/`: the last run, with the `roster.md` the router chose from,
  `asked.jsonl` (the questions, shuffled, without their chapters) and the
  `routes.jsonl` it wrote: `{"id", "experts": [best first, at most three]}`. The router
  works on a copy, in a folder away from the shelf, which holds the answers.

[`report()`](#expertsmith.routing.report) scores them. Standard library only, but for the skill’s front matter.

### Module Attributes

| [`MOST_EXPERTS`](#expertsmith.routing.MOST_EXPERTS)    | How many experts a question goes to at most.                         |
|------------------------------------------------------------------|----------------------------------------------------------------------|
| [`MOST_EXAMPLES`](#expertsmith.routing.MOST_EXAMPLES)   | How many of an expert's example questions the roster shows.          |
| [`MAX_DESCRIPTION`](#expertsmith.routing.MAX_DESCRIPTION) | The longest description a skill may have.                            |
| [`MADE_BY`](#expertsmith.routing.MADE_BY)         | The last line of a roster skill; one without it is not written over. |
| [`OLD_MADE_BY`](#expertsmith.routing.OLD_MADE_BY)     | The same line as written while the package was named `conjure`.      |

### Functions

| [`built_experts`](#expertsmith.routing.built_experts)(folder, \*, ids)              | `{expert id: its bundle's manifest}` for the bundles of `ids` right under `folder`.   |
|----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`describe`](#expertsmith.routing.describe)(title, experts)                    | The roster skill's description, with as many names as fit.                            |
| [`named`](#expertsmith.routing.named)(plan)                                 | The plan's experts that have the lines to be chosen by: a name and a scope.           |
| [`prepare_router`](#expertsmith.routing.prepare_router)(shelf, folder, \*, seed)     | Lay out a run in the shelf, and in `folder` the copy the router works on.             |
| [`read_questions`](#expertsmith.routing.read_questions)(shelf)                       | The shelf's test questions, checked: `[{"chapters", "question"}]`.                    |
| [`report`](#expertsmith.routing.report)(shelf)                               | How well the roster routes: what the router chose against who holds each chapter.     |
| [`roster_text`](#expertsmith.routing.roster_text)(experts, \*[, skills])          | What an agent chooses from.                                                           |
| [`take_routes`](#expertsmith.routing.take_routes)(shelf, path)                    | Bring the `routes.jsonl` a router wrote elsewhere into the shelf, once it is checked. |
| [`write_skill`](#expertsmith.routing.write_skill)(shelf, out, \*, title, bundles) | Write the roster skill of the accepted experts as `out/<name>/SKILL.md`.              |

### expertsmith.routing.MADE_BY *= '<!-- Written by \`expertsmith roster\`, which replaces it. Take this line out to keep your edits. -->'*

The last line of a roster skill; one without it is not written over.

### expertsmith.routing.MAX_DESCRIPTION *= 1024*

The longest description a skill may have.

### expertsmith.routing.MOST_EXAMPLES *= 5*

How many of an expert’s example questions the roster shows.

### expertsmith.routing.MOST_EXPERTS *= 3*

How many experts a question goes to at most.

### expertsmith.routing.OLD_MADE_BY *= '<!-- Written by \`conjure roster\`, which replaces it. Take this line out to keep your edits. -->'*

The same line as written while the package was named `conjure`.

### expertsmith.routing.built_experts(folder, `*`, ids)

`{expert id: its bundle's manifest}` for the bundles of `ids` right under `folder`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.routing.describe(title, experts)

The roster skill’s description, with as many names as fit.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.routing.named(plan)

The plan’s experts that have the lines to be chosen by: a name and a scope.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.routing.prepare_router(shelf, folder, `*`, seed)

Lay out a run in the shelf, and in `folder` the copy the router works on.

The routes in the shelf are of the run before, and go.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### expertsmith.routing.read_questions(shelf)

The shelf’s test questions, checked: `[{"chapters", "question"}]`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.routing.report(shelf)

How well the roster routes: what the router chose against who holds each chapter.

- `top_1`, `top_3`: of the questions with one chapter, the share whose first
  expert, or any chosen one, holds it, be it at home there or shared.
  `by_chance` and `by_chance_3` are the same for a router that picks one, or
  three, blindly;
- `coverage`: of the questions that need several chapters, the share for which the
  chosen experts together hold them all;
- `shared`: the share of one-chapter questions whose chapter several experts hold, so
  that more than one first choice is right;
- `confused`: which expert was named first instead of which, most often first: two
  descriptions to write further apart;
- `missed`: each question whose first expert was wrong, to read;
- `unheld`: chapters asked about that no expert of the roster holds (an orphan, or the
  expert has no name or scope yet). No choice is right for their questions, which are
  left out of the shares;
- `untested`: body chapters that no question asks about.

A question the router left out, or for which it named no one, counts as missed. The
shares are `None` when there is no such question.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.routing.roster_text(experts, `*`, skills={})

What an agent chooses from. `skills` maps an expert’s id to the skill that answers for it.

```pycon
>>> e = {"id": "bread", "name": "Bread", "scope": "Dough and ovens.", "examples": ["Why rye?"]}
>>> print(roster_text([e], skills={"bread": "bread-expert"}))
## Bread (`bread`)

- Ask it by the skill `bread-expert`.
- Scope: Dough and ovens.
- For example: "Why rye?"
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.routing.take_routes(shelf, path)

Bring the `routes.jsonl` a router wrote elsewhere into the shelf, once it is checked.

The files it worked on have to be beside it, the same as in the last run laid out:
routes chosen by other lines, or for other questions, say nothing of these.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### expertsmith.routing.write_skill(shelf, out, `*`, title, bundles)

Write the roster skill of the accepted experts as `out/<name>/SKILL.md`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
