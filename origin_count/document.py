# SPDX-License-Identifier: Apache-2.0
"""Read one untrusted document into the few facts a scan uses.

A document is text or HTML that somebody else wrote, and it may have been written to mislead
whoever reads it. Nothing of its wording is kept: the body becomes a set of hashes of eight-word
runs, a wire label becomes one of four fixed codes, and a host name is kept, to be compared and
never output, only if it has the shape of a host name. Characters that do not show on screen
are removed before anything is compared, and counted, so text hidden between letters cannot
make a copy look different.
"""
import hashlib
import json
import re
import unicodedata
import urllib.parse
from html.parser import HTMLParser

MAX_CHARS = 8000000        # per text or html field; a saved page with its images inside runs to millions
MAX_TOTAL = 64000000       # characters in one scan
MAX_WORDS = 20000          # words of body compared per document
MIN_RUNS = 50              # fewer eight-word runs than this is too short to compare
RUN = 8
LEAD = 1500                # a dateline is looked for in this many leading characters
MAX_LD_BLOCKS = 20

WIRES = {
    "AP": ("ap", "the associated press", "associated press"),
    "Reuters": ("reuters", "thomson reuters"),
    "AFP": ("afp", "agence france-presse", "agence france presse"),
    "UPI": ("upi", "united press international"),
}
_DATELINE = re.compile(r"\((AP|Reuters|AFP|UPI)\)\s*[—–-]")
_HOST = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+\Z")
_UNCLEAR = re.compile(r"[\s\\@\x00-\x1f\x7f]")
_WORD = re.compile(r"[^\W_]+")
# A note clipped from a web page: a block of properties between --- lines, then Markdown.
_PROPERTIES = re.compile(r"\A---[ \t]*\r?\n(.{0,8000}?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)
_SOURCE = re.compile(r"^(?:source|url):[ \t]*[\"']?(https?://[^\s\"']{1,2000})", re.M)
# The target of a Markdown link or image. It starts at "](" and cannot run past a bracket, so
# no input makes the search slow.
_TARGET = re.compile(r"\]\([^()\[\]\s]{0,2000}\)")
_HIDDEN_STYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?![.\d])")
_SECOND_LEVEL = ("co", "com", "org", "net", "gov", "ac", "edu")
_CREDIT_KEYS = ("author", "creditText", "sourceOrganization", "publisher", "copyrightHolder")

_SKIPPED = frozenset(("script", "style", "nav", "footer", "header", "aside", "noscript",
                      "template", "svg", "form", "iframe", "select", "button"))
_VOID = frozenset(("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
                   "param", "source", "track", "wbr"))


def site(url):
    """The site of a URL or host (its last two labels, three under a country's second level),
    or None unless it is a plain http or https host name."""
    if not isinstance(url, str) or len(url) > 4096:
        return None
    # Programs disagree on where the host is in an address with a backslash, a space or a
    # user part, so such an address has no site here.
    if _UNCLEAR.search(url):
        return None
    try:
        parts = urllib.parse.urlsplit(url if "//" in url else "//" + url)
        host = (parts.hostname or "").lower().rstrip(".")
    except ValueError:
        return None
    if parts.scheme not in ("", "http", "https") or not _HOST.match(host) or len(host) > 253:
        return None
    labels = host.split(".")
    wide = len(labels) > 2 and len(labels[-1]) == 2 and labels[-2] in _SECOND_LEVEL
    return ".".join(labels[-3:] if wide else labels[-2:])


def visible(text):
    """TEXT in compatibility form without characters that do not show, and how many of those
    there were: format characters such as zero-width spaces and direction marks, and control
    characters other than line breaks and tabs."""
    kept, hidden = [], 0
    for ch in unicodedata.normalize("NFKC", text):
        kind = unicodedata.category(ch)
        if kind == "Cf" or (kind in ("Cc", "Co", "Cn") and ch not in "\n\r\t"):
            hidden += 1
        else:
            kept.append(ch)
    return "".join(kept), hidden


class _Page(HTMLParser):
    """Collects the paragraphs, the canonical link and the structured-data blocks of a page.

    Text inside page furniture (scripts, navigation, forms) and inside elements a browser
    would not show is left out; the latter are counted.
    """

    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.paragraphs, self.loose, self.ld, self.canonical = [], [], [], None
        self.hidden_elements = 0
        self._skip = 0          # depth inside a skipped element, counted in its own tag only,
        self._skip_tag = None   # so an unclosed <li> inside it cannot keep the skip open
        self._in_p = False
        self._ld = None
        self._buffer = []

    def handle_starttag(self, tag, attrs):
        attrs = dict((k, v or "") for k, v in attrs)
        if tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
            if self.canonical is None:
                self.canonical = attrs.get("href", "")
        if tag == "script" and attrs.get("type", "").strip().lower() == "application/ld+json":
            if self._skip == 0 and len(self.ld) < MAX_LD_BLOCKS:
                self._ld = []
        if tag in _VOID:
            return
        concealed = ("hidden" in attrs or attrs.get("aria-hidden", "").lower() == "true"
                     or _HIDDEN_STYLE.search(attrs.get("style", "").lower()) is not None)
        if self._skip:
            if tag == self._skip_tag:
                self._skip += 1
        elif tag in _SKIPPED or concealed:
            self._skip, self._skip_tag = 1, tag
            if concealed:
                self.hidden_elements += 1
        elif tag == "p":
            self._flush()
            self._in_p = True

    def handle_endtag(self, tag):
        if tag in _VOID:
            return
        if tag == "script" and self._ld is not None:
            self.ld.append("".join(self._ld))
            self._ld = None
        if self._skip:
            if tag == self._skip_tag:
                self._skip -= 1
        elif tag == "p" and self._in_p:
            self._flush()
            self._in_p = False

    def handle_data(self, data):
        if self._ld is not None:
            self._ld.append(data)
        elif not self._skip:
            (self._buffer if self._in_p else self.loose).append(data)

    def _flush(self):
        text = " ".join("".join(self._buffer).split())
        if text:
            self.paragraphs.append(text)
        self._buffer = []

    def close(self):
        HTMLParser.close(self)
        self._flush()


def _wire_named(value, depth=0):
    """The code of the first wire service that VALUE (a JSON-LD value) names exactly."""
    if depth > 6:
        return None
    if isinstance(value, str):
        name = " ".join(visible(value)[0].casefold().split())
        for code, names in WIRES.items():
            if name in names:
                return code
    elif isinstance(value, list):
        for item in value[:50]:
            found = _wire_named(item, depth + 1)
            if found:
                return found
    elif isinstance(value, dict):
        return _wire_named(value.get("name"), depth + 1)
    return None


def _credited(block, depth=0):
    """The wire a structured-data block credits, looking only at the keys that name a source."""
    if depth > 6:
        return None
    if isinstance(block, list):
        for item in block[:50]:
            found = _credited(item, depth + 1)
            if found:
                return found
    elif isinstance(block, dict):
        for key in _CREDIT_KEYS:
            found = _wire_named(block.get(key))
            if found:
                return found
        return _credited(block.get("@graph"), depth + 1)
    return None


def read(text=None, html=None, url=None):
    """The facts of one document: site, body runs, wire label, canonical site, hidden counts."""
    canonical = credit = None
    hidden_elements = 0
    if html is not None:
        page = _Page()
        try:
            page.feed(html)
            page.close()
        except Exception:      # a page the parser cannot finish is read as far as it got
            page._flush()
        body = "\n".join(page.paragraphs) or " ".join(" ".join(page.loose).split())
        canonical, hidden_elements = site(page.canonical), page.hidden_elements
        for block in page.ld:
            try:
                credit = credit or _credited(json.loads(block))
            except (ValueError, RecursionError):
                continue
        if text is not None:
            body = text
    else:
        body = text
        properties = _PROPERTIES.match(body)
        if properties:
            # The properties are the clipping tool's words, not the article's.
            source = _SOURCE.search(properties.group(1))
            url = url or (source.group(1) if source else None)
            body = body[properties.end():]
        body = _TARGET.sub("] ", body)
    body, hidden = visible(body)
    dateline = _DATELINE.search(body[:LEAD])
    words = _WORD.findall(body.casefold())
    truncated = len(words) > MAX_WORDS
    words = words[:MAX_WORDS]
    runs = set()
    for start in range(len(words) - RUN + 1):
        run = " ".join(words[start:start + RUN]).encode("utf-8")
        runs.add(hashlib.blake2b(run, digest_size=8).digest())
    own = site(url)
    if own is None and canonical:
        # A saved page with no address still says where it lives.
        own, canonical = canonical, None
    return {
        "site": own,
        "runs": runs,
        "words": len(words),
        "truncated": truncated,
        "comparable": len(runs) >= MIN_RUNS,
        "wire": dateline.group(1) if dateline else credit,
        "wire_evidence": "dateline" if dateline else ("structured-data" if credit else None),
        "canonical": canonical if canonical and canonical != own else None,
        "hidden_characters": hidden,
        "hidden_elements": hidden_elements,
    }
