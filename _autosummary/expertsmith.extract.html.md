# expertsmith.extract

Level 0: what can be extracted from a part’s Markdown without judgement.

Extract-first: every later layer (gists, claims, positions, scripts, literature)
is checked against what is extracted here, so it is extracted faithfully and
kept apart from analysis. All functions are pure: Markdown in, records out.

- [`formulas()`](#expertsmith.extract.formulas): display math (`$$ ... $$`, `\[ ... \]`, `equation` and
  friends), with the equation’s own number or label when it has one.
- [`labelled_blocks()`](#expertsmith.extract.labelled_blocks): numbered definitions, theorems, lemmas, algorithms,
  examples and exercises: the anchors a reader cites, and the candidates for
  scripts and exam items.
- [`references()`](#expertsmith.extract.references): the entries of a bibliography part, and the DOIs, arXiv
  ids and URLs cited anywhere, as strings to be resolved later (not parsed).
- [`lead_gist()`](#expertsmith.extract.lead_gist): the level-1 default gist, the part’s opening sentence
  (a lead baseline), until an agent writes a better one.

### Functions

| [`extract_part`](#expertsmith.extract.extract_part)(markdown, \*[, title])   | Everything level 0 extracts from one part.                                          |
|----------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| [`formulas`](#expertsmith.extract.formulas)(markdown)                    | The display formulas of `markdown`, in order, with their labels.                    |
| [`is_reference_part`](#expertsmith.extract.is_reference_part)(title)              | Whether a part's title says it is a bibliography.                                   |
| [`labelled_blocks`](#expertsmith.extract.labelled_blocks)(markdown)             | Numbered definitions, theorems, algorithms, examples.                               |
| [`lead_gist`](#expertsmith.extract.lead_gist)(markdown, \*[, max_words])  | The opening sentence of `markdown`, cut to `max_words` words, markup removed.       |
| [`references`](#expertsmith.extract.references)(markdown, \*[, title])     | Reference strings to resolve: bibliography entries, and identifiers cited anywhere. |

### expertsmith.extract.extract_part(markdown, `*`, title='')

Everything level 0 extracts from one part.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### expertsmith.extract.formulas(markdown)

The display formulas of `markdown`, in order, with their labels.

Each record is `{'latex', 'label', 'line'}`; code blocks are skipped, and
a dollar sign in prose is not taken for math.

```pycon
>>> md = 'Costs $5 and $10.\n\n$$\nE = mc^2\n$$ (1.2)\n\n\\[ a^2+b^2=c^2 \\]\n'
>>> [(f['latex'], f['label']) for f in formulas(md)]
[('E = mc^2', '1.2'), ('a^2+b^2=c^2', '')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.extract.is_reference_part(title)

Whether a part’s title says it is a bibliography.

```pycon
>>> is_reference_part('References'), is_reference_part('Referencing styles in Python')
(True, False)
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### expertsmith.extract.labelled_blocks(markdown)

Numbered definitions, theorems, algorithms, examples… as `{kind, number, title, line}`.

```pycon
>>> md = '**Definition 2.1** (Convex set). A set is convex if...\n\nAlgorithm 3 Gradient descent\n'
>>> [(b['kind'], b['number'], b['title']) for b in labelled_blocks(md)]
[('definition', '2.1', 'Convex set'), ('algorithm', '3', 'Gradient descent')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### expertsmith.extract.lead_gist(markdown, `*`, max_words=25)

The opening sentence of `markdown`, cut to `max_words` words, markup removed.

The level-1 default: a lead baseline, honest about what it is (the
manifest records its method as `lead`), until an agent writes a gist.

```pycon
>>> lead_gist('# Title\n\nConvex sets are closed under intersection. More text.')
'Convex sets are closed under intersection.'
>>> lead_gist('Small examples in **C#** call `read_all`, see [the guide](http://x.org). More.')
'Small examples in C# call read_all, see the guide.'
>>> lead_gist('> A quoted _opening_ line [3](#ref-3). More.')
'A quoted opening line.'
>>> lead_gist('')
''
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### expertsmith.extract.references(markdown, `*`, title='')

Reference strings to resolve: bibliography entries, and identifiers cited anywhere.

In a part titled like a bibliography, every entry is kept whole (a string to
resolve against a catalogue, not to parse). Elsewhere only DOIs, arXiv ids
and URLs are kept. Each record is `{'text', 'doi', 'arxiv', 'url', 'line'}`.

```pycon
>>> md = '[1] A. Author. A paper. 2020. doi:10.1000/xyz123\n[2] B. Writer. arXiv:2101.00001\n'
>>> [(r['doi'], r['arxiv']) for r in references(md, title='References')]
[('10.1000/xyz123', ''), ('', '2101.00001')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)
