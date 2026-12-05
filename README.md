# origin-count

origin-count counts the independent origins among the articles an agent holds. Copies of one
report, such as a wire story run by several outlets, count as one origin, and every join is
listed with the evidence for it. It runs offline on the text or HTML it is given.

An agent that finds five articles saying the same thing may be looking at one report printed
five times. origin-count tells it which.

## Install

Python 3.9 or later, no other packages.

```sh
pipx install git+https://github.com/jacob-adm/origin-count
```

From a checkout, `python3 -m origin_count` runs it without installing.

## Use

Give it one file per document. Each line is an origin: its number, the documents in it by
position, the wire service its pages name, and the kinds of evidence that joined them.

```console
$ origin-count tests/data/wire.html \
    tests/data/copy-labelled.html \
    tests/data/copy-unlabelled.html \
    tests/data/independent.html \
    tests/data/unrelated.html
1	0,1,2	AP	shared-text,same-wire
2	3	-	-
3	4	-	-
```

Five documents, three origins. The first three are one wire report; the fourth is another
outlet's own report of the same event and stands alone. The exit status is 1 because documents
share an origin, 0 when every document stands alone, and 2 on an error.

`--json` prints one `origin-scan/1` object with each join's evidence:

```console
$ origin-count --json tests/data/wire.html tests/data/copy-unlabelled.html
{
  "format": "origin-scan/1",
  "tool": {
    "name": "origin-count",
    "version": "0.1.0"
  },
  "exit": 1,
  "document_count": 2,
  "independent_origins": 1,
  "unverified_origins": 0,
  "origins": [
    {
      "origin": 1,
      "documents": [
        0,
        1
      ],
      "wire": "AP",
      "evidence": [
        {
          "type": "shared-text",
          "documents": [
            0,
            1
          ],
          "overlap": 0.9
        }
      ]
    }
  ],
  "documents": [
    {
      "index": 0,
      "id": null,
      "site": null,
      "words": 170,
      "comparable": true,
      "truncated": false,
      "wire": "AP",
      "wire_evidence": "dateline",
      "canonical_site": null,
      "hidden_characters": 0,
      "hidden_elements": 0
    },
    {
      "index": 1,
      "id": null,
      "site": null,
      "words": 156,
      "comparable": true,
      "truncated": false,
      "wire": null,
      "wire_evidence": null,
      "canonical_site": null,
      "hidden_characters": 0,
      "hidden_elements": 0
    }
  ],
  "errors": []
}
```

An agent passes documents it already holds as a bundle, `origin-count --bundle FILE`, or calls
the MCP tool `count_origins` served by `origin-count mcp`. See [Commands](docs/commands.md) and
[For agents](docs/AGENTS.md).

## What counts as one origin

| Evidence | Meaning |
| --- | --- |
| `shared-text` | Half or more of the shorter document's text, in runs of eight words, is in the other. |
| `same-wire` | Both pages name the same wire service in a dateline or in their structured data. |
| `canonical` | One page names the other's site as its canonical address. |
| `same-site` | Both documents come from one site. |

Nothing else joins documents. A rewritten copy that shares no long run of words is not
detected, and the count says nothing about whether a report is true. See
[Limitations and security](docs/limitations-and-security.md).

## Security

The documents are text that somebody else wrote, possibly to mislead the agent reading them.

- No wording from a document reaches the output. The result holds numbers, fixed words, wire
  codes, site names of host-name shape and the caller's own ids.
- Zero-width characters, direction marks and look-alike letter forms are normalized before
  anything is compared, and counted per document.
- Text in elements a browser would not show is left out, and counted per document.
- It uses no network, writes no file and runs no program. Every input has a size limit.

## Documentation

- [Commands](docs/commands.md)
- [For agents](docs/AGENTS.md)
- [Limitations and security](docs/limitations-and-security.md)
- [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md)

## Licence

Apache-2.0. See [LICENSE](LICENSE).
