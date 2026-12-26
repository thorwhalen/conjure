# From formulas to tested scripts — research

Date: 2026-12-15. Theme R2 for `expertsmith`. Method: 6 web searches and about 25 page fetches (arXiv abstracts opened by id, library docs, repo pages). Most sources are read at abstract or landing-page level only; each reference is marked. Where a claim rests on a source not marked (read), the sentence says so.

## Summary and recommendation

**Main finding.** No system turns the formulas of a book into tested scripts end to end. What exists is (a) paper-to-code agents and benchmarks, whose measured success is low and whose graders are mostly LLM judges or hand-written tests [1]-[6]; (b) a mature, deterministic toolbox for the pieces (SymPy, lambdify, Hypothesis, pint) [8]-[13]; and (c) evidence that the weak point is the test oracle: tests an LLM writes after, or from, the code it checks tend to agree with the code's mistakes [15]. So the design that follows from the evidence is: let the LLM propose the implementation, but take the expected values from the source text (worked examples, tables), from an independent route (SymPy of the LaTeX, a reference library), or from stated invariants, and never from the code under test.

**Recommended pipeline (detail in section 5).**

1. Deterministic: select candidate formulas by cheap rules (numbered equations, "Algorithm n", "Example n", a worked-example nearby), and extract worked-example numbers with programmatic table parsing, not LLM transcription.
2. LLM: write one function per method with a docstring that carries the section anchor and equation number; write tests in three independent families (source examples, invariants, differential).
3. Deterministic gate: run the tests; accept only functions that pass at least one test whose expected value comes from the source or an independent reference; mark the rest `unverified` in the manifest instead of dropping them.
4. Human review: only the oracle list (which numbers were taken from the source, and whether they were transcribed correctly), not the code.

**Expected cost (estimate, not measured by me).** The one public number I found is about $0.50 to $0.70 to generate a whole repository from one paper with o3-mini in PaperCoder [7]. A per-formula pipeline for a book with 50 to 200 scriptable formulas is therefore likely in the low tens of dollars at 2026 prices (estimate, my extrapolation).

**Things you did not ask about but should know.** Formula-to-code is fragile to how the formula is written (LLMs are not "syntactically robust" on formulas [16]); LLMs introduce hallucinated decimal points and unit slips when transcribing numbers from tables [17]; benchmark gold values themselves are wrong often enough to matter [14]; and the legal position of formulas is favourable but the surrounding prose is not (section 6).

## 1. Methods and systems

| System | What it does | Measured result | Source status |
|---|---|---|---|
| PaperCoder / Paper2Code | Three-stage multi-agent pipeline (planning, analysis, generation) turning an ML paper into a repository; Apache-2.0 | Abstract claims it beats baselines on PaperBench and its own benchmark but gives no numbers; reference-based model-judge example scores 4.5 of 5 on one paper; about $0.50-0.70 per repository with o3-mini [1][7] | (abstract), repo page (read) |
| AutoReproduce | Multi-agent end-to-end reproduction; "paper lineage" mines cited literature; sampling-based unit testing | Abstract claims consistent gains over baselines on PaperBench and its own benchmark, no numbers [2] | (abstract) |
| SciCode | 80 main problems, 338 subproblems across 16 natural-science subfields; scientist-written gold solutions and tests | Best model in the paper (Claude 3.5 Sonnet) solved 4.6% of problems in the most realistic setting [3]. A later audit reports score-suppressing defects in 58 of 64 main problems (wrong gold values or tolerances, spec gaps, cascading subproblems) [14] | [3] (abstract); [14] (secondary: via search snippet) |
| PaperBench | 20 ICML 2024 papers, 8,316 rubric items co-written with authors, LLM judge | Best agent 21.0%; ML PhD students on a subset still did better [4]. A secondary summary says agents quit early or fail to plan [18] | [4] (abstract); [18] (secondary: via search snippet) |
| ResearchCodeBench | 212 challenges from 2024-2025 ML papers, implement the paper's novel contribution | Best pass rate 37.3% (Gemini-2.5-Pro-Preview), then 32.3% and 30.8% [5] | (abstract) |
| LMR-Bench | 28 tasks from 23 NLP papers; repo with masked functions; unit tests plus LLM code-correctness judge | "Persistent limitations in scientific reasoning and code synthesis"; no numbers in abstract [6] | (abstract) |
| FEM-Bench | 33 finite-element tasks; reference numeric tests and expected-failure tests | Best model completed 30 of 33 at least once and 26 of 33 on all five tries; best test-writing joint success 73.8% [19] | (abstract) |
| MMSciCode | 624 expert-annotated research coding problems, expert-written unit tests | Described only [20] | (secondary: via search snippet) |

**Reading across them.** These benchmarks give the model the paper and ask for a repository or one function. Success falls from about a third on single, well-scoped functions in ML papers [5] to a few percent on multi-step science problems [3]. That is the scoped, single-function case closest to `expertsmith`, so assume the first-pass failure rate for non-trivial methods is high and design for verification, not for trust. All dates are those of the papers; newer model generations will score higher (the SciCode figure is from the original paper and is stale for current models).

**Failure modes reported.** Cascading errors through dependent subproblems and all-or-nothing scoring [14]; spec gaps and wrong gold values [14]; agents stopping early [18]; flawed algorithm design, wrong problem mapping, edge-case mishandling in general code benchmarks [21] (secondary, via search snippet); wrong expected value in an LLM-written test of a numerical integrator, found only by recomputing in numpy [22] (secondary, via search snippet).

**Formula-specific evidence.** A study of formula-to-code prompts finds LLMs "not syntactically robust": equivalent rewritings of the same formula produce different code, worst when reasoning is required; a reduction pre-processing step raised robustness from 54.05% to 74.42% [16]. Implication: normalise the formula (for example through SymPy simplification) before prompting, and test the generated function against several equivalent forms.

## 2. Symbolic routes

- **`sympy.parsing.latex.parse_latex`.** Two backends: ANTLR (default, ported from latex2sympy, needs the `antlr4` runtime pinned to 4.11) and a newer Lark backend. The docs mark the whole feature experimental. ANTLR can silently parse only part of an input (`x -` returns `x`), while Lark raises an error; `||x||` becomes `Abs(Abs(x))`. Lark's documented support includes fractions, roots, trig, simple sums and products, definite and indefinite integrals, first-order derivatives and single-variable limits; it does not support matrices, higher-order or partial derivatives, or multiple integrals [8] (read). SymPy itself is BSD-licensed (memory, unverified).
- **`latex2sympy2`.** MIT, pure Python (Java only to regenerate the parser), about 145 stars; adds matrices, determinants, user-defined variables and functions; no unit handling; rejects partial parses in strict mode; unbraced multi-character subscripts split (`x_22` reads as `x_2*2`) [9] (read, landing page; release date not confirmed).
- **LLM-to-SymPy wrappers.** `symantex` uses structured-JSON LLM calls to produce SymPy objects and logs failures [23] (secondary: via search snippet). A physics benchmark pipeline used regex rewriting before SymPy's parser and checked equivalence numerically because SymPy's symbolic equality was unreliable across equivalent forms [24] (secondary: via search snippet). I found no head-to-head benchmark of parser versus LLM on the same equations, so the comparison below is design reasoning, not measurement.
- **`lambdify`.** Turns a SymPy expression into a numpy/scipy/mpmath/jax function, with optional common-subexpression elimination; it uses `exec`, so only feed it trusted expressions [10] (read). Given LLM-influenced LaTeX, treat the parse result as data and validate the free symbols before lambdifying.

**When symbolic parsing beats LLM generation (reasoned, not measured).** Use it when the formula is a closed-form expression (no loops, no prose conditions): the parse is deterministic, auditable and gives an independent oracle (evaluate the parsed expression at test points and compare with the LLM function). Use the LLM when the method is procedural (an algorithm, an iteration, a recursion), uses matrices or indexed sums beyond the parsers' subset, or relies on text conventions (what `n` means, which norm). The strongest design uses both: SymPy as the independent oracle for the closed-form core, the LLM for the surrounding procedure. A parse that does not consume the whole string must count as a failure, not a partial success.

## 3. Test oracles

**Evidence that tests catch LLM errors.** Adding about 80 times more tests to HumanEval cut measured pass@k by 19.3 to 28.9% across 26 models and changed rankings, so thin tests overstate correctness [11] (abstract). Metamorphic prompt testing (paraphrase the prompt, compare the programs) flagged 75% of GPT-4's wrong programs at an 8.6% false-positive rate on HumanEval [12] (abstract). LLM-synthesised property-based tests reached validity and soundness in 2.4 samples on average, but covered only about 21% of the properties extractable from API docs [13] (abstract). None of these is specific to numerical formula code; treat them as supporting, not decisive.

**Evidence that LLM-written tests are weak oracles.** Reported in secondary sources I only saw as search snippets: faults in generated code are replicated in tests generated afterwards (fault detection 14% versus 25% when tests are generated independently), and in a small HumanEval case most failing generated tests were wrong expected outputs rather than bad inputs [15]. A wrong oracle is invisible to coverage tools [25]. The mitigation these sources point to is the one adopted here: derive oracles from the specification (the book), not from the implementation.

**Oracle families for `expertsmith`, in decreasing order of independence.**

1. **Source-derived examples** (worked examples, numeric tables, exercises with printed answers). Independent of any code; highest value. Risk: transcription. LLMs introduce hallucinated decimal points and unit errors when extracting numbers from legacy scientific PDFs [17] (secondary: via search snippet), and a workshop paper routes table extraction through programmatic code rather than the LLM [26] (secondary: via search snippet). So: extract numbers with a parser from the Markdown/LaTeX table, and have a second pass check every number appears verbatim in the section text. I found no published work on textbook worked examples as test oracles, so this is a gap, which supports building it in `expertsmith`.
2. **Differential testing against a reference library** (numpy, scipy, sklearn, statsmodels) when one implements the method. Strong, but only for the standard parts; note the book's convention can differ from the library's (ddof, normalisation, sign). Compare on random inputs with tolerances; a mismatch is a prompt to read the book's convention, not automatically a bug.
3. **Independent symbolic route** (section 2): evaluate the SymPy-parsed expression and compare.
4. **Property-based tests (Hypothesis)** for invariants the text states: symmetry, normalisation (a distribution sums or integrates to 1), limits, monotonicity, special cases (n=1), scaling. Hypothesis is a mature Python library under MPL-2.0 [27] (read). Properties have to be extracted from the text, ideally as a quoted sentence; the evidence that an LLM does this well is modest (21% property coverage in [13]).
5. **Metamorphic relations**: scaling, permutation, additivity, conservation. A recent paper uses an LLM to pick relations from a catalogue (scaling, symmetry, additivity, conservation, monotonicity) for scientific code [28] (secondary: via search snippet).
6. **Dimensional analysis (pint)**: BSD-3-Clause [29] (read, licence file); the docs landing page lists dimensionality checks and numpy support but I did not read those pages. Useful when the text states units; cheap, catches exponent and factor errors. Optional.
7. **Self-consistency across independent generations**: generate two implementations from different prompts or paraphrases and compare on random inputs. Disagreement flags a problem [12]; agreement is weak evidence, because correlated mistakes are the known failure [15].

**Acceptance rule (proposal).** A script is `verified` only if it passes at least one test of family 1, 2 or 3 and no test fails; one passing family-4 to 7 test alone gives `plausible`. Record which families backed each script.

## 4. What to script, and provenance

**Selection (proposed criteria; no source defines them for books).** Script a formula when it is (a) computable: inputs and outputs can be typed, no undefined primitives; (b) used: referenced later, named, or boxed, or the section is an algorithm or method; (c) non-trivial: not an identity or a one-line product that the reader would write inline; (d) testable: has a worked example, an invariant or a reference implementation. Leave as LaTeX: definitions, identities, derivation steps, asymptotic statements, proofs, anything needing unstated context. Cheap deterministic signals: equation labels (`\label`, `\tag`), "Algorithm", "Example", "Theorem" environments, and how often the symbol set recurs.

**Provenance in code (convention, my proposal).** One function per method; docstring first line states the result, then a `Source:` block (book or corpus id, section anchor, equation number, page if known), then `Conventions:` (index base, norm, ddof). Machine-readable twin: a `scripts/manifest.json` row per function (name, section anchor, equation label, oracle families, status verified/plausible/unverified, source hash). Tests carry the same anchor in their docstring plus a `source_quote` string holding the text the expected number came from. This also gives the human reviewer one list to audit.

## 5. Recommended pipeline

| Step | Kind | Verified by | Human |
|---|---|---|---|
| 1. Parse sections, find equations, algorithms, examples, tables | Deterministic | Counts and anchors checked against the section tree | No |
| 2. Rank candidates (section 4 criteria) | Deterministic rules, optional cheap LLM tie-break | Sampling | Approves the selection list once per book |
| 3. Extract worked-example numbers and tables | Deterministic parser; LLM only to map prose to (inputs, expected) | Every number must appear verbatim in the section text | Spot-check |
| 4. Try SymPy parse of closed-form formulas (Lark first, strict) | Deterministic | Full-string consumption, free-symbol check | No |
| 5. Write function plus docstring plus provenance | LLM | Static checks, import, runs | No |
| 6. Write tests: source examples, properties, differential | LLM for properties and differential harness; step 3 and 4 values for oracles | Tests run against the function and against a deliberately mutated copy (mutants must fail) | No |
| 7. Gate and label verified, plausible, unverified | Deterministic | Acceptance rule in section 3 | No |
| 8. Review oracle list and disagreements | | | Yes: unverified items, any source-vs-library disagreement, extracted numbers |

The mutation check in step 6 reuses the idea in [13] (property mutants) and guards against vacuous tests. Prompt for the formula in a normalised form and, for high-value formulas, in two equivalent forms, per [16].

**Cost notes (estimates).** Step 5 and 6 dominate; per formula roughly two to four short LLM calls plus retries, so tokens scale with the number of selected formulas, not with book length. PaperCoder's published $0.50-0.70 per full repository [7] bounds the order of magnitude for a whole book to dollars to low tens of dollars; I did not measure this. Deterministic steps cost nothing but engineering time. The expensive resource is the human oracle review, so keep that list short and ordered by risk.

**Languages.** Python first. JS and Rust can be generated later by translating the verified Python function and re-running the same expected-value tests as shared fixtures (`tests/cases.json`), which makes the oracles language-neutral. I found no study of this for formula code; it is a design suggestion.

## 6. Terminology and other considerations

- **Terms.** Paper-to-code / paper reproduction / "code repository generation from papers" [1][2]; "research code benchmarks" [3][5]; test oracle, oracle problem; property-based testing; metamorphic testing / metamorphic relation [12][28]; differential testing; mutation testing; pass@k [11]; "syntactic robustness" for formula prompts [16]; formula-to-code is also called equation implementation.
- **Licence of code derived from a book's formulas.** In US law, formulas, equations and algorithms are not protectable subject matter under 17 U.S.C. 102(b) (idea-expression), and under the merger doctrine an expression with one practical way to state the idea is free; Ho v. Taflove (7th Cir. 2011) held a mathematical model's equations unprotectable [30][31] (secondary: via search snippet; US-only; courts split on merger's reach). What can be protected: the author's prose, explanations, examples as written, figures, and selection and arrangement. Practical rules (my proposal, not legal advice): implement from the formula, never copy the book's code listings (those are expression), write docstrings in your own words with a citation rather than quoting, keep any `source_quote` in tests short, and keep numeric worked-example values (facts) but not the surrounding problem text. Code listings in a book may carry their own licence; check. Outside the US the position can differ (not researched). Ask counsel before shipping scripts derived from a book whose licence forbids derivatives.
- **Privacy.** The built agents may be derived from private corpora; keep their `scripts/` out of the public `expertsmith` repo, which should hold only the generator.
- **Security.** `lambdify` and any generated code execute; run tests in a sandbox with a timeout [10].
- **Numerical issues.** Set tolerances from the book's printed precision (a table with 4 digits gives rtol about 1e-3), not a default; and prefer `mpmath` for reference values where conditioning is poor (suggestion).
- **Benchmark hygiene.** Wrong gold values are common in benchmarks [14]; budget for the source itself having typos or errata, and when a verified-looking disagreement appears, check the errata before blaming the code.
- **Not found.** No prior system for book worked examples as oracles; no parser-versus-LLM head-to-head for LaTeX to SymPy; no measurement of Hypothesis or metamorphic tests on LLM-generated formula code specifically. Search limits: 6 searches used of 20; results often returned only snippets, so the (secondary) entries should be opened before being relied on.

## REFERENCES

1. [Paper2Code: Automating Code Generation from Scientific Papers in Machine Learning (arXiv 2504.17192)](https://arxiv.org/abs/2504.17192) (abstract)
2. [AutoReproduce: Automatic AI Experiment Reproduction with Paper Lineage (arXiv 2505.20662)](https://arxiv.org/abs/2505.20662) (abstract)
3. [SciCode: A Research Coding Benchmark Curated by Scientists (arXiv 2407.13168)](https://arxiv.org/abs/2407.13168) (abstract)
4. [PaperBench: Evaluating AI's Ability to Replicate AI Research (arXiv 2504.01848)](https://arxiv.org/abs/2504.01848) (abstract)
5. [ResearchCodeBench (arXiv 2506.02314)](https://arxiv.org/abs/2506.02314) (abstract)
6. [LMR-Bench (arXiv 2506.17335)](https://arxiv.org/abs/2506.17335) (abstract)
7. [Paper2Code repository (going-doer/Paper2Code)](https://github.com/going-doer/Paper2Code) (read, landing page)
8. [SymPy parsing documentation, parse_latex](https://docs.sympy.org/latest/modules/parsing.html) (read)
9. [latex2sympy2 repository (OrangeX4/latex2sympy)](https://github.com/OrangeX4/latex2sympy) (read, landing page)
10. [SymPy lambdify documentation](https://docs.sympy.org/latest/modules/utilities/lambdify.html) (read)
11. [Is Your Code Generated by ChatGPT Really Correct? EvalPlus (arXiv 2305.01210)](https://arxiv.org/abs/2305.01210) (abstract)
12. [Validating LLM-Generated Programs with Metamorphic Prompt Testing (arXiv 2406.06864)](https://arxiv.org/abs/2406.06864) (abstract)
13. [Can LLMs write property-based tests from API documentation (arXiv 2307.04346)](https://arxiv.org/abs/2307.04346) (abstract)
14. [SciCode-Verified (arXiv 2608.04975)](https://arxiv.org/pdf/2608.04975) (secondary: via search snippet)
15. [On the risk of coding before testing: LLM-based test generation workflow (arXiv 2607.05139)](https://arxiv.org/abs/2607.05139) (secondary: via search snippet; arXiv id as the index showed it; also [Can we find bugs using LLM-generated oracles? (arXiv 2410.21136)](https://arxiv.org/pdf/2410.21136), same status)
16. [Syntactic Robustness for LLM-based Code Generation (arXiv 2404.01535)](https://arxiv.org/abs/2404.01535) (abstract)
17. [Extraction from legacy scientific PDFs (ACL Anthology 2026.wasp-1.10)](https://aclanthology.org/2026.wasp-1.10.pdf) (secondary: via search snippet)
18. [OpenAI PaperBench summary (W&B report)](https://wandb.ai/byyoung3/ml-news/reports/OpenAI-s-new-research-agent-benchmark-Paperbench---VmlldzoxMjEyODQ5NA) (secondary: via search snippet)
19. [FEM-Bench (arXiv 2512.20732)](https://arxiv.org/abs/2512.20732) (abstract)
20. [MMSciCode (ACL 2026 long 1566)](https://aclanthology.org/2026.acl-long.1566.pdf) (secondary: via search snippet)
21. [Where Do LLMs Still Struggle? Code generation benchmarks (arXiv 2511.04355)](https://arxiv.org/pdf/2511.04355) (secondary: via search snippet)
22. [LLM Benchmarking with LLaMA2 across programming languages (arXiv 2503.19217)](https://arxiv.org/pdf/2503.19217) (secondary: via search snippet)
23. [symantex on PyPI](https://pypi.org/project/symantex/) (secondary: via search snippet)
24. [CMT-Benchmark (arXiv 2510.05228)](https://arxiv.org/pdf/2510.05228) (secondary: via search snippet)
25. [Beyond Coverage and Mutation: blind-spot analysis of LLM-generated unit tests (arXiv 2610.32548)](https://arxiv.org/pdf/2610.32548) (secondary: via search snippet)
26. [LLM-backed parameter extraction from articles (ACL Anthology 2026.wasp-1.18)](https://aclanthology.org/2026.wasp-1.18.pdf) (secondary: via search snippet)
27. [Hypothesis repository and licence file](https://raw.githubusercontent.com/HypothesisWorks/hypothesis/master/LICENSE.txt) (read, licence only)
28. [LASSI-Verify (arXiv 2612.00686)](https://arxiv.org/pdf/2612.00686) (secondary: via search snippet)
29. [Pint licence file (hgrecco/pint)](https://raw.githubusercontent.com/hgrecco/pint/master/LICENSE) (read, licence only); [Pint documentation](https://pint.readthedocs.io/en/stable/) (read, landing page only)
30. [Ho v. Taflove (Stanford fair use summary)](https://fairuse.stanford.edu/case/ho-v-taflove) (secondary: via search snippet)
31. [US Copyright Office Review Board decision on formulas (converse flow depths)](https://www.Copyright.Gov/rulings-filings/review-board/docs/converse-flow-depths.pdf) (secondary: via search snippet)

Reference check 2026-12-15: 6 opened, 6 confirmed, 0 corrected, 0 dropped/flagged.
