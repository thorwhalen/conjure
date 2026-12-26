# Math-preserving ingestion to Markdown — research

Date: 2026-12-15. Scope: theme R1 for `expertsmith` (expert agents built from a corpus of book PDFs, EPUBs, arXiv papers and web pages). Method: about 30 page fetches of READMEs, licence files and model cards, 4 web searches (of the 20 allowed), and one local experiment with pandoc 3.5. Marks in the REFERENCES: (read) = page opened and read; (abstract) = only the abstract seen; (secondary: via [n]) = claim relayed by another source; (memory, unverified) = from model memory, not checked. Fetched pages were summarised by a small model, so quoted licence text comes from the fetch result and not from my reading of the raw file; where a licence decides something, re-read the LICENSE file before shipping.

## Summary and recommendation

1. **Math survives only if you avoid the PDF, or read the PDF with a model.** Text-layer extractors (pypdf, PyMuPDF4LLM) lose or scramble formulas: on a formula benchmark with exact LaTeX ground truth, PyPDF scored 7.69 and PyMuPDF4LLM 6.67 out of 10, against 9.3 to 9.8 for the best model-based parsers [35]. Order of preference: (a) a source that already holds the math (arXiv LaTeX source or HTML, EPUB/HTML MathML or TeX annotations), (b) a layout-plus-formula model, (c) a vision-LLM reading page images.
2. **For sources with structure, no heavy dependency is needed.** pandoc (an external GPL binary, called as a subprocess) turned MathML into TeX math, preferred the TeX annotation inside MathML, and converted LaTeX source with a table and a citation to Markdown in my local test [51]. That covers arXiv (e-print source or arXiv HTML), EPUB, and MathJax/KaTeX pages.
3. **For PDFs, the default should be the user's own vision-LLM, used selectively.** No new dependency: render only the pages that look math-heavy and send them to the model the user already configured. Model choice matters a great deal: Gemini 3 Pro scored 9.75/10 on formulas, GPT-5 mini 6.61 [35]. Claude accepts PDFs directly (each page is processed as text plus an image; 1,500 to 3,000 text tokens per page, image tokens extra) [49]. I found no published math-specific score for Claude in the sources I opened (see "What I could not run").
4. **Best permissive local upgrade:** Docling with formula enrichment (MIT code [9], CodeFormula MIT [13], layout model Apache-2.0 [14]), which `dn` already hooks behind `converters=`. For GPU owners, small permissive VLMs behind an OpenAI-compatible endpoint: PaddleOCR-VL (Apache-2.0, 0.9B) [25], GLM-OCR (MIT, 0.9B) [32], dots.ocr (MIT on the card) [24], LightOnOCR-2 (Apache-2.0, 1B) [33], olmOCR-2 (Apache-2.0, 7B, needs a 12 GB GPU) [15][16].
5. **Never core:** Nougat (weights CC-BY-NC [7]); MinerU2.5 weights (model card says AGPL-3.0 [6], while the repo licence is Apache-based with extra conditions [5]); PyMuPDF4LLM (AGPL [19]); Marker's and Chandra's weights (modified OpenRAIL-M with a revenue or funding cap and a no-compete clause [3][30]), even though Marker's code is Apache-2.0 [2]. They can be optional, user-installed backends behind the seam.
6. **Two things you did not ask about that matter:** the arXiv terms forbid storing and serving e-prints from your own servers without the right holder's permission and bar indiscriminate automated download (unverified) [38][40], so expertsmith must keep arXiv-derived text on the user's machine and never ship it as a dataset; and model readers can silently omit or hallucinate content, which a benchmark category can even reward [33] (section 8).

## 1. Candidates

Speeds are as reported by the authors unless marked estimate. "Weights licence" is the model card's licence field; where the page did not state one I say so.

### 1.1 Comparison table

| Tool | Math output | Tables / order / headings / refs | CPU vs GPU | Code licence | Weights licence | Install weight | Maturity |
|---|---|---|---|---|---|---|---|
| Marker (Datalab) | LaTeX; display as `$$`; inline math converted in `balanced` mode, needs `--ocr_inline_math` in `fast` mode [1] | Markdown tables; layout and order from models; references only listed as an element, footnotes as superscripts [1] | `no_ocr` 57 pages/s CPU, `fast` 23.6 (CPU/MPS), `balanced` 16.9 (GPU+CPU), `vllm` 4.5 (GPU) [1] | Apache-2.0 [1][2] | Modified AI Pubs Open RAIL-M: free for research, personal use, and entities under USD 5M revenue and funding; no competing with the licensor's service [3] | torch; `balanced` and `vllm` also need Docker or `llama-server` [1] | Active; optional `--use_llm` calls Gemini, Claude or others [1] |
| MinerU | Formulas as LaTeX-style text (README only hints, via `\left`/`\right` repair) [4]; the 2.5 card names no format [6] | Table fixes in 4.3 and 4.4; joins text and tables across pages [4] | ONNX CPU path plus GPU engines [4]; 2.12 fps on one A100 [6] | MinerU Open Source License: Apache-2.0 plus conditions (separate licence above 100M monthly users or USD 20M monthly revenue; attribution for online services) [5] | Model card: AGPL-3.0 [6] | About 0.8 GB (basic) to 3 GB of models; `full` extra about 5 GB [4] | Very active (4.4 listed) [4] |
| Nougat (Meta) | Mathpix-Markdown-like `.mmd`; tables in LaTeX [7] | Page image to markup; English only ("Chinese, Russian, Japanese etc. will not work") [7] | torch; float32 flag "can speed up CPU conversion for some setups" [7] | MIT [7] | CC-BY-NC [7] | torch plus a transformer | Dated (2023 paper [8]); `[MISSING_PAGE]` failure mode [7] |
| Docling (IBM, LF AI) | Optional `do_formula_enrichment` runs CodeFormula to "extract their LaTeX representation" [10]; off by default, extra processing time [10] | TableFormer tables, layout analysis, reading order [9][11] | "Commodity hardware" [11]; the `dn` README documents 50 to 200 times the time of its plain converter | MIT [9] | Per model: CodeFormula MIT [13]; layout heron Apache-2.0 [14]; Granite-Docling Apache-2.0 [12]; the README says to "refer to the model licenses found in the original packages" [9] | torch and models (heavy) | Active; Python 3.9 dropped in 2.70.0 [9] |
| Granite-Docling-258M | Formulas to LaTeX via the `<formula>` instruction; equation edit distance 0.073, F1 0.968 [12] | DocTags output; OTSL tables; "may hallucinate" [12] | Runs on CPU (SDPA), no speed given [12] | Apache-2.0 [12] | Apache-2.0 [12] | 0.3B params | New; meant for Docling pipelines only [12] |
| GROBID | No formula handling mentioned [21]; 5.70/10 on formulas [35] | Best structured bibliography: header, references, citation contexts, sections, as TEI XML [21] | CRF models on CPU, about 10.6 PDFs/s on 16 CPUs [21] | Apache-2.0 [21] | CRF models ship with it (no separate licence stated) [21] | Java 21 or Docker | Production-ready, since 2008 [21] |
| olmOCR 2 (Ai2) | RL training to "boost its performance at math equations" [16]; training mix uses `\[` and `\(` [17] | Markdown, natural reading order, strips headers and footers [15] | GPU: at least 12 GB VRAM, 30 GB disk [15] | Apache-2.0 [15] | Apache-2.0 (Qwen2.5-VL-7B base) [16] | GPU stack and a 7B model | v0.4.0, Oct 2025 [15] |
| PyMuPDF4LLM | Not covered in the docs I read [20]; 6.67/10 on formulas [35] | Markdown/JSON; "layout analysis without any GPU requirement" [20] | CPU | AGPL-3.0 per the repo listing; commercial licence via Artifex [19][20] | n/a | Small; ships inside `pymupdf` [19] | Mature |
| pypdf, pdfplumber | Text only; PyPDF 7.69/10 on formulas [35] | pdfplumber finds tables (memory, unverified) | CPU, light | BSD-3 and MIT (memory, unverified) | n/a | Pure Python | Mature |
| Mathpix (paid; note only) | Mathpix Markdown, LaTeX, DOCX, HTML [36]; 9.64/10 on formulas [35] | Whole documents | Cloud | Proprietary | n/a | API | USD 0.005 per page, 0.0035 above 1M pages; bulk Files API 0.0015 [36] |
| MarkItDown (Microsoft) | None built in; formulas only via the paid Azure Document Intelligence option [22] | Light tables; EPUB listed [22] | CPU | MIT [22] | n/a | Per-format extras | `markitdown-ocr` plugin sends images to an LLM [22] |
| dots.ocr | LaTeX for formulas, HTML for tables, reading-order sort [23] | olmOCR-Bench 79.1; later dots.mocr 83.9 [23] | CUDA and vLLM recommended; CPU only via a linked issue [23] | MIT [23] | "mit" on the card [24]; the repo also lists a separate "LICENSE AGREEMENT" file I could not read [23] | 1.7B to 3B | Renamed dots.mocr in Mar 2026 [23] |
| PaddleOCR-VL | Handles formulas; LaTeX not stated on the card [25] | Tables, charts, reading order [25] | PaddlePaddle plus GPU (CUDA 12.6 shown); vLLM server option [25] | PaddleOCR Apache-2.0 (memory, unverified) | Apache-2.0 [25] | 0.9B; version 1.6 exists [25] | Active |
| DeepSeek-OCR | Card does not mention formulas [27] | "Convert the document to markdown" prompt [26] | CUDA 11.8, flash-attn [26] | MIT [26] | "mit" on the card [27] | GPU stack | OCR 2 announced 2026-01-27 [26] |
| Nanonets-OCR2-3B | LaTeX, inline `$` vs display `$$` distinguished [28] | Tables as markdown and HTML; checkboxes, watermarks, flowcharts [28] | GPU | Not stated on the page [28] | Not stated on the card; base Qwen2.5-VL-3B [28] | About 4B params | Active |
| Chandra (Datalab) | Markdown, HTML, JSON with layout; "Good support for tables, math" [29] | olmOCR-Bench 83.1 (v0.1) [29]; Chandra 2: 85.8 [30] | GPU; 1.44 pages/s on an H100 [30] | Not stated on the cards | Modified OpenRAIL-M; the Chandra 2 card says startups under USD 2M, Marker's says 5M [3][30] | 5B to 9B | Active |
| GLM-OCR (Z.ai) | Formula recognition prompt; output format not stated [32] | 94.62 on OmniDocBench v1.5, author-reported [32] | vLLM, SGLang, Ollama; CPU not mentioned [32] | MIT; layout part Apache-2.0 [32] | MIT [32] | 0.9B | 2026 |
| LightOnOCR-2-1B | "Improved LaTeX handling" [33] | olmOCR-Bench 83.2, with a caveat (section 8) [33] | GPU | Apache-2.0 [33] | Apache-2.0 [33] | 1B | 2026; LightOnOCR-3-4B exists [33] |
| Surya 2.5 (Datalab) | Equations inline in `<math>` tags as KaTeX-compatible LaTeX [31] | Layout plus OCR | CPU/Apple via `llama-server`, GPU via vLLM container; 4.5 pages/s on an H100 [31] | Apache-2.0 [31] | Modified OpenRAIL-M [31] | About 1.4 GB weights [31] | Active |
| Vision-LLM page transcription (Claude, Gemini, GPT) | Whatever the prompt asks (`$...$`, `$$...$$`). Formula judge scores: Gemini 3 Pro 9.75, Gemini 2.5 Pro 9.28, Gemini 2.5 Flash 8.78, GPT-5 mini 6.61 [35] | Gemini 3 Pro: table TEDS 89.15, read-order edit 0.165 [18] | Cloud | n/a | n/a | One API client | Claude: 600 pages per request (100 on smaller context windows), 128 MB [49] |

### 1.2 Notes on the table

- **Marker.** The README says "Our code is licensed under Apache 2.0" [1] and the repo LICENSE is Apache 2.0 [2], but the weights sit under a separate modified Open RAIL-M [3]. The fetched model licence has three separate triggers: more than USD 5M gross revenue in the prior year, more than USD 5M raised, or offering something that competes with the licensor; hosting counts as distribution [3]. Not a clean permissive licence, so Marker stays an optional, user-installed backend.
- **MinerU.** Two licence facts conflict. The repository licence is Apache-2.0 plus conditions and says nothing about weights [5]; the MinerU2.5 model card says AGPL-3.0 [6]. Until the maintainers clarify, treat the weights as AGPL and never bundle them.
- **Docling.** The code is MIT [9] but the README defers to each model's licence [9]. The three I checked are permissive [12][13][14]; I did not check TableFormer or the picture classifier.
- **GROBID** is not a math tool, but it is the strongest free route to a structured bibliography [21].
- **PyMuPDF4LLM** is AGPL [19]. My reading (not legal advice): importing it makes the importing package a combined work, so it could only ever be a user-installed extra, and its formula score gives little reason to bother [35].

## 2. arXiv

**Routes, best first (my ranking, based on the evidence below):**

1. **LaTeX source (the e-print).** The bulk S3 buckets hold source "mostly TeX/LaTeX with figures" in `.tar` files of about 500 MB [39]. The per-paper e-print URL is not documented on the pages I opened, so its policy is unverified; use the export host or API for per-paper access (see terms). Then `pandoc -f latex`: in my test it kept `\section` as a heading with its label, `$x\in\mathbb{R}$` as inline math, an `equation` environment as display math, a `tabular` as a table, and `\cite{foo}` as `[@foo]` [51]. Real papers use custom macros and packages that pandoc will not always resolve (estimate); fall back to the next route when it fails.
2. **arXiv HTML.** arXiv is "gradually backfilling HTML for arXiv's corpus of over 2 million papers"; a small percentage of papers will have no HTML, and some show errors [42]. The page names LaTeXML as a collaborator [42]. LaTeXML converts TeX to XML, then to HTML with MathML [44]. Whether its MathML carries the original TeX as an annotation I could not confirm [44]; test one paper. If an `application/x-tex` annotation is there, pandoc prefers it (my test turned `<annotation encoding="application/x-tex">e^{x}</annotation>` into `e^{x}`) [51]; otherwise texmath converts the MathML [46].
3. **ar5iv**, an older LaTeXML-based mirror (MIT-licensed code, hosted through arXivLabs); its maintenance status is not stated on its page [43]. Prefer arXiv's own HTML.
4. **The PDF with a model**, as the last resort (sections 1 and 6).

**Terms, which decide what expertsmith may do:**

- Bulk access is open "with certain stipulations": follow the API Terms of Use, brand guidelines and content licences; commercial projects need no MOU at present; for new or partial content, crawl the export service [37].
- Legacy APIs: "no more than one request every three seconds", one connection, and the limit applies to all your machines together [38].
- Redistributing e-prints "requires permission from the copyright holder"; storing and serving e-prints (PDFs, source files or other content) from your servers is prohibited unless permitted; metadata is CC0 [38].
- Full sets live in requester-pays S3 buckets; most articles use the default arXiv licence, so arXiv "is thus unable to grant others the right to distribute arXiv articles", and tools built from full text must link back to arXiv [39].
- "Indiscriminate automated downloads from this site are not permitted"; requests continuing after a 403 "will be interpreted as an attack"; exceptions need advance contact [40]. A search summary also reports a data-policy page saying full-content harvesting from arxiv.org is not permitted except by special arrangement (secondary: via [41]).

**Implication.** Fetching the specific papers a user names, one request per three seconds, kept on that user's machine, fits these terms. Crawling a category, or bundling derived Markdown of arXiv papers in the package or a public dataset, does not. expertsmith should expose a rate-limited fetcher, store results in the user's own data folder, never bundle corpus text, and keep the arXiv id so answers can link back.

## 3. EPUB with MathML, and HTML with MathJax or KaTeX

Results are from my local run of pandoc 3.5 [51], with the manual and texmath documentation as support.

- **MathML in HTML or EPUB to Markdown TeX.** A `<math>` element with `<mfrac>` came out as `$x = \frac{- b}{2a}$`; a display `<math>` wrapping `semantics` and an `application/x-tex` annotation came out as `$$e^{x}$$`, the original TeX and not a reconstruction [51]. pandoc relies on texmath, which reads and writes TeX, presentation MathML and OMML [46]; pandoc's own test suite checks MathML under several namespace prefixes for DocBook input [47]. A search summary also warns that MathML-to-TeX conversion occasionally fails (secondary: via [41], page not read), so keep a fallback that preserves the MathML as a raw block.
- **Output flavour.** `-t markdown` gives `$...$` and `$$...$$`; `-t gfm` gives `` $`...`$ `` and a math code fence [51]. The manual says Markdown output surrounds math with `$...$` or `$$...$$` [45]. Use `markdown-raw_html` and normalise to `$`/`$$`.
- **Pages that carry TeX text.** The TeX-math extensions can be used with HTML input, which the manual calls "handy for reading web pages formatted using MathJax" [45]. In my test `\(...\)` text was only recovered when I added `tex_math_single_backslash`; with the dollar extension alone it was escaped as literal text [51]. KaTeX output includes MathML by default (`htmlAndMathml`) [50]; its options page does not say whether the TeX annotation is included [50]. An expertsmith HTML reader should therefore look for the annotation first, then for MathJax `script type="math/tex"` elements (memory, unverified), then fall back to texmath.
- **Licence caution.** texmath is GPL-2.0 [46]; pandoc is GPL too (memory, unverified). Calling the `pandoc` binary as a subprocess keeps GPL out of expertsmith's dependency graph; do not vendor it. `dn` already treats pandoc as a system tool for ebooks (see its README).

## 4. Benchmarks

No single benchmark covers everything, and scores are not comparable across tables.

**olmOCR-Bench** (math tests check that a formula "visually renders the same way with KaTeX"); starred rows are author-reported, others reproduced by the olmOCR authors [17]:

| System | ArXiv math | Old scans math | Tables | Overall |
|---|---|---|---|---|
| Marker 1.10.1 | 83.8 | 66.8 | 72.9 | 76.1 |
| MinerU 2.5.4* | 76.6 | 54.6 | 84.9 | 75.2 |
| DeepSeek-OCR | 77.2 | 73.6 | 80.2 | 75.7 |
| Nanonets-OCR2-3B | 75.4 | 46.1 | 86.8 | 69.5 |
| PaddleOCR-VL* | 85.7 | 71.0 | 84.1 | 80.0 |
| Chandra 0.1.0* | 82.2 | 80.3 | 88.0 | 83.1 |
| olmOCR 2 | 83.0 | 82.3 | 84.9 | 82.4 |
| Mistral OCR API | 77.2 | 67.5 | 60.6 | 72.0 |

The paper does not state how many tests the bench has, and Mathpix is absent [17]. Marker's README reports its own modes on this bench (`vllm` 83.7, `balanced` 76.0, `fast` 66.6, `no_ocr` 43.6) and docling at 50.3, a competitor's figure [1]. Chandra 2 is reported at 85.8 [30] and LightOnOCR-2 at 83.2 with a caveat [33].

**OmniDocBench v1.6_full, end to end** [18] (formula CDM and table TEDS: higher is better; text and read-order edit distance: lower is better):

| System | Overall | Text edit | Formula CDM | Table TEDS | Read-order edit |
|---|---|---|---|---|---|
| MinerU2.5-Pro | 95.75 | 0.036 | 97.45 | 93.42 | 0.120 |
| PaddleOCR-VL | 94.18 | 0.040 | 95.91 | 90.65 | 0.135 |
| MinerU-2.5 | 93.04 | 0.045 | 95.77 | 87.88 | 0.130 |
| Gemini 3 Pro | 92.91 | 0.064 | 95.99 | 89.15 | 0.165 |
| dots.ocr | 90.77 | 0.048 | 89.95 | 87.18 | 0.138 |
| DeepSeek-OCR 2 | 90.25 | 0.050 | 91.84 | 83.89 | 0.144 |
| GPT-5.2 | 86.59 | 0.114 | 88.21 | 82.95 | 0.193 |
| MinerU-Pipeline | 86.47 | 0.055 | 83.07 | 81.88 | 0.153 |
| olmOCR | 85.74 | 0.139 | 88.10 | 83.00 | 0.216 |
| Marker | 78.44 | 0.157 | 85.24 | 65.77 | 0.243 |

The leaderboard has no entry for Docling, Nougat or Mathpix [18]. Author-reported figures elsewhere: GLM-OCR 94.62 on v1.5 [32]; dots.ocr and dots.mocr Elo 1027.2 and 1059.0 on v1.5 [23].

**Formula-only benchmark (Horn and Keuper, Dec 2025).** Synthetic PDFs with exact LaTeX ground truth, 100 documents and more than 2,000 formulas per parser, scored by an LLM judge on a 0 to 10 scale; in a human study (250 pairs, 750 ratings, 30 raters) the judge correlated with people at r = 0.78, against 0.34 for CDM and about 0 for plain text similarity [34]. Scores [35]: Qwen3-VL-235B 9.76, Gemini 3 Pro 9.75, PaddleOCR-VL 9.65, Mathpix 9.64, dots.ocr 9.43, PP-StructureV3 9.34, Nanonets-OCR-s 9.31, Gemini 2.5 Pro 9.28, MinerU2.5 9.17, olmOCR-2 8.94, Gemini 2.5 Flash 8.78, DeepSeek-OCR 8.55, PyPDF 7.69, PyMuPDF4LLM 6.67, GPT-5 mini 6.61, GROBID 5.70. Marker, Docling and Nougat were not in the table [35]. The paper notes LaTeX and MathML do not enforce a unique representation, so edit-distance metrics mislead [34].

**Reading the numbers.** (a) Several scores are author-reported. (b) Rankings shift by benchmark: Marker is competitive on olmOCR-Bench's ArXiv-math column but last of the listed systems on OmniDocBench table TEDS. (c) On the formula-only benchmark the top six systems sit within 0.4 points of each other [35], so (my judgement) choose among them by licence and install weight rather than score.

## 5. Verdict table

Categories: **depend** (core dependency), **extra** (optional pip extra), **wrap** (subprocess or service behind a seam; the user installs it), **study**, **avoid**.

| Candidate | Verdict | Why |
|---|---|---|
| pandoc (binary, GPL) | wrap; default for EPUB, HTML and LaTeX source when present | MathML to TeX and LaTeX source to Markdown worked locally [51]; subprocess keeps GPL outside |
| arXiv fetcher (HTML, then source) | depend (small, standard-library HTTP, rate-limited) | Best route for arXiv; terms require per-paper, on-machine use [38][39] |
| pypdf, pdfplumber (via `dn`) | depend (already there) | Light baseline; math lost [35] |
| Vision-LLM page transcription through the user's own provider | depend on a seam, no vendor SDK baked in | Top formula scores for the best models [35][18]; cost and privacy are the user's call |
| Docling plus formula enrichment | extra (`dn[docling]`) | MIT code, permissive models checked [9][13][14]; heavy but local |
| PaddleOCR-VL, GLM-OCR, dots.ocr, LightOnOCR-2, olmOCR-2 | wrap (user-run OpenAI-compatible server) | Permissive card licences [16][24][25][32][33]; GPU-hungry; read dots.ocr's extra agreement first [23] |
| Granite-Docling-258M | extra (through Docling) | Apache-2.0, tiny; hallucination warning [12] |
| GROBID | wrap (optional Docker service, references only) | Apache-2.0, best bibliography structure [21]; useless for math [35] |
| Marker | wrap (never core) | Apache code [2] but restricted weights [3]; can call hosted LLMs with `--use_llm` [1] |
| MinerU | wrap, with a licence warning | Best OmniDocBench scores [18]; AGPL on the model card [6]; extra code conditions [5] |
| Surya, Chandra | wrap (never core) | Restricted weights [29][30][31] |
| Nougat | avoid | CC-BY-NC weights [7]; English only; superseded |
| PyMuPDF4LLM, PyMuPDF | avoid as a dependency | AGPL [19]; weak math [35] |
| MarkItDown | study | MIT, but no built-in math [22]; its LLM-client plugin pattern resembles the seam wanted |
| DeepSeek-OCR, Nanonets-OCR2 | study | DeepSeek card MIT [27] but no formula claims; Nanonets licence unstated [28] |
| Mathpix | note only | Strong score [35], proprietary, paid per page [36] |

## 6. Recommended default chain and upgrade path

Each step is a `dn` converter behind the existing `converters=` seam, tried in order, and each reports what it could not do (for example "formulas not recovered on pages 12 to 14").

**Default (no new heavy dependency):**

1. **arXiv id or URL:** fetch the arXiv HTML (one request per three seconds, cached locally); take math from the TeX annotation, else from MathML through pandoc; else the e-print source through pandoc; else the PDF chain. Keep the arXiv id with each chunk.
2. **EPUB and HTML:** pandoc to Markdown with the TeX-math extensions when the binary exists; otherwise a small built-in reader that prefers the TeX annotation (or an `alttext` attribute, unverified for LaTeXML output) and keeps unconvertible MathML as a raw block.
3. **PDF with a text layer:** the current `dn` converter plus a cheap math-density check (my proposal; estimate: count math-block Unicode symbols and math-font glyphs per page) that flags pages that probably lost formulas.
4. **Flagged and scanned pages:** render those pages to images and send them to the user's configured vision-LLM with a fixed prompt ("transcribe to Markdown; math as `$...$` and `$$...$$`; tables as Markdown; do not summarise"). Cost estimate: 1,500 to 3,000 text tokens per page [49] plus image tokens, so on the order of 10^5 tokens for a 50-page chapter. Cache per page hash.

**Upgrade path (each one keyword, user-installed):**

- `pip install 'dn[docling]'` with formula enrichment on: local, permissive, no API cost, slower [10].
- A local OpenAI-compatible endpoint serving PaddleOCR-VL, GLM-OCR, dots.ocr, LightOnOCR-2 or olmOCR-2, for batches on a GPU [15][25][32][33].
- GROBID as a sidecar for references only [21].
- Marker or MinerU if the user accepts their licences; expertsmith documents the terms and never installs them.
- Mathpix if the user already pays for it [36].

**Quality guard (my proposal).** After any model step, validate cheaply: balanced braces and `\left`/`\right` pairs (MinerU repairs these itself [4]); non-empty output per page; formula count against the text layer when one exists. Mark failing pages so the agent says "formulas on this page are uncertain" instead of answering from corrupted math.

## 7. Terminology

- **Document parsing**, **document conversion**, **PDF-to-Markdown** (the task); **document layout analysis** and **reading-order detection** (its steps); **table structure recognition**; **mathematical formula recognition** or **image-to-LaTeX**; **born-digital** versus **scanned** PDFs.
- **Pipeline parser** (layout detector plus separate OCR, table and formula models: Marker, MinerU pipeline, Docling) versus **end-to-end VLM parser** (one vision-language model reads the page: olmOCR, dots.ocr, PaddleOCR-VL, DeepSeek-OCR) [17][18]. MinerU 2.5 and Granite-Docling blur the line [6][12].
- **Metrics:** edit distance; TEDS (tree-edit-distance similarity, for tables); CDM (a formula metric, expansion "character detection matching" from memory, unverified); LLM-as-judge for formulas [34]; unit-test checks (olmOCR-Bench) [17].
- **Representations:** LaTeX; presentation versus content MathML (memory, unverified); Mathpix Markdown `.mmd` [7]; DocTags and OTSL (Granite-Docling) [12]; TEI XML (GROBID) [21]; LaTeXML, the TeX-to-XML engine behind arXiv HTML [42][44].
- **Delimiters:** `$...$` and `$$...$$` (pandoc Markdown [45], Nanonets [28]); `\(...\)` and `\[...\]` (olmOCR training data [17], MathJax [45]); `<math>` tags holding KaTeX-compatible LaTeX (Surya [31]). Normalise on ingestion.

## 8. What you did not ask about

- **Silent omission and hallucination are the real failure mode.** Small VLMs may hallucinate [12]; Nougat has a `[MISSING_PAGE]` mode [7]. LightOnOCR's card says the headers-and-footers category "rewards omission, not transcription", so its 83.2 excludes it [33]. A high overall score does not prove formulas are intact; use the validator in section 6.
- **Delimiters and macros.** Models disagree on delimiters, and sources use custom macros (a `\R` defined in the preamble) that an agent cannot read without the definition. Expand macros when the LaTeX source is available (the frequency in real papers is my estimate, not measured).
- **Privacy and cost of hosted models.** Sending a user's book page by page to a provider is a copy leaving the machine; make it opt-in and say so in the README. Listed prices: Gemini 2.5 Pro USD 1.25 and 10.00 per million input and output tokens, Mathpix USD 0.005 per page [35].
- **Licence terms drift.** Datalab's cards already disagree (USD 5M in Marker's [3], USD 2M in Chandra 2's [30]). Record licence, URL and date checked beside each backend in expertsmith's catalogue, and re-check on release.
- **Provenance for citation.** Keep page numbers and heading paths with every math chunk so answers can cite them; `dn.sections` already cuts at headings. arXiv HTML and GROBID's TEI give section structure that PDF models must guess.
- **Equation images inside EPUBs** (one image per formula, no MathML) need an image-to-LaTeX model; CodeFormula (MIT, 0.2B, 120 DPI input) is the lightest I found [13].

## What I could not run

- No search or fetch was refused. I did not open: the OmniDocBench paper itself, the olmOCR-Bench repository, Mistral OCR's terms, TableFormer's licence, or any Claude-specific math score (the sources I read list none). I ran none of the candidates on a sample document; the only experiment was pandoc 3.5 on small hand-written samples.
- Unverified against a primary file: pandoc's own licence, the pypdf, pdfplumber and pdfminer licences, PaddleOCR's code licence, dots.ocr's separate agreement file, whether LaTeXML MathML carries a TeX annotation, the per-paper e-print URL policy, and arXiv's robots.txt (a search did not surface it [41]).
- The MinerU licence conflict (repo: Apache-based; model card: AGPL-3.0) is reported as found, not resolved.

## REFERENCES

1. [Marker README, datalab-to/marker](https://github.com/datalab-to/marker) (read)
2. [Marker LICENSE (Apache-2.0)](https://raw.githubusercontent.com/datalab-to/marker/master/LICENSE) (read)
3. [Marker MODEL_LICENSE (AI Pubs Open RAIL-M, modified)](https://github.com/datalab-to/marker/blob/master/MODEL_LICENSE) (read)
4. [MinerU README, opendatalab/MinerU](https://github.com/opendatalab/MinerU) (read)
5. [MinerU Open Source License](https://raw.githubusercontent.com/opendatalab/MinerU/master/LICENSE.md) (read)
6. [MinerU2.5-2509-1.2B model card](https://huggingface.co/opendatalab/MinerU2.5-2509-1.2B) (read)
7. [Nougat README, facebookresearch/nougat](https://github.com/facebookresearch/nougat) (read)
8. [Blecher et al., Nougat: Neural Optical Understanding for Academic Documents, arXiv:2308.13418](https://arxiv.org/abs/2308.13418) (abstract)
9. [Docling README](https://github.com/docling-project/docling) (read)
10. [Docling enrichments documentation](https://docling-project.github.io/docling/usage/enrichments/) (read)
11. [Docling Technical Report, arXiv:2408.09869](https://arxiv.org/abs/2408.09869) (abstract)
12. [Granite-Docling-258M model card](https://huggingface.co/ibm-granite/granite-docling-258M) (read)
13. [CodeFormula model card](https://huggingface.co/ds4sd/CodeFormula) (read)
14. [docling-layout-heron model card](https://huggingface.co/docling-project/docling-layout-heron) (read)
15. [olmOCR README, allenai/olmocr](https://github.com/allenai/olmocr) (read)
16. [olmOCR-2-7B-1025 model card](https://huggingface.co/allenai/olmOCR-2-7B-1025) (read)
17. [olmOCR 2: Unit Test Rewards for Document OCR, arXiv:2510.19817, HTML version](https://arxiv.org/html/2510.19817) (read)
18. [OmniDocBench README and leaderboard (v1.6_full)](https://github.com/opendatalab/OmniDocBench) (read)
19. [pymupdf4llm repository](https://github.com/pymupdf/pymupdf4llm) (read)
20. [PyMuPDF4LLM documentation](https://pymupdf.readthedocs.io/en/latest/pymupdf4llm/index.html) (read)
21. [GROBID, kermitt2/grobid](https://github.com/kermitt2/grobid) (read)
22. [MarkItDown, microsoft/markitdown](https://github.com/microsoft/markitdown) (read)
23. [dots.ocr, rednote-hilab/dots.ocr](https://github.com/rednote-hilab/dots.ocr) (read)
24. [dots.ocr model card](https://huggingface.co/rednote-hilab/dots.ocr) (read)
25. [PaddleOCR-VL model card](https://huggingface.co/PaddlePaddle/PaddleOCR-VL) (read)
26. [DeepSeek-OCR, deepseek-ai/DeepSeek-OCR](https://github.com/deepseek-ai/DeepSeek-OCR) (read)
27. [DeepSeek-OCR model card](https://huggingface.co/deepseek-ai/DeepSeek-OCR) (read)
28. [Nanonets-OCR2-3B model card](https://huggingface.co/nanonets/Nanonets-OCR2-3B) (read)
29. [Chandra model card (v0.1)](https://huggingface.co/datalab-to/chandra) (read)
30. [Chandra OCR 2 model card](https://huggingface.co/datalab-to/chandra-ocr-2) (read)
31. [Surya, datalab-to/surya](https://github.com/datalab-to/surya) (read)
32. [GLM-OCR model card](https://huggingface.co/zai-org/GLM-OCR) (read)
33. [LightOnOCR-2-1B model card](https://huggingface.co/lightonai/LightOnOCR-2-1B) (read)
34. [Horn and Keuper, Benchmarking Document Parsers on Mathematical Formula Extraction from PDFs, arXiv:2512.09874](https://arxiv.org/abs/2512.09874) (abstract)
35. [Same paper, HTML version, Table 1](https://arxiv.org/html/2512.09874v1) (read)
36. [Mathpix API pricing](https://mathpix.com/pricing/api) (read)
37. [arXiv Bulk Data Access overview](https://info.arxiv.org/help/bulk_data/index.html) (read)
38. [Terms of Use for arXiv APIs](https://info.arxiv.org/help/api/tou.html) (read)
39. [arXiv bulk data on Amazon S3](https://info.arxiv.org/help/bulk_data_s3.html) (read)
40. [arXiv, "Robots Beware"](https://info.arxiv.org/help/robots.html) (read)
41. [arXiv, Policy for full-content harvesting](https://info.arxiv.org/help/oa/dataPolicy.html) (secondary: via the search tool's summary of it, page not opened; the same search summary is the source of the pandoc MathML-failure remark)
42. [arXiv accessible HTML](https://info.arxiv.org/about/accessible_HTML.html) (read)
43. [ar5iv, dginev/ar5iv](https://github.com/dginev/ar5iv) (read)
44. [LaTeXML](https://math.nist.gov/~BMiller/LaTeXML/) (read)
45. [Pandoc User's Guide](https://pandoc.org/MANUAL.html) (read, first 200,000 of 309,783 characters)
46. [texmath, jgm/texmath](https://github.com/jgm/texmath) (read)
47. [pandoc test 7173, MathML in DocBook to LaTeX](https://github.com/jgm/pandoc/blob/main/test/command/7173.md) (read)
48. [Dr. Drang, MathML with Pandoc](https://leancrew.com/all-this/2025/05/mathml-with-pandoc/) (read; shows pandoc's `application/x-tex` annotation in MathML output)
49. [Claude PDF support](https://platform.claude.com/docs/en/build-with-claude/pdf-support) (read)
50. [KaTeX options](https://katex.org/docs/options.html) (read)
51. Local experiment with pandoc 3.5 on small hand-written HTML (MathML) and LaTeX samples, scratch files, not kept (own output)
Reference check 2026-12-15: 5 opened, 5 confirmed, 0 corrected, 0 dropped/flagged.
