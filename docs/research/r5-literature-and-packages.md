# Wider literature and third-party packages — research

Date: 2026-12-15. Theme R5 for `expertsmith`. Method: 11 web searches (limit 20), about 20 page fetches, and live probes of public APIs from a local machine on 2026-12-15 (reference [29]). No search was refused. What I could not read is listed at the end of the report.

## Summary and recommendation

**Main finding.** The default can be built from public, key-less HTTP APIs and the standard library, with no parser and no heavy dependency. The reason is that Crossref's own evaluation found that *searching* with the raw reference string and then validating the hit beats parsing the string first (F1 0.963 vs 0.925 on 2,000 real strings) [6]. So `expertsmith` should treat a bibliography entry as "a string to resolve", not "a string to parse". GROBID, AnyStyle and LLM parsing become optional backends, needed mainly for PDFs and for entries with no usable identifier.

**Recommended defaults (no key, no heavy dependency):**

1. Extract the reference section from the Markdown, split it into entries, and pull out DOI, arXiv ID and URL by regex.
2. Resolve each entry: by DOI/arXiv ID if present; otherwise by a bibliographic search (Crossref `query.bibliographic`, OpenAlex `search`). Accept a match only after validation (title similarity, year, first author). Record how it was verified.
3. Expand one step only: the OpenAlex `related_works` list (up to 10 per work, embedding-based [14]) and, optionally, the top-N citing works of the source's most-cited references. Hard caps on depth, node count and API calls.
4. Write a **reference card** per entry and a **package card** per candidate implementation. Every field carries a `verified_by` value. Nothing the LLM supplies from memory reaches a card as fact.
5. Method to package: candidates come from the paper's own links and Hugging Face paper pages, GitHub search, and registry endpoints. A package is only kept after it is shown to exist on its registry and its licence and last release are read from the registry.

**Optional upgrades:** an OpenAlex free key (10x the daily budget [13]); a Semantic Scholar key for citation contexts and intents [16]; GROBID in Docker (the CRF-only image is about 500 MB [2]) for PDF input; AnyStyle (Ruby gem) for string parsing [3]; an LLM parser with schema-constrained output for multilingual or footnote-heavy sources [9]; ecosyste.ms and deps.dev for package metadata [19][20].

**Things I would not do.** Do not depend on `refextract` (GPL-2.0, Docker-oriented, "cannot be locally installed on a mac" per its README [4]) or CERMINE (AGPL-3.0 per the GitHub licence field [5]) in a public package that others import. Do not depend on Papers with Code (shut down July 2025 [23]) or the PyPI search API (disabled [22]). Do not rely on libraries.io (see section 4).

## 1. Bibliography parsing from Markdown and PDF

Three separate sub-problems are usually blurred together: *extraction* (find the reference strings in a document), *parsing* (split a string into author, title, year, venue), and *matching or resolution* (link the string to a record with an identifier). The benchmark literature separates the same three tasks [9].

| Tool | What it does | Licence | Install weight | Accuracy evidence | Role for expertsmith |
|---|---|---|---|---|---|
| Search-based matching (Crossref `query.bibliographic`, OpenAlex `search`) | Resolves a raw string to a DOI/record, no parsing | API terms of the service | HTTP only | SBMV: precision 0.981, recall 0.946, F1 0.963 vs legacy parse-based F1 0.925 on 2,000 real strings [6] | **Default** |
| GROBID | PDF to structured full text and references; also parses isolated reference strings | Apache-2.0 [1] | JVM; Docker CRF-only image about 500 MB; full DL image about 5 GB (CPU variant over 3 GB); about 3 GB RAM for citation extraction [2] | About 0.87 F1 on a 1,943-PDF PubMed Central set and about 0.90 on a 2,000-PDF bioRxiv set (DL model); isolated reference parsing above 0.90 F1 instance level and 0.95 field level with the DL model; default config is CRF-only and the DL models must be enabled [1] | **Optional backend for PDFs** |
| AnyStyle | Parses reference strings; CRF-style model | BSD-2-Clause (gem metadata, v1.6.0, May 2025 [29]) | Ruby gem plus CLI | README gives no general benchmark [3]; a 2022 study of seven tools found it best overall at 0.77 reference-level F1 (secondary, abstract-level, via [10]) | Optional, strings only; needs Ruby |
| CERMINE | PDF extraction and parsing | AGPL-3.0 (GitHub licence field) [5] | Java | 2018 out-of-the-box evaluation: GROBID 0.89, CERMINE 0.83, ParsCit 0.75 F1 (secondary, via [11]) | Avoid as a dependency (licence) |
| refextract | PDF or string to references, tuned for high-energy physics | GPL-2.0-or-later [4] | Docker recommended, needs `pdftotext`, README says it cannot be installed locally on a Mac [4]; v1.1.7 released 2026-10 [29] | None given | Avoid |
| LLM parsing | Free-form string or page image to JSON | Model terms | An API or a local model | A 2026 benchmark of GROBID against open LLMs (DeepSeek-V3.1, Mistral-Small-3.2-24B, Gemma-3-27B, Qwen3-VL 4B to 32B) on three datasets: extraction is good once a model passes a moderate capability level; parsing and end-to-end parsing stay hardest; light LoRA tuning helps; authors recommend GROBID for well-structured PDFs and LLMs for multilingual or footnote-heavy ones [9] | Optional; the agent's own model can do it, but outputs must be verified by resolution |

Notes on the accuracy figures. They come from different datasets and metrics and are not comparable across rows: the 2018 and 2022 studies disagree on which classic parser is best [10][11], and the 2022 and 2018 figures are known to me only from search-result abstracts. I did not find a benchmark that puts GROBID, AnyStyle and an LLM side by side on the same data. A newer public benchmark built from real journal PDFs (RenoBench) exists but I saw only its abstract-level description [12].

Markdown specifically: no tool in the table reads a Markdown reference list natively. GROBID and refextract want PDFs; AnyStyle and GROBID's `processCitation` take strings. A Markdown reference list is already text, one entry per list item or paragraph, so the extraction step is a small heuristic (find a heading matching references/bibliography/works cited, split on list markers or blank lines) and does not need a tool. The `citeget` package already parses a references section into entries ("Parsed 34 references" in its README [30]); the open question is whether its parser returns structured records, which I did not check.

## 2. Metadata resolution and expansion

All numbers below are as documented on the pages I read, or as observed in my probes of 2026-12-15 [29]. Rate-limit regimes have changed recently (OpenAlex now meters by daily budget), so `expertsmith` should read the limit headers and not hard-code figures.

| Source | Gives | Key / limits | Data licence and terms |
|---|---|---|---|
| OpenAlex | Work record with `referenced_works` (what it cites), `related_works` (up to 10, embedding-based), `cited_by_count`, a query for citing works (`filter=cites:`), `open_access.oa_url`, and the abstract only as `abstract_inverted_index` ("for legal reasons" it ships no plaintext abstract) [14] | Key-less works but shares a budget of $0.10 per day per IPv4 or IPv6 /64; a free key gives $1 per day; 10 requests per second without a key, 30 with one; `per_page` max 100; cursor paging needs a key [13]. My key-less probe returned a notice about the shared budget [29] | Data is CC0, "no non-commercial carve-out" [13] |
| Crossref REST | Bibliographic metadata, DOI lookup, `query.bibliographic` search, deposited reference lists (`reference` field), `is-referenced-by-count`; abstracts only when the publisher deposited them [8][29] | No key. Public pool: DOI lookup 5 per second, filters and queries 1 per second, concurrency 1. Polite pool (add `mailto`): 10 and 3 per second, concurrency 3. Plus: 150 per second [7]. My search probe got HTTP 429 on the public pool, even once with `mailto`, so assume 1 per second is enforced strictly [29] | Licence page not read (fetch failed); I believe Crossref asserts no copyright over the metadata (memory, unverified) |
| Semantic Scholar Graph API | Paper, `/references` and `/citations` endpoints, batch endpoint; fields include `tldr`, `openAccessPdf`, and per-edge `contexts`, `intents`, `isInfluential` (checked in the swagger file) [16] | Key goes in header `x-api-key`. Unauthenticated users share 1,000 requests per second among all; key holders start at 1 per second [15]. My probe got 429 key-less [29] | Terms are in a separate "API License Agreement" that I did not read [15] |
| arXiv API | Title, abstract, authors, categories for an arXiv ID | One request per 3 seconds, one connection [18] | Descriptive metadata is CC0 1.0 [18] |
| OpenCitations Index | Citation links by DOI: `/citations/{id}`, `/references/{id}`, counts | Token encouraged, not required; 180 requests per minute per IP; dumps recommended for bulk [17] | Page says docs are CC BY 4.0; the data licence was not stated on the page I read [17] |
| DBLP | Computer-science bibliography search API | Not read: the site served a bot-challenge page to both a fetch and curl [29] | I believe CC0 (memory, unverified) |

**Sources disagree, so record the source on every number.** For one test paper (the Optuna paper, DOI 10.1145/3292500.3330701), OpenAlex gave `cited_by_count` 14,587 and 17 referenced works; OpenCitations gave 6,558 citations; Crossref returned 29 deposited references [29]. This is one record and proves nothing general, but it shows that citation counts and reference lists depend on the index. A card must say "cited_by_count: 14,587 (OpenAlex, 2026-12-15)", never a bare number.

**Snowballing terminology and bounds.** Backward snowballing is reading the reference lists of seed papers; forward snowballing is finding papers that cite them; the process repeats on newly included papers until no relevant new ones appear, with each candidate screened against inclusion criteria (Wohlin 2014; abstract-level, via secondary summaries) [28]. For an agent this needs explicit bounds because "until nothing new" is unbounded on a dense citation graph. Suggested bounds (my design, not from a source; label as estimate):

- Depth 1 by default: the source's own references are depth 0 (backward is already done by the author); expansion adds related works and top citing works only.
- Per-node cap (about 10 related, about 20 citing, ranked by `cited_by_count` or by embedding similarity to the source's abstract), global cap on nodes (about 100 to 300), and a call budget derived from the rate limits above.
- A relevance gate before a candidate is added: similarity to the corpus, or an explicit LLM check on title and abstract only.
- Stop when a pass adds fewer than a set number of relevant works, per Wohlin's criterion [28].

## 3. The "literature map" an agent can use

A literature map is two small tables the agent reads on demand: one row per reference, one row per related work, each with provenance.

**Reference card** (one JSON or YAML per cited work):

```yaml
id: openalex:W2949676527          # a stable id; DOI, arXiv ID also listed
raw: "Akiba et al. 2019 Optuna..."  # the string as it appeared in the source
doi: 10.1145/3292500.3330701
title: ...
authors: [...]
year: 2019
venue: ...
oa_url: ...                        # open-access location if any, else null
counts: {cited_by: 14587, source: openalex, retrieved: 2026-12-15}
role: cited_by_source              # cited_by_source | related | citing
cited_at: [{section: "3.2", line: 118, sentence: "..."}]   # where and in what sentence the source cites it
why_cited: "..."                   # one line, derived from the citing sentence; marked as agent-written
verified_by: [doi_resolves, title_match>=0.9, year_match]   # or [unresolved]
```

- *Where*: found by locating the citation marker (`[12]`, `(Akiba, 2019)`) in the body text. This is text work on the source and needs no API.
- *Why the source cites it*: written from the citing sentence(s) only. Semantic Scholar offers per-edge `contexts` and `intents` for the same purpose (citation function) [16], useful as an upgrade and as a cross-check, but it only covers works it indexed.
- *Related work beyond the citations*: OpenAlex `related_works` (embedding of title, abstract and venue; excludes errata, retractions and same-title works) [14], plus forward citations of the source's key references. Semantic Scholar has a Recommendations API that I did not test [15].

**Avoiding fabricated citations.** Fabrication by language models is common enough that it must be designed against: abstract-level reports give a 17.0% unresolvable-citation rate in 50 AI survey papers (5,514 citations) [26a], and 11.4% to 56.8% hallucination across models and prompts in a cross-model audit [26c], with no model above 0.475 citation-level existence rate in a controlled prompting study [26b]. I read only abstracts and snippets of these, and definitions of "unresolved" differ. Design rules that follow:

1. Bibliographic facts (title, authors, year, DOI) only ever come from an API response or from the source text, never from the model's memory.
2. A card is `verified` only if an identifier resolves (DOI via Crossref or OpenAlex, arXiv ID via arXiv) or a search hit passes a validation step (the SBMV idea: candidate from search, then check title and year and first author) [6]. Otherwise it is `unresolved` and the agent must say so when it cites it.
3. Store `verified_by` and `retrieved` date so staleness is visible.
4. Agent-time rule: when asked about a work not in the map, look it up through the same resolver before citing; do not cite from memory.

## 4. Method to implementation mapping

**Papers with Code is gone.** Meta retired the site in July 2025 and the domain redirects to Hugging Face's Trending Papers feed; the old API and the task-based SOTA tracker are not maintained, and archived JSON dumps remain on GitHub (`paperswithcode/paperswithcode-data`) [23]. These facts come from one aggregator page and one search summary; a second source (a revival effort by a Hugging Face team member) is a single unconfirmed report [24b]. The archive is useful as a one-off *historical* paper-to-repo table, not as a live service.

**Hugging Face Papers replaces part of it, for ML only.** In my probe, `GET https://huggingface.co/api/papers/{arxiv_id}` returned the title, summary, `linkedModels`, `linkedDatasets` and `linkedSpaces`, and `GET /api/models?filter=arxiv:{id}` listed models whose README cites the paper [29]. The paper endpoint did not return a GitHub repository field in my probe for 1706.03762 [29]. The paths are not in the official docs I found, which cover only paper pages and the arXiv tag [24a], so treat them as undocumented and fragile.

**Candidate generators, by ecosystem** (probes from [29] unless noted):

| Source | Use | Status and limits |
|---|---|---|
| GitHub repository search | Find repos by method name and language | 10 requests per minute unauthenticated, 30 authenticated; code search needs authentication [21]. Probe worked key-less |
| npm registry search | `registry.npmjs.org/-/v1/search?text=...` returns package, downloads, dependents, update date | Worked key-less in my probe |
| crates.io search | `crates.io/api/v1/crates?q=...` | Worked key-less; I sent a descriptive User-Agent (its policy not read) |
| PyPI | JSON by exact name works (`pypi.org/pypi/{name}/json`); **keyword search is not available**: the XML-RPC search was permanently disabled in January 2022 and there is no official replacement [22] | Use GitHub search or ecosyste.ms to find names, PyPI JSON to verify |
| ecosyste.ms Packages | Cross-registry lookup by name, with licences, repository URL, keywords; 134 sources; polite pool by adding an email; data under CC-BY-SA-4.0 [19] | Probe: `packages/lookup?name=` returned a bower entry, and `registries/pypi.org/packages/{name}` returned a full record with SPDX licence [29]. Its experimental "Papers" service indexes software mentioned in academic papers, which fits this task but I did not test it [19] |
| deps.dev API v3 | Versions, SPDX licences, linked project with stars and OpenSSF Scorecard; PyPI, npm, Cargo, Maven, Go, NuGet, RubyGems; data CC-BY 4.0, caching permitted [20] | No rate limit stated on the page; use only for verification |
| Software Heritage | Archive and provenance by origin URL | Rate limits reported as 120 per hour anonymous and 1,200 per hour authenticated, from a mirror's documentation (secondary) [25]; my key-less origin-search call got HTTP 403 [29]. Treat as optional, authenticated-only |
| libraries.io | Cross-registry search and dependents | The `libraries.io/api` page redirected to an unrelated Sonar product page in my fetch [29]; a search found no shutdown notice and the site appeared to be running (inconclusive, secondary) [30]. **Do not use as a default** |
| Awesome lists | Curated by topic | I did not test them; a GitHub topic or list search is the same GitHub-search mechanism above |
| LLM recall | Names the agent believes implement the method | Always unverified until a registry confirms the name |

**LLM knowledge needs verification, because package names are hallucinated.** A study of 16 code-generation models and 576,000 samples reports hallucinated package rates of about 5.2% for commercial and about 21.7% for open-source models (as summarised from the abstract-level search result, which also noted version differences) and an attack ("slopsquatting") where an adversary registers the invented name [27]. So the rule for `expertsmith`: a package name that came only from a model is a *lead*, and is shown to the user as unverified until a registry call returns it.

**Package card** (one per candidate):

```yaml
name: filterpy
ecosystem: pypi
implements:
  - method: "Kalman filter"
    paper: openalex:W...            # link into the literature map
    symbol: filterpy.kalman.KalmanFilter    # the function or class that does it
    evidence: docs_mention_method   # see verified_by
licence: MIT                        # SPDX, read from registry metadata
repo: https://github.com/<owner>/<repo>
last_release: 2018-10-10            # read from registry, with retrieved date
maturity: {stars: ..., archived: false, scorecard: ..., maintained: stale}  # derived, rules documented
verified_by: [registry_exists, licence_spdx, repo_resolves, symbol_in_docs]
verified_at: 2026-12-15
source_of_lead: github_search       # github_search | hf_paper | paper_link | llm_recall | awesome_list
```

`verified_by` values, ordered by strength: `registry_exists` (exact-name 200 from the registry), `licence_spdx` (read from registry or deps.dev), `repo_resolves` (the repository URL from metadata responds and is not archived), `symbol_in_docs` or `symbol_in_source` (the claimed function or class is found in the package's documentation or source by string match), `paper_cited_in_docs` (docs or README cite the paper, the strongest mapping evidence), `llm_only` (unverified). The method-to-function mapping is the part no API provides; it needs a cheap read of the package's docs or source, which is why it is a separate field.

## 5. Recommended pipeline for expertsmith

Stages are functions with one seam each (a keyword argument naming the backend), defaults need no key and no new dependency beyond an HTTP client.

| Stage | Default (no key, no heavy dependency) | Optional upgrade (seam value) |
|---|---|---|
| 1. Extract | Regex and heading heuristic on Markdown; DOI, arXiv ID and URL regexes | `extractor="grobid"` for PDFs (Docker CRF image, about 500 MB [2]) |
| 2. Parse | None (resolve the raw string) | `parser="anystyle"` or `parser="llm"` (schema-constrained, then verify) |
| 3. Resolve | Identifier lookup, then Crossref and OpenAlex search with validation | OpenAlex key; Semantic Scholar key; DBLP for CS |
| 4. Enrich | OpenAlex fields: abstract (rebuilt from the inverted index), `related_works`, `oa_url`, counts | Semantic Scholar `tldr`, `contexts`, `intents` |
| 5. Expand | Depth 1, capped, relevance-gated | Deeper or wider with a larger budget |
| 6. Cards | Reference cards, with `verified_by`, plus a `unresolved` list | |
| 7. Packages | Candidates from GitHub search, npm and crates.io search, HF paper links; verify by registry JSON and ecosyste.ms or deps.dev | GitHub token; Software Heritage; LLM recall as extra leads |
| 8. Package cards | As above | |

Operational defaults: a descriptive User-Agent with a contact address supplied by the user, never a hard-coded one (Crossref and ecosyste.ms ask for one [7][19]); an on-disk cache of every response keyed by URL; read rate-limit headers and back off on 429; a global call budget per run; the cache doubles as the audit trail for `verified_by`.

## 6. Standard terminology, and things you did not ask about

Terms: reference extraction, reference parsing, reference matching or resolution (entity linking) [6][9]; citation chaining, snowballing, backward and forward, seed set [28]; related work (embedding-based) [14]; citation context and citation intent [16]. Terms I am using from memory (unverified): bibliographic coupling and co-citation (alternatives to direct citation for finding related work), CSL-JSON (a common record format for references), CITATION.cff and CodeMeta (machine-readable software citation files that a package card could read), SPDX (licence identifiers, confirmed in use by deps.dev [20]), software mention extraction (finding software named in papers, the aim of ecosyste.ms Papers [19]).

Points worth knowing:

1. **Abstracts are a licensing question.** OpenAlex deliberately ships no plaintext abstracts [14]; Semantic Scholar's terms are in a separate agreement I did not read [15]. A public package that bundles built agents should store pointers, short agent-written notes and the `verified_by` trail, not copied abstracts or PDFs.
2. **Full-text acquisition.** For a public package, the default fetch route for cited works should be open-access locations (OpenAlex `oa_url`, arXiv); any other route should be opt-in.
3. **Fetched text is untrusted.** Abstracts, READMEs and web pages can carry instructions aimed at an agent. The literature map should hold them as quoted data, never as instructions.
4. **Service instability is the norm in 2025-2026.** Papers with Code closed [23]; PyPI search stayed closed [22]; OpenAlex moved its docs and changed to budget-based limits [13]; libraries.io is uncertain. Seam everything, cache everything, and make each backend fail soft.
5. **Retractions and versions.** OpenAlex excludes retractions from `related_works` [14]; a verifier that also flags retracted cited works would be valuable, but I did not research the retraction data sources (Crossref carries "update-policy" and "relation" fields in the record, as seen in my probe [29]).
6. **Cost of the key-less OpenAlex budget.** $0.10 per day shared per network [13] is small, but I did not read the pricing page, so I cannot say how many requests that buys. Estimate to confirm before launch: enough for tens to low hundreds of single-work lookups per day, not for a crawl. Crossref's polite pool is the fallback for resolution.

## What I could not read or run

- GROBID benchmarking page: HTTP 404 (accuracy figures taken from the GROBID README instead [1]).
- Crossref metadata-licence page: the fetch returned no page content.
- DBLP API FAQ and live API: bot-challenge "Access Denied" page, both by fetch and curl.
- Software Heritage docs (bot-challenge page) and live origin search (HTTP 403).
- Semantic Scholar docs pages (navigation only; I used the swagger JSON instead) and a live call (HTTP 429 key-less).
- Crossref `query.bibliographic` live search: HTTP 429 twice, so I have no live evidence of match quality.
- libraries.io API: redirected to an unrelated page.
- CERMINE maintenance status and last commit; GROBID release cadence beyond the latest tag (0.9.1, 2026-08-04 [29]).
- OpenAlex pricing and example-costs pages; Semantic Scholar licence agreement; Hugging Face official API docs for `/api/papers`.
- The abstract-level sources [10][11][12][26][27][28] were not opened in full.

## REFERENCES

[1] [GROBID repository README](https://github.com/grobidOrg/grobid) (read; licence Apache-2.0, accuracy figures, install requirements, default CRF-only config; latest release tag 0.9.1 per GitHub API [29])
[2] [GROBID Docker documentation](https://grobid.readthedocs.io/en/latest/Grobid-docker/) (read)
[3] [AnyStyle repository README](https://github.com/inukshuk/anystyle) (read)
[4] [refextract repository README](https://github.com/inspirehep/refextract) (read)
[5] [CERMINE repository, licence field via GitHub API](https://github.com/CeON/CERMINE) (read, metadata only)
[6] [Crossref blog: reference matching for real this time](https://crossref.org/blog/reference-matching-for-real-this-time) (read)
[7] [Crossref REST API access and authentication](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) (read)
[8] [Crossref REST API swagger docs](https://api.crossref.org/swagger-docs) (read)
[9] [Zhu, Colavizza, Romanello: reference benchmark, GROBID vs open LLMs (arXiv 2603.13651)](https://arxiv.org/abs/2603.13651) (read, abstract page)
[10] [Peroni and Cioffi et al.: structured references from PDF articles, assessing the tools (arXiv 2205.14677)](https://arxiv.org/pdf/2205.14677) (abstract; secondary: via search-result summary)
[11] [An evaluation of open-source bibliographic reference and citation parsers (arXiv 1802.01168)](https://arxiv.org/pdf/1802.01168) (abstract; secondary: via search-result summary)
[12] [RenoBench: citation-parsing benchmark (arXiv 2603.25640)](https://arxiv.org/pdf/2603.25640) (abstract; secondary: via search-result summary)
[13] [OpenAlex: rate limits and authentication](https://help.openalex.org/how-to-use-the-api/rate-limits-and-authentication) (read)
[14] [OpenAlex: work object](https://help.openalex.org/api-entities/works/work-object) (read)
[15] [Semantic Scholar API product page](https://www.semanticscholar.org/product/api) (read)
[16] [Semantic Scholar Graph API swagger file](https://api.semanticscholar.org/graph/v1/swagger.json) (read; checked endpoint paths and field names)
[17] [OpenCitations Index API v2](https://api.opencitations.net/index/v2) (read)
[18] [arXiv API terms of use](https://info.arxiv.org/help/api/tou.html) (read)
[19] [ecosyste.ms API overview](https://ecosyste.ms/api) (read)
[20] [deps.dev API v3 documentation](https://docs.deps.dev/api/v3/) (read)
[21] [GitHub REST API: search](https://docs.github.com/en/rest/search/search) (read)
[22] [PyPI XML-RPC search disabled, status incident](https://status.python.org/incidents/grk0k7sz6zkp) (abstract; secondary: via search-result summary)
[23] [CodeSOTA: Papers with Code shutdown record](https://www.codesota.com/papers-with-code/shutdown) (read; a third-party page, single source)
[24a] [Hugging Face Hub docs: paper pages](https://huggingface.co/docs/hub/paper-pages) (abstract; secondary: via search-result summary). [24b] [AI Weekly: Hugging Face revives PapersWithCode benchmark tracker](https://aiweekly.co/alerts/hugging-face-revives-paperswithcode-benchmark-tracker) (abstract; secondary, single unconfirmed report)
[25] [Software Heritage API throttling module](https://docs.softwareheritage.org/devel/apidoc/swh.web.api.throttling.html) (abstract; secondary: the 120 and 1,200 per hour figures came from a mirror site's page via search summary, not from this page)
[26a] [The 17% Gap: epistemic decay in AI-assisted survey papers (arXiv 2601.17431)](https://arxiv.org/html/2601.17431v1); [26b] [Controlled-prompting citation existence study (arXiv 2603.07287)](https://arxiv.org/pdf/2603.07287); [26c] [How LLMs cite and why it matters: cross-model audit (arXiv 2603.03299)](https://arxiv.org/pdf/2603.03299) (all abstract; secondary: via search-result summary)
[27] [We Have a Package for You: package hallucinations by code-generating LLMs (arXiv 2406.10279)](https://arxiv.org/abs/2406.10279v3) (abstract; secondary: via search-result summary, versions differ)
[28] [Wohlin: guidelines for snowballing in systematic literature studies (EASE 2014), as described in a replication study](https://arxiv.org/pdf/2004.09741) (abstract; secondary: via search-result summary)
[29] Live probes by the author, 2026-12-15, of the OpenAlex, Crossref, Semantic Scholar, OpenCitations, arXiv, Hugging Face, PyPI, npm, crates.io, ecosyste.ms, deps.dev, GitHub, DBLP and Software Heritage endpoints, and of PyPI and RubyGems package metadata for pyalex (0.21, MIT), habanero (2.9.2, MIT classifier), semanticscholar (0.12.0, MIT), refextract (1.1.7, GPL-2.0-or-later), grobid-client-python (0.2.2), pybtex, bibtexparser (2.1.0, MIT), citeproc-py, arxiv (4.1.1, MIT), anystyle gem (1.6.0, BSD-2-Clause) (read; reproducible, single-day snapshot)
[30] [libraries.io](https://www.libraries.io) (abstract; secondary, via search summary, inconclusive)

Reference check 2026-12-15: 6 opened, 6 confirmed, 0 corrected, 0 dropped/flagged.
