# conjure.mcp

A built agent’s corpus as an MCP server (`conjure serve <bundle>`; needs `conjure[mcp]`).

The tools are the query verbs of [`conjure.runtime`](conjure.runtime.html.md#module-conjure.runtime) (the same functions as the
skill’s `scripts/corpus.py`), over one index, with a shared `corpus_` prefix
so they stay recognisable among the other servers a client has connected.

### Module Attributes

| [`TOOLS`](#conjure.mcp.TOOLS)   | [`conjure.runtime.VERBS`](conjure.runtime.html.md#conjure.runtime.VERBS) (the one list), prefixed.   |
|----------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`serve`](#conjure.mcp.serve)(index)     | Run the MCP server over stdio for the corpus index at `index`.   |
|-------------------------------------------------------------------|------------------------------------------------------------------|
| [`tools_for`](#conjure.mcp.tools_for)(index) | The tool functions, bound to one index file and renamed for MCP. |

### conjure.mcp.TOOLS *= {'corpus_info': <function info>, 'corpus_open_part': <function open_part>, 'corpus_outline': <function outline>, 'corpus_positions': <function positions>, 'corpus_search': <function search>, 'corpus_verify_quote': <function verify_quote>}*

[`conjure.runtime.VERBS`](conjure.runtime.html.md#conjure.runtime.VERBS) (the one list), prefixed.

* **Type:**
  The MCP tools

### conjure.mcp.serve(index)

Run the MCP server over stdio for the corpus index at `index`.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### conjure.mcp.tools_for(index)

The tool functions, bound to one index file and renamed for MCP.

Each is a plain function whose signature is the runtime function’s minus its
first argument (the index), which MCP turns into the tool’s input schema.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)
