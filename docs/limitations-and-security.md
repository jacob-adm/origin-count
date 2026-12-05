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
- **Short documents cannot be compared.** A document with fewer than 50 runs of eight words is
  counted as its own origin and reported in `unverified_origins`.
- **Text of a page is its paragraphs.** Navigation, forms, scripts and footers are left out. A
  page that keeps its article outside paragraph elements is read as loose text, furniture
  included.
- **It counts origins. It does not judge truth.**

## One measurement

On 2026-12-05 the text comparison was run once on 41 readable pages from 30 news sites, found
through a news search and grouped into 18 current stories. Of 787 pairs of pages from different
sites, 5 shared half or more of their text. Going by headlines and labels, 4 of the 5 were two
wire reports carried by several sites, 3 of them pairs in which at least one page had no wire
label, and the fifth was two sites' articles on one event without any label. Of the other 782
pairs, 779 shared under 5 percent and 3 shared 6, 13 and 36 percent. The pages were not read by
hand, so no pair is confirmed as a copy or as independent.
This is one small sample, not an error rate.

## Security

origin-count is meant to be given text from the open web by an agent. That text may have been
written to mislead the agent or the tool.

**Nothing a document says is in the result.** Body text is reduced to hashes of eight-word
runs and compared; the hashes are not output. A wire label becomes one of four fixed codes. A
site is kept only if it has the shape of a host name (letters, digits, hyphens and dots). Error
messages name a document by position and never quote it, and a file name is never repeated.
The only caller string that comes back is an `id`, limited to 64 plain characters. An
instruction planted in an article therefore has no path to the agent through this tool.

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

**Input is bounded.** At most 200 documents, 2,000,000 characters per field, 20,000 words
compared per document, 20 structured-data blocks per page read to a depth of 6. Broken HTML and
broken or deeply nested JSON are read as far as they go, without an error.

**What it cannot defend.** An agent that also reads the articles themselves is exposed to
whatever they say; this tool does not clean text for reading. A publisher who rewrites a copy
by hand defeats the comparison.
