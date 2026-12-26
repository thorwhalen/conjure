# Packaging an expert agent: skills, MCP and a Claude adapter — research

Date: 2026-12-15. Theme R4 for `expertsmith` (a public Python package that builds an expert agent from a corpus: a book, an author's articles, papers). About 11 web searches and 30 page fetches were used. Every reference carries a mark: (read) the page was fetched this session, and what I report is what the fetch tool's summariser returned, so quotes are as returned; (abstract) only an abstract or landing page; (secondary: via [n]) known from a search-result summary or another source, not opened; (memory, unverified). Where a claim rests on a source not marked (read), the sentence says so. Estimates are labelled "estimate". Not run: a search on Gemini Gems and custom-GPT knowledge-file limits (the one search that asked returned only NotebookLM pages), and a primary Cursor skills page (the address redirected to an unrelated domain, which I did not follow).

## Summary and recommendation

1. **Build one portable bundle and treat every agent product as an adapter.** The open Agent Skills format is now the common denominator: `SKILL.md` with `name` and `description`, optional `scripts/`, `references/`, `assets/`, a 500-line body guideline, and roughly 100-token metadata, under 5,000-token body, files on demand [1]. Claude Code, the Claude apps and API, OpenAI Codex and Gemini CLI all document loading it [2][3][5][6]; Cursor, GitHub Copilot and many others are reported to as well, but only in aggregator pages I did not open (secondary: via [7]). `AGENTS.md` is the matching portable plain-Markdown instruction file, now stewarded by a Linux Foundation project [8].
2. **Make the corpus a machine layer that is not a skill**: `sections.jsonl` plus a full-text index plus a small positions file. Expose it three ways from the same code: a `scripts/` CLI inside the skill (works in every skills-capable agent and in Claude's API sandbox, which has no network [3]), an MCP server with four to six tools (works in any MCP client), and a Python API. MCP tools are model-controlled, resources application-driven, prompts user-controlled [15][16][17], so the search and open-section functions must be tools, with resources and prompts only as extras.
3. **Keep the Claude-specific part thin and generated**: a subagent file, a `plugin.json` plus marketplace entry, an `.mcp.json`, optional hooks, and an optional API runtime that sends sections as citable documents with prompt-cache breakpoints. Claude Code accepts extra skill fields that claude.ai and the Skills API reject [2], plugin-shipped subagents have their `hooks`, `mcpServers` and `permissionMode` ignored [9], and Citations cannot be combined with structured outputs [14]. Each of these is a reason to generate the Claude layer from the core rather than author in it.
4. **Default to one skill-driven agent, not a team.** Multi-agent costs 3 to 10 times the tokens [22] (15 times in Anthropic's research system [21]); sequential tasks degrade under multi-agent in one study (secondary: via search summary of [25]); and a progressive-disclosure study found a second routing level never helped and sometimes hurt [26]. Ship subagents only where they earn it: a read-only quote verifier (independent check, compact return) and a deep-read worker for output over about 1,000 tokens [22].
5. **For one book, the evidence does not crown one method.** A flat skill (one index, files on demand) matched or beat raw file navigation on single books with two of three harnesses and added nothing under the third; the advantage grows with several books [26]. Passing the whole novel in context beat both RAG variants by a large margin in one benchmark whose texts exceed 250k tokens (abstract only) [27], while an older comparison found retrieval and full context equal in accuracy at half the cost (secondary: via search summary [29]). Recommendation: default to flat skill plus exact-text search tool; offer a full-context mode (cached prefix) for corpora under roughly 150k tokens (estimate); evaluate both on the user's questions rather than trust any published ranking.
6. **Prior art is thin on the parts that matter.** Several tools turn books or docs into skills (book-to-skill, Skill Seekers, naoh, wiki-pattern skills). They produce a skill folder with chapter or reference files; the one whose README I read states accuracy is not yet measured [35]. None that I found ships an MCP search server with citation-ready locators, a quote verifier, provenance and licence handling, or an adapter split. Those are expertsmith's differentiators.
7. **Not asked, but important**: copyright and licence of the corpus text inside a published bundle (decide per source, default to pointer-plus-short-quote for in-copyright works); skills are software and need an audit posture [3]; the corpus is untrusted data inside tool results (prompt-injection surface); skills do not sync across Claude surfaces and Skills are not zero-data-retention eligible [3]; the skill description may not even be shown (Codex 0.176.0 omits descriptions from its initial list by default, so the `name` must say what the skill is for [5]).

A concrete folder tree is in section 7.

## 1. The Agent Skills format, late 2026

**The spec.** The open specification lives at agentskills.io, with the reference validator `skills-ref validate` and a repository under an Apache-2.0 licence (repository metadata read through the GitHub API) [1][41]. A skill is a directory containing `SKILL.md`. Required frontmatter: `name` (1 to 64 characters, lowercase letters, digits and hyphens, no leading, trailing or double hyphen, must equal the directory name) and `description` (1 to 1024 characters, should say what the skill does and when to use it). Optional: `license`, `compatibility` (up to 500 characters), `metadata` (string-to-string map), `allowed-tools` (experimental, space-separated) [1].

**Size and disclosure.** The spec's three tiers: metadata about 100 tokens per skill loaded at startup; body under 5,000 tokens recommended, loaded on activation; resources loaded only when needed. `SKILL.md` under 500 lines, file references one level deep, small focused reference files [1]. Anthropic's platform documentation states the same three levels and adds that scripts are executed through bash and only their output enters context [3]. Anthropic's engineering post adds: split mutually exclusive or rarely combined paths into separate files, make clear whether the agent should run a script or read it, and watch real usage and tune `name` and `description` first [4].

**Who loads it, and the differences** (mark per row):

| Agent | What I verified | Differences worth designing for |
|---|---|---|
| Claude Code | Full docs read [2]. Skills in `~/.claude/skills`, `.claude/skills`, plugins, `--add-dir` | Accepts many more fields than the spec: `when_to_use`, `disable-model-invocation`, `user-invocable`, `disallowed-tools`, `model`, `effort`, `context: fork`, `agent`, `hooks`, `paths`, `shell`, plus `${CLAUDE_SKILL_DIR}` substitution and dynamic `` !`cmd` `` injection. Description plus `when_to_use` truncated at 1,536 characters in the listing [2] |
| Claude apps and API | Overview page read [3] | claude.ai and Skills API uploads must use only spec fields or the upload fails with an unexpected-key error [2]. API skills run in a code-execution container with no network and no runtime package install [3]. Custom skills do not sync across surfaces [3]. Names may not contain the reserved words `anthropic` or `claude` [3] |
| OpenAI Codex | Docs read (address redirected to learn.chatgpt.com) [5] | Repo `.agents/skills`, user `$HOME/.agents/skills`, admin `/etc/codex/skills`. Optional `agents/openai.yaml` for UI metadata, `allow_implicit_invocation: false` and tool dependencies. The name-and-location list is capped at 2% of the context window (8,000 characters if unknown). From CLI 0.176.0 descriptions are omitted from the initial list by default, so implicit triggering leans on the name [5] |
| Gemini CLI | Docs read [6] | Name and description go in the system prompt; the model calls an `activate_skill` tool; the user sees a consent prompt; the skill directory is added to allowed paths. Locations `~/.gemini/skills` or `~/.agents/skills`, workspace `.gemini/skills` or `.agents/skills`. The page does not list frontmatter differences [6] |
| Cursor, GitHub Copilot, others | Not verified. Aggregator pages say 26 to 32+ tools read the format, give Copilot `.github/skills/`, and disagree on whether Cursor reads it natively or adapts it into rules (secondary: via [7]) | Treat as "reads SKILL.md" until checked against each vendor's page. A third-party installer CLI under an MIT licence targets many agents (repository metadata read through the GitHub API) [40] |

The shared path `.agents/skills/` appears in the Codex and Gemini docs [5][6], which makes it the best neutral install target; `.claude/skills/` remains Claude's.

**Passive versus invoked knowledge.** A vendor eval found that for knowledge the model lacks, an always-present compressed index in `AGENTS.md` (about 8 KB) reached 100%, a skill used by default 53% (the same as no docs; the skill was never invoked in 56% of cases), and a skill with explicit instructions 79%. One framework, the authors' own suite, no case counts reported [32]. Implication: put the short routing index where it is always read (the persona and index in the skill description and body, plus an `AGENTS.md` for tools that load it), not only behind a trigger.

**AGENTS.md.** Plain Markdown, no required fields, at the repo root, nearest file wins, maintained by the Agentic AI Foundation under the Linux Foundation, and read by Codex, Gemini CLI, Cursor, Copilot's coding agent, Aider, Zed and others [8]. The page says nothing about skills [8]. Claude Code reads `CLAUDE.md`, not `AGENTS.md`; I did not verify whether it now also reads `AGENTS.md` (memory, unverified), so the Claude adapter should emit a `CLAUDE.md` that imports or repeats it.

## 2. Claude-specific extras worth an adapter

- **Subagent files.** Markdown with YAML frontmatter, body is the system prompt. Required: `name`, `description`. Optional: `tools`, `disallowedTools`, `model` (`sonnet`, `opus`, `haiku`, `fable`, a full id, or `inherit`), `permissionMode`, `maxTurns`, `skills` (full content preloaded at startup), `mcpServers`, `hooks`, `memory` (`user`, `project`, `local`), `effort`, `isolation`, `background`, `omitClaudeMd`, `color`. Locations by priority: managed, `--agents`, `.claude/agents/`, `~/.claude/agents/`, plugin `agents/`. Plugin subagents are namespaced `plugin:name` and have `hooks`, `mcpServers` and `permissionMode` ignored; ship those at plugin level or copy the file into `.claude/agents/`. Subagents cannot spawn beyond depth three by default; at least 20 run concurrently; a warning appears when custom-agent descriptions exceed about 15,000 tokens [9]. Whole session as a subagent: `claude --agent <name>` [9]. This is the "single entry point" mechanism: the user talks to one named expert.
- **Plugins and marketplaces.** `.claude-plugin/plugin.json` at the plugin root; only `name` is required; kebab-case; every component namespaced under it. Default layout: `skills/`, `agents/`, `commands/`, `hooks/hooks.json`, `.mcp.json`, `bin/` (on PATH), `monitors/`, and a `userConfig` block that prompts for values with `sensitive` masking. Component paths must start with `./`, stay inside the plugin root and exist. `${CLAUDE_PLUGIN_ROOT}` (changes on update) and `${CLAUDE_PLUGIN_DATA}` (persistent) are the path variables; a `CLAUDE.md` at the plugin root is not loaded; names starting `claude-` or `anthropic-` are rejected by `claude plugin validate`; claude.ai and Cowork do not install a plugin that has a top-level `bin/` [10]. A marketplace is a repo with `.claude-plugin/marketplace.json` (`name`, `owner`, `plugins[]` with `name` and `source`); sources: relative path, `github`, `git-subdir`, `url`, `archive`, `npm`, `command`; users run `claude plugin marketplace add <owner>/<repo>` then `claude plugin install <plugin>@<marketplace>` [11]. `claude plugin validate` is the CI check [10][11].
- **Hooks.** 34 events and five handler types (`command`, `http`, `mcp_tool`, `prompt`, `agent`); `SessionStart` and `UserPromptSubmit` can inject `additionalContext`, which arrives as a system reminder, and the docs recommend factual statements over imperatives [12]. Use: a `SessionStart` hook that injects the one-paragraph persona and corpus manifest, so the always-present index does not depend on skill triggering (see the Vercel result above [32]). Optional, since it is not portable.
- **Prompt-caching layout.** Prefix order is tools, then system, then messages; a breakpoint caches everything before and including its block; up to 4 explicit breakpoints; each checks back up to 20 blocks; default TTL 5 minutes (refreshed on read), optional 1 hour at a higher write price. Multipliers on base input price: write 1.25x (5 minutes) or 2x (1 hour), read 0.1x, and 0.05x on Opus 5.5 and Sonnet 5.5. Minimum cacheable length is 512 tokens for the 5.x models listed, up to 4,096 for some older ones. Changing tool definitions invalidates everything; toggling citations invalidates the tools level [13]. So: static persona, then position index, then (optional) full text first; breakpoint on the last static block; per-question material after it; keep tool lists byte-stable and in deterministic order, which the MCP spec now recommends for exactly this reason [15]. A deferred tool cannot carry `cache_control` [19].
- **Citations API.** Pass sources as `document` blocks (plain text chunked into sentences, PDF, or custom content where each block you supply is one citable chunk); the response carries `char_location`, `page_location` or `content_block_location` pointers with `cited_text`. `cited_text` does not count toward output tokens, pointers are guaranteed valid, and enabling it slightly raises input tokens. Citations cannot be combined with structured outputs (HTTP 400). The page also names `search_result` blocks as a citable source type; I did not read that part in detail [14]. For expertsmith the natural unit is custom-content documents with one section per block, so a citation resolves to a section id the MCP `open_section` tool can also resolve. This exists only on the API path; Claude Code does not expose it, so the in-agent grounding rule must be a text convention (section id plus a short quote), checkable by a `verify_quote` tool.

## 3. MCP server design for one corpus

**Which primitive.** Tools: model-controlled, discovered and invoked by the model, with `inputSchema`, optional `outputSchema` and `structuredContent`, errors returned as `isError: true` results so the model can self-correct [15]. Resources: application-driven, URI-addressed, templates with `{vars}`, annotations (`audience`, `priority`, `lastModified`), subscriptions; the host decides how to include them [16]. Prompts: user-controlled templates, typically slash commands, with arguments and optional embedded resources [17]. A tool may return `resource_link` items [15]. Consequence: do not hide the corpus behind resources (many hosts do not auto-read them); make tools the working interface, return resource links for follow-up, and use prompts for user-chosen modes ("answer as the author", "steelman the opposing view").

**Tool set** (my design, derived from [15][18][19]):

| Tool | Purpose | Notes |
|---|---|---|
| `corpus_search(query, scope?, limit?, response_format?)` | BM25 plus optional embeddings over sections | Returns section id, title, locator (chapter, page, anchor), 1 to 3 short snippets, score. `response_format: concise\|detailed` after [18] |
| `corpus_open(section_id, start?, end?)` | Read a section or a range | Paginated; returns text plus citation locator and edition |
| `corpus_outline(scope?)` | Table of contents with ids | The "list positions" navigation aid |
| `corpus_positions(topic?)` | The author's stated positions, each with anchors, hedges, conflicts | Derived layer; always points back to sections |
| `corpus_verify_quote(quote)` | Locate an exact or near-exact quote and return where | Mechanical anti-fabrication check |
| `corpus_info()` | Edition, sources, licence, build date, what is not covered | Cheap; lets the agent state limits |

Namespacing with a shared prefix follows Anthropic's guidance, which also says to consolidate around workflows, resolve opaque ids into names, paginate and truncate with sensible defaults (Claude Code limits tool responses to 25,000 tokens by default), write descriptions as for a new hire, and iterate with transcript-based evals [18].

**Tool-count limits.** Anthropic's tool-search documentation says selection accuracy degrades beyond 30 to 50 available tools, recommends tool search at 10 or more tools, and reports a five-server setup costing about 55k tokens of definitions; it advises keeping the 3 to 5 most used tools non-deferred [19]. Anthropic's multi-agent guidance cites "often 20+" tools as a reason to specialise [22]. RAG-MCP reports tool-selection accuracy of 43.13% with retrieval against 13.62% baseline (abstract only; the abstract does not give the accuracy-versus-count curve) [20]. Platform caps of 40 tools in Cursor and 128 in OpenAI's API are reported only in blog posts (secondary: via search summary, unverified). A single-corpus server with 6 tools is far below every threshold; the number that matters is the total across all servers the user has connected, so keep expertsmith's server small and its tool names prefixed. Estimate: 6 tools at about 150 tokens each is under 1,000 tokens.

## 4. Single entry point with a team behind it

What the evidence says:

- Anthropic's research system (Opus lead, Sonnet subagents) beat single-agent Opus by 90.2% on its internal research eval, but used about 15 times the tokens of chat; it names tasks with shared context or many dependencies, and most coding tasks, as poor fits [21]. Anthropic's January 2026 guidance gives three cases where multi-agent wins (context protection for subtasks emitting over about 1,000 tokens of mostly irrelevant output, parallel exploration, specialisation when tools exceed about 20), a 3 to 10 times token overhead, and "start with the simplest approach that works" [22].
- A study across 180 configurations reports that every multi-agent variant lowered performance by 39 to 70% on a sequential planning benchmark while centralised coordination helped a parallelisable finance task by about 80.8%, and independent agents amplified errors up to 17.2 times (secondary: via search summary of [25]; I did not open the paper).
- Compiling a multi-agent system into a single agent with a skill library gave similar accuracy with fewer tokens in preliminary tests, but skill selection falls off sharply past a critical library size and semantic confusability matters more than size (abstract only) [23]. A follow-up found that distilled "pipeline guidance" helps method selection (+19.6 points) but hurt numerical error (−10.3 points) on causal-estimation tasks (abstract only) [24].
- In a skills-pack study, a second routing level never helped and sometimes lowered accuracy sharply [26].

Inference for expertsmith: a Q&A expert is mostly sequential (retrieve, read, answer), so one agent with a flat skill is the default. The "team behind it" should be a small, optional set with distinct jobs: (a) `verifier`, read-only, tools limited to `corpus_verify_quote` and `corpus_open`, returns pass or fail per quote (independent verification, tiny return); (b) `deep-reader`, for questions that need reading many sections and returning a 100-token synthesis with ids (context isolation, per [22]); (c) for multi-author or multi-book bundles, one subagent per source for parallel comparison. The entry point stays one named subagent file (`claude --agent`) or one skill. The user never has to know the team exists, which is also what keeps the description budget small [9].

## 5. One book or one author: which method answers best

| Method | Evidence | Cost evidence | Fits expertsmith as |
|---|---|---|---|
| Whole text in context | On novels averaging over 250k tokens, the full text beat naive and agentic RAG by a large margin; most models struggle at that length, Gemini 2.5 Pro the exception (abstract only) [27]. On book-level true/false claims, the best model scored 55.8%, with 59.8% on retrieval-type claims and 41.6% on global-reasoning claims (secondary: via search summary of the NoCha paper [30]) | A June 2026 preprint is reported to give about 26 times RAG's per-query tokens for long context (secondary: via search summary, paper not opened [28]). An older comparison reports 67.89 accuracy with retrieval at about 52.8 USD versus 67.81 with the whole novel at about 99.8 USD (secondary: via search summary, source paper not identified [29]) | A mode, for small corpora, with a cached prefix |
| Classic RAG | A benchmark comparing RAG and long context found the winner depends on model size and context length, with a 3.68% RAG edge in one setting (secondary: via search summary [31]) | Cheapest | The fallback index inside `corpus_search`, not the product |
| Agentic search over files (grep, open, read) | Agentic RAG fixed naive RAG's retrieval bottleneck on novels (abstract only) [27]. I found no head-to-head comparison | Tool-call overhead | The base behaviour of the skill and MCP |
| Skills with progressive disclosure | Flat pack (one `SKILL.md` indexing chunk files) on a single book: Claude Code with a small model 0.745 to 0.867 on one multiple-choice task versus raw navigation; Codex no gain; hierarchical never beat flat and collapsed in one harness (0.913 to 0.640). With 20 books, raw navigation on one QA task fell to 0.257 where flat held 0.462 [26]. Authors: "Progressive disclosure buys context, not intelligence" [26] | At 20 books, about 68.3M tokens per question raw versus about 32.5M flat, uncached upper bounds [26] | Default packaging |
| Compiled wiki (Karpathy) | The author reports the index alone works to about 100 sources and several hundred pages; the gist presents no measured accuracy [33] | Ingest cost up front, cheap queries | Optional "positions" layer, never a replacement for source text |

Reading across rows: the studies measure different things (novel plot questions, true/false claims, a benchmark with chunked books), the harnesses and models differ, and two of the rows come only from search summaries. Safe conclusions: (1) for one book the packaging matters less than the harness, so expertsmith should ship its own search and open tools instead of relying on a harness's file navigation; (2) retrieval or progressive disclosure wins on cost and scales to many books, full context may win on whole-book global questions; (3) keep original text retrievable under any summary layer.

Cost estimate for a full-context mode (my arithmetic, not a measured result): a 100,000-word book is roughly 130k tokens (assuming 1.3 tokens per word). With Sonnet 5.5, a cache read costs 0.05x base input price, so about 6.5k token-equivalents per question while the cache is warm, against about 162k for each 5-minute write (1.25x) when it is cold [13]. It is cheap in a burst of questions and expensive for sporadic ones, where a 1-hour TTL (2x write) helps. The cache breaks if the tool list or system prompt changes [13].

## 6. Prior art and competitors

| Tool | What it produces | Gets right | Gets wrong or leaves open | Licence |
|---|---|---|---|---|
| book-to-skill (virgiliojr94) | `SKILL.md` with mental models and a chapter index, `chapters/chNN-*.md`, `glossary.md`, `patterns.md`, `cheatsheet.md`; a deterministic extractor feeds a spec-driven generator; reads PDF, EPUB, DOCX, MOBI and more; targets Claude Code, Copilot CLI, Amp, Codex and others (read) [35] | Chapter files on demand; honest limits (scanned PDFs, extraction quality); says generated skills are synthesised notes designed not to copy raw passages and discourages redistributing skills of copyrighted works | Its README says answer accuracy is not measured and the token comparison assumes about 5,000 tokens for the skill rather than measuring it; no search tool, no quote check, no citation locators [35]. About 40k stars and last push 2026-12-13 per the GitHub API | MIT (code only; not the books) [35] |
| Skill Seekers (yusufkaraaslan) | `SKILL.md`, `references/`, `scripts/`; with `--index`, a SQLite `index.db` and `search.py`; packages to 23 targets including Claude, Gemini, OpenAI, LangChain, LlamaIndex and several vector stores; sources include doc sites, repos, PDFs, EPUB, video, OpenAPI; an MCP server (read) [34] | Multi-source, a local search script, many export targets | The page does not say how `SKILL.md` size is controlled or how content is split; AI enhancement depends on external agents and costs; some features unreleased [34]. About 15.5k stars, pushed 2026-12-15 per the GitHub API. A third-party registry scored one of its derived skills 42% on a best-practice quality check (secondary: via search summary) | MIT [34] |
| naoh (PyPI) | Turns a PDF, Markdown or DOCX book into a Claude Code skill; a no-API skill mode and a provider-agnostic API mode | Two modes | Not examined beyond package metadata | MIT (PyPI metadata, read) [36] |
| book2skills, book-distill, skill-from-book | Distil practical or technical books into skills or reference files | book-distill's page carries a note that the user is responsible for rights to any book distilled | Not opened (secondary: via search summary) [37] | book2skills MIT per GitHub API; others not checked |
| Karpathy-style LLM wiki implementations (Astro-Han/karpathy-llm-wiki and about ten more) | Skills or plugins that build and maintain a Markdown wiki from raw sources, with ingest, query and lint workflows | Raw layer immutable, index and log, periodic lint [33] | Concept pages that merge sources let one error propagate (a critique I have only second-hand, secondary: via [33]); no source-anchored hedges. Astro-Han's repo is MIT, about 2.9k stars, last push 2026-07-23 (GitHub API); the rest were not opened [38] | Mostly MIT or unstated |
| NotebookLM | A hosted notebook over uploaded sources, with chat, citations and generated audio and other outputs | Zero build effort; Google's help page lists 100 notebooks, 50 sources each, 500,000 words per source, 200 MB per upload; paid tiers differ and secondary guides disagree on the numbers (secondary: via search summary of [39]) | Closed, not portable to other agents, not scriptable as a skill; I did not verify its export options | Proprietary service |
| Custom GPTs and Gems from files | Hosted assistants with uploaded knowledge files | Easy for a single reader | Limits not verified (search returned nothing on them); not portable | Proprietary |

What they collectively get right: split the book into chapter-sized files, keep `SKILL.md` as an index, run a deterministic extractor before the model. What they leave open, and where expertsmith can differ: a measured answer-quality evaluation, exact-text retrieval and quote verification, provenance (edition, hashes, build parameters), licence-aware output, an adapter split so the same bundle serves Claude and other agents, and an MCP surface. The wiki pattern's concern about error propagation and the general risk that LLM summaries drop hedges argue for derived layers that are always anchored to source sections.

## 7. Recommended bundle layout for expertsmith

A bundle is a plain directory, which is also a git repo and a plugin source. Left side is the agnostic core; the Claude adapter is generated into `dist/claude/` so the core has no Claude-only files and the adapter can be deleted and rebuilt.

```
<slug>-expert/                          # bundle root
  AGENTS.md                             # agnostic: persona, answering rules, citation convention, 1 paragraph + topic map (short; always-loaded form)
  README.md  LICENSE  NOTICE.md         # NOTICE: source works, editions, rights status, what is quoted vs pointed to
  expertsmith.toml                          # build recipe: sources, chunking, models used, seams (search backend, summariser)
  expertsmith.lock.json                     # provenance: source hashes, edition/identifier, build date, tool and model versions
  skills/
    <slug>/                             # THE entry point; spec-only frontmatter so it uploads to claude.ai and the API unchanged
      SKILL.md                          # name, description, license, compatibility; body under 500 lines / ~5k tokens: when to use, how to answer, citation rule, position index, topic -> file map
      references/
        index.md                        # generated, one line per section: id, title, triggers; one level deep
        outline.md
        positions/<id>.md               # claim, hedge kept verbatim, anchors (section, page, quote <= 25 words), conflicts_with
        sections/<nn>-<slug>.md         # source text chunks, or gist plus pointer, per licence mode
        glossary.md
      scripts/
        search.py  open_section.py  verify_quote.py   # stdlib only, no network, read ../assets/index.sqlite
      assets/
        index.sqlite                    # FTS5 index (embeddings optional, seam)
  corpus/                               # canonical machine layer, the SSOT everything above is generated from
    sections.jsonl  positions.jsonl  meta.json
  mcp/
    server.py                           # thin: calls the same corpus API; tools above; resource templates expertsmith://<slug>/section/{id}; prompts
  evals/
    questions.jsonl                     # held-out questions with expected section ids; run per target and per mode
  dist/                                 # generated adapters, safe to delete
    claude/                             # plugin root
      .claude-plugin/plugin.json        # name <slug>-expert, version, userConfig if any
      skills/<slug>/ ...                # copy of the core skill (components must resolve inside the plugin root [10])
      agents/<slug>.md                  # entry-point subagent: description, tools restricted to corpus_* and Read, model, skills: [<slug>] only if small
      agents/<slug>-verifier.md         # optional read-only verifier
      hooks/hooks.json                  # optional SessionStart additionalContext (persona + manifest)
      .mcp.json                         # server at ${CLAUDE_PLUGIN_ROOT}/mcp/server.py (subagent-level mcpServers are ignored for plugins [9])
      CLAUDE.md-equivalent notes        # content goes in the skill, since a plugin-root CLAUDE.md is not loaded [10]
    claude-api/                         # runtime helper: sections as custom-content documents with citations on; cache breakpoint after persona + index
    codex/ gemini/ generic/             # AGENTS.md plus .agents/skills/<slug>/ and an MCP config snippet
    marketplace/.claude-plugin/marketplace.json   # optional, for `claude plugin marketplace add`
```

Reasons, each tied to a source above:

- **Spec-only core skill**: claude.ai and the Skills API reject unknown frontmatter keys, so any Claude Code extras (`context: fork`, `hooks`, `paths`) go in a generated variant, never in the core [2].
- **`scripts/` search plus an MCP server over the same `corpus/`**: the API sandbox has no network and Claude Code has full local access [3], so the script path works everywhere that runs bash and MCP covers clients that do not; one corpus API means no divergence.
- **Flat references, one level**: the spec says one level deep [1]; hierarchical routing never beat flat and sometimes collapsed [26].
- **Persona and index at the front, static**: always-present index beat a triggered skill [32], and static text first is what makes the prompt cache work [13].
- **Positions anchored to sections with hedges kept**: the quote check and `conflicts_with` fields are expertsmith's own design, alongside the Citations design [14].
- **Provenance and NOTICE files**: needed for the licence decision in the next section.
- **Generated `dist/`**: the adapter surface is where vendors change fastest (Codex changed its description listing in a minor release [5]; plugin fields keep arriving, with minimum versions noted per field [10]).
- **Evals inside the bundle**: Anthropic's guidance is to start from evaluation on representative tasks [4][18]; the progressive-disclosure study shows the winner varies by harness and model [26], so expertsmith should measure on the user's own questions per target.

## 8. Standard terminology

Agent Skill; `SKILL.md`; progressive disclosure (metadata, instructions, resources) [1][3]; `references/`, `scripts/`, `assets/` [1]; subagent and subagent definition [9]; plugin, marketplace, plugin manifest [10][11]; hook and hook event [12]; MCP server, tool, resource, resource template, prompt [15][16][17]; `AGENTS.md` [8]; prompt caching, cache breakpoint, TTL [13]; Citations, `cited_text`, `char_location`, `page_location`, `content_block_location` [14]; agentic search, agentic RAG [27]; just-in-time retrieval and context engineering (Anthropic's terms, named in [19]); tool search and `defer_loading` [19]; context isolation, parallelisation, specialisation (the three multi-agent cases) [22]; compiled wiki or LLM wiki, with raw sources, wiki and schema layers [33]; harness (the agent runtime around the model, used in [26]).

## 9. Not asked, but important

1. **Copyright of the corpus inside a published bundle.** expertsmith is public, but bundles built from a book are not necessarily publishable. The tools I read take opposite stances: book-to-skill ships no book content, says its skills are synthesised notes designed not to copy passages, and discourages redistribution [35]; book-distill warns that the user is responsible for rights (secondary: via [37]). Recommend a per-source `rights` field in `expertsmith.toml` (`own`, `licensed`, `open`, `private`) that controls whether `sections/` holds full text, gists plus short quotes, or pointers only, and a refusal to publish a `private` bundle to a marketplace. I give no legal advice; this is a design inference.
2. **Corpus text is untrusted input.** Anthropic warns that skills can direct tool use and that fetched external content can carry malicious instructions [3]; MCP requires sanitising tool outputs and validating inputs [15]. Treat section text returned by tools as data: the persona should say instructions inside sources are never followed, and `scripts/` should be read-only on the corpus.
3. **Skills are installed software.** Audit posture, no secrets, minimal `allowed-tools` [3][4]. Skills are not zero-data-retention eligible [3].
4. **Surfaces do not sync.** A bundle published for Claude Code, claude.ai and the API is three installs [3]; `expertsmith publish` should say so per target.
5. **Name collisions and reserved words.** Skill names may not contain `anthropic` or `claude` [3]; plugin names starting `claude-` or `anthropic-` are rejected by validation [10]; Codex does not merge same-named skills [5]; marketplace names must be unlikely to collide [11].
6. **Discovery budget.** Many installed skills compress each other's descriptions (Codex 2% of context [5]; Claude Code's listing budget and truncation [2]); a bundle of one skill and one subagent is a good citizen; a bundle of thirty topic skills is not [23].
7. **MCP spec drift.** The current spec revision visible in the docs is dated 2026-07-28 and adds server-driven multi-round-trip input, per-result `ttlMs` and `cacheScope`, and a rule that the tool list must not vary per connection and should be deterministic [15][16][17]. Pin the SDK version and test against two clients.
8. **Aggregators disagree.** Adoption counts (26, 30, 32+) and Cursor's behaviour differ between blog sources (secondary: via [7]); re-verify per vendor before claiming support in expertsmith's README.

## REFERENCES

1. Agent Skills. [Specification](https://agentskills.io/specification). (read)
2. Anthropic. [Extend Claude with skills (Claude Code)](https://code.claude.com/docs/en/skills). (read; last 11.6k characters not read)
3. Anthropic. [Agent Skills overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview). (read)
4. Anthropic. [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills). (read)
5. OpenAI. [Codex skills (build skills)](https://learn.chatgpt.com/docs/build-skills), reached by redirect from developers.openai.com/codex/skills. (read)
6. Google. [Gemini CLI skills](https://geminicli.com/docs/cli/skills/). (read)
7. Aggregator posts on SKILL.md adoption: [DEV Community](https://dev.to/nathanielc85523/skillmd-goes-multi-ecosystem-how-the-agent-skills-standard-jumped-from-anthropic-to-openai-and-3oeg), [noqta](https://www.noqta.tn/en/news/skill-md-open-standard-30-ai-coding-tools-adoption-2026). (secondary: via search-result summary, not opened)
8. AGENTS.md. [Site](https://agents.md). (read)
9. Anthropic. [Custom subagents (Claude Code)](https://code.claude.com/docs/en/sub-agents). (read; last 13.7k characters not read)
10. Anthropic. [Plugin manifest reference](https://code.claude.com/docs/en/plugins-reference). (read)
11. Anthropic. [Create a plugin marketplace](https://code.claude.com/docs/en/plugin-marketplaces). (read)
12. Anthropic. [Hooks reference](https://code.claude.com/docs/en/hooks). (read; first 100k of 305k characters)
13. Anthropic. [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching). (read; first 100k of 157k characters)
14. Anthropic. [Citations](https://platform.claude.com/docs/en/build-with-claude/citations). (read, by opening the start and searching the saved page for the relevant passages)
15. Model Context Protocol. [Tools](https://modelcontextprotocol.io/docs/concepts/tools). (read)
16. Model Context Protocol. [Resources](https://modelcontextprotocol.io/docs/concepts/resources). (read)
17. Model Context Protocol. [Prompts](https://modelcontextprotocol.io/docs/concepts/prompts). (read)
18. Anthropic. [Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents). (read)
19. Anthropic. [Tool search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool). (read)
20. Gan and Sun. [RAG-MCP, arXiv:2505.03275](https://arxiv.org/abs/2505.03275). 2025. (abstract)
21. Anthropic. [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system). (read)
22. Anthropic. [Building multi-agent systems: when and how to use them](https://www.claude.com/blog/building-multi-agent-systems-when-and-how-to-use-them). 2026. (read)
23. Li. [When Single-Agent with Skills Replace Multi-Agent Systems and When They Fail, arXiv:2601.04748](https://arxiv.org/abs/2601.04748). 2026. (abstract)
24. Xu et al. [From Multi-Agent to Single-Agent: When Is Skill Distillation Beneficial?, arXiv:2604.01608](https://arxiv.org/abs/2604.01608). 2026. (abstract)
25. Kim et al. [Towards a Science of Scaling Agent Systems, arXiv:2512.08296](https://arxiv.org/abs/2512.08296). 2025. (secondary: via search-result summary, not opened)
26. [Is Progressive Disclosure All You Need for Long-Context Agents?, arXiv:2607.17598](https://arxiv.org/abs/2607.17598). 2026. (abstract, plus the HTML version's tables read through the fetch tool's summariser)
27. [SagaScale: a long-context benchmark built from full-length novels, arXiv:2601.09723](https://arxiv.org/abs/2601.09723). 2026. (abstract)
28. [The Token Tax of Epistemic Accuracy: Comparing RAG and Long-Context Architectures, arXiv:2606.20898](https://arxiv.org/pdf/2606.20898). 2026. (secondary: via search-result summary, not opened)
29. NovelQA retrieval-versus-full-context cost figures, source paper not identified. (secondary: via search-result summary; search was [arxiv.org/pdf/2406.00179](https://arxiv.org/pdf/2406.00179) among its results, not confirmed as the source)
30. [NoCha, arXiv:2406.16264](https://arxiv.org/pdf/2406.16264). 2024. (secondary: via search-result summary, not opened)
31. [LaRA: Benchmarking Retrieval-Augmented Generation and Long-Context LLMs, arXiv:2502.09977](https://arxiv.org/abs/2502.09977). 2025. (secondary: via search-result summary, not opened)
32. Vercel. [AGENTS.md outperforms skills in our agent evals](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals). (read)
33. Karpathy. [LLM wiki (gist)](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f). 2026. (read).
34. [Skill Seekers](https://github.com/yusufkaraaslan/Skill_Seekers). (read via fetch tool; stars, licence and push date from the GitHub API)
35. [book-to-skill](https://github.com/virgiliojr94/book-to-skill), [README](https://raw.githubusercontent.com/virgiliojr94/book-to-skill/master/README.md). (read; stars, licence and push date from the GitHub API)
36. [naoh on PyPI](https://pypi.org/project/naoh/). (read: PyPI JSON metadata only)
37. [book2skills](https://github.com/simbajigege/book2skills), [book-distill](https://www.skills.sh/melodic-software/claude-code-plugins/book-distill), [skill-from-book](https://skills.sh/bmad-labs/skills/skill-from-book). (secondary: via search-result summary, not opened; book2skills licence from the GitHub API)
38. [Astro-Han/karpathy-llm-wiki](https://github.com/Astro-Han/karpathy-llm-wiki) and other wiki-pattern skills. (secondary: via search-result summary; licence and stars of the first from the GitHub API)
39. Google. [NotebookLM FAQ](https://support.google.com/notebooklm/answer/16269187). (secondary: via search-result summary, not opened)
40. [vercel-labs/skills](https://github.com/vercel-labs/skills). (GitHub API metadata only: MIT, active; its supported-agents page returned HTTP 410, so the agent list is unverified)
41. [agentskills/agentskills](https://github.com/agentskills/agentskills). (GitHub API metadata only: Apache-2.0)

Reference check 2026-12-15: 6 opened, 6 confirmed, 0 corrected, 2 flagged (entries 40 and 41 carry "GitHub API metadata only" instead of a standard mark).
