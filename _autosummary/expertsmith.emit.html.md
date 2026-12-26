# expertsmith.emit

### expertsmith.emit(bundle, `*`, targets='')

Regenerate the skill, AGENTS.md, NOTICE.md and the adapters from the corpus.

Also links the skill where Claude Code looks when it is opened in the bundle
(`.claude/skills/`), or says in `notes` why not.
On a copy made without the `sources/` folder, they no longer speak of its files.

`targets`: comma-separated adapter names; default, those chosen at build time.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
