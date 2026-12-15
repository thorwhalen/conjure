# Reference check 2026-12-15

## r1

## r1-math-preserving-ingestion

- [35] Horn and Keuper Table 1: confirmed (PyPDF 7.69, PyMuPDF4LLM 6.67, Gemini 3 Pro 9.75, GPT-5 mini 6.61; best is Qwen3-VL 9.76, so "9.3 to 9.8" range plausible).
- [6] MinerU2.5 model card: confirmed (AGPL-3.0).
- [49] Claude PDF support: confirmed (1,500-3,000 text tokens per page; image of each page).
- [38] arXiv API terms: confirmed on storing/serving e-prints without permission. The page itself does not bar indiscriminate download; it sets one request per three seconds. That claim is cited to [38][40]; [40] not opened, so the "bar indiscriminate download" part rests on [40]. Flag only, no edit.
- [32] GLM-OCR (random): confirmed (MIT, 0.9B in features, 1B listed).
- Marks: all 51 entries carry a mark.

## r2

## r2-formula-to-tested-script

All 31 REFERENCES entries carry a mark (none unmarked).

- [3] SciCode: confirmed (80 problems, 338 subproblems, 16 subfields, Claude 3.5 Sonnet 4.6%).
- [7] Paper2Code repo: confirmed ("Estimated cost for using o3-mini: $0.50-$0.70").
- [11] EvalPlus: confirmed (80x tests, pass@k down 19.3-28.9%, 26 LLMs).
- [12] Metamorphic prompt testing: confirmed (75%, 8.6% false positives, HumanEval).
- [13] Property-based tests: confirmed (2.4 samples, 21% of properties; report says "covered only about 21%", source says correct tests for 21%, fine).
- [15] Coding before testing, arXiv 2607.05139: confirmed (14% vs 25%); opened at abstract, so stronger than the "search snippet" mark.

## r3

## r3
- [9] confirmed: 18.7% Llama, 9.6% Claude, 100 figures; stricter prompts raised abstention, lowered accuracy.
- [17] confirmed: 2,410 questions, 4 model families, no improvement, effect largely random.
- [5] corrected: actual title is "Measuring and Controlling Instruction (In)Stability in Language Model Dialogs"; claim (significant drift within eight rounds, LLaMA2-chat-70B and GPT-3.5) confirmed.
- [27] confirmed: Article 50 applies 2 Aug 2026; transition to 2 Dec 2026.
- [21] confirmed: taxonomy with desired behaviour per type; explicit conflict reasoning improves responses (type list not on abstract page).
- [13] could not verify: PDF fetched as binary; the 13 models / 9 significant / r=0.87 not re-checked.
- Marks: all 34 entries carry a mark. [16] still says "title from memory, unverified" (not opened).

## r4

## r4 (bundle, skills, MCP, Claude adapter)

- [1] agentskills.io specification: confirmed (name 1-64, description 1-1024, compatibility 500, ~100 tokens metadata, <5000 body, <500 lines, one-level refs).
- [22] Claude blog multi-agent: confirmed (3-10x tokens; 1000-token threshold for context isolation). "Read-only quote verifier" is the report's own design, not the source's (source's verifier example can run code); not a misattribution as written.
- [21] Anthropic multi-agent research system: confirmed (about 15x for multi-agent, about 4x for single agent vs chat).
- [26] arXiv 2607.17598 (abstract): confirmed (benefit depends on harness, near zero with strong harness; many books favour one-level disclosure; second routing level never helped). "two of three harnesses" detail not verifiable from abstract; the report cites HTML tables read earlier.
- [14] Citations: confirmed (citations incompatible with structured outputs; API returns 400).
- [15] MCP Tools: confirmed (tools model-controlled).

Marks: all entries carry a mark except [40] and [41], which say "GitHub API metadata only" (no standard mark; flagged, not edited).
Totals: 6 opened, 6 confirmed, 0 corrected, 2 flagged.

## r5

## r5 literature and packages
- [6] Crossref blog: confirmed (SBMV P 0.981, R 0.946, F1 0.963; legacy F1 0.925; 2,000 strings).
- [13] OpenAlex rate limits: confirmed (10x daily budget with free key).
- [14] OpenAlex work object: confirmed (related_works up to 10, embedding-based).
- [4] refextract: confirmed (GPLv2; README says cannot be locally installed on a mac).
- [23] CodeSOTA PwC shutdown: confirmed (July 2025).
- [1] GROBID README: confirmed (Apache-2.0; 0.87 PMC / 0.90 bioRxiv with DL; CRF default). Note: page does not say which model gave the 0.87 figure.
- Marks: all REFERENCES entries carry a mark; none missing.

## r6

## r6-depth-growth-evaluation.md

All 41 REFERENCES entries carry a mark ((read), (abstract) or (secondary)); none unmarked.

- [3] Pricing: confirmed. Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50 (<=100k), Opus 5.5 $4/$20, cache read 0.05x on Sonnet 5.5 and Opus 5.5, write 1.25x/2x, batch 50%, ~30% more tokens on 4.7+ tokenizer.
- [1] Effort: confirmed. Five levels, "behavioral signal, not a strict token budget", effort-sweep advice, low for subagents.
- [12] DVC running pipelines: confirmed (skips unchanged stage, restores from run cache).
- [13] Bazel remote caching: confirmed (whitelisted --action_env, content-addressable outputs, undeclared compilers can share keys wrongly).
- [37] ACE arXiv 2510.04618: confirmed for brevity bias and context collapse; abstract says "structured, incremental updates" rather than "delta" (wording only, left as is).
- [27] FABLES: confirmed (3,158 claims, 26 books, LLM raters weakly correlated, end-of-book over-emphasis).
- [34] MT-Bench: confirmed (position, verbosity, self-enhancement; >80% agreement matching human-human).
- [8] Chain of Density (random pick): confirmed.

