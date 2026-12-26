# expertsmith

Build expert agents from a corpus.

`expertsmith` turns a book, an author’s articles or a set of papers into a
**bundle**: a folder that is an Agent Skill (portable across agents), a corpus
servable over MCP, and, through a generated adapter, a Claude Code plugin.

```pycon
>>> from expertsmith import build, search
>>> build('book.pdf', out='book-expert', author='A. Author', year='2009')
>>> search('book-expert', 'what is a convex set')
```

The deterministic half (reading, extracting, indexing, emitting) runs in code; the
judgement half (synopses, claims, positions, scripts, literature, the exam) is
planned as tasks (`plan`) and done by agents (`deepen`, or the shipped
`expertsmith` skill), then checked by `lint` before `emit` folds it in.

Imports are light: the line formats in [`expertsmith.anchors`](expertsmith.anchors.html.md#module-expertsmith.anchors) and the runtime in
[`expertsmith.runtime`](expertsmith.runtime.html.md#module-expertsmith.runtime) use the standard library only.

### Modules

| [`anchors`](expertsmith.anchors.html.md#module-expertsmith.anchors)               | The line formats of anchored notes, and the pure checks that keep them honest.                    |
|---------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------|
| [`assemble`](expertsmith.assemble.html.md#module-expertsmith.assemble)             | From one expert of a partition plan to the sources of its bundle.                                 |
| [`base`](expertsmith.base.html.md#module-expertsmith.base)                     | The bundle on disk: its layout, its manifest, and the small helpers every stage shares.           |
| [`corpus`](expertsmith.corpus.html.md#module-expertsmith.corpus)                 | Put a source into a bundle: read it, store its parts, extract level 0, record it.                 |
| [`depth`](expertsmith.depth.html.md#module-expertsmith.depth)                   | How deep a build goes, and the plan that takes a bundle deeper.                                   |
| [`emit`](expertsmith.emit.html.md#expertsmith.emit)(bundle, \*[, targets])     | Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.                      |
| [`executors`](expertsmith.executors.html.md#module-expertsmith.executors)           | Who does the judgement work of a plan: the `executor=` seam of `expertsmith deepen`.              |
| [`extract`](expertsmith.extract.html.md#module-expertsmith.extract)               | Level 0: what can be extracted from a part's Markdown without judgement.                          |
| [`ingest`](expertsmith.ingest.html.md#module-expertsmith.ingest)                 | Read a source into parts: the `reader` seam and its default, built on `dn`.                       |
| [`lint`](expertsmith.lint.html.md#expertsmith.lint)(bundle)                    | Check every agent-written layer against the text: anchors, quotes, positions, links.              |
| [`mcp`](expertsmith.mcp.html.md#module-expertsmith.mcp)                       | A built agent's corpus as an MCP server (`expertsmith serve <bundle>`; needs `expertsmith[mcp]`). |
| [`merge`](expertsmith.merge.html.md#expertsmith.merge)(bundle, \*[, by])        | Fold the part files agents wrote into the bundle's layers and record them.                        |
| [`originals`](expertsmith.originals.html.md#module-expertsmith.originals)           | The files a bundle was read from, brought into its `sources/` folder.                             |
| [`partitioning`](expertsmith.partitioning.html.md#module-expertsmith.partitioning)     | Propose a set of experts from the chapter notes of several books: the partition step.             |
| [`rights`](expertsmith.rights.html.md#expertsmith.rights)(bundle, source, value) | Declare a source's rights (`public-domain`, `cc-by`, `own-work`, .                                |
| [`routing`](expertsmith.routing.html.md#module-expertsmith.routing)               | Which expert to ask: the roster of a partition, and the test of routing by it.                    |
| [`runtime`](expertsmith.runtime.html.md#module-expertsmith.runtime)               | The built agent's corpus tools: search, open, outline, positions, quote check.                    |
| [`similarity`](expertsmith.similarity.html.md#module-expertsmith.similarity)         | How alike two subjects are: what the partition step groups labels by.                             |
| [`split`](expertsmith.split.html.md#module-expertsmith.split)                   | Split a book's PDF into one PDF per chapter, each under a size cap.                               |
| [`tools`](expertsmith.tools.html.md#module-expertsmith.tools)                   | The verbs of `expertsmith`: the single list every surface is built from.                          |
