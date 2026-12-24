# SPDX-License-Identifier: Apache-2.0
"""MCP server with one tool, count_origins, over stdio (JSON-RPC 2.0, one message per line).

The tool returns the same origin-scan/2 object as `origin-count --json`, unchanged. The
documents an agent passes in are untrusted text; none of their wording comes back.
"""
import json

from . import __version__
from .scan import MAX_DOCUMENTS, scan

PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")

TOOL = {
    "name": "count_origins",
    "description": (
        "Count the independent origins among articles you already hold. Pass each article's "
        "text or HTML (and its URL if you have it); copies of one report, such as a wire story "
        "run by several outlets, come back as one origin with the evidence for each join: "
        "shared-text, same-wire, canonical or same-site. Sites come back as numbers, not host "
        "names; the url you passed says which site a number is. Runs offline. exit is 0 when "
        "every document stands alone, 1 when documents share an origin, 2 when the input cannot be "
        "scanned. It counts origins; it does not judge whether a report is true, and "
        "paraphrased copies are not detected."),
    "inputSchema": {
        "type": "object",
        "required": ["documents"],
        "additionalProperties": False,
        "properties": {
            "documents": {
                "type": "array", "minItems": 1, "maxItems": MAX_DOCUMENTS,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "id": {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$",
                               "description": "Your own short label for the document."},
                        "url": {"type": "string", "description": "Where the document came from."},
                        "text": {"type": "string", "description": "The article text."},
                        "html": {"type": "string", "description": "The page's HTML."},
                    },
                },
            },
            "overlap": {"type": "number", "minimum": 0.2, "maximum": 1, "default": 0.5,
                        "description": "Share of the shorter document's text another must "
                                       "hold to count as a copy."},
        },
    },
}


def call(given):
    """The MCP result of one count_origins call."""
    problem = None
    if not isinstance(given, dict):
        problem = "arguments: an object is required"
    elif set(given) - set(("documents", "overlap")):
        problem = "arguments: only documents and overlap are accepted"
    else:
        overlap = given.get("overlap", 0.5)
        number = isinstance(overlap, (int, float)) and not isinstance(overlap, bool)
        if not number or not 0.2 <= overlap <= 1.0:
            problem = "argument overlap: a number from 0.2 to 1 is required"
    if problem:
        return {"content": [{"type": "text", "text": problem}], "isError": True}
    result = scan(given.get("documents"), float(overlap))
    return {"content": [{"type": "text", "text": json.dumps(result)}],
            "structuredContent": result, "isError": result["exit"] == 2}


def _valid_id(ident):
    """Whether IDENT is an id JSON-RPC allows and JSON can write: text, a finite number or null."""
    if isinstance(ident, (int, float)) and not isinstance(ident, bool):
        return float("-inf") < ident < float("inf")
    return ident is None or isinstance(ident, str)


def handle(message):
    """The response to one JSON-RPC message, or None if it needs none."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return _error(None, -32600, "not a JSON-RPC 2.0 message")
    if "id" not in message:
        return None  # a notification
    if not _valid_id(message["id"]):
        return _error(None, -32600, "id: text, a finite number or null is required")
    ident, method, params = message["id"], message.get("method"), message.get("params") or {}
    if not isinstance(params, dict):
        return _error(ident, -32602, "params: an object is required")
    if method == "initialize":
        asked = params.get("protocolVersion")
        return _result(ident, {
            "protocolVersion": asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "origin-count", "version": __version__}})
    if method == "ping":
        return _result(ident, {})
    if method == "tools/list":
        return _result(ident, {"tools": [TOOL]})
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            return _error(ident, -32602, "unknown tool")
        return _result(ident, call(params.get("arguments") or {}))
    return _error(ident, -32601, "method not found")


def _result(ident, result):
    return {"jsonrpc": "2.0", "id": ident, "result": result}


def _error(ident, code, message):
    return {"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": message}}


def answer(raw):
    """The response to one input line (bytes) as JSON text, or None if it needs none."""
    try:
        message = json.loads(raw.decode("utf-8"))
    except ValueError:
        response = _error(None, -32700, "not JSON")
    else:
        response = handle(message)
    return None if response is None else json.dumps(response)


def serve(stdin, stdout):
    """Answer messages from STDIN, a binary stream, on STDOUT until STDIN ends."""
    for raw in stdin:
        if not raw.strip():
            continue
        try:
            text = answer(raw)
        except RecursionError:  # reading the line, or quoting part of it in a response
            text = json.dumps(_error(None, -32700, "nested too deeply"))
        if text is not None:
            stdout.write(text + "\n")
            stdout.flush()
    return 0
