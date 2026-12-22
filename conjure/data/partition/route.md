# Partition step: route (choose who answers each question)

Input, both in the folder you were started in: `roster.md`, some lines about each expert, and `asked.jsonl`, one question a line with its `id`. Choose from those lines alone. Open no other file or folder, and do not answer the questions.

Write `routes.jsonl` in the same folder, one JSON line per question:

    {"id": "q001", "experts": ["<expert id>"]}

- `experts` holds the ids given in the headings of `roster.md`, the best one first, at most three.
- Take the expert whose scope covers the question. What an expert is not for outranks its scope.
- Name a second or a third only when the question needs them too, or when you cannot tell which of them it belongs to.
- When no scope covers the question, write an empty list. Do not stretch one.
- Every question gets a line.
