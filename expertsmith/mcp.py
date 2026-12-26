# SPDX-License-Identifier: MIT
"""A built agent's corpus as an MCP server (``expertsmith serve <bundle>``; needs ``expertsmith[mcp]``).

The tools are the query verbs of :mod:`expertsmith.runtime` (the same functions as the
skill's ``scripts/corpus.py``), over one index, with a shared ``corpus_`` prefix
so they stay recognisable among the other servers a client has connected.
"""

from __future__ import annotations

import inspect

from expertsmith import runtime

PREFIX = "corpus_"
#: The MCP tools: :data:`expertsmith.runtime.VERBS` (the one list), prefixed.
TOOLS = {PREFIX + name: fn for name, fn in runtime.VERBS.items()}


def tools_for(index: str) -> list:
    """The tool functions, bound to one index file and renamed for MCP.

    Each is a plain function whose signature is the runtime function's minus its
    first argument (the index), which MCP turns into the tool's input schema.
    """
    return [_bound(fn, index, name) for name, fn in TOOLS.items()]


def _bound(fn, index: str, name: str):
    sig = inspect.signature(fn)

    def tool(*args, **kwargs):
        return fn(index, *args, **kwargs)

    tool.__name__ = name
    tool.__doc__ = fn.__doc__
    tool.__signature__ = sig.replace(parameters=list(sig.parameters.values())[1:])
    return tool


def serve(index: str) -> None:
    """Run the MCP server over stdio for the corpus index at ``index``."""
    try:
        from py2mcp import mk_mcp_server
    except ImportError as e:
        raise ImportError(
            "`expertsmith serve` needs the MCP extra: pip install 'expertsmith[mcp]'"
        ) from e
    info = runtime.info(index)
    mcp = mk_mcp_server(
        tools_for(index),
        name=f"expertsmith: {info.get('title', 'corpus')}",
        instructions="Search the corpus before answering; cite every claim with its anchor; "
        "verify a quote before presenting it as the author's words.",
    )
    mcp.run()
