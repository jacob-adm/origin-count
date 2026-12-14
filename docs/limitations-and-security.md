# Limitations and security

## Limitations

- **Rewritten copies are not detected.** Text is compared in runs of eight words. An article
  that paraphrases another, or translates it, shares no such run and stands as its own origin.
  The count is an upper bound on independence.
- **Shared quotations can join documents.** Two reports that both print the same long statement
  can pass the bar when one of them is short. `--overlap` raises the bar.
- **A label is a page's own claim.** A dateline or a structured-data credit is read as written.
  A page can name a wire service falsely; the effect is to join it with other pages naming the
  same wire, which lowers the count.
- **Four wire services are recognised.** AP, Reuters, AFP and UPI, by dateline and by exact
  name in structured data. Other agencies are found only by shared text.
- **Two stories from one wire are one origin.** `same-wire` joins any two pages naming the same
  wire, whatever they report. Scan the documents of one claim at a time.
- **Sites are compared by their last two labels,** or three under a short list of country
  second levels such as `co.uk`. There is no public-suffix list, so two unrelated sites under
  another shared suffix would be joined as `same-site`.
- **A saved page without an address is placed by its canonical link.** A republished copy
  whose canonical link names the original's site is then given that site's number.
- **Markdown is read as text.** Link and image targets are left out, and so is a block of
  properties at the very start. Other Markdown marks stay; they hold no words.
- **Short documents cannot be compared.** A document with fewer than 50 runs of eight words is
  counted as its own origin and reported in `unverified_origins`.
- **Text of a page is its paragraphs.** Navigation, forms, scripts and footers are left out. A
  page that keeps its article outside paragraph elements is read as loose text, furniture
  included.
- **It counts origins. It does not judge truth.**

## One measurement

On 2026-12-05 the text comparison was run once on 130 readable pages from 85 news sites, found
through a news search on that day's stories. That gave 8,102 pairs of pages from different
sites.

| Shared text | Pairs |
| --- | --- |
| Half or more (joined) | 14 |
| 20 to 50 percent | 3 |
| 5 to 20 percent | 37 |
| Under 5 percent | 8,048 |

The opening paragraphs of the 14 joined pairs were read by hand.

- 13 were the same report on two sites. The reports came from wire services and from
  broadcasters whose stories other sites carry.
- 1 was two different articles on one event that share long passages. It sat just above the
  bar, at 54 percent.
- In 7 of the 14 neither page carried a wire label, and in 5 only one did. Labels alone would
  have joined 2.
- 9 of the 14 had headlines alike enough (word overlap of 0.55 or more) to be matched by
  headline. Another 40 pairs had headlines that alike and shared under 5 percent of their text.
- One joined pair held zero-width characters inside words on one side.

What it missed, among the pairs read:

- Two pages on one story that both named the same wire service shared no text. They are joined
  by `same-wire`, not by text.
- Two pairs built on one press release shared 26 and 33 percent, under the bar. One was a
  rewrite and one a short excerpt.

The pairs under the bar were not read, apart from those two, so this run says how often a join
was a copy and does not say how many copies were missed. It is one day's sample.

## Security

origin-count is meant to be given text from the open web by an agent. That text may have been
written to mislead the agent or the tool.

**Nothing a document says is in the result.** Body text is reduced to hashes of eight-word
runs and compared; the hashes are not output. A wire label becomes one of four fixed codes. A
host name is chosen by whoever runs the site, so it is treated as the page's text, whether it
comes from the page's canonical link, from a clipped note's properties or from the `url` passed
with the page. It is kept only if it has the shape of a host name, compared, and reported as a
site number, never as the name. The strings in a result are fixed words, the four wire codes,
the version of the tool and the caller's `id`s, each limited to 64 plain characters. The
numbers in it, such as word counts, depend on the pages but hold no words. Error messages name
a document by position and never quote it, and a file name is never repeated. An instruction planted in an
article, or in the name of the site it is on, therefore has no path to the agent through this
tool. A test puts a word of its own in every part of a page the scan reads, and in the parts it
skips, and checks that none of them comes back from the command, `--json` or the MCP tool.

**Disguised copies are compared as plain text.** Before comparison, text is put in Unicode
compatibility form (NFKC) and case-folded, and format characters (zero-width spaces and
joiners, direction marks, soft hyphens) and control characters are removed. The number removed
is reported per document as `hidden_characters`. Look-alike letters from another alphabet are
not mapped; a copy disguised that way is not detected.

**Hidden elements are left out.** Text inside an element with the `hidden` attribute,
`aria-hidden="true"`, or an inline style of `display:none`, `visibility:hidden` or
`font-size:0` is not compared and cannot supply a wire label; the number of such elements is
reported as `hidden_elements`. Styles set by a stylesheet or a script are not seen. Text in
scripts and comments is never read as content.

**Addresses that programs read differently have no site.** A URL holding a backslash, a space,
a control character or a user part is given no site, as is any scheme other than http and
https, an IP address, or a single-label host.

**It stays on the machine.** The package uses no network, starts no program and evaluates no
code, and its only file access is reading the files named on the command line. A test checks
the imports of every module against a fixed list.

**Input is bounded.** At most 200 documents, 8,000,000 characters per field and 64,000,000 characters in all, 20,000 words
compared per document, 20 structured-data blocks per page read to a depth of 6. Broken HTML and
broken or deeply nested JSON are read as far as they go, without an error.

**What it cannot defend.** An agent that also reads the articles themselves is exposed to
whatever they say; this tool does not clean text for reading. A publisher who rewrites a copy
by hand defeats the comparison.
