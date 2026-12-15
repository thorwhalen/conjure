# Facet: packages

List third-party packages (any language) that implement the source's methods, so the agent knows the tools a practitioner would use. Evidence: `docs/research/r5-literature-and-packages.md`.

1. List the named methods and algorithms (from `corpus/*/extract/blocks.jsonl`, takeaways and the gists).
2. Find candidates: the source's own links, the papers' code links, Hugging Face paper pages, GitHub search, your own knowledge.
3. **Verify every candidate on its registry** (LLMs invent package names): PyPI `https://pypi.org/pypi/<name>/json`, npm `https://registry.npmjs.org/<name>`, crates.io `https://crates.io/api/v1/crates/<name>`. Read the licence and the last release date from the response. Drop any that does not exist.
4. Append one JSON line per package to `packages.jsonl` at the bundle root: `{"name", "ecosystem", "url", "license", "last_release", "implements": "which method, and which function or class", "anchor_seq": N, "verified_by": "pypi|npm|crates"}`.
