# Design: building expert agents from a corpus

*2026-12-15 · the design of the first version of `expertsmith`, from six research reports (R1 to R6, in [research/](research/)) and a review of the packages it builds on.*

## Summary and recommendation

`expertsmith` is a **compiler**: it turns a corpus into a **bundle**, a plain folder that is at once an Agent Skill, an MCP-servable corpus and, through a generated adapter, a Claude Code plugin. What it builds rests on five findings.

1. **The corpus is the SSOT; everything an agent reads is generated from it.** One machine layer (`corpus/`: section text, a map, extraction sidecars, anchored notes, positions) feeds the skill, the `AGENTS.md` entry point, the search index, the MCP tools and the Claude adapter. Vendors change the adapter surface monthly (Codex changed how it lists skills in a minor release; plugin fields keep arriving) [R4], so the adapter is generated into `dist/` and never edited by hand.
2. **One entry skill with flat references, not a skill per part.** The open Agent Skills format is the common denominator (Claude Code, the Claude apps and API, Codex and Gemini CLI all load it) and asks for references one level deep [R4]. A study of progressive disclosure found that a second routing level never helped and sometimes hurt [R4]. Each part of the source becomes one reference file, routed by a generated `index.md`. This is a deliberate reading of the spec's "skills per part": the parts are there, one level down, not as separate skills.
3. **Depth is two axes plus a manifest, and "go deeper" is a plan, not a rebuild.** A level (L0 extract, L1 map and gists, L2 anchored claims and positions, L3 notes, L4 cross-part synthesis) times a set of facets (extract, synopses, positions, glossary, formulas, literature, packages, exam). A content-hashed manifest records what exists per part, so going deeper computes the missing work like a build system and appends to it; lower layers are never regenerated [R6]. Default "medium-deep": L2 everywhere, L3 on core parts, with facets extract, synopses, claims, positions, glossary, persona and exam; about 0.6 million tokens per 400 pages (estimate) [R6].
4. **Faithfulness comes from anchors, not from the persona.** Persona prompts add no factual accuracy; distillation drops hedges and overgeneralises; models do not surface conflicts at query time unless they were recorded at build time [R3]. So every claim and position carries an anchor (section, page, quote of at most 25 words), keeps the source's own hedge, and links its conflicts (`conflicts_with`, with a kind: revision, scope, tension, contradiction, disagrees-with). Answers list conflicting positions side by side with dates and attribution; there is no consensus line [R3].
5. **Deterministic where it can be, agentic where judgement is needed.** Ingestion, sectioning, extraction of formulas, labelled blocks and references, lead-sentence gists, the search index, planning, linting and emission are code. Synopses, claims, positions, the author's reasoning moves, formula-to-script, literature and package cards and the exam are written by agents following shipped facet instructions, then validated by the lint before the manifest records them. Formula scripts are accepted only when a test's expected value comes from the source (a worked example, a table) or an independent route (SymPy, a reference library), never from the code under test [R2]. Literature and package cards hold nothing an LLM supplied from memory: every field is resolved and verified against an API or a registry [R5].

## What it builds on

| Part of the builder | Package | Used how |
|---|---|---|
| Ingestion to Markdown | [`dn`](https://github.com/thorwhalen/dn) (converters, ebooks, OCR, a Docling hook) | core dependency, behind the `reader=` seam |
| Sections and map | `dn.sections` (PDF bookmarks, headings, EPUB table of contents) | core |
| Formulas and labelled blocks | `markdown-it-py` with `mdit-py-plugins` (dollar math, amsmath) | core |
| Skill files | [`skill`](https://github.com/addaix/skill) (frontmatter, validation against the open specification) | core |
| Command line | `cw` | core |
| MCP | `py2mcp` | optional extra `[mcp]` |
| Author's style | [`penlike`](https://github.com/thorwhalen/penlike) (how an author writes) | later: style is a separate layer from positions |
| Fetching cited works | [`citeget`](https://github.com/thorwhalen/citeget) | later, open-access routes only |

## The six themes, in one line each

- **R1 ingestion.** Math survives only from structured sources (arXiv HTML or LaTeX, EPUB or HTML MathML through pandoc) or when a model reads the page; text-layer PDF extractors score about 7 of 10 on formulas. Default chain: structured source first, `dn` for PDFs with a math-density flag, the user's vision model or Docling with formula enrichment on flagged pages. Nougat, PyMuPDF4LLM, MinerU's weights and Marker's weights can never be core. arXiv's terms bar redistributing arXiv text. [R1]
- **R2 formulas to scripts.** No end-to-end system exists; paper-to-code benchmarks score low (best 4.6% on SciCode, 21% on PaperBench, 37% on ResearchCodeBench). The oracle is the weak point; take expected values from the source, verify with SymPy or a reference library and Hypothesis properties, label verified, plausible or unverified, and send only the oracle list to a person. [R2]
- **R3 persona and plurality.** No benchmark measures fidelity to an author's positions; the persona literature gives failure modes (drift within eight turns, agreeableness-linked sycophancy, poor abstention on post-boundary questions). Anchored position records, a reported voice by default, disclosure on by default, five cheap probes. [R3]
- **R4 the bundle.** Spec-only core skill; `scripts/` search plus an MCP server over the same corpus code; generated Claude layer; one skill-driven agent by default (multi-agent costs 3 to 10 times the tokens); prior-art book-to-skill tools ship no search tool, quote verifier or provenance. [R4]
- **R5 literature and packages.** Resolve, do not parse: searching with the raw reference string then validating beat parsing first (F1 0.963 vs 0.925). Crossref and OpenAlex, key-less, one expansion step with hard caps; packages verified on their registry, since LLMs invent package names. [R5]
- **R6 depth, growth, evaluation.** Levels times facets, a manifest keyed by input hashes and recipe, append-only deepening, and an exam shipped with each agent (closed-book, agent, extract-only arms; judges from a different model family; position and length bias controlled). [R6]

## Seams decided before the first commit

| # | Seam | v1 default (no new dependency) | Replacement it exists for |
|---|---|---|---|
| 1 | `reader=`: a source path to sections of Markdown | `dn`: PDF cut at its bookmarks (else per page), EPUB and HTML through `dn`, Markdown at its headings | R1's chain: arXiv HTML or e-print through pandoc, Docling formula enrichment, a vision model on flagged pages |
| 2 | `targets=`: which adapters `emit` writes | `("agents", "claude")`: the portable `AGENTS.md` beside the spec-only skill, and the Claude Code plugin | Codex and Gemini adapters (R4 section 7) |
| 3 | `executor=`: who does the tasks of one facet, as a batch (`executor(briefs, *, bundle, workers) -> results`; its job is to make the part files exist) | headless Claude Code (`claude -p`), each task's model tier, two workers (one for facets calling rate-limited APIs) | a batch runner over the API (half the cost for plain calls, R6), other agent CLIs |

Not seams yet: `layout=` (how one skill's `references/` is laid out; one skill per part would need the layout to own `skills/` and the adapters to loop over the skills it returns, so it is not declared a seam until that is built). Not seams, on purpose: the search engine (stdlib SQLite FTS5, the same code in the bundle's script, the CLI and the MCP server), the bundle store (a folder), templates (small functions), the line formats (one module, `expertsmith.anchors`).

Surfaces: the command line (`cw` over `expertsmith.tools`), the shipped `expertsmith` skill and its `expertsmith-worker` subagent for the agent doing the building, and in each built bundle a standard-library script plus `expertsmith serve` for MCP. HTTP and a frontend: not needed.

## Several books: the partition step

`expertsmith.partitioning` proposes a set of experts from a **shelf** of chapter notes, before any bundle is built: an agent labels every chapter (one primary and at most two secondary subjects, with evidence), code groups the labels (not the chapters) by average-link agglomeration on the Jaccard overlap of their chapter sets (or, with `similarity="words"`, on the TF-IDF cosine of what their chapters say: `expertsmith.similarity`, whose `vectorize=` is where an embedding model goes), takes the largest number of experts that still covers every chapter with enough material each, gives each chapter one home and references elsewhere, and scores the per-book and per-author cuts as baselines; an agent names and scopes the experts, and a person accepts them in `experts.json` (decisions), which is kept apart from the computed `plan.json` so a rerun never loses them, and accepting an expert freezes its home chapters there (`freeze_accepted`). Every decided home is a pin (`Pins`) that goes into the grouping itself: pinned experts are clusters given in advance and never joined to each other, so a rerun after new books groups only the other chapters. Only labels that are some chapter's primary subject are grouped, so every expert has a home chapter; one that is only ever secondary (safety, say) follows the chapters that have it. The sweep and its feasibility describe the experts that are built. The agent steps run through the same `executor=` seam as `deepen`. `expertsmith.assemble` joins an accepted expert to its chapter files (through the `parts.json` of each split), and `build --plan --expert` makes its bundle: a source per chapter, so attribution, rights and anchors stay those of each book. `expertsmith gather` then brings the files themselves into the bundle's `sources/`, by copy, link or move. It is a step of its own, because it can stop halfway (a full disk) and has to go on from there: it finds each file by the name and hash the build recorded, never writes over a file, and swaps an original for a link in one rename once its copy is on the disk and checked. Research: [r7 synthesis](research/r7-partition-synthesis.md), with [r7a](research/r7a-chapter-labelling-taxonomy.md), [r7b](research/r7b-grouping-into-experts.md) and [r7c](research/r7c-specialist-agents-routing.md).

`expertsmith.routing` says which expert to ask. Its text (each accepted expert's name, scope, "not for" line and examples) is the body of a small roster skill, and it is also all that the router sees in the **routing test**: an agent writes questions from the chapter notes without seeing the experts, another agent assigns each question to at most three experts from the roster alone, in a folder of its own away from the shelf, and code scores the result against the plan: the share whose first expert, or any chosen one, holds the chapter, next to a blind pick; coverage for questions that need two chapters; and which experts are taken for each other. It refuses to score a run that failed, or when the descriptions or the questions changed since; a question about a chapter that no expert holds is listed and not scored. The research names three arms to compare (themes, one expert per book, one agent with search over everything) [r7c]; only the plan as it stands is routed today, and no threshold is claimed.

## Rights

A bundle carries the source's extracted text by default, because answers are better when the agent reads the text. `expertsmith check-release` refuses a bundle that carries text whose rights are not declared open (public domain, CC0, CC BY, CC BY-SA, own work), and names the three ways out: declare the rights, rebuild with `--no-text`, or pass `--allow-text` and take responsibility. It never strips text silently. It also holds a bundle whose agent speaks as the author (`voice=first`) until the author's consent, or their death, is recorded (`expertsmith consent`). `NOTICE.md` lists every source with its rights, the attribution, licence link and note of changes that Creative Commons sources require, and the voice.

## Open questions

- Whether the default voice should be first person for a single-author corpus. R3's evidence argues for reported voice, with first person as an opt-in that always carries a simulation banner; v1 follows R3.
- Measured accuracy of Claude on math-heavy PDF pages (R1 found no published figure).
- The exam's judge model and its calibration set: designed in R6, not built in v1.

## REFERENCES

[R1] [Math-preserving ingestion to Markdown — research](research/r1-math-preserving-ingestion.md) (read)
[R2] [From formulas to tested scripts — research](research/r2-formula-to-tested-script.md) (read)
[R3] [Author agents: positions, persona and plurality — research](research/r3-persona-positions-plurality.md) (read)
[R4] [Packaging an expert agent: skills, MCP and a Claude adapter — research](research/r4-bundle-skills-mcp-adapter.md) (read)
[R5] [Wider literature and third-party packages — research](research/r5-literature-and-packages.md) (read)
[R6] [Depth, growth and evaluation of corpus-built agents — research](research/r6-depth-growth-evaluation.md) (read)
