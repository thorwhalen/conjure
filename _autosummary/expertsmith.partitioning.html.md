# expertsmith.partitioning

Propose a set of experts from the chapter notes of several books: the partition step.

When a corpus holds several books on overlapping subjects, one expert per book
gives near-duplicate experts. This step proposes experts from **chapter-level
multi-label themes** instead, and always computes the per-book and per-author cuts
as baselines. The method and its evidence are in
`docs/research/r7-partition-synthesis.md`.

Everything lives in a **shelf** folder, before any expert exists:

- `chapters.jsonl`: one row per chapter (`CHAPTER_FIELDS`), written by
  whatever took the chapter notes; draft `themes` are optional, primary first.
- `labels.jsonl` (and `labels-2.jsonl` for a second, independent run): one row
  per chapter, `{"id", "labels": [primary, secondary...], "evidence": {...}}`,
  written by an agent (`expertsmith label-chapters`).
- `plan.json`: computed, rewritten by every run: the proposed experts, the
  sweep over their number, the label report and the baselines.
- `experts.json`: decided: each expert’s name, scope, examples, any chapter
  moves and its status (`expertsmith name-experts`, then the person), plus the
  review proposals. [`read_plan()`](#expertsmith.partitioning.read_plan) lays it over `plan.json`, keyed by stable
  expert ids ([`expert_id()`](#expertsmith.partitioning.expert_id)). The code adds one thing to it: when a person
  accepts an expert, the chapters and labels they accepted
  ([`freeze_accepted()`](#expertsmith.partitioning.freeze_accepted)), because the next run rewrites `plan.json`.

A chapter listed in an expert’s `home` in `experts.json` is **pinned**
([`Pins`](#expertsmith.partitioning.Pins)): it stays there, and only the other chapters are grouped, into
the pinned experts or into new ones.

This module is the deterministic half: it groups **labels** (not chapters) by
average-link agglomeration on the Jaccard overlap of their chapter sets (or on what
the chapters say: `similarity=`, [`expertsmith.similarity`](expertsmith.similarity.html.md#module-expertsmith.similarity)), sweeps
the number of experts under constraints (the largest feasible number wins),
reports stability under bootstrap resampling, gives each chapter one home and
references elsewhere, and checks the plan as decided. Standard library only.
The agent steps are verbs in [`expertsmith.tools`](expertsmith.tools.html.md#module-expertsmith.tools).

### Module Attributes

| [`label_similarity`](#expertsmith.partitioning.label_similarity)(members)   | `{(a, b): Jaccard of their chapter sets}` for every pair of labels, `a < b`.   |
|------------------------------------------------------------------------------|--------------------------------------------------------------------------------|

### Functions

| [`agglomerate`](#expertsmith.partitioning.agglomerate)(labels, similarity, \*[, apart])       | Average-link agglomeration of `labels`; returns the merges in order.                                                                       |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------|
| [`anchors`](#expertsmith.partitioning.anchors)(labels[, pins])                            | The labels that get grouped: those that are the primary label of some chapter.                                                             |
| [`assign`](#expertsmith.partitioning.assign)(groups, labels, \*, max_memberships[, ...]) | Experts from label groups: each chapter's home is the group of its primary label.                                                          |
| [`baseline`](#expertsmith.partitioning.baseline)(chapters, labels, key)                    | The metrics of one expert per value of `key` (`source` or `author`).                                                                       |
| [`chapter_id`](#expertsmith.partitioning.chapter_id)(row)                                    | The id of a chapter row: `<source>:<chapter>`.                                                                                             |
| [`chapters_of`](#expertsmith.partitioning.chapters_of)(labels)                                | `{label: set of chapter ids}`, inverted from `{chapter id: [labels]}`.                                                                     |
| [`check`](#expertsmith.partitioning.check)(shelf)                                       | Re-validate the plan as it now stands: what blocks building the experts.                                                                   |
| [`choose_k`](#expertsmith.partitioning.choose_k)(rows, \*[, limit])                        | The largest feasible k: the most specific experts that still cover every chapter and each have enough material.                            |
| [`co_membership_agreement`](#expertsmith.partitioning.co_membership_agreement)(a, b)                      | How often two labellings agree on whether a pair of chapters shares a label.                                                               |
| [`cut`](#expertsmith.partitioning.cut)(labels, merges, k)                             | The `k` groups of labels left after replaying merges until `k` remain.                                                                     |
| [`dendrogram`](#expertsmith.partitioning.dendrogram)(labels, \*[, similarity, pins])         | `(label names, merges)`: the agglomeration of the [`anchors()`](#expertsmith.partitioning.anchors), computed once per labelling. |
| [`expert_id`](#expertsmith.partitioning.expert_id)(labels, support)                         | A stable id for a group of labels: its best-supported label (ties: alphabetical).                                                          |
| [`experts_at`](#expertsmith.partitioning.experts_at)(k, labels, tree, \*, params[, pins])    | `k` experts, the pinned ones included, each with a home chapter.                                                                           |
| [`foundations`](#expertsmith.partitioning.foundations)(experts, labels, \*[, params])         | Labels whose chapters sit in `foundations_span` experts or more, with enough material.                                                     |
| [`freeze_accepted`](#expertsmith.partitioning.freeze_accepted)(shelf)                             | Record in `experts.json` what was accepted: the home chapters and labels of each accepted expert.                                          |
| [`is_feasible`](#expertsmith.partitioning.is_feasible)(experts, measured, \*, params)         | Whether experts cover every chapter, are enough, and each has enough material.                                                             |
| [`label_groups`](#expertsmith.partitioning.label_groups)(k, labels, tree, \*[, pins])          | The `k` groups of labels that `tree` gives, every label in one of them.                                                                    |
| [`label_report`](#expertsmith.partitioning.label_report)(chapters, labels, \*[, second, ...])  | The mechanical checks of a labelling: what a person or the labeller fixes first.                                                           |
| [`labelled`](#expertsmith.partitioning.labelled)(chapters)                                 | The chapters that take part in labelling (front and back matter are left out).                                                             |
| [`metrics`](#expertsmith.partitioning.metrics)(experts, chapter_ids)                      | Coverage, sizes, memberships and distinctness of a set of experts.                                                                         |
| [`most_groups`](#expertsmith.partitioning.most_groups)(names[, pins])                         | How many groups the anchors `names` can make: a pinned expert's labels stay together.                                                      |
| [`normalise_label`](#expertsmith.partitioning.normalise_label)(label)                             | A label in its canonical form: lower case, words joined by hyphens.                                                                        |
| [`pins_from`](#expertsmith.partitioning.pins_from)(decided, labels, \*, known)              | The pins that `experts.json` asks for: every chapter in an entry's `home`.                                                                 |
| [`propose`](#expertsmith.partitioning.propose)(shelf, \*[, k, params, similarity])        | Group the labels into experts and write the computed `plan.json`.                                                                          |
| [`read_chapters`](#expertsmith.partitioning.read_chapters)(shelf)                               | The validated chapter rows of a shelf, each with its `id`.                                                                                 |
| [`read_decisions`](#expertsmith.partitioning.read_decisions)(shelf)                              | The shelf's `experts.json`: `{"experts": {id: {field: value}}, "review": [...]}`.                                                          |
| [`read_labels`](#expertsmith.partitioning.read_labels)(shelf, chapters, \*[, file])           | `{chapter id: [primary, secondary, ...]}` from a labels file.                                                                              |
| [`read_plan`](#expertsmith.partitioning.read_plan)(shelf)                                   | The plan as it now stands: `plan.json` with `experts.json` laid over it.                                                                   |
| [`stability`](#expertsmith.partitioning.stability)(labels, k, \*[, params, ...])            | How well the `k` label groups survive bootstrap resampling of the chapters.                                                                |
| [`supported`](#expertsmith.partitioning.supported)(labels, \*[, params])                    | The labelling without rare labels (fewer than `min_label_support` chapters).                                                               |
| [`sweep`](#expertsmith.partitioning.sweep)(labels, \*[, params, similarity, tree, ...]) | One row per candidate number of experts, with its metrics and feasibility.                                                                 |
| [`write_decisions`](#expertsmith.partitioning.write_decisions)(shelf, decisions)                  | Write `experts.json`, indented so a person can edit and diff it.                                                                           |

### Classes

| [`Params`](#expertsmith.partitioning.Params)([min_chapters, min_experts, ...])   | The knobs of the grouping step; every default is a placeholder to tune on real builds.       |
|---------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------|
| [`Pins`](#expertsmith.partitioning.Pins)([homes, labels])                      | What is decided before grouping: the home of some chapters, and the labels of those experts. |

### *class* expertsmith.partitioning.Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

The knobs of the grouping step; every default is a placeholder to tune on real builds.

### *class* expertsmith.partitioning.Pins(homes=dict(), labels=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What is decided before grouping: the home of some chapters, and the labels of those experts.

#### *property* groups *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)*

The label groups of the pinned experts that hold labels.

#### *property* unlabelled *: [int](https://docs.python.org/3/builtins/functions.html#int)*

How many pinned experts hold no label, so that no grouping shows them.

### expertsmith.partitioning.agglomerate(labels, similarity, `*`, apart=())

Average-link agglomeration of `labels`; returns the merges in order.

Each merge is `(i, j)`, the indices of the two clusters joined, where the
clusters are numbered as in scipy: the labels are `0..n-1` and the cluster
made by merge `m` is `n + m`. Ties (often at similarity 0, joining
unrelated groups to reach a small `k`) go to the smaller pair, then the
smaller indices, so the result is balanced and deterministic. `similarity`
maps a sorted label pair to a number (absent pairs count as 0).

`apart` lists groups of labels that are given: each is put together first,
whatever its similarity, and no two of them are ever joined. At a tie they are
joined last: an unrelated label never goes to a given group for its small size.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.anchors(labels, pins=Pins(homes={}, labels={}))

The labels that get grouped: those that are the primary label of some chapter.

Each brings its group a home chapter. Any other label is only ever a second
subject (safety, say) and follows the chapters that have it ([`label_groups()`](#expertsmith.partitioning.label_groups)),
unless a pinned expert has no better one.

```pycon
>>> anchors({"c1": ["bread", "safety"], "c2": ["soup", "bread"]})
['bread', 'soup']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.assign(groups, labels, `*`, max_memberships, pins=Pins(homes={}, labels={}))

Experts from label groups: each chapter’s home is the group of its primary label.

A chapter is referenced by every other group that holds one of its labels, up
to `max_memberships` experts in all, in the order of its labels. A pinned
chapter’s home is its pinned expert, and its labels’ groups are references.
Pinned experts carry their `id`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.baseline(chapters, labels, key)

The metrics of one expert per value of `key` (`source` or `author`).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.chapter_id(row)

The id of a chapter row: `<source>:<chapter>`.

Rows without a chapter number (front matter, an unnumbered appendix) use
their section range, `<source>:§<sections>`.

```pycon
>>> chapter_id({"source": "b", "chapter": "3"}), chapter_id({"source": "b", "chapter": "", "sections": "0001-0002"})
('b:3', 'b:§0001-0002')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.partitioning.chapters_of(labels)

`{label: set of chapter ids}`, inverted from `{chapter id: [labels]}`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.check(shelf)

Re-validate the plan as it now stands: what blocks building the experts.

Recomputes the metrics from the experts with their decisions applied, and
lists errors (unknown chapter ids, a chapter homed twice, a body chapter in
no expert, an unknown status, a missing name or scope, decisions for an
expert the plan no longer has) and what is not yet accepted: whole experts,
and chapters that joined an accepted expert later (`unreviewed`; add them to
a `home` in `experts.json` to accept or move them). Acceptance covers an
expert’s home chapters: its references follow the labels on every run, and a
changed reference is not reported.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.choose_k(rows, `*`, limit=None)

The largest feasible k: the most specific experts that still cover every chapter
and each have enough material.

Constraints first (r7b). Stability is reported in the sweep, not used to
choose: on small shelves it favours too few experts, as r7b warns; the namer
and the person merge experts from the sweep when it says a smaller k holds
better. With nothing feasible, the k with the best coverage and minimum size,
so the person sees the nearest proposal and the plan says it is infeasible.

With a `limit`, the largest feasible k up to it, or else the smallest above.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### expertsmith.partitioning.co_membership_agreement(a, b)

How often two labellings agree on whether a pair of chapters shares a label.

Compares which chapters go together, not the label wording, which drifts
between runs while the themes hold (r7a). 1.0 is full agreement.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### expertsmith.partitioning.cut(labels, merges, k)

The `k` groups of labels left after replaying merges until `k` remain.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.dendrogram(labels, `*`, similarity=None, pins=Pins(homes={}, labels={}))

`(label names, merges)`: the agglomeration of the [`anchors()`](#expertsmith.partitioning.anchors), computed once per labelling.

`similarity` maps `{label: chapter set}` to `{(a, b): number}`; the
default is [`chapter_overlap()`](expertsmith.similarity.html.md#expertsmith.similarity.chapter_overlap) (Jaccard of chapter sets). The labels of
each pinned expert are together from the start and no two of them ever join.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.partitioning.expert_id(labels, support)

A stable id for a group of labels: its best-supported label (ties: alphabetical).

Stable across reruns as long as that label stays in the group, which is what
lets the decisions in `experts.json` find their expert again.

```pycon
>>> expert_id(["b", "a", "c"], {"a": 3, "b": 5, "c": 5})
'b'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.partitioning.experts_at(k, labels, tree, `*`, params, pins=Pins(homes={}, labels={}))

`k` experts, the pinned ones included, each with a home chapter.

Never fewer than are pinned, nor more than there are [`anchors()`](#expertsmith.partitioning.anchors) for.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.foundations(experts, labels, `*`, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0))

Labels whose chapters sit in `foundations_span` experts or more, with enough material.

These are candidates for a shared foundations expert; the namer and the person
decide (r7b, r7c: a shared core, by analogy with shared experts in MoE models).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.freeze_accepted(shelf)

Record in `experts.json` what was accepted: the home chapters and labels of each accepted expert.

Both come from the plan the person accepted, which the next [`propose()`](#expertsmith.partitioning.propose)
rewrites. Only an accepted entry that lacks one of them is completed; a list
already there stays as it is. A chapter another entry has as its `home` was
moved there, so it is left out; an expert left with none is not completed.
Returns the ids completed.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.is_feasible(experts, measured, `*`, params)

Whether experts cover every chapter, are enough, and each has enough material.

A pinned expert (one with an `id`) may be small: a person decided it.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### expertsmith.partitioning.label_groups(k, labels, tree, `*`, pins=Pins(homes={}, labels={}))

The `k` groups of labels that `tree` gives, every label in one of them.

A label that is no anchor joins the pinned expert that holds it, or else the
group that is home to most of its chapters (ties: the first group). Never fewer groups than pinned experts with labels,
nor more than [`most_groups()`](#expertsmith.partitioning.most_groups).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.label_report(chapters, labels, `*`, second=None, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0))

The mechanical checks of a labelling: what a person or the labeller fixes first.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.label_similarity(members)

The earlier name of [`expertsmith.similarity.chapter_overlap()`](expertsmith.similarity.html.md#expertsmith.similarity.chapter_overlap).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.labelled(chapters)

The chapters that take part in labelling (front and back matter are left out).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.metrics(experts, chapter_ids)

Coverage, sizes, memberships and distinctness of a set of experts.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.most_groups(names, pins=Pins(homes={}, labels={}))

How many groups the anchors `names` can make: a pinned expert’s labels stay together.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### expertsmith.partitioning.normalise_label(label)

A label in its canonical form: lower case, words joined by hyphens.

```pycon
>>> normalise_label(' Bread  Baking ')
'bread-baking'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.partitioning.pins_from(decided, labels, `*`, known)

The pins that `experts.json` asks for: every chapter in an entry’s `home`.

`decided` is the `experts` table of the decisions, `labels` the
labelling to group and `known` the chapters of the shelf. A label belongs to
the pinned expert with most of the chapters whose primary label it is, at a
tie to one accepted with it. An expert that was not accepted with it needs as
many of those chapters as are pinned nowhere: moving one chapter does not move
its subject. A label an expert was accepted with but which is the primary
label of none of its chapters is left free (it means something else now, or a
new book is about it), unless it is the primary label of no chapter at all.

Returns `(pins, report)`, `report` being `{"pinned": number of chapters,
"carried_over": [experts left with no label], "pins_dropped": [chapters the
shelf no longer has], "dropped": [experts left with no chapter]}`.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.partitioning.propose(shelf, `*`, k=0, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0), similarity=None)

Group the labels into experts and write the computed `plan.json`.

The home chapters decided in `experts.json` stay where they are
([`pins_from()`](#expertsmith.partitioning.pins_from)), those of experts accepted since the last run included
([`freeze_accepted()`](#expertsmith.partitioning.freeze_accepted)). A chapter that joins such an expert is listed
under its `added`: nobody has reviewed it there. Returns the plan with the
decisions laid over it, as [`read_plan()`](#expertsmith.partitioning.read_plan) does.

* **Parameters:**
  * **k** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The number of experts, the pinned ones included (0: the largest
    feasible, [`choose_k()`](#expertsmith.partitioning.choose_k); with decided homes, at most those experts plus
    the groups they have no part of). Fewer are made when there are not enough
    primary labels for `k`, and never fewer than are pinned. With a `k` of
    your own, accepting one expert can still change how the rest are grouped.
  * **params** ([`Params`](#expertsmith.partitioning.Params)) – The grouping knobs ([`Params`](#expertsmith.partitioning.Params)).
  * **similarity** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable), [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – What two labels are grouped by: a name of
    [`expertsmith.similarity.SIMILARITIES`](expertsmith.similarity.html.md#expertsmith.similarity.SIMILARITIES) (`chapters`, the default, or
    `words`), or a function `{label: chapter set} -> {(a, b): number}`.
    The plan records its name.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.read_chapters(shelf)

The validated chapter rows of a shelf, each with its `id`.

Raises an `ExpertsmithError` naming the first row that lacks a required
field, has an unknown `kind`, or repeats an id. A chapter without a
synopsis is accepted; the label report lists it among the unlabelled.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.read_decisions(shelf)

The shelf’s `experts.json`: `{"experts": {id: {field: value}}, "review": [...]}`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.read_labels(shelf, chapters, `*`, file='labels.jsonl')

`{chapter id: [primary, secondary, ...]}` from a labels file.

With no labels file, the chapters’ draft `themes` stand in, so the step can
run on a first draft. Unknown chapter ids raise an `ExpertsmithError`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.read_plan(shelf)

The plan as it now stands: `plan.json` with `experts.json` laid over it.

Each expert gets the decided fields (`DECIDED_FIELDS`) from its entry
in `experts.json`, `status` defaulting to `proposed`. A decided `home`
(an empty one decides nothing) replaces the computed one, except that chapters `added` to it since stay
until some entry places them, and chapters the shelf no longer has go.
Decisions for an id the computed plan no longer has are listed under
`stale_decisions`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.stability(labels, k, `*`, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0), similarity=None, pins=Pins(homes={}, labels={}))

How well the `k` label groups survive bootstrap resampling of the chapters.

For each resample the labels are regrouped from the resampled chapters; the
score is the Jaccard overlap of the label pairs grouped together in the
original and in the resample (over the labels both contain), averaged over
resamples. Pairs, not best-matching groups, so the score does not rise just
because `k` does. Pairs that `pins` puts together are not counted.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### expertsmith.partitioning.supported(labels, `*`, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0))

The labelling without rare labels (fewer than `min_label_support` chapters).

Chapters left with no label drop out; [`propose()`](#expertsmith.partitioning.propose) lists them as
`orphans` for the namer and the person to place.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.partitioning.sweep(labels, `*`, params=Params(min_chapters=6, min_experts=2, max_experts=12, max_memberships=3, min_label_support=2, foundations_span=3, near_duplicate=0.8, resamples=20, seed=0), similarity=None, tree=(), pins=Pins(homes={}, labels={}))

One row per candidate number of experts, with its metrics and feasibility.

The rows describe the experts that would be built, the pinned ones included.
[`is_feasible()`](#expertsmith.partitioning.is_feasible) says which could be used as they are. `tree` is a precomputed [`dendrogram()`](#expertsmith.partitioning.dendrogram) of `labels`
(computed if empty).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.partitioning.write_decisions(shelf, decisions)

Write `experts.json`, indented so a person can edit and diff it.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)
