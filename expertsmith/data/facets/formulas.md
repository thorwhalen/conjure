# Facet: formulas (tested scripts)

Implement the source's computable formulas and algorithms in your range as tested Python, so the agent can compute rather than recite. Evidence behind this procedure: `docs/research/r2-formula-to-tested-script.md` in the expertsmith repository. The weak point of generated code is the test oracle: **a test's expected value never comes from the code under test.**

1. **Select.** Candidates are in `corpus/<source>/extract/formulas.jsonl` and `extract/blocks.jsonl` (algorithms, examples) for your range. Keep those that are computable, used in the text, and not trivial (skip definitions of notation and one-line identities). Prefer the ones with a worked example nearby.
2. **Write** `scripts/<source>_<first>_<last>.py`: one function per method, a docstring stating the formula in LaTeX, its label and its anchor (`[§NNNN p.x]`), its inputs and units. Standard library and numpy only, unless the text's method needs scipy.
3. **Test** in `tests/test_<source>_<first>_<last>.py`, with oracles from three independent families, as many as apply:
   - **source**: the worked examples, tables or exercise answers in the text; copy every number exactly and anchor it in a comment;
   - **independent**: the same quantity from SymPy (evaluate the LaTeX), or from a reference library that implements the method (numpy, scipy, scikit-learn);
   - **properties**: invariants the text states (symmetry, normalisation, limits, monotonicity), with Hypothesis when installed.
4. **Run** `python3 -m pytest tests/test_<source>_<first>_<last>.py -q`. Mutate one constant in a copy of a function and check a test fails (a vacuous test passes everything).
5. **Label** each function in `corpus/<source>/parts/<first>-<last>.formulas.jsonl`: `verified` (a passing test with a `source` or `independent` oracle), `plausible` (passes property tests only), `unverified` (no oracle). Keep unverified functions; never mark them verified. Fields: `function`, `path`, `seq`, `label`, `status`, `oracle` (`source`, `independent`, `properties` or `none`), `tests`.

Reply with the counts per status and any disagreement between the source's numbers and a reference library (those are for a person to review).
