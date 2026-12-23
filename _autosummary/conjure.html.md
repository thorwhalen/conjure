# conjure

Build expert agents from a corpus.

`conjure` turns a book, an author’s articles or a set of papers into a
**bundle**: a folder that is an Agent Skill (portable across agents), a corpus
servable over MCP, and, through a generated adapter, a Claude Code plugin.

```pycon
>>> from conjure import build, search
>>> build('book.pdf', out='book-expert', author='A. Author', year='2009')
>>> search('book-expert', 'what is a convex set')
```

The deterministic half (reading, extracting, indexing, emitting) runs in code; the
judgement half (synopses, claims, positions, scripts, literature, the exam) is
planned as tasks (`plan`) and done by agents (`deepen`, or the shipped
`conjure` skill), then checked by `lint` before `emit` folds it in.

Imports are light: the line formats in [`conjure.anchors`](conjure.anchors.html.md#module-conjure.anchors) and the runtime in
[`conjure.runtime`](conjure.runtime.html.md#module-conjure.runtime) use the standard library only.

### Modules

| [`anchors`](conjure.anchors.html.md#module-conjure.anchors)               | The line formats of anchored notes, and the pure checks that keep them honest.            |
|-----------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| [`assemble`](conjure.assemble.html.md#module-conjure.assemble)             | From one expert of a partition plan to the sources of its bundle.                         |
| [`base`](conjure.base.html.md#module-conjure.base)                     | The bundle on disk: its layout, its manifest, and the small helpers every stage shares.   |
| [`corpus`](conjure.corpus.html.md#module-conjure.corpus)                 | Put a source into a bundle: read it, store its parts, extract level 0, record it.         |
| [`depth`](conjure.depth.html.md#module-conjure.depth)                   | How deep a build goes, and the plan that takes a bundle deeper.                           |
| [`emit`](conjure.emit.html.md#conjure.emit)(bundle, \*[, targets])     | Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.              |
| [`executors`](conjure.executors.html.md#module-conjure.executors)           | Who does the judgement work of a plan: the `executor=` seam of `conjure deepen`.          |
| [`extract`](conjure.extract.html.md#module-conjure.extract)               | Level 0: what can be extracted from a part's Markdown without judgement.                  |
| [`ingest`](conjure.ingest.html.md#module-conjure.ingest)                 | Read a source into parts: the `reader` seam and its default, built on `dn`.               |
| [`lint`](conjure.lint.html.md#conjure.lint)(bundle)                    | Check every agent-written layer against the text: anchors, quotes, positions, links.      |
| [`mcp`](conjure.mcp.html.md#module-conjure.mcp)                       | A built agent's corpus as an MCP server (`conjure serve <bundle>`; needs `conjure[mcp]`). |
| [`merge`](conjure.merge.html.md#conjure.merge)(bundle, \*[, by])        | Fold the part files agents wrote into the bundle's layers and record them.                |
| [`originals`](conjure.originals.html.md#module-conjure.originals)           | The files a bundle was read from, brought into its `sources/` folder.                     |
| [`partitioning`](conjure.partitioning.html.md#module-conjure.partitioning)     | Propose a set of experts from the chapter notes of several books: the partition step.     |
| [`rights`](conjure.rights.html.md#conjure.rights)(bundle, source, value) | Declare a source's rights (`public-domain`, `cc-by`, `own-work`, .                        |
| [`routing`](conjure.routing.html.md#module-conjure.routing)               | Which expert to ask: the roster of a partition, and the test of routing by it.            |
| [`runtime`](conjure.runtime.html.md#module-conjure.runtime)               | The built agent's corpus tools: search, open, outline, positions, quote check.            |
| [`similarity`](conjure.similarity.html.md#module-conjure.similarity)         | How alike two subjects are: what the partition step groups labels by.                     |
| [`split`](conjure.split.html.md#module-conjure.split)                   | Split a book's PDF into one PDF per chapter, each under a size cap.                       |
| [`tools`](conjure.tools.html.md#module-conjure.tools)                   | The verbs of `conjure`: the single list every surface is built from.                      |
