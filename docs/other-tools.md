# Other tools

## corroborate-mcp

[corroborate-mcp](https://github.com/chefcohen/corroborate-mcp) is an MCP server that takes a
claim, searches for coverage of it and reports how many independent origins it found. Both
tools answer the same question, how independently something is reported, from different ends.
The column for corroborate-mcp is taken from the README of version 0.1.3; it was not run here.

| | corroborate-mcp 0.1.3 | origin-count |
| --- | --- | --- |
| Input | A claim, as a sentence | The documents the caller already holds, as text or HTML |
| Finds coverage | Yes: Google News RSS, GDELT and Hacker News | No |
| Network | Required | None |
| Compares | Headlines (near-identical across domains) | Body text in eight-word runs, wire labels, canonical links, sites |
| Result | A verdict, a confidence score, and the sources found | Counts, and the evidence for each join |
| Source titles in the result | Not checked here | None; no wording from a document |
| Tools | `corroborate_claim`, `find_sources` | `count_origins` |
| Runs on | Node 18 or later, three packages | Python 3.9 or later, standard library only |
| Licence | MIT | Apache-2.0 |

Where each fits:

- An agent that has a claim and no articles yet needs something that searches. corroborate-mcp
  does that; origin-count does not.
- An agent that has already fetched its articles can pass them to origin-count and learn which
  are copies, with no further requests and without the articles' wording coming back.
- The two can be used together: one finds coverage, the other compares the full text of what
  was found.
