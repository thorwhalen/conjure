# Partition step: experts (name, scope and review the proposed experts)

Input: `plan.json` in the shelf folder, written by `conjure partition` (do not edit it: it is rewritten on every run). Each entry of `experts` has a stable `id`, `labels` (the subjects grouped into it), `home` (chapters whose primary subject it is) and `ref` (chapters it shares with other experts), plus `authors` and `sources` counts. The plan also has `sweep` (other numbers of experts, with coverage, size, distinctness and stability), `foundations` (labels spread across several experts), `label_report` and `baselines` (one expert per book, per author), and `pins` (experts accepted earlier keep their home chapters: `carried_over` experts the new grouping no longer had, `dropped` ones left without a home, `pins_dropped` chapters that vanished; name carried-over experts' labels with care, they may be thin). Chapter titles and synopses are in `chapters.jsonl`.

Write your decisions to `experts.json` in the shelf folder (keep any entries already there: a person may have written them):

    {"version": 1, "experts": {"<expert id>": {"name": "...", "scope": "...", "not_for": "...", "examples": ["..."], "rationale": "..."}}, "review": []}

The fields of each expert:

- `name`: the expert's speciality in three to six words ("Sourdough and wild fermentation"). Never a person's name, never a book title.
- `scope`: one or two sentences, third person, what questions this expert answers ("Answers questions on ..."). Distinct from every other expert's scope: a router will choose between experts from these lines alone.
- `not_for`: one sentence naming the neighbouring subjects that belong to another expert, and which one.
- `examples`: five to ten questions this expert answers, each answerable from its `home` chapters.
- `rationale`: two to four sentences: why these labels go together, what the shared (`ref`) chapters bring, and anything a person should check.

Then review the grouping and record proposals in the top-level list `review` of `experts.json` (do not move chapters yourself; a person does, by writing `home` and `ref` lists for an expert in `experts.json`):

    {"kind": "merge|split|move|foundations|baseline", "experts": ["expert-1", "expert-3"], "chapters": [], "why": "one or two sentences"}

- **merge** two experts whose scopes you cannot write apart;
- **split** an expert whose labels form two groups a reader would not bring to one person;
- **move** a chapter whose home is plainly wrong, and place every chapter listed in `orphans` (its only labels were too rare to group): name the expert it belongs in;
- **foundations** when a label in `foundations` deserves its own shared expert;
- **baseline** when one expert per book (or per author) would serve readers better, for example a single coherent author voice; say so plainly.

Never write `status`: accepting an expert (`"status": "accepted"` in `experts.json`) is the person's decision. Never invent content the notes do not contain.
