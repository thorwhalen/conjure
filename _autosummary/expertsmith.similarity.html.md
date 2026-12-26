# expertsmith.similarity

How alike two subjects are: what the partition step groups labels by.

[`expertsmith.partitioning.propose()`](expertsmith.partitioning.html.md#expertsmith.partitioning.propose) takes `similarity=`: a function from
`{label: its chapter ids}` to `{(a, b): number}`, one number per pair of labels
(`a < b`), larger when they belong together. [`SIMILARITIES`](#expertsmith.similarity.SIMILARITIES) names the two that
need nothing installed:

- `chapters` (the default): the share of chapters the two labels have in common
  ([`chapter_overlap()`](#expertsmith.similarity.chapter_overlap)). It knows nothing of two labels that never meet on a chapter,
  which a shelf with one subject per chapter is full of: they are joined by size.
- `words`: how alike the titles and synopses of their chapters are ([`text_similarity()`](#expertsmith.similarity.text_similarity)).
  It also tells such labels apart, and depends on how the synopses are written.

A model has its place in the second one: `text_similarity(chapters, vectorize=...)` takes
any function from texts to vectors, such as one that calls an embedding model. Standard
library only.

### Module Attributes

| [`Vector`](#expertsmith.similarity.Vector)       | `{dimension: weight}` or a sequence of numbers.        |
|---------------------------------------------------------------|--------------------------------------------------------|
| [`TEXT_FIELDS`](#expertsmith.similarity.TEXT_FIELDS)  | The fields of a chapter row that say what it is about. |
| [`SIMILARITIES`](#expertsmith.similarity.SIMILARITIES) | `{name: chapter rows -> similarity}`.                  |

### Functions

| [`chapter_overlap`](#expertsmith.similarity.chapter_overlap)(members)                   | `{(a, b): Jaccard of their chapter sets}` for every pair of labels, `a < b`.    |
|---------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`jaccard`](#expertsmith.similarity.jaccard)(a, b)                              | The Jaccard overlap of two sets (0 when both are empty).                        |
| [`similarity_of`](#expertsmith.similarity.similarity_of)(asked, chapters)             | `(name, function)` of a similarity given by its name, or as a function.         |
| [`text_similarity`](#expertsmith.similarity.text_similarity)(chapters, \*[, vectorize]) | A `similarity=` that compares what the chapters of two labels say.              |
| [`tfidf`](#expertsmith.similarity.tfidf)(texts)                               | A vector per text: its words, each weighing less the more of the texts have it. |

### expertsmith.similarity.SIMILARITIES *= {'chapters': <function <lambda>>, 'words': <function text_similarity>}*

`{name: chapter rows -> similarity}`.

### expertsmith.similarity.TEXT_FIELDS *= ('title', 'synopsis')*

The fields of a chapter row that say what it is about.

### expertsmith.similarity.Vector

`{dimension: weight}` or a sequence of numbers.

* **Type:**
  A vector

alias of [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping) | [`Sequence`](https://docs.python.org/3/library/typing.html#typing.Sequence)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

### expertsmith.similarity.chapter_overlap(members)

`{(a, b): Jaccard of their chapter sets}` for every pair of labels, `a < b`.

```pycon
>>> chapter_overlap({"bread": {"c1", "c2"}, "yeast": {"c2"}})
{('bread', 'yeast'): 0.5}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.similarity.jaccard(a, b)

The Jaccard overlap of two sets (0 when both are empty).

```pycon
>>> jaccard({1, 2}, {2, 3})
0.3333333333333333
```

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### expertsmith.similarity.similarity_of(asked, chapters)

`(name, function)` of a similarity given by its name, or as a function.

```pycon
>>> similarity_of("words", [])[0], similarity_of(None, [])[0]
('words', 'chapters')
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.similarity.text_similarity(chapters, \*, vectorize=<function tfidf>)

A `similarity=` that compares what the chapters of two labels say.

Each chapter’s title and synopsis become a vector, once; a label is the mean of its
chapters, each of the same weight whatever its length; two labels are as alike as the
cosine of these. Below 0, which only another `vectorize` can give, counts as 0.

`chapters` are rows with an `id`, as [`expertsmith.partitioning.read_chapters()`](expertsmith.partitioning.html.md#expertsmith.partitioning.read_chapters) gives
them. The arithmetic is plain Python: vectors of a thousand numbers make a sweep over a
shelf of 500 chapters take minutes, so ask the model for short ones.

```pycon
>>> rows = [
...     {"id": "a:1", "title": "Baking rye loaves", "synopsis": "Oven heat and crust."},
...     {"id": "b:1", "title": "Oven care", "synopsis": "Heat, crust and steam."},
...     {"id": "b:2", "title": "Pruning", "synopsis": "When to cut pear trees."},
... ]
>>> alike = text_similarity(rows)({"baking": {"a:1"}, "ovens": {"b:1"}, "trees": {"b:2"}})
>>> max(alike, key=alike.get), alike["baking", "trees"]
(('baking', 'ovens'), 0.0)
```

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### expertsmith.similarity.tfidf(texts)

A vector per text: its words, each weighing less the more of the texts have it.

A word that all the texts have weighs nothing, whatever the language, so no list of
common words is needed. Words are compared as they are written, case aside: “loaf” and
“loaves” are two, and a script without spaces between words gives few to compare.

```pycon
>>> [sorted(v) for v in tfidf(["The rye loaf", "The rye field", "The barn"])]
[['loaf', 'rye'], ['field', 'rye'], ['barn']]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)
