# Partition step: questions (to test which expert a question goes to)

Input: `chapters.jsonl` in the shelf folder: one line per chapter, with its title and synopsis. A chapter's id is its `source` and its `chapter` with a colon between, as in `bread-ferments:3`; a row without a chapter number has its `sections` instead, as in `bread-ferments:§0009-0010`. Read nothing else there. Above all do not open `plan.json` or `experts.json`: the questions test the experts' descriptions, so they must not come from them.

Write `routing/questions.jsonl` in the shelf folder, one JSON line per question:

    {"chapters": ["<chapter id>"], "question": "..."}

- For each body chapter (skip those whose `kind` is `front` or `back`), two or three questions that this chapter answers and the others do not.
- Then, for about one chapter in five, a question that needs two chapters, best of two books: list both ids.
- Write each question as someone would ask it who has not read the books: in everyday words, without the chapter's title, its author, the book's name, or a term that only this chapter uses.
- One question a line, no two alike. Never invent content the notes do not contain.
