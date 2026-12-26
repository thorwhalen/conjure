# expertsmith.mcp

A built agent’s corpus as an MCP server (`expertsmith serve <bundle>`; needs `expertsmith[mcp]`).

The tools are the query verbs of [`expertsmith.runtime`](expertsmith.runtime.html.md#module-expertsmith.runtime) (the same functions as the
skill’s `scripts/corpus.py`), over one index, with a shared `corpus_` prefix
so they stay recognisable among the other servers a client has connected.

### Module Attributes

| [`TOOLS`](#expertsmith.mcp.TOOLS)   | [`expertsmith.runtime.VERBS`](expertsmith.runtime.html.md#expertsmith.runtime.VERBS) (the one list), prefixed.   |
|----------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`serve`](#expertsmith.mcp.serve)(index)     | Run the MCP server over stdio for the corpus index at `index`.   |
|-------------------------------------------------------------------|------------------------------------------------------------------|
| [`tools_for`](#expertsmith.mcp.tools_for)(index) | The tool functions, bound to one index file and renamed for MCP. |

### expertsmith.mcp.TOOLS *= {'corpus_info': <function info>, 'corpus_open_part': <function open_part>, 'corpus_outline': <function outline>, 'corpus_positions': <function positions>, 'corpus_search': <function search>, 'corpus_verify_quote': <function verify_quote>}*

[`expertsmith.runtime.VERBS`](expertsmith.runtime.html.md#expertsmith.runtime.VERBS) (the one list), prefixed.

* **Type:**
  The MCP tools

### expertsmith.mcp.serve(index)

Run the MCP server over stdio for the corpus index at `index`.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### expertsmith.mcp.tools_for(index)

The tool functions, bound to one index file and renamed for MCP.

Each is a plain function whose signature is the runtime function’s minus its
first argument (the index), which MCP turns into the tool’s input schema.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)
