# Cutting a corpus of books into experts — synthesis

*2026-12-16 · scope: three theme reports (r7a chapter labelling and taxonomy induction, r7b grouping labelled chapters into experts, r7c specialist agents and routing), a search of existing public packages, a reference check · requested for: expertsmith's partition step (corpus → set of experts)*

## Summary and recommendation

When a corpus holds several books on overlapping subjects, expertsmith should propose the set of experts from **chapter-level multi-label themes**, not one expert per book or per author. It should always compute those two cuts as **baselines**, and keep the theme cut only when it beats them. The step is a proposal that a person reviews in a plan file. Nothing is built until each expert is accepted.

1. **Labels come from one agent pass over all the synopses.** At 100 to 400 chapters the synopses fit in one or two prompts, so a clustering library is the wrong tool. The closest published recipe is TnT-LLM's: induce a taxonomy over batches of summaries, review it, then assign labels [1][R7a]. State the goal in the prompt ("a subject a reader would bring to one expert"), since goal-driven clustering with a written description per cluster is the method GoalEx proposes [2][R7a].
2. **Assign one primary label and at most two secondary labels per chapter, each with a quote or a takeaway as evidence.** LLMs over-apply labels in multi-label assignment (high recall, low precision) [1], so the cap and a written threshold belong in the instructions. TopicGPT attaches a supporting quote to each assignment and re-prompts on invalid ones [3].
3. **Cluster the labels, not the chapters.** Group the 20 to 100 labels into expert scopes, by average-link agglomeration on the Jaccard overlap of their chapter sets. A chapter then belongs to every expert whose labels it carries, so overlap comes for free and each expert is explained by its label list [R7b]. This is a design judgement, not a published result. It needs only the standard library.
4. **Choose the number of experts by constraints first, then by stability.** The constraints are coverage of every body chapter, a minimum of material per expert, and a cap set by routing and review. Stability is measured under bootstrap resampling. No single index is trusted alone: modularity has a resolution limit [4], and stability-based selection can favour too few clusters [R7b]. Aim for 5 to 12 experts, and stay under about 20. This is an estimate [R7c], to be checked by the routing test below.
5. **Overlap: one home per chapter, references elsewhere, and a foundations expert only when it earns its place.** In overlapping community detection, overlapping nodes are a minority and mostly sit in two or three communities [5]. That is a sensible target here: most chapters in one expert, a minority in two or three. A label shared by three or more experts that has enough material becomes a shared "foundations" expert. This follows DeepSeekMoE's shared experts by analogy only [6]: no study measures duplication between separately deployed specialist agents [R7b][R7c].
6. **Attribution survives any cut.** Every chapter keeps its source and author ids, so an expert that mixes authors still lists each author's positions side by side, as r3 requires [R3].
7. **Experts are bundles plus a roster, not always-on agents.** No controlled study shows specialist agents beating one strong generalist over the same corpus. Multi-agent results run from +80.8% to −70.0% against a single agent, depending on the task [7], and multi-agent systems cost several times the tokens [8]. So the partition emits a **roster skill**: each expert's name, scope, a "not for" line and example questions, within the Agent Skills description budget [9]. A reader opens one or a few expert bundles. For a question that spans experts, it consults the top two or three and lists their positions side by side.
8. **A partition is judged by routing.** Held-out questions are written from each chapter by a different model or prompt from the one that labelled it. They are routed with the roster alone and scored on top-1 and top-3 hit rate, coverage and ambiguity. Three arms are compared: per book, the theme partition, and one agent with search over everything [R7c]. The thresholds are for the first real builds to set.

## What already existed (public packages)

| Need | Existing | Verdict |
|---|---|---|
| Chapter notes (gists, takeaways, anchors) | expertsmith's own corpus layers (`gists.md`, `takeaways.md`, `notes/`) and their anchored line formats | reuse: the partition reads a chapter table (`chapters.jsonl`) that any note-taker can write, expertsmith included |
| Labelling, taxonomy induction, grouping, naming, routing | none found | new, in expertsmith |
| Embedding clustering | `imbed` (embeddings, k-means) | optional, and only as a second opinion on stability, behind one argument |
| Positions per author, anchors, exam | expertsmith r3 and r6 | reuse: author ids on every chapter; the routing test is another exam facet |

## The step, as expertsmith will run it

Inputs and outputs live in one **shelf** folder: a set of books' chapter notes, before any expert exists.

| # | Step | Who | Output |
|---|---|---|---|
| 1 | Build or read the chapter table: one row per chapter with `source`, `author`, `chapter`, `title`, `kind`, `sections`, `synopsis`, draft `themes` (primary first), `n_takeaways` | code | `chapters.jsonl` |
| 2 | Leave out chapters of kind front, back and index; keep exercises and appendices, weighted lower | code | the labelling set |
| 3 | Induce the label set over all synopses; assign a primary label and up to two secondary labels, each with evidence; a second run on another model for stability | agent (step `labels`) | `labels.jsonl` (one or two runs) |
| 4 | Check the labels: coverage, label counts, rare labels, near-duplicate labels, labels drawn from a single book, agreement between runs on which chapters share a label | code | the label report |
| 5 | Group labels: Jaccard agglomeration, sweep of k under constraints, homes and references, the foundations test, per-book and per-author baselines with the same metrics | code | `plan.json` (proposed) |
| 6 | Name each expert; write its scope, "not for" line and example questions; propose merges and splits; write the rationale | agent (step `experts`) | `experts.json` (decisions) |
| 7 | Review: rename, move chapters, merge or split, set `status: accepted`; code lays the decisions over the computed plan and recomputes the metrics | person + code | `experts.json` (accepted) |
| 8 | Later: build one bundle per accepted expert over its chapters, emit the roster skill, run the routing test | code + agents | expert bundles, roster |

Seams: the two agent steps (labels, experts) run through the existing `executor=` seam, with their instructions shipped as files. A `similarity=` argument keeps Jaccard over chapter sets as the default, with the TF-IDF cosine of titles and synopses beside it (`words`); embedding cosine from `imbed` goes in through its `vectorize=`. The computed plan (`plan.json`, rewritten on every run) and the decisions (`experts.json`, never written by code, keyed by stable expert ids) are separate files, so a rerun keeps every decision. Plan files are JSON (no YAML dependency). Planned, not in v1: a rerun after new books proposes changes only for chapters nobody moved by hand.

## Conflicts between the reports

- **Who proposes the labels.** r7c's procedure asks the agent for 5 to 12 *speciality* labels directly. r7a and r7b want finer labels (20 to 100) that code then groups. The synthesis follows r7a and r7b: finer labels keep the grouping step explainable and let k be swept, and the speciality names come afterwards (step 6).
- **Section-level splitting.** r7a allows a second pass that splits a two-label chapter's sections between experts. The synthesis keeps the chapter as the unit in v1, so references stay cheap, and leaves section splitting to a later version.

## Open questions

- Does routing accuracy fall as the number of experts and the similarity of their descriptions grow? No study varies these with everything else fixed. The first builds must measure it [R7c].
- Do experts beat one agent with search at 100 to 400 chapters? This needs the three-arm test, run on the first real corpus.
- Does seeding the label set from a standard scheme (DDC, UDC, a domain body of knowledge) help? No source was found. MSC cannot ship in a public package because of its NC licence [R7a].
- How healthy is overlap between deployed experts? There is no direct evidence, so the foundations threshold is a placeholder.

## REFERENCES

[R3] [expertsmith r3 — author agents: positions, persona and plurality](r3-persona-positions-plurality.md) (read)
[R7a] [expertsmith r7a — LLM-assisted thematic labelling of chapters and taxonomy induction](r7a-chapter-labelling-taxonomy.md) (read)
[R7b] [expertsmith r7b — grouping labelled chapters into experts](r7b-grouping-into-experts.md) (read)
[R7c] [expertsmith r7c — specialist agents versus generalists, and routing among experts](r7c-specialist-agents-routing.md) (read)
[1] [Wan et al., TnT-LLM: Text Mining at Scale with Large Language Models, arXiv:2403.12173](https://arxiv.org/abs/2403.12173) (read: via R7a, reference-checked)
[2] [Wang, Shang, Zhong, Goal-Driven Explainable Clustering via Language Descriptions, arXiv:2305.13749](https://arxiv.org/abs/2305.13749) (abstract)
[3] [Pham et al., TopicGPT: A Prompt-based Topic Modeling Framework, arXiv:2311.01449](https://arxiv.org/abs/2311.01449) (read: via R7a, reference-checked)
[4] [Fortunato and Barthélemy, Resolution limit in community detection, PNAS 2007, arXiv:physics/0607100](https://arxiv.org/abs/physics/0607100) (abstract)
[5] [Xie, Kelley and Szymanski, Overlapping community detection in networks: the state of the art and comparative study, ACM Computing Surveys 2013, arXiv:1110.5813](https://arxiv.org/abs/1110.5813) (abstract)
[6] [Dai et al., DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models, arXiv:2401.06066](https://arxiv.org/abs/2401.06066) (abstract)
[7] [Towards a Science of Scaling Agent Systems, arXiv:2512.08296](https://arxiv.org/abs/2512.08296) (abstract)
[8] [Anthropic, How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system) (read: via R7c, reference-checked)
[9] [Anthropic, Agent Skills: skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) (read: via R7c, reference-checked)
