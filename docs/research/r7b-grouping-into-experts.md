# Grouping labelled chapters into experts — research

*2026-12-16 · scope: overlapping clustering, choosing the number of experts, healthy overlap, baselines, a stdlib v1 algorithm, libraries · requested for: expertsmith's partition step (corpus → set of experts)*

## Summary and recommendation

1. Treat the task as clustering the labels, not the chapters. With 100 to 400 chapters carrying a few labels each, the chapter×label incidence matrix is small and sparse; grouping the (30 to 100) labels into expert scopes, then letting each chapter join every expert whose label set it carries, gives overlap for free, keeps each expert explainable by its label list, and needs no overlapping-community machinery. This is my design judgement, not a published result.
2. Overlapping community detection is the right vocabulary but the wrong v1 tool. The comparative study of 14 algorithms finds that detection under high overlapping density and diversity is still not fully resolved, and that in real networks overlapping nodes are a small share (typically under 30%) and mostly belong to 2 or 3 communities (abstract) [1]. That is a sensible target for expertsmith: most chapters in one expert, a minority in two or three.
3. Choose the number of experts by constraints first, scores second. Hard constraints (minimum chapters per expert, coverage of every chapter, a cap from the routing/tool budget) cut the candidate range to a handful; then rank by stability under resampling and by distinctiveness. Single indices (silhouette, modularity, gap statistic) are known to be unreliable alone: modularity has a resolution limit [2], stability can favour too small a k [3].
4. Overlap policy: one home per chapter, references elsewhere (no copies), and a "foundations" expert only when a label spans many experts and has enough material. By analogy with shared experts in mixture-of-experts models [4], not by direct evidence: I found no study of knowledge duplication between separately deployed specialist agents.
5. Always compute the baselines (one expert per book, per author) with the same metrics and keep the label-derived partition only if it beats them. A single coherent author voice is the case where the baseline wins; r3's per-author positions stay intact because every chapter keeps its author and work id whichever expert it sits in.
6. v1 is about 150 lines of stdlib Python: label normalisation (agent), Jaccard agglomeration, a sweep over k with constraint and stability checks, a hub test, and a plan file the person edits and re-validates. Agents name, merge and split. networkx and scikit-learn are optional; cdlib and FCA libraries are not worth a dependency.

## 1. Terminology and formulations

Standard terms: *overlapping community detection* or *cover* (a set of node sets whose union is all nodes, members may repeat; networkx exposes `is_cover` and `overlapping_modularity` [5]), *soft / fuzzy clustering* (membership degrees), *co-clustering / biclustering* (rows and columns clustered together), *formal concept analysis (FCA)* (concepts = maximal object-set / attribute-set pairs in a binary context), *set cover* and *facility location* (choose a few items covering everything), *constrained clustering* (size bounds).

| Formulation | What it gives | Fit for 100–400 chapters, reviewable | Verdict |
|---|---|---|---|
| Label clustering then derive chapter sets (my proposal) | Overlap by construction; each expert = a label list | Excellent: dozens of labels, each expert explained by its labels | **v1 default** |
| Clique percolation (k-clique communities) [6] | Overlapping node sets from adjacent k-cliques; in networkx as `k_clique_communities` [5] | Works on a chapter similarity graph; clique enumeration can blow up when dense; k and threshold are fragile | Optional, for a chapter graph |
| Link communities [7] | Clusters edges, so nodes overlap; hierarchy as a dendrogram | Natural for the label graph; a person can read the dendrogram; needs an edge-clustering implementation (not in networkx) | Candidate v2 |
| BigCLAM / community-affiliation model [8] | Probabilistic memberships; assumes overlaps are denser, which matches ground-truth communities in six large networks (abstract) | Built for large networks; needs an optimiser; weak at this size | Skip |
| Fuzzy c-means / Gaussian mixture | Soft memberships over vectors | Needs embeddings or TF-IDF vectors; sklearn offers mixtures, no overlapping `cluster` estimator [9]; threshold on membership is arbitrary | Optional with embeddings |
| Co-clustering / biclustering | Clusters chapters and labels together | scikit-learn's spectral co-clustering gives each row and column exactly one bicluster; spectral biclustering has a checkerboard structure; no free overlap [9b] | Use only as a non-overlapping seed |
| FCA (concept lattice) | Every maximal (chapter set, label set) pair; exact, deterministic | Lattice size can grow exponentially with context size (my knowledge, unverified here); iceberg lattices keep only concepts above a support threshold [10] | Use iceberg idea (support threshold), not the full lattice |
| Set cover / facility location | Pick the fewest experts (label groups) covering all chapters; greedy gives about ln n, and Feige shows that is essentially optimal [11] | Good as a coverage check and for choosing a *foundations* expert; no notion of coherence by itself | Use as a post-step, greedy |
| Constrained k-means (min/max size) [12] | Disjoint clusters with size bounds, solved as min-cost flow | Needs vectors; disjoint, so overlap must be added after | Optional extra |

## 2. Choosing the number of experts

Criteria and their known weaknesses:

- Silhouette (mean over items of (b−a)/max(a,b)) is available in scikit-learn [9] (read); it needs distances, not labels alone, and favours compact convex clusters (my knowledge).
- Modularity maximisation can miss modules smaller than a scale that depends on the network size, roughly modules with about √(2L) or fewer internal links (abstract) [2]. With sparse label graphs this pushes toward fewer, larger experts.
- Gap statistic compares within-cluster dispersion with a reference null distribution and picks the smallest k whose gap is within one standard error of k+1 (via search summary) [13]. It needs vectors and a null sampler.
- Stability under resampling (Ben-Hur et al.) scores each k by agreement of clusterings of subsamples; known weakness: a k smaller than the truth can give misleadingly high stability, so the candidate range must be kept small (via search summary of [3]).

Expertsmith-specific constraints (my judgement; numbers are placeholders to be parameters, not findings): minimum chapters per expert (start at 8, estimate) so the expert has material to answer from; minimum distinctiveness (mean pairwise Jaccard between chapter sets of two experts at most 0.3, estimate) so routing to it is justified; maximum number of experts from the routing and tool budget (start at 8, estimate); coverage of every chapter by at least one expert; mean memberships per chapter at most about 1.5, in line with the under-30% overlap finding in [1] (read, abstract).

Procedure: for each k in a small range, cut the label tree, drop or merge groups violating the minimum size, require full coverage, then rank survivors by stability (agreement across 20 resamples of chapters, adjusted Rand or Jaccard of chapter sets) and distinctiveness; take the largest k with stability above a threshold, then ask the agent to review. Report the whole table in the plan so the person sees the trade-off, not only the winner.

## 3. How much overlap is healthy

Direct evidence is thin. What I found:

- Mixture-of-experts language models isolate "shared experts" that capture common knowledge so the routed experts do not each store the same information; the abstract describes the design aim and reports whole-model comparisons, not an ablation isolating shared experts (abstract) [4]. This supports a *foundations* expert for material many specialists need, by analogy only.
- Routing queries to domain experts beats one model trained on all domains in a retrieval benchmark (via search summary of [14]), and domain-level routing generalises better than finer routing (via the survey [15]). These support specialists plus a router; they say nothing about overlap.
- In MoE pruning work, domains often share many of their top experts, so clean partitions are not the norm (via search summary of [16]).
- I did not find a study of duplicated content between separately deployed specialist agents (search negative, one query).

Principles I recommend, as judgement: (a) each chapter has one *home* expert (highest label affinity) and zero or more *reference* memberships; references are pointers to the same anchored sections, never copies, so a corrected gist or a new position record is fixed once and search results dedupe by anchor id. (b) Hub-and-spoke: a label whose chapters fall in three or more experts and which has at least the minimum size becomes a *foundations* expert (for example "star charts" in an astronomy corpus, "heat and timing" in a cooking corpus); otherwise leave it as references. (c) A generalist front (the bundle's existing router/skill) names the specialists and handles questions that cross them.

## 4. Baselines and when they win

| Baseline | Wins when | Loses when | Verdict |
|---|---|---|---|
| One expert per book | Few books (about 3 or fewer), books barely overlap in labels, or each book is a unified method | Many books on one subject: questions cut across books, and routing between near-duplicate experts fails | Default for tiny corpora and the control arm |
| One expert per author | Author voice and positions are the point; r3 recommends tracking positions per author | An author's works span unrelated subjects; an author with one short paper is too small | Control arm; also the attribution key inside any expert |
| Label-derived partition | Many books, shared subjects, cross-cutting questions | Few chapters per label; noisy labels | Default above about 5 books |

Rule for v1: compute all three, compare on coverage, mean memberships, minimum size, within-expert label cohesion (mean pairwise label Jaccard) and distinctiveness; recommend the baseline unless the label partition improves cohesion and distinctiveness by a stated margin. An expert mixing authors lists its authors, and every position record keeps `(author, work, anchor)`, so the expert reports who said what, as r3 requires.

## 5. v1 algorithm (stdlib, deterministic, agent judgement at marked steps)

Input per chapter: id, work, author, title, synopsis, takeaways, section gists, and a label set (1 to 4 labels, assigned by an agent in the chapter-note step).

1. **Normalise labels (agent).** Merge synonyms into a controlled vocabulary; write the map to the plan file. Deterministic part: lowercase, strip, count support per label, drop labels under support 3 into the nearest label or `misc` (agent confirms).
2. **Build the incidence structure.** `chapters_of[label]` as sets; chapter×label as a dict of sets.
3. **Label similarity.** Jaccard of chapter sets between labels, optionally plus token overlap of their chapters' synopses (stdlib counters, TF-IDF cosine).
4. **Agglomerate labels.** Average-link on Jaccard with a heap, giving a dendrogram of labels. Pure Python is fast at under 200 labels.
5. **Sweep k.** For each k in 2..kmax cut the dendrogram; expert chapter set = union of chapters of its labels, or labels with at least half the chapter's labels in the group (parameter, to cap overlap). Evaluate: coverage, minimum size, mean memberships, mean pairwise Jaccard of chapter sets, and stability by 20 bootstrap resamples of chapters (re-run steps 3 to 5, compare chapter sets).
6. **Homes and references.** Home = expert with most of the chapter's labels (ties broken by the larger expert); the rest are references. Foundations test: label spanning at least 3 experts with at least the minimum size gets its own expert.
7. **Baselines.** Same metrics for per-book and per-author.
8. **Write the plan file** (below).
9. **Agent steps:** name each expert and write a scope description from its labels and top chapter titles; propose merges of near-duplicate experts and splits of an expert exceeding a size cap or mixing two clusters of labels; write the rationale. Code then re-validates the edited plan.

Optional extras behind one `embedder=` argument: embed chapter synopses, use cosine in step 3, add the gap statistic or silhouette from scikit-learn as extra columns in the sweep table [9]; `networkx` for `k_clique_communities` on a chapter graph [5].

**Plan file** (YAML or JSON, one file, diff-friendly, versioned with the corpus):

```yaml
params: {min_chapters: 8, max_experts: 8, max_overlap: 1.5, min_distinctness: 0.3}
label_map: {"yeast": "fermentation", "sourdough": "fermentation"}
sweep: [{k: 4, coverage: 1.0, min_size: 9, overlap: 1.2, distinct: 0.18, stability: 0.81}, ...]
chosen_k: 5
experts:
  - id: fermentation
    name: "Fermentation and dough"   # agent-written, editable
    scope: "..."
    labels: [fermentation, hydration]
    chapters: {home: [b1-c3, b2-c1], ref: [b4-c7]}
    authors: {A: 5, B: 3}
    rationale: "..."
    status: proposed        # proposed | accepted | edited
baselines: {per_book: {...}, per_author: {...}}
```

Review: the person edits names, moves a chapter between `home` and `ref`, merges or splits experts, or sets `status: accepted`; `expertsmith plan --check` recomputes the metrics for the edited plan and prints a before/after diff; nothing is built until every expert is `accepted`. Edited choices are pinned, so a rerun after new books proposes changes only for unpinned parts (my design).

## 6. Libraries

| Library | Licence | Verdict |
|---|---|---|
| networkx | BSD-3-Clause (read: LICENSE file) [17][5] | Optional: `k_clique_communities`, `louvain`/`leiden`, `overlapping_modularity`, `is_cover`. Not needed by the default path |
| cdlib | BSD-2-Clause (read); built on networkx, optional deps with C builds [18] | Skip: large dependency surface; it is the place to look up an algorithm, then port the few lines needed |
| scikit-learn | BSD-3-Clause (read: COPYING file) [19] | Optional extra: silhouette, mixtures; no overlapping clustering estimator in `sklearn.cluster` [9] |
| concepts (FCA) | MIT (read); needs `bitsets`, `graphviz` (rendering needs the Graphviz binary) [20] | Skip as a dependency; the iceberg idea (support-pruned concepts) is cheap to do with sets |
| k-means-constrained | Exists, min and max sizes (listing only; licence not checked) [12] | Optional if embeddings are used |

## Open questions

- Label quality is the dominant risk: how consistent are agent-assigned labels across chapters and runs? A first build should measure label agreement between two agent runs before tuning anything above.
- The numeric defaults (min 8 chapters, max 8 experts, overlap 1.5, distinctiveness 0.3) are placeholders; they need a pilot corpus of a few books.
- Are references (not copies) enough for answer quality when a specialist needs a foundation chapter? Test with the r6 exam in arms: specialist with references versus with copies.
- Link-community clustering on the label graph [7] is a promising v2 but unimplemented in the libraries I checked; effort unknown.
- Not searched: LLM-based topic labelling and clustering papers (for example LLM topic modelling), and multi-agent routing studies with overlapping knowledge bases beyond the one query above.

## REFERENCES

[1] [Xie J, Kelley S, Szymanski BK. Overlapping community detection in networks: the state of the art and comparative study. ACM Computing Surveys 2013. arXiv:1110.5813](https://arxiv.org/abs/1110.5813) (abstract)

[2] [Fortunato S, Barthélemy M. Resolution limit in community detection. PNAS 2007. arXiv:physics/0607100](https://arxiv.org/abs/physics/0607100) (abstract)

[3] [Ben-Hur A, Elisseeff A, Guyon I. A stability based method for discovering structure in clustered data. Pac Symp Biocomput 2002; weaknesses per Tibshirani and Walther](https://sites.stat.washington.edu/wxs/Stat592-w2011/Literature/tibshirani-walther-prediction-strength-2005.pdf) (secondary: via search summary)

[4] [Dai D et al. DeepSeekMoE: towards ultimate expert specialization in mixture-of-experts language models. arXiv:2401.06066](https://arxiv.org/abs/2401.06066) (abstract)

[5] [NetworkX community algorithms (v3.7)](https://networkx.org/documentation/stable/reference/algorithms/community.html) (read)

[6] [Palla G, Derényi I, Farkas I, Vicsek T. Uncovering the overlapping community structure of complex networks in nature and society. Nature 2005. arXiv:physics/0506133](https://arxiv.org/abs/physics/0506133) (abstract)

[7] [Ahn Y-Y, Bagrow JP, Lehmann S. Link communities reveal multiscale complexity in networks. Nature 2010. arXiv:0903.3178](https://arxiv.org/abs/0903.3178) (abstract)

[8] [Yang J, Leskovec J. Structure and overlaps of communities in networks. arXiv:1205.6228](https://arxiv.org/abs/1205.6228) (abstract; it introduces the affiliation-graph model, the base of BigCLAM; the BigCLAM paper itself was not opened)

[9] [scikit-learn clustering user guide](https://scikit-learn.org/stable/modules/clustering.html) (read, first 100k characters)

[9b] [scikit-learn biclustering user guide](https://scikit-learn.org/stable/modules/biclustering.html) (read)

[10] [Stumme G et al. Computing iceberg concept lattices with Titanic. Data Knowl Eng 42(2), 2002](https://www.kde.cs.uni-kassel.de/stumme/papers/2004/stumme2004iceberg.pdf) (secondary: via search summary; exponential-size claim not verified)

[11] [Feige U. A threshold of ln n for approximating set cover. JACM 1998](https://courses.cs.duke.edu/spring07/cps296.2/papers/p634-feige.pdf) (secondary: via search summary)

[12] [Bradley PS, Bennett KP, Demiriz A. Constrained k-means clustering. MSR-TR-2000-65](https://www.microsoft.com/en-us/research/publication/constrained-k-means-clustering/) (abstract, via search summary); [k-means-constrained](https://pypi.org/project/k-means-constrained) (listing only)

[13] [Tibshirani R, Walther G, Hastie T. Estimating the number of clusters in a data set via the gap statistic. JRSS B 63(2), 2001](https://ideas.repec.org/a/bla/jorssb/v63y2001i2p411-423.html) (abstract, via search summary)

[14] [RouterRetriever: routing over a mixture of expert embedding models. arXiv:2409.02685](https://arxiv.org/pdf/2409.02685) (secondary: via search summary)

[15] [Doing more with less: a survey on routing strategies for resource optimisation in LLM-based systems. arXiv:2502.00409](https://arxiv.org/pdf/2502.00409) (secondary: via search summary)

[16] [Laying off experts: domain-conditioned pruning of mixture-of-experts models. arXiv:2612.01722](https://arxiv.org/pdf/2612.01722) (secondary: via search summary; title and arXiv number as returned by the search, not checked)

[17] [networkx LICENSE.txt](https://github.com/networkx/networkx/blob/main/LICENSE.txt) (read: "distributed with the 3-clause BSD license")

[18] [cdlib repository](https://github.com/GiulioRossetti/cdlib) (read)

[19] [scikit-learn COPYING](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING) (read: "BSD 3-Clause License")

[20] [concepts repository (xflr6)](https://github.com/xflr6/concepts) (read)

Not verified (memory, unverified): Rousseeuw's silhouette (1987), Bezdek's fuzzy c-means, Kluger et al. spectral biclustering, Ganter and Wille on FCA, Nemhauser et al. on submodular facility selection.
