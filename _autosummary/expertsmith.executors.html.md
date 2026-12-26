# expertsmith.executors

Who does the judgement work of a plan: the `executor=` seam of `expertsmith deepen`.

An executor takes a **batch** of briefs (`[{"task": task, "prompt": text}]`, all
of one facet or step) and `bundle`, any object whose `root` is the folder the
agents work in (a [`Bundle`](expertsmith.base.html.md#expertsmith.base.Bundle), or a shelf for the partition
steps; an executor must use nothing else of it), and returns one result per brief
(`{"task": id, "returncode": int, "reply": text}`). Its job is to make the part
files each brief names exist in the bundle; `deepen` then merges, lints and
emits. Taking a whole batch lets an executor submit it at once (a batch API, a
queue) rather than one task at a time.

The default, [`claude_code()`](#expertsmith.executors.claude_code), runs each brief with headless Claude Code on the
user’s own subscription, `workers` at a time.

### Functions

| [`claude_code`](#expertsmith.executors.claude_code)(briefs, \*, bundle[, workers])   | Run each brief with `claude -p` in the bundle folder, `workers` at a time.   |
|-----------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|

### expertsmith.executors.claude_code(briefs, `*`, bundle, workers=2)

Run each brief with `claude -p` in the bundle folder, `workers` at a time.

Uses the task’s model tier, accepts file edits, allows only file and Python
tools, and removes `ANTHROPIC_API_KEY` from the child’s environment so the
run uses the logged-in subscription.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)
