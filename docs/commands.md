# Commands

```text
origin-count [--json] [--overlap SHARE] FILE...
origin-count [--json] [--overlap SHARE] --bundle FILE
origin-count mcp
origin-count --version
```

| Argument | Meaning |
| --- | --- |
| `FILE...` | One document per file. `.html` and `.htm` are read as HTML, anything else as text. A text file that opens with a block of properties between `---` lines, as a note clipped from a web page does, is compared without that block, and takes its site from the block's `source` or `url` line. At most 200 files of 8 MiB each. |
| `--bundle FILE` | A JSON file, or `-` for standard input, holding `{"documents": [...]}`. At most 64 MiB. |
| `--json` | Print one `origin-scan/2` object. |
| `--overlap SHARE` | The share of the shorter document's text another must hold to count as a copy, 0.2 to 1.0. The default is 0.5. |
| `mcp` | Serve the MCP tool `count_origins` over standard input and output. |
| `--version` | Print the version. |
| `--help` | Print the usage. |

## The MCP tool

`origin-count mcp` serves one tool, `count_origins`, over standard input and output (JSON-RPC
2.0, one message per line). Its arguments are `documents`, the same list as in a bundle, and
optionally `overlap`. Its result is the same `origin-scan/2` object as `--json` prints, as
`structuredContent` and as text, and `isError` is true when `exit` is 2.
A line that is not JSON in UTF-8, or is nested too deeply to read, gets a parse error (`-32700`),
and the server goes on to the next line.

```json
{"mcpServers": {"origin-count": {"command": "origin-count", "args": ["mcp"]}}}
```

## Exit status

| Status | Meaning |
| --- | --- |
| 0 | Every document stands alone. |
| 1 | Two or more documents share an origin. |
| 2 | The input could not be scanned, or the arguments were wrong. |

With `--json` the object is printed in all three cases, and its `exit` field is the status.

## A bundle

Each document is an object with `text` or `html`, and optionally `url` and `id`. A page given
without a `url`, as every file on the command line is, takes its site from its own canonical
link when it has one. No other key
is accepted. With both `text` and `html`, the text is compared and the HTML is read for labels.

```json
{"documents": [
  {"id": "a", "url": "https://wire.example/story", "html": "<html>...</html>"},
  {"id": "b", "url": "https://herald.example/news/1", "text": "The article text."}
]}
```

An `id` is 1 to 64 letters, digits or `. _ : -`, starting with a letter or digit, and is the
only string of the caller's that comes back. The host of a `url` is compared and never
returned. A `text` or `html` value may hold 8,000,000
characters, enough for a saved page with its images embedded, and one scan 64,000,000 characters in all; the first 20,000 words of a document are compared and `truncated` says when there
were more.

## The result

| Field | Meaning |
| --- | --- |
| `format` | `origin-scan/2`. |
| `tool` | `name` and `version` of the program. |
| `exit` | 0, 1 or 2, as above. |
| `document_count` | Documents scanned. |
| `independent_origins` | Origins after joining. |
| `unverified_origins` | Origins that are one document too short to compare (under 50 runs of eight words). They are counted, and could be copies. |
| `origins[]` | `origin` (number), `documents` (positions), `wire` (the one wire its pages name, else null), `evidence`. |
| `origins[].evidence[]` | `type`, `documents` (the pair), and `overlap`, `wire` or `site` (a site number) by type. For `canonical` the first document's canonical link names the second one's site, or the site the second one's canonical link names too. |
| `documents[]` | `index`, `id`, `site` (a site number, or null), `words`, `comparable`, `truncated`, `wire`, `wire_evidence` (`dateline` or `structured-data`), `canonical_site` (the site number its canonical link names when that is not its own site, else null), `hidden_characters`, `hidden_elements`. |
| `errors[]` | `message`. Any error makes the exit 2 and leaves the lists empty. |

A site is a number, never a host name: a host name is chosen by whoever runs the site, so it
is text a page's author controls. Sites are numbered from 1 in the order they are met, document
by document, its own site first and then the one its canonical link names. Documents with the
same `site` come from one site, and the `url` passed with a document says which site that is. A
`canonical_site` that no document has as its `site` is a site outside the scan. In
`origin-scan/1`, printed by 0.1.x, these fields held host names.

Text output is one line per origin with four TAB-separated fields: the origin number, the
document positions, the wire code or `-`, and the kinds of evidence or `-`.
