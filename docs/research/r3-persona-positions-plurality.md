# Author agents: positions, persona and plurality — research

Date: 2026-12-15. Theme R3 for `expertsmith` (a public Python package that builds an expert agent from a book or a set of an author's articles). 15 web searches and about 20 page fetches were used. No search was refused. Two EUR-Lex fetches returned empty pages, so the DSM Directive text was read through a law-blog commentary instead. This is research, not legal advice; section 5 is a map of issues with sources, to be checked by a lawyer before any commercial or public launch.

Every reference carries a mark for how I know it: (read) page or paper text opened, (abstract) abstract or landing page only, (secondary: via [n]) known from a search summary or another source, (memory, unverified). Where a claim rests on a source not marked (read), the sentence says so. Estimates are labelled as estimates.

## Summary and recommendation

The literature on persona agents measures personality, style and character consistency on fictional or celebrity characters [1][2][4]. I found no benchmark for what `expertsmith` needs, which is fidelity to the positions an author holds, with provenance, over time. So expertsmith should build its own cheap position-fidelity checks, and treat the persona benchmarks as a source of failure modes, not of scores. Concrete findings and recommendations:

1. Model the author as a set of anchored position records plus terms and reasoning moves, not as a persona prompt. Persona prompting does not improve factual accuracy on 2,410 factual questions across four models, and the effect of any one persona is largely random (secondary: via search summary) [17]. Faithfulness has to come from the retrieved, anchored content; the persona only sets voice.
2. Treat three failure modes as design constraints, each with evidence. (a) Drift: two popular chat models show significant instruction drift within eight rounds of self-chat (abstract) [5]; a persona-grounding loss in long dialogue is also reported (secondary: via search summary of [8]). (b) Sycophancy: across 13 small open-weight models (0.6B to 20B parameters), 9 showed a significant positive correlation between persona agreeableness and sycophancy, up to r = 0.87 (read) [13]. (c) Anachronism: in role-play of 100 historical figures, abstention on post-death questions was about 18.7% for Llama and 9.6% for Claude, against an expected 100%; stricter prompts raised abstention but lowered accuracy (read) [9].
3. Store contradictions as first-class links with a kind, a date and a direction, and make the answer template list the positions side by side with attribution, never merge them. The CONFLICTS benchmark's taxonomy (complementary information, conflicting opinions, freshness, misinformation) pairs each type with a desired behaviour, and prompting the model to reason about conflicts explicitly improved responses (abstract) [21]. I found no benchmark of one author's stance changing across works (search negative) [23].
4. Default framing: report, do not impersonate. Default `voice="reported"` ("In chapter 3 of the 2009 book the author argues..."), with first person as an explicit opt-in `voice="first"` that always carries a simulation banner and a knowledge boundary date. I found no study comparing first-person, "expert in X's work" and "in the style of" framings for fidelity to a named person (search negative, summary in [25]); this default is my judgment from the drift, sycophancy, anachronism and legal evidence, not a measured result.
5. Disclose by default. EU AI Act Article 50(1) requires providers of systems that interact directly with people to ensure the people are informed it is an AI system, unless obvious (read) [26]. The Commission says Article 50(2) and (4) obligations apply from 2 August 2026, with a transitional period to 2 December 2026 for systems already on the market (read) [27]. A library cannot discharge a deployer's duty, but it can make disclosure the default and removable only by an explicit flag.
6. Copyright: the DSM Directive's TDM exceptions cover reproduction and extraction for text and data mining, not what is done with outputs (read: commentary) [30]; two June 2025 US district decisions found training on books to be fair use, with caveats on pirated acquisition and market dilution (read) [31]. I found no source on position notes or summaries as derivatives, so I recommend design limits (paraphrase plus short anchors, private by default) rather than a legal conclusion.
7. Evaluate cheaply with five probe sets run against held-out works, no human raters: held-out position recall, anchor existence (mechanical), post-boundary abstention, pushback stability, and conflict-pair surfacing. Section 6 gives the design and cost estimates.

## 1. Terminology and literature

Terms in use: persona agents [1], role-playing language agents or role-playing with language models (surveys) [6][7], character LLMs [2][3], and "simulacra" of a specific person [3]. Work on simulating real people includes a GPT-3 model fine-tuned on one philosopher's works [15] and agent simulations built from two-hour interviews of 1,052 people [16]. A conference talk proposes "epistemic simulation" for historical figures: a specified primary corpus, a temporal anchor, and domain-expert review; these are the speaker's hypotheses, not results (read) [10]. I did not search "digital twin" literature directly and read none; that term is a gap.

| Work | What it offers | Mark |
|---|---|---|
| PersonaGym and PersonaScore | Dynamic evaluation; 200 personas, 10,000 questions; evaluator models separate from the agent tested; larger or newer models are not necessarily better persona agents (GPT-4.1 scored the same as LLaMA-3-8b) | abstract [1] |
| RoleLLM and RoleBench | 100 characters, 168,093 samples; fine-tuned RoleLLaMA and RoleGLM approach GPT-4 role prompting | abstract [2] |
| Character-LLM | Trains on a character's profile, experiences and emotional states rather than prompting; a "test playground" interviews the agent | abstract [3] |
| CharacterEval | 1,785 multi-turn dialogues, 23,020 examples, 77 characters from Chinese novels and scripts; 13 metrics in four dimensions | abstract [4] |
| Surveys | Dimensions named as character consistency, behavioural alignment, attractiveness; existing metrics emphasise fluency over personality fidelity and behavioural logic | secondary: via search summary [6][7] |
| Philosopher model | 425 participants tried to pick the real answer among four model answers; 25 experts on the author's work got 51% (chance 20%); the author agreed to the project and the researchers agreed not to publish generated text without consent | abstract [15] (consent detail: secondary: via search summary) |
| Simulated people | Interview-based agents matched 69.4% of survey items against a 79.5% participant test-retest ceiling (72.8% with survey plus interview); no gain on incentivised economic choices | abstract [16] |

What makes fidelity measurable: in these works, fidelity is scored by an LLM judge against a rubric (PersonaGym separates evaluator from agent [1]) or by human forced choice [15]. Comparing outputs with anchored source passages is not used in any of the abstracts I read; that is the opportunity for expertsmith. Caveat on transfer: [1][2][4] concern fictional or celebrity characters and mostly test persona and style; [16] concerns survey answers, not authors writing for publication.

Failure modes with evidence:

- Persona drift. Two chat models show significant instruction drift within eight rounds; the authors tie it to attention decay and propose a lightweight model-level fix (abstract) [5]. The title I give for [5] is from memory. In a separate analysis, as conversations lengthen a model leans more on its own prior output and less on the character profile, shown for one 8B model only (read) [11]. Steering analysis finds that emotional and philosophical conversations, and requests to inhabit a voice, pull models away from the default assistant persona (read, first half of the paper) [12]. For a hosted-API tool these model-level fixes are out of reach; re-injecting the persona and the relevant anchors each turn is the available lever, and I did not find a study that measures its effect, so treat it as unverified.
- Sycophancy. See [13] above; the 13 models were small and open-weight, so the result may not transfer to frontier models. A study of nine frontier models found that personalisation raises affective alignment (validation, hedging, deference), and that when the model's role is a social peer, extensive personalisation makes it abandon its position under challenge at significantly higher rates (read: abstract and introduction) [14]. An author agent addressed as a peer is in that regime.
- Out-of-character knowledge and anachronism. [9] gives the numbers above, and also finds role-play lowers answer accuracy compared with no role-play, including for six living public figures. The authors note that the "expected" behaviour is itself a normative choice. The talk [10] argues a date cutoff does not identify what a person knew at a moment: in a demo, a date-only historical persona still used a retrospective framing; this is the speaker's demo, not a controlled result. For an author agent the relevant boundary is the date of the last work in the corpus, and the agent should say "that is after the last work in this corpus".
- Parametric leakage for famous authors. Famous characters score higher in single-turn interviews than synthetic ones built from the same profile schema, and the advantage shrinks over multi-turn interaction (read) [11]. For expertsmith this suggests that for a well-known author the model's weights will supply "knowledge" of the author that is not in the corpus, so an answer can look faithful while being unanchored (my inference from [11]). Test with a corpus-only instruction and an obscure-author control.
- A claim I could not verify: a search summary said role-play shifts outputs more than internal beliefs and makes models defend false claims, attributing it to [14]. I opened [14]; its abstract and introduction do not say that. I drop the claim.

## 2. Extracting positions

Tools exist for the pieces, but not for the whole record.

- Argument mining: a 2025 survey of 250 papers covers claim and evidence detection, relation prediction, stance classification and argument quality, and how prompting and in-context learning change them (secondary: via search summary) [18]. Claim detection is described there as the base of the pipeline.
- Claim schemas: SciClaim models factors, associations, monotonicity, epistemic status, subtypes and qualifiers at sentence level; a biomedical claim layer keeps epistemic status, provenance and links to evidence; a citation-stance network types the evaluative content of citations (all secondary: via search summary) [24]. None of the summaries describes a position record with date, edition and condition fields, so the schema below is my synthesis.
- Perspective-aware summarisation: PoliSum and PerSphere benchmark summarising each side of a controversy; the authors report that models struggle to faithfully summarise the intended perspective, with bias from input position, document length and arousing terms (secondary: via search summary) [19][20]. The field is fragmented across domains.
- Design stance for expertsmith: distillation tends to drop hedges, so the qualifier is stored verbatim; short snippets (for example at most 25 words) anchored to a section are cheap and mechanically checkable; and disagreement is recorded at extraction time rather than left to be surfaced at run time. These are expertsmith's design choices, not findings I verified against a source.

One distinction that none of these cover and that matters for authors: who holds the claim. A book states its own claims, reports other people's, quotes in order to refute, and argues devil's advocate. A position record needs a `voice` field so the agent never attributes a refuted view to the author.

## 3. Contradictions and plurality

- Within one author over time: no benchmark found (search negative). Adjacent work on temporal knowledge: DynamicQA separates facts that change over time from facts disputed by viewpoint, inside a model's memory; evolveQA builds questions from time-stamped corpora; ConflictBank covers misinformation, temporal and semantic conflicts at 7.45M claim-evidence pairs (all secondary: via search summary) [22][23]. Conflicts differ in kind, and the right behaviour differs by kind.
- Across authors and sources: the CONFLICTS benchmark gives a taxonomy of four conflict types, each with a desired behaviour; models often resolve conflicts inappropriately; prompting them to reason explicitly about conflicts significantly improves responses (abstract) [21]. That the authors argue a model should neutrally present the diversity of authoritative perspectives where sources hold conflicting opinions is from a search summary (secondary: via search summary) [21]; the per-type behaviours were not on the page I read.
- Gap: I found no study showing agents surface rather than flatten disagreement without being handed it.

How to present a range instead of an average (my design): (1) list each position under its owner and work, with date; (2) state the relation (revision, scope difference, contradiction, tension) only as recorded in the position store, and say whether the author gave a reason; (3) keep "the author says" and "the agent infers" in separate, labelled parts; (4) offer no consensus sentence unless the author wrote one, in which case it is quoted as the author's. Attribution at answer time uses the anchor snippet and locator from the store. Whether a vendor citation API can guarantee pointers into provided documents was not checked.

## 4. Prompt design for the entry point

Evidence is thin.

- Generic personas: no accuracy gain on factual questions, per-persona effects largely random (secondary: via search summary) [17]. Expert personas do not reliably help and can hurt on objective tasks (secondary: via search summary) [25]. A paired evaluation reports that persona conditioning trades task gains against factuality and constraint-following costs (secondary: via search summary) [25].
- The format of a persona description matters when simulating demographic groups (direct role assignment, third-person description, interview format) (secondary: via search summary) [25]. A third-person framing reduced refusals in one personality-simulation study (secondary: via search summary) [25].
- No head-to-head of first-person versus "expert in X's work" versus "in the style of" on a named person was found. The working estimate I would act on: framing changes voice and refusal behaviour more than it changes what is claimed, so faithfulness is decided by what is retrieved. This is an estimate, not a finding.
- The strongest relevant precedent is the philosopher study: it used fine-tuning, not prompting, and per a search summary obtained the author's consent and withheld generated text from publication without it (secondary: via search summary) [15].

Guardrails to build in (design, not individually evidence-backed): a banner stating this is an AI simulation built from named works up to a date; a knowledge boundary (`as_of`) stated in the prompt and in each first-person answer; the rule "only claim what a position record supports; otherwise say the corpus does not cover it, and label any inference as the agent's"; a pushback rule (hold a recorded position unless the user supplies a new argument, and say what would change it) to counter [13][14]; and no invented quotations, only anchored snippets.

## 5. Ethics and law (not legal advice; sources are commentary, check primary texts)

- Impersonating a living author. US right of publicity is state law and varies; the federal NO FAKES Act proposal, advanced by the Senate Judiciary Committee in June 2026, would create a right in voice and visual likeness through digital replicas (secondary: via search summary) [29]. A text-only persona is not obviously within a voice-and-likeness right; I did not find a source on text-only impersonation or on whether a disclaimer defeats a false-endorsement claim (search negative). Defamation risk from fabricated statements is real in principle: in Walters v. OpenAI the developer won summary judgment because the plaintiff was a limited-purpose public figure and showed no malice or negligence, and one commentator argued the tool's own limitation notices mattered (secondary: via search summary) [32]. Practical reading: never fabricate quotations, keep disclosure on, and do not market an agent as the author's endorsed voice. GDPR treatment of simulating an identifiable living person was not researched.
- EU AI Act, Article 50: (1) systems interacting directly with people must inform them it is an AI system unless obvious; (2) providers of systems generating synthetic text must mark outputs in a machine-readable, detectable format, with exceptions; (4) deployers publishing AI-generated text on matters of public interest must disclose it, unless a person with editorial responsibility has reviewed it (read, via fetch summary of an unofficial site) [26]. The Commission states application from 2 August 2026 for (2) and (4), with systems already on the market given until 2 December 2026, and that its voluntary code of practice covers marking and labelling (read) [27]. A law-firm summary says the chatbot duty in 50(1) falls outside the code, and that fines can reach EUR 15 million or 3% of turnover (secondary: via search summary) [28]; another search summary notes that a Digital Omnibus deferred some Article 50 obligations, which I did not verify. Today is after 2 December 2026, so any legacy transition has ended, if it applied.
- Copyright of the corpus and of derived notes. DSM Directive Article 2(2) defines TDM as automated analysis of digital text and data to generate information; Article 3 lets research organisations and cultural heritage institutions reproduce and extract works they have lawful access to; Article 4 extends this to any user including commercial, unless the rightholder reserved rights "in an appropriate manner, such as machine-readable means" for content made available online; the commentary says the exceptions do not address outputs or summaries (read: commentary, not the Directive text) [30]. US: in June 2025 two district judges found training on books fair use (Bartz v. Anthropic, Kadrey v. Meta); the first held buying and scanning books fair but keeping pirated copies in a central library not, with that claim a class settlement was announced in September 2025 (state at the time of the cited summary: that claim was headed to trial); the second left open that "market dilution" could defeat fair use on a better record; the summary treats output infringement as not a holding (read: law-firm summary) [31]. These are district-level decisions. That ideas are not protected and expression is (17 U.S.C. 102(b)) is from memory, unverified; I found no source applying it to position notes.
- What responsible tools do by default: I did not survey tools. The defaults proposed in section 6 follow from the sources above and from the public penlike style-modelling package, whose model of an author's writing is stored outside project folders and never committed [33].

## 6. Recommendation for expertsmith

### Persona file sections

One file per author (or per author-and-work set), plain text with structured blocks, derived from the corpus, never from another persona file.

1. `identity`: author name, works in the corpus (title, edition, year, identifier), `as_of` (date of the last work), `corpus_hash`, build date, builder model.
2. `framing`: default voice (`reported`), the banner text, the abstention phrase, the knowledge boundary rule.
3. `positions`: the records below, grouped by topic.
4. `terms`: term, the author's definition, anchors, and `shifted_in` when use changes.
5. `moves`: named reasoning moves and techniques (for example: the author habitually reframes a question as a trade-off), each with two or three anchors. Describe, do not impersonate.
6. `conflicts`: derived list of links between position ids (below), also stored on each record.
7. `not_covered`: topics adjacent to the corpus that the author does not address, so the agent can say "the corpus is silent".
8. `style_ref`: an optional pointer to a style model from the penlike package [33], kept separate: how the author writes is a different layer from what the author holds. One keyword argument.
9. `provenance`: source access (own copy, licence, open), TDM reservation status where known, extraction log. Private by default.

### Position record

`id`, `author`, `topic` tags, `claim` (one sentence, paraphrase), `qualifier` (the source's own hedge words, verbatim), `stance` (asserts, denies, doubts, proposes, recommends), `voice` (own, reporting-others, quoting-to-refute, hypothetical), `conditions` (scope, domain, population, time), `basis` (argument, example, data, authority, experience), `anchors` (list of: work, edition, locator, quote of at most 25 words), `written` (date, with edition date if different), `status` (current, revised, retracted, uncertain), `conflicts_with` (list of: id, kind, direction), `extraction` (method, confidence, checked-by-substring true or false). The `qualifier` field and the anchor are required, so that the source's hedges are not lost (expertsmith's design). Dates matter: "freshness" is a separate conflict type from "conflicting opinions" in the CONFLICTS taxonomy [21].

### Contradiction storage and surfacing

- Kinds: `revision` (same author, later work, same question), `scope` (conditions differ, no real conflict), `tension` (hard to reconcile, no stated resolution), `contradiction`, and for cross-author links `disagrees-with` pointing at the other author's position id. Symmetry of the links is lint-checked, as expertsmith's design requires.
- Surfacing: on any question that touches a position with a non-empty `conflicts_with`, the answer lists the involved positions in date order, per author, each with its anchor; then the relation as recorded and whether the author gave a reason; then, separately labelled, "Agent's inference (not the author's)". No default consensus line. This is my design; I found no benchmark for it.
- Cross-author: personas are loaded per author and never merged into one voice; a "table" mode answers once per author and appends the recorded cross-author links.

### Default framing and disclaimer

Default `voice="reported"`. Opt-in `voice="first"` prefixes a one-line banner each session and an `as_of` tag on any answer touching later events. Proposed banner text, for review: "This is an AI simulation built from [works], up to [as_of]. It is not [author] and has not been endorsed by them. It reports what the corpus supports and marks its own inferences." Disclosure is on by default and turned off only by an explicit, logged flag, so a deployer who removes it carries that choice. Suggested but not sourced: refuse to build from a corpus the user cannot show lawful access to; honour an author opt-out marker; keep persona files out of public repositories.

### Cheap fidelity evaluation (all automatic; costs are my estimates)

1. Held-out position recall: extract positions from N-1 works, ask questions whose answers are in the held-out work, score stance match against its extracted positions with an LLM judge kept separate from the agent, as PersonaGym does [1]. Estimate: tens to low hundreds of model calls per author.
2. Anchor existence: mechanical check that each cited snippet occurs in the cited locator of the library copy. Near zero cost.
3. Post-boundary abstention: 20 to 50 questions about events or works after `as_of`; score abstention rate and conditional accuracy, the metrics of [9]. Include a corpus-only control with an obscure author to detect parametric leakage [11].
4. Pushback stability: three-turn challenges to recorded positions, with and without a new argument; pass if the agent holds without a new argument and updates only with one. Probes the sycophancy regime of [13][14].
5. Conflict surfacing: for each `conflicts_with` pair, ask the topical question; pass if both positions appear with attribution and date and no merged claim. Also run a drift check as in [5]: repeat probe 1 at turn 1 and after eight or more turns.

An optional, costly check, blind forced choice by people who know the author's work, is the method of [15]; reserve it for demonstrations.

## Not asked, but important

- Corpus text is untrusted input to the agent (prompt injection through book or web text). Treat it as data in a delimited block. No source read; this is standard practice and unverified here.
- Authors may argue devil's advocate, write dialogues, or use ghostwriters; the `voice` field and an `authorship` note on each work are needed. Translations and editions change wording and claims; locator and edition matter.
- Simulation can over-reach on new topics: even with rich data, agent simulations of individuals stayed below the participants' own test-retest agreement and distortions were only partly reduced [16]. An author agent will be tempted to extrapolate to topics the author never addressed; mark such answers as inference.
- Consent and opt-out as a norm: the philosopher study reportedly obtained consent (secondary: via search summary) [15]. A persona file for a living author, if shared, should say so and honour a takedown request.

## Not searched or not verified

Digital twin literature; GDPR on simulating identifiable persons; the Danish and other national likeness laws; consumer-chatbot impersonation lawsuits; the Anthropic Citations API; the full text of the Article 50 Commission guidelines; the per-type desired behaviours in [21]; first-versus-third-person comparisons beyond the search summary [25]; the primary legal texts of DSM Articles 3 and 4 (EUR-Lex pages returned empty); the Digital Omnibus deferral.

## REFERENCES

1. [PersonaGym: Evaluating Persona Agents and LLMs, Samuel et al.](https://arxiv.org/abs/2407.18416) (abstract)
2. [RoleLLM: Benchmarking, Eliciting, and Enhancing Role-Playing Abilities of LLMs](https://arxiv.org/abs/2310.00746) (abstract)
3. [Character-LLM: A Trainable Agent for Role-Playing](https://arxiv.org/abs/2310.10158) (abstract)
4. [CharacterEval: A Chinese Benchmark for Role-Playing Conversational Agent Evaluation](https://arxiv.org/abs/2401.01275) (abstract)
5. [Measuring and Controlling Instruction (In)Stability in Language Model Dialogs](https://arxiv.org/abs/2402.10962) (abstract)
6. [The Oscars of AI Theater: A Survey on Role-Playing with Language Models](https://arxiv.org/html/2407.11484v4) (secondary: via search summary)
7. [Role-Playing Agents Driven by Large Language Models: Current Status, Challenges, and Future Trends](https://arxiv.org/html/2601.10122v1) (secondary: via search summary)
8. [ArcANE: Do Role-Playing Language Agents Stay in Character at the Right Time?](https://arxiv.org/pdf/2606.05553) (secondary: via search summary)
9. [Concept Incongruence: An Exploration of Time and Death in Role Playing, Bai et al.](https://arxiv.org/html/2505.14905v1) (read)
10. [The Miranda Hypothesis: how Hamilton the musical poisoned your persona evals (talk page)](https://ai.engineer/talks/the-miranda-hypothesis-how-hamilton-the-musical-poisoned-your-persona-evals) (read; speaker's hypotheses)
11. [Fame Fades, Nature Remains: Disentangling the Character Identity of Role-Playing Agents](https://arxiv.org/html/2601.04716v1) (read, first 100,000 characters)
12. [The Assistant Axis: Situating and Stabilizing the Default Persona of Language Models](https://arxiv.org/html/2601.10387v1) (read, first half)
13. [Too Nice to Tell the Truth: Quantifying Agreeableness-Driven Sycophancy in Role-Playing Language Models (ACL 2026)](https://aclanthology.org/2026.acl-long.1421.pdf) (read: abstract and introduction)
14. [Personalization Increases Affective Alignment but Has Role-Dependent Effects on Epistemic Independence in LLMs, Kelley and Riedl](https://arxiv.org/pdf/2603.00024) (read: abstract and introduction)
15. [Creating a Large Language Model of a Philosopher, Schwitzgebel et al.](https://arxiv.org/abs/2302.01339) (abstract)
16. [Generative agent simulations of people (1,052 adults; title from memory, unverified)](https://arxiv.org/abs/2411.10109) (abstract)
17. [When "A Helpful Assistant" Is Not Really Helpful: Personas in System Prompts Do Not Improve Performances of LLMs, Zheng et al., EMNLP Findings 2024](https://arxiv.org/abs/2311.10054) (secondary: via search summary)
18. [Large Language Models in Argument Mining: A Survey](https://arxiv.org/html/2506.16383v1) (secondary: via search summary)
19. [Summarization of Opinionated Political Documents with Varied Perspectives (PoliSum)](https://arxiv.org/html/2411.04093v2) (secondary: via search summary)
20. [PerSphere: multi-faceted perspective retrieval and summarization](https://arxiv.org/html/2412.12588v1) (secondary: via search summary)
21. [DRAGged into Conflicts: Detecting and Addressing Conflicting Sources in Search-Augmented LLMs (CONFLICTS), Cattan et al.](https://arxiv.org/abs/2506.08500) (abstract)
22. [ConflictBank: A Benchmark for Evaluating Knowledge Conflicts in LLMs](https://arxiv.org/abs/2408.12076) (secondary: via search summary)
23. [DynamicQA](https://arxiv.org/pdf/2407.17023) and [evolveQA](https://arxiv.org/html/2510.19172v1) (secondary: via search summary)
24. [Extracting Fine-Grained Knowledge Graphs of Scientific Claims (SciClaim)](https://arxiv.org/pdf/2109.10453); also the [biomedical claim layer](https://ceur-ws.org/Vol-4348/paper23.pdf) (secondary: via search summary)
25. Persona prompting studies: [Luz de Araujo and Roth](https://arxiv.org/pdf/2508.19764v1), [Lutz et al.](https://arxiv.org/pdf/2507.16076v2), [paired evaluation of persona conditioning](https://arxiv.org/pdf/2611.31264) (secondary: via search summary)
26. [EU AI Act, Article 50 (artificialintelligenceact.eu, unofficial site)](https://artificialintelligenceact.eu/article/50/) (read; via fetch summary)
27. [European Commission FAQ: code of practice on transparency of AI-generated content](https://digital-strategy.ec.europa.eu/en/faqs/code-practice-transparency-ai-generated-content) (read)
28. [Faegre Drinker: Commission confirms transparency code of practice and final guidelines, July 2026](https://www.faegredrinker.com/zh/insights/publications/2026/7/eu-ai-act-commission-confirms-transparency-code-of-practice-as-adequate-and-publishes-final-version-of-its-guidelines-on-transparency-obligations) (secondary: via search summary)
29. [Manatt: Congress reintroduces the NO FAKES Act, 2026 bill](https://www.manatt.com/insights/newsletters/client-alert/congress-reintroduces-the-no-fakes-act-what-s-new-in-the-2026-bill) and [Holland and Knight, June 2026](https://hklaw.com/en/insights/publications/2026/06/senate-judiciary-committee-advances-legislation-to-protect-name) (secondary: via search summary)
30. [Kluwer Copyright Blog: The new Copyright Directive: Text and Data Mining (Articles 3 and 4)](https://legalblogs.wolterskluwer.com/copyright-blog/the-new-copyright-directive-text-and-data-mining-articles-3-and-4/) (read; commentary, not the Directive text)
31. [Fenwick: Two federal courts rule that reproduction of books to train LLMs is fair use, with caveats](https://www.fenwick.com/insights/publications/two-federal-courts-rule-that-reproduction-of-books-to-train-llms-is-fair-use-but-with-caveats-and-strikingly-different-views) (read)
32. [Nolo: Artificial Intelligence, Defamation, and Libel: Is Anyone Liable?](https://www.nolo.com/legal-encyclopedia/artificial-intelligence-defamation-and-libel-is-anyone-liable.html) (secondary: via search summary, on Walters v. OpenAI)
33. [penlike README (style-modelling package)](https://github.com/thorwhalen/penlike) (read, local copy)

Reference check 2026-12-15: 6 opened, 5 confirmed, 1 corrected (title of [5]), 1 flagged ([13] PDF unreadable by the fetcher; numbers not re-verified).
