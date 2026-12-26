# Partition step: labels (induce the label set, then label every chapter)

Input: `chapters.jsonl` in the shelf folder, one row per chapter: `source`, `chapter`, `title`, `synopsis`, optional `author`, `kind`, `sections`, draft `themes` (primary first) and `n_takeaways`. If the shelf has a `notes.md`, it says how to read more of a chapter (its section gists and takeaways); read more only for chapters whose synopsis does not settle their labels.

Output: `labels.jsonl` in the shelf folder (or the file your brief names), one row per chapter you label:

    {"id": "<source>:<chapter>", "labels": ["<primary>", "<secondary>", "<secondary>"], "evidence": {"<label>": "<a phrase from the synopsis or a takeaway, at most 25 words>"}}

The goal of the labels: **a subject a reader would bring to one expert**, not a topic the text happens to mention. The labels will be grouped into experts by code afterwards, so they should be finer than the experts: aim for roughly one label per four to eight chapters (for 200 chapters, about 25 to 50 labels).

1. Skip chapters whose `kind` is `front` or `back` (preface, index, bibliography). Label `exercises` and `appendix` chapters only by the subject they practise or support.
2. Read every synopsis first, all of them, before writing any label. Then write the label set: lower-case, hyphenated, two to four words, a noun phrase naming a subject (`soil-chemistry`, not `chapter-on-soils` or `introduction`). Treat draft `themes` as suggestions; merge synonyms and drop labels that only one chapter would carry unless the chapter is genuinely alone in its subject.
3. Review the set once before assigning: no two labels that would always go together, no label that covers most chapters (that is the corpus's subject, not a label), no label naming a book or an author.
4. Assign each chapter one **primary** label (what most of the chapter is about) and **at most two** secondary labels, and only when a substantial part of the chapter (a section or more) is about that subject. Models over-apply labels; when in doubt, leave the secondary out.
5. Give evidence for every label you assign: a short phrase from the synopsis or a takeaway. A label without evidence is not assigned.
6. Never invent content the notes do not contain. If a chapter's notes are too thin to label, give it the single label `unclear` and say so in your reply.

When the caller asks for a **second run** (`labels-2.jsonl`), do the whole step again from the synopses without reading `labels.jsonl`: the code compares which chapters the two runs put together, to measure stability.
