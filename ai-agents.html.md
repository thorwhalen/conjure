# For AI agents

`expertsmith` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `expertsmith`

Build an expert agent from a corpus with the `expertsmith` command: a book (PDF, EPUB, Markdown), an author’s articles or a folder of papers becomes a skill that answers from the text with anchored citations, the author’s positions with their hedges and conflicts, tested scripts for its formulas, its literature and the packages that implement its methods. Use on “make an expert agent from this book”, “bring the author to the table”, “turn these papers into a skill”, “build a persona agent of X from their writing”, “go deeper on the  agent”, “add this article to the agent”, and to answer from a bundle already built.

```bash
gh skill install thorwhalen/expertsmith expertsmith --agent claude-code
```

Source: [`expertsmith/data/skills/expertsmith`](https://github.com/thorwhalen/expertsmith/tree/HEAD/expertsmith/data/skills/expertsmith) (bundled with the pip package).

The bundled skills are also on disk after `pip install expertsmith`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Subagents

Subagents are Markdown files with a frontmatter (`name`, `description`, `tools`) and a system prompt as the body. Copy one into your project’s `.claude/agents/` (or your agent host’s equivalent) to delegate the task it describes.

### `expertsmith-worker`

Does one task of an expertsmith build (gists, claims, positions, glossary, formula scripts, literature, packages, persona or exam for one range of parts of a corpus), following the facet instructions named in its brief, and writes only the files that task names. Spawned by the `expertsmith` skill, one per task, several at once; give it the prompt `expertsmith brief <bundle> <task-id>` prints.

Source: [`expertsmith/data/agents/expertsmith-worker.md`](https://github.com/thorwhalen/expertsmith/tree/HEAD/expertsmith/data/agents/expertsmith-worker.md); tools: `Bash, Read, Write, Edit, Glob, Grep`.

## Instruction files

Files agents read before working in this repository.

- [`.claude/CLAUDE.md`](https://github.com/thorwhalen/expertsmith/tree/HEAD/.claude/CLAUDE.md): read by Claude Code

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/expertsmith/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`expertsmith.md`](https://thorwhalen.github.io/expertsmith/expertsmith.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/expertsmith/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)
