# Depth, growth and evaluation of corpus-built agents — research

Compiled 2026-12-15 for the design of `expertsmith`, a package that builds an expert agent from a corpus (a book, an author's articles, papers). Theme R6. About 5 web searches and 40 page fetches were used, of the 20 searches allowed; no search was refused. Every REFERENCES entry carries a mark: (read) the fetched page text was returned and used, (abstract) only an abstract or landing page, (secondary: via [n]) known only through another source or a search summary, (memory, unverified). Caveat on the marks: the fetch tool returns the page after a small model has summarised it against my question, so "read" means "the page was fetched and answered", not "I saw the raw text"; where a page was longer than one fetch window I say so. Numbers marked "estimate" are my own arithmetic from sources named beside them.

## Summary and recommendation

1. **Use two axes, not one dial.** Axis A is a quantitative level L0 to L4 saying how many layers of derived artifacts exist for a part of the source (extract, map and gists, anchored claims, expanded notes, deep synthesis). Axis B is a set of qualitative facets saying which kinds of work are done (extract, synopses, positions, formulas to scripts, literature, packages, glossary and index, exercises). Keep the model's per-call effort a third, separate knob: effort controls how hard one call works, not what artifacts exist [1]. Existing tools each cover a slice: effort levels per call [1], hierarchical levels of summary [5][6][7], an iterative density knob [8], query-type taxonomies for tests [9]. None records, per part of a source, what has been done; that is the gap a manifest fills.
2. **Make "go deeper" a plan computed from a manifest, as a build system does.** Record per artifact the hashes of its inputs and a recipe (prompt hash, model, effort, tool versions); an artifact is fresh when the key matches. DVC skips a stage when commands, dependencies and parameters are unchanged and restores outputs from a run cache [12]; Bazel keys each action by declared inputs, command and whitelisted environment, with outputs stored by content hash [13]; LLM-cache implementations already hash source bytes, tool version, model id and prompt template [15]. Add the one thing build tools do not give: never regenerate a lower layer when going deeper; append deltas, as ACE does for evolving contexts to avoid "context collapse" [37].
3. **Extract first, as a stage boundary, not only as a quality step.** Faithful extraction into Markdown with LaTeX, stable anchors and structured sidecars (definitions, equations, figures, tables, references, index terms) makes every later analysis re-runnable, cacheable and auditable against text. Evidence that quoting before abstracting improves faithfulness is real but from news and government-report summarisation, not books [20][22], and a caution applies: part of any gain can be mere extractiveness [21].
4. **Evaluate with an exam generated from the source, anchored to passages, run in several arms, and read from transcripts.** Book-length benchmarks agree on what to include: detail questions, multi-hop and global questions, minimal true and false pairs, and checks that explanations and citations are right, not only labels [28][29][31]. LLM judges are biased by position, length and self-preference [34][35][36], and automatic faithfulness raters correlated weakly with human readers on book-length summaries [27]; so grade against short anchored passages, swap orders, control length, use a different model family from the builder, and calibrate on a small human-labelled set.
5. **Cost is small in money, large in tokens, and dominated by output and repeated reads.** At current Sonnet 5.5 list prices ($2 per million input tokens, $10 output) [3], one full distillation of a 400-page book at an estimated scale of about one million tokens (to be checked against the first expertsmith builds) is on the order of $2 to $4 (estimate, assuming an 80/20 input/output split). Output costs five times input, caching cuts repeated reads to 5% to 10% of input price [2][3], and batch halves everything where the work is a plain API call [3][4].
6. **Recommended default for expertsmith: "medium-deep".** L0 and L1 for every part, L2 for every part, L3 only for parts chosen by importance or by demand; facets extract, synopses, positions, glossary on; formulas to scripts, literature and packages opt-in. Estimated 0.6 million tokens and $1 to $2.50 per 400 pages (estimate). Ship with every built agent a manifest, a frozen exam of 100 or more anchored items with a 25-item smoke subset, and a runner with four arms (closed-book, agent, extract-only, full text where it fits). Details in section 5.

## 1. Depth parametrisation

### 1.1 How existing tools express depth, effort and coverage

| Mechanism | What the knob is | What it controls | Source and strength |
|---|---|---|---|
| Effort parameter (Claude API) | `low`, `medium`, `high`, `xhigh`, `max` | How many tokens one response spends, across text, tool calls and thinking; a "behavioral signal, not a strict token budget"; the docs advise running an effort sweep on your own evals and recommend `low` for subagents on simple tasks | [1] (read) |
| Task budgets | An advisory token budget for a whole agentic loop | Self-regulation on long tasks | Linked from [1]; page not opened |
| Hierarchical community levels (GraphRAG) | Levels of a hierarchical Leiden clustering until a community-size threshold; a report per community | Granularity of corpus summaries, top level for the whole graph, low level for a cluster | [5] (read); the page did not name the query-time level setting |
| Summary tree (RAPTOR) | Layers of recursively clustered and summarised chunks | Abstraction level retrievable at query time; +20 points absolute on QuALITY with GPT-4 | [6] (abstract) |
| Recursive task decomposition (book summarisation) | Recursion depth: summarise sections, then summaries of summaries | Whole-book summary from small supervised steps | [7] (abstract) |
| Chain of Density | Number of densification rounds at fixed length | Entity density of a summary; people preferred denser than vanilla but nearly as dense as human summaries; informativeness trades against readability | [8] (abstract) |
| Query-type taxonomy for test generation (Ragas) | Single-hop versus multi-hop, specific versus abstract | Which contexts a generated question needs | [9] (read) |
| Build-system targets | Which targets are wanted, which are fresh | What work is rerun | [12][13] (read) |

Two lessons. First, every tool above is either per call (effort), per artifact kind (a summary tree), or per run (a pipeline), and none keeps a per-part ledger; "depth" in the literature is a property of an output, not a recorded state of a source. Second, effort is orthogonal to depth: raising effort at L1 does not produce notes. Keep them as separate parameters, and apply the vendor's advice to sweep effort against your own exam rather than carrying defaults [1].

### 1.2 A two-axis scheme with a state

Axis A, level (quantitative, cumulative per part). A part is a section, chapter, article or paper.

| Level | Name | Artifacts per part | Typical LLM work |
|---|---|---|---|
| L0 | extract | Faithful Markdown, structured sidecars, stable ids, page map | Mostly deterministic parsing; LLM or vision only to repair hard pages |
| L1 | map | One-line gist per section, chapter synopsis, source abstract | One read, short output |
| L2 | claims | Anchored one-line takeaways keeping the source's hedges, with a verbatim snippet | One more read, careful output |
| L3 | notes | Expanded notes: argument, conditions, when it does not apply, conflicts | Read, longer output |
| L4 | deep | Cross-part topic pages, conflicts across sources, worked exercises, facet extras below | Reads of derived layers plus tools |

Axis B, facets (qualitative, independent, each with its own level range).

| Facet | Meaning | Default | Volatility |
|---|---|---|---|
| extract | Verbatim-structured text and sidecars | on, always | none |
| synopses | Gists, chapter and source summaries at levels | on | low |
| positions | The author's claims, recommendations, stances, with conditions and `conflicts_with` links | on | low |
| glossary and index | Defined terms, back-of-book index terms mapped to sections | on (deterministic from extract) | none |
| exercises | Problems and, where the source gives them, solutions | off | none |
| formulas to scripts | Equations and algorithms reproduced as tested code, checked against the source's worked numbers | off (opt-in) | low |
| literature | What the source cites, and later work that supersedes it | off (opt-in) | high |
| packages | Software that implements the source's methods, with versions | off (opt-in) | high |

The state is a manifest of what was done per (part, facet): see section 5.2. The scheme is a design of mine; no surveyed tool combines these, and the facet list is a proposal, not drawn from a source.

Coverage targets are then plain statistics over the manifest: the fraction of parts at or above each level, per facet; extraction completeness (numbered items found against the highest number seen, for equations, figures, theorems, exercises); and claim density per 1,000 source tokens.

### 1.3 Provenance and versioning of derived artifacts

What the build-system literature and practice give, and how it maps:

| Build idea | Source | Mapping to an LLM pipeline |
|---|---|---|
| Skip a target when commands, dependencies and parameters are unchanged; restore outputs from a run cache | DVC [12] (read; the page does not describe the lock file contents) | A stage is "build L2 for part p"; parameters include the prompt and model |
| Action cache keyed by declared inputs, command line and whitelisted environment; outputs stored by content hash; undeclared tools are not tracked, so two machines with different compilers can share a key wrongly | Bazel [13] (read) | The model id, effort, parser version and prompt text are the undeclared tools; declare them or you get silent staleness |
| Constructive traces and "early cutoff" as design axes of build systems | Mokhov, Mitchell and Peyton Jones [14] (secondary: search results; paper not opened) | Early cutoff: if a rebuilt artifact is byte-identical, downstream artifacts need not rebuild |
| Cache key = hash of source bytes, tool version, model id and skills hash with null separators; or model id, prompt-template hash, parameters and corpus version; a hand-bumped schema constant is a staleness risk | llm-git, xpile-llm and a vendor-neutral caching article [15] (secondary: search summary) | Use exactly this key; avoid manual version constants |
| Entity, Activity, Agent; `used`, `wasGeneratedBy`, `wasDerivedFrom`, `wasAttributedTo` | W3C PROV-O [16] (read, first 100,000 of 263,673 characters) | Vocabulary for the manifest: an artifact is an Entity, a build run an Activity, the model an Agent |

Two points specific to LLM pipelines, both my inference. Output is not a pure function of the key, so a hit means "reuse", never "reproduce"; store the output and trust the cache rather than re-running to check. And a model upgrade is a staleness cause that should warn, not auto-rebuild: rebuilding a whole library on every model release erodes detail (the context-collapse finding [37]) and costs tokens; instead run the exam before and after and decide.

## 2. Extract-first

### 2.1 Why separate extraction

A deep, faithful extraction is a stage whose output is text the later stages can be checked against. It makes anchors resolvable, lets each later stage be re-run or replaced without touching the source, and makes errors in analysis distinguishable from errors in reading. Evidence on extract-then-abstract:

- Two-stage extract-then-generate with ChatGPT gave "significant" faithfulness gains over abstractive baselines, with lower ROUGE but higher scores on LLM-based metrics [20] (abstract only).
- A December 2025 preprint finds that identifying key sentences first and then writing from them beats the end-to-end variant on long, information-dense documents: +4.1 ROUGE-L on GovReport and about 35% higher SummaC [22] (abstract only).
- Caution: apparent faithfulness gains can simply reflect more extractive outputs; at matched abstractiveness many methods fail to beat a control [21] (abstract only). A separate study argues extractive summaries can still be unfaithful (secondary: via a search summary, arXiv 2209.03549, not opened).
- None of these is about books or about distillation into reference knowledge. I found no controlled study of quote-first-then-claim for this purpose. So extract-first for expertsmith rests on engineering reasons plus modest summarisation evidence; I would not claim more.

### 2.2 What to extract

| Item | Why it matters | Format |
|---|---|---|
| Structure: table of contents, section tree, page map (printed page labels and file page indices) | Anchors and navigation | `map.json`; heading path per section |
| Definitions | Exact wording is what agents misquote | JSONL: id, term, text, section, page |
| Theorems, lemmas, propositions, with proofs optional | Statements must be exact | JSONL plus inline blocks |
| Equations with the source's numbers | Numbers are the reference users cite | LaTeX in `$...$` and `$$...$$` with `{#eq-3-14}` ids |
| Algorithms and pseudocode | Reproducible procedures | Fenced blocks with captions |
| Figures: caption, alt-text description, image file | Captions carry claims | Markdown image plus sidecar |
| Tables | Numeric facts | Markdown or CSV sidecar |
| Exercises and solutions | Test oracles and worked examples | JSONL |
| Glossary and back-of-book index | The index is a free, author-made concept-to-page map for retrieval | Term to sections mapping |
| Bibliography | Literature facet, citation chasing | CSL-JSON with DOIs (memory, unverified: CSL-JSON is the common reference interchange format) |
| Footnotes, sidebars, code listings, front matter (edition, ISBN, date) | Provenance and exact facts | Inline, flagged by kind |

Anchors: one Markdown file per section with YAML frontmatter, page markers as comments, and ids that are stable under re-cutting. Design advice: make the canonical id content-derived (heading path plus a hash of the section's opening text) and keep the ordinal as an alias; keep a migration map when a source is re-cut.

Extractors: Docling is an MIT-licensed PDF converter using DocLayNet for layout and TableFormer for tables [17] (abstract; output formats not stated on the page). Nougat is a vision transformer that converts scientific documents into a markup language [18] (abstract; the page does not name the markup; Markdown with LaTeX math per memory, unverified). OmniDocBench evaluates parsers across nine document types with 19 layout categories and reports strengths and weaknesses that differ by document type [19] (abstract; no numbers obtained). Consequence: choose the extractor per document type, and verify.

Extraction checks (design suggestions, mine): balanced math delimiters and a LaTeX compile of every equation; numbering continuity (a gap in equation, figure or theorem numbers flags a missed item); word count of the extract against the page text layer; image-based spot checks of a random sample of pages; and a rule that anything the parser flagged low confidence is routed to a vision pass. Store the check results in the manifest.

## 3. Evaluation

### 3.1 What the built agent must be shown to do

Three separable claims: (i) it knows the source (answers correctly that the source supports); (ii) it uses its parts (opens the right artifact, cites what it opened); (iii) its artifacts are faithful (each claim is supported by its anchored passage, with the source's hedges). A fourth is that availability does not guarantee use, so activation should be measured rather than assumed.

### 3.2 Generating an exam from the source

Pattern across tools: generate question and answer pairs from passages, anchor each to its gold passage, filter, then sample for human review.

- Ragas builds a knowledge graph of document nodes enriched with extracted entities, links related nodes, and generates queries by type: single-hop or multi-hop, specific or abstract [9] (read).
- Public QA sets can mislead system design, common generators produce unbalanced data, and Know Your RAG proposes labelling and targeting dataset characteristics [10] (abstract).
- Synthetic benchmarks ranked RAG systems consistently when only the retriever varied but unreliably when the generator varied, with stylistic bias suspected [11] (abstract). My inference: comparing build depths of one agent with a fixed answering model is closer to the reliable case (the knowledge layer varies), while comparing answering models on the exam is the unreliable case; say so in the harness report.
- A minimal-pair design is stronger for detail: NoCha uses 1,001 pairs of near-identical true and false claims about 67 new books, so reading the claim and the gold passage settles it [28] (abstract).

Recommended item schema: `id, type, question, gold_answer, anchors[{part_id, snippet}], difficulty, source_hash, generated_by, closed_book_pass, human_checked`. Types, balanced on purpose: detail (single-hop, specific), definitional, numeric or formula, multi-hop across sections, global or abstract, true/false minimal pair, and unanswerable-from-source (the correct answer is "the source does not say"). Filters: (a) drop items a closed-book model answers correctly when contamination is plausible, since models memorise popular books and score better on memorised ones [33]; (b) drop items a keyword search of the extract answers trivially, borrowing QuALITY's design in which only about half the questions could be answered by annotators under time pressure so that skimming and keyword search are not enough [30]; (c) verify that the gold answer is supported by the anchor via an NLI or LLM check. Generate with a different model family than the builder and keep the exam outside any directory the agent can read, so it cannot be learned or edited.

### 3.3 Arms

| Arm | What it shows |
|---|---|
| Closed-book (no agent, same answering model) | Contamination floor; what the model already knows [33] |
| Agent with expertsmith artifacts | The product |
| Extract-only agent (L0, no derived layers) | Value added by distillation over search of the raw text |
| Full text in context, when it fits | Upper bound; also exposes lost-in-the-middle effects, where information in the middle of a long input is used worse than at the ends [38] |
| Previous manifest version | Regression and "did going deeper help" |

Comparisons should be paired per item and task-clustered. With 100 items, a single accuracy has a worst-case 95% interval of about plus or minus 10 points (estimate: 1.96 times the square root of 0.25/100); so report flipped items and per-type results, and treat differences under about 10 points as noise unless paired and repeated.

### 3.4 Metrics

| Metric | How | Source |
|---|---|---|
| Answer correctness | Reference-based grading against the gold answer and anchor | Judge protocol in 3.6 |
| Citation support | Citation recall (is each claim supported by its citations) and precision (is each citation needed), NLI-judged | ALCE defines automatic metrics for fluency, correctness and citation quality that correlate with human judgement; even the best system lacked complete citation support about half the time on ELI5 [23] (abstract; NLI mechanics per memory, unverified) |
| Attribution | Human or model judgement of "attributable to identified sources" | AIS framework [24] (abstract) |
| Claim faithfulness | Split a takeaway into atomic facts and check each against its anchored passage | FActScore: percentage of atomic facts supported, with an automatic estimator under 2% error on biographies [25] (abstract); Ragas has reference-free faithfulness metrics [26] (abstract; definitions not read) |
| Anchor validity | Anchor resolves; snippet occurs in that section; quotation under a word cap | Deterministic lint |
| Hedge preservation | Qualifiers in the anchored passage survive in the claim | Check that qualifiers and hedges in the anchored passage are carried into the claim |
| Use from transcripts | See 3.5 | Design |
| Coverage uniformity | Share of exam and of claims per part, by position in the source | FABLES found summaries over-emphasise events near the end of a book [27] |
| Cost | Tokens and tool calls per answer | Transcript |

FABLES is the warning for faithfulness at book scale: annotators who had read each book labelled 3,158 claims from summaries of 26 books; unfaithful claims concerned events and character states and needed indirect reasoning; LLM-based faithfulness raters did not correlate strongly with the human labels, especially for catching unfaithful claims [27] (abstract). Implication, mine: judge claims against a short anchored passage, never against the whole book, and keep a human-labelled calibration sample.

### 3.5 Measuring that parts are actually opened and used

From the agent's transcript (tool-call records), compute per question: whether any artifact was opened before answering; whether the opened artifact contained the gold anchor (open-gold rate); whether irrelevant artifacts were opened (open-irrelevant rate); whether the answer cited anchors that were never opened (a fabrication signal, the same logic as citation precision [23]); whether the router (the always-loaded description) fired at all; and answers given with no opening when the exam item needs source knowledge. Report these per question type and per level, since the expected failure is "the agent answers from its own knowledge and never opens the library". This is a design of mine; the metric names are not from a source.

### 3.6 Judge protocol and pitfalls

- LLM judges show position, verbosity and self-enhancement biases, and limited reasoning; strong judges agreed with humans above 80%, about the rate humans agree with each other [34] (abstract).
- Position bias is not random, varies by judge and task, and depends on the quality gap; swapping positions is the standard fix and is incomplete [36] (secondary: search summary of arXiv 2406.07791).
- Length bias: judges prefer longer answers; a regression-based length control raised Spearman correlation with human-preference rankings from 0.94 to 0.98 on AlpacaEval [35] (abstract).
- Protocol for expertsmith: grade reference-based on short answers with a rubric of atomic facts; for pairwise arm comparisons run both orders and count only consistent verdicts; cap or control answer length; use a different model family from the builder to limit self-enhancement; calibrate the judge on 30 to 50 human-labelled items and report agreement; where possible replace judgement by deterministic checks (exact numeric match, anchor-in-answer).

### 3.6a Benchmarks for book-length understanding and what they teach

| Benchmark | Facts | Lesson for the exam |
|---|---|---|
| QuALITY | English passages averaging about 5,000 tokens; questions written and validated by people who read the whole passage; about half the questions answerable under tight time limits; baselines 55.4% against 93.5% for humans [30] (abstract; 2021 numbers, dated) | Filter out skim-solvable items |
| NovelQA | Documents over 200,000 tokens; models struggle with multi-hop, detail-oriented questions and very long inputs [29] (abstract; item count not on the page) | Include detail and multi-hop types; stratify by position in the source |
| ∞Bench | Average length over 100,000 tokens, synthetic and realistic tasks, English and Chinese, requiring long-range dependencies so that retrieving a few passages is not enough [31] (abstract) | Include global questions that no single anchor answers |
| LongBench v2 | 503 multiple-choice questions, contexts 8,000 to 2,000,000 words; human experts 53.7% under 15 minutes; a reasoning model 57.7% [32] (abstract) | More inference-time compute helped; sweep effort when answering the exam; absolute numbers are stale for current models (my inference) |
| NoCha | 1,001 true/false minimal pairs on 67 recent books; GPT-4o best at 55.8%; models do much better on sentence-level retrieval pairs than global reasoning; explanations often wrong even when the label is right [28] (abstract) | Minimal pairs; check explanations and citations, not only verdicts; new sources reduce contamination |
| FABLES | Faithfulness of LLM book summaries, human annotators who read the books [27] (abstract) | Faithfulness of distillation needs human calibration; omission and end-of-book bias are measurable |
| Contamination study | Models memorised many copyrighted books and perform better on them downstream [33] (abstract) | Closed-book arm is mandatory; prefer items the closed-book model fails |

### 3.7 Cheap regression suites for when the agent grows

1. Make the exam a manifest artifact: each item carries the `source_hash` of its anchor part, so items go stale with the part, exactly like any other artifact.
2. Two tiers: deterministic checks on every build step (anchors, snippets, quote caps, numbering continuity; no model calls), a 25-item smoke subset after each go-deeper run, the full exam at release or on model change.
3. When a part is deepened, add at least two items for it, from the new layer and from the source, so growth is tested where it happened.
4. Compare by item flips (newly failing and newly passing items listed), not by score deltas, and run each stochastic item several times before calling a flip real (3 repeats is my default suggestion).
5. Keep per-item history keyed by manifest version, so "which build broke this item" is a lookup.
6. Never tune prompts or notes on the exam items; keep a held-out half for that reason.

## 4. Cost

### 4.1 Prices and levers (current, from the vendor pages)

| Item | Figure | Source |
|---|---|---|
| Sonnet 5.5 list price | $2 per million input tokens, $10 output | [3] (read) |
| Haiku 5.5 list price | $0.10 input, $0.50 output (prompts up to 100,000 tokens) | [3] (read) |
| Opus 5.5 list price | $4 input, $20 output | [3] (read) |
| Cache write, 5 minutes / 1 hour | 1.25x / 2x input price | [2][3] (read) |
| Cache read | 0.1x on most models; 0.05x on Opus 5.5 and Sonnet 5.5 | [2][3] (read) |
| Minimum cacheable prompt | 512 tokens on Sonnet 5.5 and Haiku 5.5 | [2] (read; first 100,000 of 156,791 characters) |
| Batch API | 50% off input and output; most batches finish in under an hour; stacks with caching multipliers | [3] (read), [4] (abstract: landing text only) |
| Batch not available for | Managed Agents sessions ("no batch mode"); fast mode | [3] (read) |
| Effort changes | A top-level change of effort between requests can invalidate cached prefixes; per-message effort preserves the cache on supported models | [1] (read) |
| Tokenizer | Models 4.7 and later produce about 30% more tokens for the same text | [3] (read) |
| English tokens per word | About 1.33 tokens per word, 100 tokens about 75 words | [39] (read) |

### 4.2 Tokens per page (estimates)

Assume 400 words per technical page (estimate), so about 530 tokens per page by the 1.33 rule [39], and about 700 on the newer tokenizer [3]; a 400-page book is then about 280,000 source tokens (S). Pages with dense math or code tokenise higher. All figures below are estimates, to be checked against the first expertsmith builds.

| Level (incremental) | Tokens per 400 pages | Basis |
|---|---|---|
| L0 extract | 0 to 0.4 million | Deterministic parsing costs no tokens; LLM or vision repair on 10% to 15% of pages (assumption) |
| L1 map and gists | about 0.25 million | One read of S plus roughly 20,000 output tokens |
| L2 claims | about 0.35 million | A second read plus about 40,000 output tokens |
| L3 notes | about 0.4 million | A third read plus notes |
| L1 to L3 together | about 1.0 million | Sum of the rows above; an estimate to be checked against the first expertsmith builds |
| L4 topics and cross-part | +0.2 to 0.4 million | Reads of derived layers (assumption) |
| L4 formulas to scripts | +0.3 to 0.8 million per 100 equations | A few thousand tokens per equation with test loops (assumption, high variance) |
| L4 literature | about 30,000 tokens per cited work examined | Search and read (assumption, high variance) |

Dollar translation at Sonnet 5.5 prices [3], assuming 80% of tokens are input and 20% output (assumption): 1.0 million tokens is 0.8 x $2 + 0.2 x $10 = $3.60 (estimate); the medium-deep default of 0.6 million is about $2.20; both halve under batch. Haiku 5.5 would be about twenty times cheaper per input token [3], suitable for L0 repair, gists and verification passes, at a quality cost that the exam should measure.

### 4.3 Cutting cost

- **Group passes by part, so the part's text is a cached prefix.** L1, L2 and L3 each read the same section. Uncached that is 3 units of input; cached it is 1.25 for the write plus about 0.1 for two reads at Sonnet 5.5's 0.05x, about 1.35, a saving of about 55% on that input (estimate from [2][3]). The 5-minute cache lasts only if the passes run back-to-back, so schedule all facets of a part together; use the 1-hour option (2x write) when passes are spread out. Do not change top-level effort between those requests [1].
- **Output is the expensive side:** it costs five times input [3]. Keep takeaways to one line and notes bounded; use low effort for subagents on simple tasks, as the vendor recommends [1].
- **Batch where the work is a plain API call;** it halves cost [3]. Chapter-parallel interactive subagent sessions cannot be batched [3]. A hybrid: do L1 and L2 as a batch, L3 interactively where review loops are needed.
- **Never rebuild:** the manifest key (section 5.2) turns reruns into cache hits [12][13][15].
- **Pay for depth only where use shows it is needed:** demand-driven deepening (5.3).
- **Estimator calibration:** record actual tokens per (level, facet) in the manifest and use their per-source-token ratio for the next `plan`; the first estimate uses the table above.

## 5. Recommendation for expertsmith

### 5.1 Depth levels and defaults

| Parameter | Values | Default |
|---|---|---|
| `depth` | 0 to 4 (table 1.2), or a per-scope map such as `{core: 3, default: 2}` | `2` for all parts, `3` for parts selected as core (top third by length and index-term density, plus any part the usage ledger shows being opened) |
| `facets` | subset of extract, synopses, positions, glossary, exercises, formulas, literature, packages | extract, synopses, positions, glossary |
| `budget` | max tokens or dollars, with `--dry-run` | none, but `plan` always prints the estimate first |
| `effort`, `model` tier | per level (a seam, not depth) | low or medium on L0 and L1, high on L2 to L3, a different model family for verification |
| `extract_first` | true or false | true; `expertsmith build --extract-only` stops at L0 and leaves a browsable, searchable library |

"Medium-deep" is therefore: extract everything faithfully; a gist for every section; anchored hedge-preserving claims for every section; expanded notes where they will be used. Estimated 0.6 million tokens and $1 to $2.50 per 400 pages at Sonnet 5.5 prices (estimate, section 4.2), plus exam generation.

Extract-only mode: deliver L0 with the map, index, glossary and sidecars, with no derived claims. Useful as a product in itself (searchable, citable text), as the extract-only exam arm, and for sources that are private or licensed (see 5.5).

### 5.2 Manifest fields

One JSON or YAML document per built agent, plus an append-only run log. Names follow PROV-O roles [16] loosely.

```
source:      id, title, edition, identifier (DOI or ISBN), files[{path, sha256}], license, visibility
parts[]:     part_id (content-derived), ordinal_alias, kind, heading_path, span {pages, printed_labels},
             text_sha256, tokens
targets[]:   scope selector, facet, level, priority, budget          # the desired state
artifacts[]: id, part_id or scope, facet, level, path, output_sha256,
             inputs[{id, sha256}],                                   # upstream artifacts: wasDerivedFrom
             recipe {prompt_id, prompt_sha256, model, effort, parser_version, params},
             key = sha256(inputs, recipe),
             run {run_id, started, tokens_in, tokens_out, cache_read, cache_write, usd},
             status (fresh | stale:<reason> | missing | failed | pinned),
             checks {anchors_ok, snippet_ok, quote_cap_ok, hedge_ok, reviewer, reviewed_at}
exam:        items file sha256, generated_by, smoke subset ids, last results per manifest version
usage:       ledger of parts opened at query time (optional, local)
```

Staleness reasons are explicit values: `source-changed`, `prompt-changed`, `upstream-changed`, `model-changed` (warn only, never auto), `check-failed`. A failed artifact is never recorded as done.

### 5.3 The go-deeper algorithm

1. **Plan.** Desired state `D` is the target list. Compute work items as `D` minus fresh artifacts, plus stale ones. Order by dependency (extract, map, gists, claims, notes, topics). Estimate cost per item from calibrated ratios. Print the plan; `--dry-run` stops here.
2. **Prioritise under a budget.** Score each item by demand over cost, where demand is the usage ledger (parts an agent opened that lack the deeper layer), exam misses on that part, and structural importance (chapter length, index-term density). Take items until the budget is spent.
3. **Execute grouped by part.** All facets of one part run back-to-back for cache reuse (4.3); parts run in parallel workers sharing a read-only glossary and style sheet so voices and terms agree; plain-API passes go through the batch endpoint.
4. **Verify before recording.** Run the deterministic lint on each artifact; only then write the manifest entry. Failures are retried once at higher effort, then logged `failed` for review.
5. **Append, never rewrite.** Going deeper adds artifacts and links them to their inputs; lower layers are untouched (the ACE remedy for context collapse [37]). A `refresh` of a lower layer is explicit, produces a diff against the previous artifact, and applies edits as itemised deltas.
6. **Early cutoff.** If a rebuilt artifact's `output_sha256` equals the old one, do not invalidate its dependants [14].
7. **Smoke exam.** Run the 25-item subset, add at least two new items per deepened part, record results against the new manifest version, and list flips.
8. **Report.** Coverage by level and facet, tokens spent against estimate, flips, and what `plan` would do next.

Re-ingesting a new edition is the same algorithm: part hashes differ only where text changed, so only those parts and their dependants go stale.

### 5.4 The evaluation harness shipped with each agent

```
exam/items.jsonl           # schema in 3.2; kept outside the agent's readable tree
exam/smoke.txt             # 25 item ids, stratified by type and part
expertsmith eval gen           # generate items per deepened part; filters in 3.2
expertsmith eval run --arm closed|agent|extract-only|fulltext --subset smoke|full --repeats 3
expertsmith eval lint          # deterministic checks only, no model calls
expertsmith eval report        # per-type accuracy, citation precision and recall, open-gold rate,
                           # flips against the previous manifest version, cost
```

Defaults: 100 items at first build (about 15 per type across the seven types in 3.2), run with arms closed-book and agent; the extract-only and full-text arms on request. Judge as in 3.6. Estimated cost: generating 150 items from 3,000-token contexts is about 0.5 million input tokens, about $1 (estimate); a smoke run of 25 items at an assumed 30,000 tokens per agent run is about 0.75 million tokens per arm (assumption).

### 5.5 Things not asked about that matter

- **Copyright and visibility.** An extract-first build holds a full-text copy of the source. Keep it private by default, mark `visibility` in the manifest, and make the published agent carry only anchors, section ids and short snippets (a word cap, for example 25 words); a public expertsmith repository must not ship source text. This is a design point, not legal advice.
- **Stable anchors.** Described in 2.2: content-derived ids, ordinal aliases, migration map.
- **Prompt injection from corpus text.** Articles and web sources are untrusted data once placed in a model's context; builder prompts should treat them as data (memory, unverified as a general practice; I found no source in this session).
- **Model drift and deprecation.** Record the model; treat upgrades as a measured event (exam before and after), classifying artifacts as capability-dependent or durable.
- **Multi-source corpora.** Conflicts between sources need a recorded link at build time.
- **Human review budget.** Plan a small spot-check per release (for example 20 claims and 20 exam items) and store the outcome in `checks.reviewer`.
- **Non-English and scanned sources.** Extractor quality varies by document type [19]; a scan needs OCR and a larger L0 repair share.

## 6. Standard terminology

- Hierarchical, recursive, map-reduce and "refine" summarisation (recursive book summarisation [7]; summary trees [6]); community summaries [5].
- Progressive refinement, anytime computation, incremental computation, memoisation, early cutoff (build-system terms [12][13][14]); "staleness" and "dirty" are the build words for the manifest's stale state.
- Provenance and lineage: Entity, Activity, Agent, `wasDerivedFrom` [16]; content-addressable storage and action cache [13].
- Document parsing, layout analysis, structure-aware chunking [17][19].
- Closed-book versus open-book question answering; retrieval-augmented generation; grounding; attribution ("attributable to identified sources") [24]; citation recall and precision [23]; faithfulness or factual consistency [25][26]; atomic facts [25].
- Synthetic test-set generation; single-hop and multi-hop, specific and abstract queries [9]; minimal pairs [28]; contamination or memorisation [33].
- LLM-as-a-judge; position, verbosity and self-enhancement bias [34]; length-controlled evaluation [35].
- Context collapse and brevity bias; itemised or incremental delta updates [37]; lost in the middle [38].
- "Knowledge distillation" in machine learning means training a smaller model from a larger one and is a different thing; avoid it for this work (memory, unverified usage note); say "corpus distillation" or "source distillation".

## Open questions and what was not run

- No search was refused. I did not run searches on: transcript-based skill-usage measurement; MemWalker-style navigation of summary trees; long-document question generation quality-filtering benchmarks beyond [9][10][11]; prompt caching behaviour inside batch requests (the cache page was read only to character 100,000 of 156,791); the Mokhov paper's text on early cutoff (only search results were seen) [14]; ALCE's NLI mechanics (abstract only) [23].
- The numbers in 4.2 are estimates from the arithmetic shown; the first real expertsmith builds should replace them with manifest-recorded actuals.
- No controlled evidence was found that extract-first improves book distillation specifically; that is worth one ablation using the harness: extract-only arm versus L2 versus L3 on the same exam.

## REFERENCES

1. Anthropic. [Effort (Claude API documentation)](https://platform.claude.com/docs/en/build-with-claude/effort). (read)
2. Anthropic. [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching). (read; first 100,000 of 156,791 characters)
3. Anthropic. [Pricing](https://platform.claude.com/docs/en/about-claude/pricing). (read)
4. Anthropic. [Batch processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing). (abstract; landing text only, 50% claim also in [3])
5. Microsoft. [GraphRAG default dataflow](https://microsoft.github.io/graphrag/index/default_dataflow/). (read; configuration parameters not on the page)
6. Sarthi P, et al. [RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval](https://arxiv.org/abs/2401.18059). (abstract)
7. Wu J, et al. [Recursively Summarizing Books with Human Feedback](https://arxiv.org/abs/2109.10862). (abstract)
8. Adams G, et al. [From Sparse to Dense: GPT-4 Summarization with Chain of Density Prompting](https://arxiv.org/abs/2309.04269). (abstract)
9. Ragas. [Test data generation for RAG](https://docs.ragas.io/en/stable/concepts/test_data_generation/rag/). (read)
10. IBM Research. [Know Your RAG: Dataset Taxonomy and Generation Strategies for Evaluating RAG Systems](https://arxiv.org/abs/2411.19710). (abstract)
11. [Do synthetic QA benchmarks rank RAG systems like human-labelled ones? (arXiv 2508.11758)](https://arxiv.org/abs/2508.11758). (abstract)
12. DVC. [Running pipelines](https://doc.dvc.org/user-guide/pipelines/running-pipelines). (read; lock file contents not described on the page)
13. Bazel. [Remote caching](https://bazel.build/remote/caching). (read)
14. Mokhov A, Mitchell N, Peyton Jones S. [Build systems a la carte (ICFP 2018; JFP 2020 version)](https://www.microsoft.com/en-us/research/publication/build-systems-a-la-carte/). (secondary: via search results; paper not opened)
15. [llm-git cache](https://docs.rs/llm-git/3.5.0/llm_git/llm_cache/), [xpile-llm](https://docs.rs/xpile-llm/0.1.37/src/xpile_llm/lib.rs.html), [MLflow LLM cache strategies](https://mlflow.org/articles/llm-cache-strategies/). (secondary: via a search summary; pages not opened)
16. W3C. [PROV-O: The PROV Ontology](https://www.w3.org/TR/prov-o/). (read; first 100,000 of 263,673 characters)
17. Docling technical report. [arXiv 2408.09869](https://arxiv.org/abs/2408.09869). (abstract)
18. Blecher L, et al. [Nougat: Neural Optical Understanding for Academic Documents](https://arxiv.org/abs/2308.13418). (abstract)
19. [OmniDocBench (arXiv 2412.07626)](https://arxiv.org/abs/2412.07626). (abstract)
20. Zhang H, Liu X, Zhang J. [Extractive Summarization via ChatGPT for Faithful Summary Generation](https://arxiv.org/abs/2304.04193). (abstract)
21. Ladhak F, et al. [Faithful or Extractive? On Mitigating the Faithfulness-Abstractiveness Trade-off](https://arxiv.org/abs/2108.13684). (abstract)
22. Du et al. [Enhancing Long Document Long Form Summarisation with Self-Planning](https://www.arxiv.org/abs/2512.17179). (abstract)
23. Gao T, Yen H, Yu J, Chen D. [Enabling Large Language Models to Generate Text with Citations (ALCE)](https://arxiv.org/abs/2305.14627). (abstract)
24. Rashkin H, et al. [Measuring Attribution in Natural Language Generation Models (AIS)](https://arxiv.org/abs/2112.12870). (abstract)
25. Min S, et al. [FActScore: Fine-grained Atomic Evaluation of Factual Precision](https://arxiv.org/abs/2305.14251). (abstract)
26. Es S, et al. [RAGAS: Automated Evaluation of Retrieval Augmented Generation](https://arxiv.org/abs/2309.15217). (abstract)
27. Kim Y, et al. [FABLES: Evaluating faithfulness and content selection in book-length summarization](https://arxiv.org/abs/2404.01261). (abstract)
28. Karpinska M, et al. [One Thousand and One Pairs: A "novel" challenge for long-context language models (NoCha)](https://arxiv.org/abs/2406.16264). (abstract)
29. [NovelQA: Benchmarking Question Answering on Documents Exceeding 200K Tokens](https://arxiv.org/abs/2403.12766). (abstract)
30. Pang RY, et al. [QuALITY: Question Answering with Long Input Texts, Yes!](https://arxiv.org/abs/2112.08608). (abstract)
31. Zhang X, et al. [InfiniteBench (∞Bench)](https://arxiv.org/abs/2402.13718). (abstract)
32. Bai Y, et al. [LongBench v2](https://arxiv.org/abs/2412.15204). (abstract)
33. Chang KK, et al. [Speak, Memory: An Archaeology of Books Known to ChatGPT/GPT-4](https://arxiv.org/abs/2305.00118). (abstract)
34. Zheng L, et al. [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685). (abstract)
35. Dubois Y, et al. [Length-Controlled AlpacaEval](https://arxiv.org/abs/2404.04475). (abstract)
36. Shi L, et al. [Judging the Judges: position bias in LLM-as-a-judge](https://arxiv.org/abs/2406.07791). (secondary: via a search summary; not opened)
37. Zhang Q, et al. [Agentic Context Engineering](https://arxiv.org/abs/2510.04618). (abstract)
38. Liu NF, et al. [Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172). (abstract)
39. OpenAI. [What are tokens and how to count them](https://help.openai.com/en/articles/4936856-what-are-tokens-and-how-to-count-them). (read)

Reference check 2026-12-15: 8 opened, 8 confirmed, 0 corrected, 0 dropped/flagged.
