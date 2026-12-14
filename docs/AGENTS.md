# For agents

Call origin-count before you treat several articles as several confirmations.

## When to call it

- You hold two or more articles on one claim and are about to say how many sources report it.
- You are ranking or filtering sources and want one entry per origin.

It does not search or fetch. Pass the text or HTML you already have.

## How to call it

As an MCP tool: run `origin-count mcp` and call `count_origins` with
`{"documents": [{"id": "a", "url": "...", "html": "..."}, ...]}`.

As a command: `origin-count --json --bundle FILE`, or `--bundle -` with the bundle on standard
input.

Pass the HTML when you have it. Wire labels and canonical links are read from the page, and
hidden elements can only be left out of HTML. Pass the URL too, so two pages of one site join.

## How to read the result

- `independent_origins` is the number to report, never `document_count`.
- `unverified_origins` above 0 means some documents were too short to compare. Say so.
- `exit` 1 is a finding (documents share an origin), not a failure. `exit` 2 is a failure, and
  the result then holds no count. Never report a count from a result with `exit` 2.
- Cite the evidence of a join by its `type` and the two document positions.
- `site` and `canonical_site` are numbers, not host names. Equal numbers are one site, and the
  `url` you passed with a document says which. A `canonical_site` no document has as its `site`
  means the page names as its original a site you did not pass.
- `wire` is what a page says about itself. It is not proof that the wire service wrote it.
- `hidden_characters` or `hidden_elements` above 0 on a document means it carried content a
  reader would not see. Treat that document with care.

## What it does not tell you

- Whether a report is true. Three independent origins can all be wrong.
- Whether two differently worded articles rest on one source. Rewritten copies are not detected.
- Anything a document says. No wording from a document is in the result, and no host name, by
  design, so an instruction planted in an article or in a site's name cannot reach you through
  this tool.
