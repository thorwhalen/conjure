# Specialist agents versus generalists, and routing among experts — research

*2026-12-16 · scope: multi-agent versus single-agent evidence, routing, mixture-of-experts analogy, cross-expert questions, roster and evaluation · requested for: expertsmith's partition step (corpus → set of experts)*

## Summary and recommendation

1. I found no controlled study showing that several specialist agents, each with its own retrieval corpus, beat one strong generalist over the same corpus. The evidence is mixed: a lead-plus-subagents research system beat a single agent by 90.2% on its own internal eval, on breadth-first tasks [1]; a 260-configuration study found multi-agent results from +80.8% to -70.0% against a single agent depending on the task [2]; and another paper reports that the multi-agent edge shrinks as models improve [3]. A web search for direct domain-specialised RAG head-to-heads returned only an enterprise paper and a practitioner blog, which I did not open (search summary only).
2. Multi-agent costs are real: about 15 times the tokens of a chat, 4 times for a single agent [1]; failures cluster in design, inter-agent misalignment and verification (14 modes in the MAST taxonomy) [4].
3. So the default for expertsmith should be: the partition produces experts as bundles (a scope description, a chapter list, an index), and a single reader agent can load one or several of them. A "roster" skill that routes is cheap; running each expert as a separate always-on agent is optional.
4. Routing quality depends on the expert descriptions. Tool-selection accuracy falls as the catalogue grows and when items look alike [8][9], and I found no study that varies expert count and similarity with everything else fixed (searched; negative). The only operating numbers I can give are estimates: aim for 5 to 12 experts per corpus, never more than about 20 (estimate, to be validated by the routing test below).
5. Each expert should carry a distinct scope statement, a "not for" statement, 5 to 10 example questions it answers, and its exclusive and shared chapters. Anthropic's skill guidance asks for what the skill does and when to use it, in the third person, within 1,024 characters [6][7].
6. Cross-expert questions: consult the top two or three experts (a panel of retrieval calls, merged by one convening step), keep the source tag on every passage, and list positions side by side. Shared material (concepts several experts need) should be a shared core, as in DeepSeekMoE's shared experts [10].
7. Evaluate a partition by routing: held-out questions made from chapters, routed with the roster, scored as top-1 and top-k hit rate, coverage by the union of routed experts, and ambiguity (questions that two experts claim equally). Section 6 gives the design.

## 1. Terminology

- Routing (Anthropic): a workflow where "routing classifies an input and directs it to a specialized followup task" [5]. Orchestrator-workers: a central model breaks a task into subtasks it chooses at run time, delegates and synthesises [5].
- Query routing / source selection in RAG, also "federated search" [11]; "expert retrieval" with a router over domain-specific retrievers [12].
- Mixture of experts (MoE), top-k gating, shared experts, expert specialisation, load balancing [10][13]. Mixture-of-Agents (MoA) is a different thing: several models answer and an aggregator merges [14].
- For the partition itself, the data-side terms are: soft or fuzzy clustering, overlapping community detection, multi-label topic assignment (topic models that give a document several topics). BERTopic assumes one topic per document and proposes using HDBSCAN's probability matrix as a proxy for multi-topic distributions (abstract and snippet only) [15]. I did not search fuzzy c-means or overlapping community detection methods (for example link-based ones); terms are given from general knowledge (memory, unverified).
- Agent Skills: "description" as the routing key, loaded at level 1, always in the system prompt [6].

## 2. Specialists versus a generalist

| Claim or evidence | Source and strength | Verdict for expertsmith |
|---|---|---|
| Lead agent with parallel subagents beat single-agent Opus 4 by 90.2% on an internal research eval; token use explained about 80% of variance on BrowseComp | [1] (read; vendor's own eval) | Gain comes from breadth and parallel reading; expertsmith's questions are mostly about a fixed corpus, so weak transfer |
| Multi-agent systems use about 15 times the tokens of chat; the post says domains where all agents must share context or have many dependencies are not a good fit today | [1] (read) | Cross-expert questions are exactly the shared-context case; keep multi-agent optional |
| Across 260 configurations, multi-agent ranged from +80.8% to -70.0% against single agent; tool-heavy tasks pay overhead; independent agents without central verification propagate errors | [2] (abstract) | Architecture must match the task; use central merge for cross-expert questions |
| Multi-agent benefits shrink as frontier models improve; cascading between single and multi gave 1.1 to 12% accuracy gain and up to 20% cost reduction | [3] (abstract) | Start with single reader; escalate to panel only for questions the router flags as spanning |
| 14 failure modes in three groups: system design, inter-agent misalignment, task verification, from over 1,600 annotated traces | [4] (abstract) | Treat handoff loss as a design risk; pass scope and anchors, not summaries |
| Subagent tasks need an objective, output format, tool guidance, and clear boundaries; vague boundaries led to duplicated work and coverage gaps | [1] (read) | Each expert's scope statement is its task boundary |
| Domain-specialised experts with a semantic router beat centralised RAG on precision, modularity, scalability (enterprise paper, unnamed here) | search summary only, not opened | Cannot verify; do not rely on it |
| Routing among specialist retrievers beat a single multi-task encoder by 3.2 points on BEIR, and helped datasets without a matching expert | [12] (abstract) | Supports routing over specialists for retrieval; but those are retrievers, not agents |
| Routing queries to a subset of sources matched accuracy of querying all sources, with up to 80.65% less communication and 52.50% less latency | [11] (abstract) | Cost argument for routing; at 5 to 20 books the saving is small |

Overall: specialisation pays when the corpus is too large to read at once, when sub-corpora have different vocabularies, or when scopes are cheap to describe. For 100 to 400 chapters a single agent with a good search index over everything is a strong baseline, and expertsmith should keep it as the comparison arm (see section 6). Estimate: the main value of experts here is the human-facing unit (a named speciality a person can pick and review), more than a measured accuracy gain.

## 3. Routing

What the sources say:
- Anthropic: routing works when "classification can be handled accurately", and complexity should be added only when it demonstrably improves outcomes [5].
- Skills are chosen by matching the request to the description among "potentially 100+" skills; each skill's metadata costs about 100 tokens (read) [6][7]. So a roster of 20 experts costs about 2,000 tokens in context, which is cheap; the limit is discrimination, not tokens.
- Tool selection degrades with catalogue size: one report cites 92.4% at 15 tools falling to 78.2% at 640 for the naive all-in-context approach (search summary only, not opened) [8]; other benchmarks report steeper falls and confusion between similar tools (search summary only) [8][9]. RAG-MCP reports selection accuracy rising from 13.62% to 43.13% when tools are retrieved first (abstract) [16]. Transfer to experts is by analogy; none of these varies similarity of descriptions with other factors fixed.
- LLM-routing benchmarks (choosing among models) find many routers reach nearly the same accuracy and trail an oracle by 10 to 30 points (search summary only) [17]. That is about model choice, not expert choice.

What makes a description routable (my synthesis from [5][6][7], an inference, not measured):
- one sentence of positive scope in the vocabulary a user would use, not the author's jargon;
- a "not for" sentence naming the neighbouring expert and what it covers, written symmetrically on both;
- 5 to 10 example questions, which also serve as routing tests;
- third person, what it covers and when to use it [7];
- distinct names (speciality, not book title).

Two failure modes to design for: overlap (two experts claim the question; the router picks arbitrarily) and gaps at boundaries (a question that needs a chapter sitting in neither expert's scope).

## 4. The mixture-of-experts analogy

| MoE idea | Source | Transfers to expertsmith? |
|---|---|---|
| Top-k routing of each token to a few experts | Mixtral: top-2 of 8 per token per layer [18] (abstract) | Yes in shape: route a question to the top 1 to 3 experts |
| Load balancing so no expert is idle or overloaded; simplified top-1 routing | Switch Transformers [13] (abstract; auxiliary loss detail not read) | No: an idle expert is not a training problem here. But a very unequal split (one expert with 60% of chapters) is a signal the cut is wrong |
| Fine-grained experts, more of them, more active at once, for flexible combinations | DeepSeekMoE [10] (abstract) | Yes: prefer narrower experts that can be combined over a few broad ones, within what a person can review |
| Shared experts always active, to hold common knowledge and reduce redundancy among routed ones | DeepSeekMoE [10] (abstract; "knowledge hybridity" rationale not read) | Yes, strongly: a shared core (definitions, terms, glossary) every expert loads, so chapters need not be duplicated |
| Experts specialise in some learned way | The abstracts do not say; I recall that Mixtral's analysis found little domain specialisation (memory, unverified) | Do not assume: unlike neural experts, expertsmith's experts are specialised by construction, from the human-readable scope |
| Training experts jointly with the router | [10][13] | No: no gradients; the router is a description and an LLM |

## 5. Cross-expert questions and attribution

Options, in increasing cost:
1. Single reader with the roster: the reader loads the relevant experts' scope and searches their chapters. Cheapest; no handoff.
2. Panel: the router picks 2 to 3 experts, each answers from its own chapters, a convening step merges. This is orchestrator-workers [5]. Risks: duplicated work, coverage gaps and misalignment [1][4]; give each expert an objective, output format and boundary [1].
3. Convening agent that reads the experts' answers and flags disagreement, listing positions side by side with their source authors (matches the position-conflict design in r3, not repeated here).

Attribution survives if every passage carries a stable source tag (book, chapter, section anchor) through retrieval and merging; a multi-agent attributed-QA system (RAGentA) reports a faithfulness gain of 10.7% from in-line citations with second-stage retrieval (search summary only; I could not read the PDF) [19]. Decide the rule early: the merging step may paraphrase but must not drop or rewrite anchors. A chapter in two experts keeps one identity, so the same passage is not counted twice.

## 6. Recommendations for expertsmith

Options for the cut, with a verdict:

| Option | Strength | Weakness | Verdict |
|---|---|---|---|
| One expert per book | Trivial, deterministic, reviewable | Overlapping books give near-duplicate experts and routing ties; reader must know which book | Baseline arm and fallback for 1 to 3 books |
| One expert per author | Matches the "author agent" idea of earlier research | Same overlap problem; an author's books may span subjects | Use when positions of a person matter, as a view over the same chapters |
| Chapter-level multi-label themes | Experts follow subjects; overlap is explicit | Needs a judgement step; labels drift | Default for 5 or more books |
| Embedding clustering | Cheap, no labelling effort | Optional dependency; hard clusters ignore overlap | Optional extra, as a proposal generator only |

Procedure (deterministic part in code, judgement by an agent following written instructions):
1. Code: build a chapter table from the notes; compute term overlap (TF-IDF or plain token counts, no new dependency) and a chapter-by-chapter similarity; flag near-duplicate chapters across books.
2. Agent: propose 5 to 12 speciality labels from titles, synopses and takeaways; assign each chapter 1 to 3 labels with a one-line reason; mark one primary label.
3. Code: compute sizes, overlap matrix, orphan chapters (no label), oversized experts (above about 35% of chapters, estimate), and the pair similarity of scope descriptions.
4. Agent: write each expert's scope, not-for sentence and example questions; list the shared core.
5. Human: review the table (name, scope, chapters, overlap, rationale), edit, then build.

How many experts: a router and a reader cope with a roster of 20 at about 2,000 tokens [6][7]; a person reviewing a rationale table is the tighter limit. Estimate 5 to 12, hard cap near 20.

Metadata each bundle should carry: name (speciality), scope, not-for, example questions, chapter and section list split into exclusive and shared, overlap with each other expert, source books and authors, date and version of the partition.

Roster or router skill: yes, emit one. A short skill that lists each expert's name, scope and not-for line and tells the reader which bundle to open; it is the same mechanism as the skills level-1 metadata [6]. It adds no dependency and doubles as the evaluation harness.

Evaluating a partition by routing:
1. For each chapter, an agent writes 2 to 3 questions answerable only from it (held out from the descriptions).
2. Route each question with the roster only (description-only, no chapter text); record the top-1 and top-3 experts.
3. Hit rate: does a routed expert contain the source chapter? Report top-1 and top-3.
4. Coverage: for questions needing two chapters, does the union of the routed experts contain both?
5. Ambiguity: share of questions where two experts have the answer chapter (expected for shared chapters) versus where the router splits between experts that do not (a description problem).
6. Compare against the per-book partition and against one-expert-over-everything with search; keep the multi-label partition only if its routing hit rate and reviewability justify the extra judgement step. Thresholds are for the first builds to set; I have no external numbers to offer.
Cost estimate: 300 chapters times 3 questions is 900 routing calls on short prompts; with a small model this is cheap (estimate, not measured).

## Things not asked

- The partition is a view, not a copy: keep the chapter table as the source and generate bundles from it, so that re-cutting after a new book is cheap.
- Hard evaluation of multi-label labels is circular if the same agent writes labels and questions; use a different model or prompt for the questions.
- Description drift: when books are added, re-run routing tests, since a new neighbour can make an old description ambiguous.

## Open questions

- Does routing accuracy fall as expert count and description similarity rise, in a corpus-expert setting? I found no study; expertsmith's own build will have to measure it.
- Do the experts add accuracy over a single agent with a search index at 100 to 400 chapters? Needs the three-arm test in section 6.
- Mixtral's expert-specialisation analysis and the MoE load-balancing details were not read (abstract level only).
- The enterprise multi-agent RAG paper and the tool-count benchmarks came from search summaries; open them before quoting numbers.
- Queries not run: fuzzy c-means and overlapping community detection methods; RouterRetriever's expert count; description-similarity effects on router accuracy beyond one search.

## REFERENCES

1. Anthropic. How we built our multi-agent research system. [anthropic.com](https://www.anthropic.com/engineering/multi-agent-research-system) (read)
2. Towards a Science of Scaling Agent Systems. arXiv:2512.08296. [arxiv.org/abs/2512.08296](https://arxiv.org/abs/2512.08296) (abstract)
3. Single-agent or Multi-agent Systems? Why Not Both. arXiv:2505.18286. [arxiv.org/abs/2505.18286](https://arxiv.org/abs/2505.18286) (abstract)
4. Why Do Multi-Agent LLM Systems Fail? arXiv:2503.13657. [arxiv.org/abs/2503.13657](https://arxiv.org/abs/2503.13657) (abstract)
5. Anthropic. Building effective agents. [anthropic.com](https://www.anthropic.com/engineering/building-effective-agents) (read)
6. Anthropic. Agent Skills overview. [platform.claude.com](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) (read)
7. Anthropic. Skill authoring best practices. [platform.claude.com](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) (read)
8. Search results on tool-selection degradation (LongFuncEval, MTU-Bench, TaskBench, TRAJECT-Bench, a cloud tool-access paper). [LongFuncEval arXiv:2505.10570](https://arxiv.org/html/2505.10570v1) (secondary: via search summary)
9. TRAJECT-Bench. arXiv:2510.04550. [arxiv.org/pdf/2510.04550](https://arxiv.org/pdf/2510.04550) (secondary: via search summary)
10. DeepSeekMoE. arXiv:2401.06066. [arxiv.org/abs/2401.06066](https://arxiv.org/abs/2401.06066) (abstract)
11. RAGRoute. arXiv:2502.19280. [arxiv.org/abs/2502.19280](https://arxiv.org/abs/2502.19280) (abstract)
12. RouterRetriever. arXiv:2409.02685. [arxiv.org/abs/2409.02685](https://arxiv.org/abs/2409.02685) (abstract)
13. Switch Transformers. arXiv:2101.03961. [arxiv.org/abs/2101.03961](https://arxiv.org/abs/2101.03961) (abstract)
14. Rethinking Mixture-of-Agents (Self-MoA). arXiv:2502.00674. [arxiv.org/abs/2502.00674](https://arxiv.org/abs/2502.00674) (abstract; used only for the MoA definition and caution that mixing can lower average quality)
15. BERTopic. arXiv:2203.05794. [arxiv.org/pdf/2203.05794](https://arxiv.org/pdf/2203.05794) (secondary: via search summary)
16. RAG-MCP. arXiv:2505.03275. [arxiv.org/abs/2505.03275](https://arxiv.org/abs/2505.03275) (abstract)
17. Routing-plateau and LLMRouterBench results. [arxiv.org/abs/2606.07587](https://arxiv.org/abs/2606.07587), [arxiv.org/html/2601.07206](https://arxiv.org/html/2601.07206) (secondary: via search summary)
18. Mixtral of Experts. arXiv:2401.04088. [arxiv.org/abs/2401.04088](https://arxiv.org/abs/2401.04088) (abstract; specialisation analysis: memory, unverified)
19. RAGentA. arXiv:2506.16988. [arxiv.org/pdf/2506.16988](https://arxiv.org/pdf/2506.16988) (secondary: via search summary; PDF not readable)
