# SPDX-License-Identifier: Apache-2.0
"""Group documents into origins and write an origin-scan/2 result.

Two documents have one origin when there is evidence for it: they share most of their body
text, they carry the same wire label, one names the other's site as its canonical address, or
they come from the same site. Every join is listed with its evidence. Nothing is inferred
beyond that, and nothing here reads a network or a file.

The result holds no wording from any document. Its strings are fixed words, wire codes from a
fixed list, and the caller's own ids, which must be plain tokens. A host name is chosen by
whoever runs the site, so no host is output: each site is a number, 1 for the first one met.
"""
import re

from . import __version__
from .document import MAX_CHARS, MAX_TOTAL, read

FORMAT = "origin-scan/2"
MAX_DOCUMENTS = 200
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}\Z")
_KEYS = frozenset(("id", "url", "text", "html"))


class InputError(Exception):
    """Documents that cannot be scanned. The message never quotes a document."""


def check(documents):
    """The documents as (id, url, text, html) tuples, or an InputError naming the position."""
    if not isinstance(documents, list) or not documents:
        raise InputError("documents: a non-empty list is required")
    if len(documents) > MAX_DOCUMENTS:
        raise InputError("documents: at most %d are scanned at once" % MAX_DOCUMENTS)
    checked, seen, total = [], set(), 0
    for position, item in enumerate(documents):
        where = "document %d" % position
        if not isinstance(item, dict):
            raise InputError("%s: an object is required" % where)
        if set(item) - _KEYS:
            raise InputError("%s: only id, url, text and html are accepted" % where)
        for key in ("url", "text", "html"):
            value = item.get(key)
            if value is not None and not isinstance(value, str):
                raise InputError("%s: %s must be a string" % (where, key))
            if value is not None and len(value) > MAX_CHARS:
                raise InputError("%s: %s is longer than %d characters" % (where, key, MAX_CHARS))
            total += len(value or "")
        if total > MAX_TOTAL:
            raise InputError("documents: more than %d characters in all" % MAX_TOTAL)
        if item.get("text") is None and item.get("html") is None:
            raise InputError("%s: text or html is required" % where)
        ident = item.get("id")
        if ident is not None:
            if not isinstance(ident, str) or not _ID.match(ident):
                raise InputError("%s: id must be 1 to 64 letters, digits or . _ : -" % where)
            if ident in seen:
                raise InputError("%s: id is used twice" % where)
            seen.add(ident)
        checked.append((ident, item.get("url"), item.get("text"), item.get("html")))
    return checked


def _overlap(a, b):
    """The share of the shorter document's eight-word runs that the other one has too."""
    return len(a & b) / float(min(len(a), len(b)))


def scan(documents, overlap=0.5):
    """One origin-scan/2 object for DOCUMENTS (a list of objects with text or html).

    exit is 1 when any two documents share an origin, 0 when every document stands alone, and
    2 when the documents cannot be scanned.
    """
    try:
        checked = check(documents)
    except InputError as exc:
        return _result([], [], [{"message": str(exc)}])
    facts = [read(text, html, url) for _, url, text, html in checked]
    count = len(facts)
    sites = {None: None}    # host name -> its number in this scan; no site stays None
    for fact in facts:
        for host in (fact["site"], fact["canonical"]):
            sites.setdefault(host, len(sites))
    parent = list(range(count))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    evidence = []

    def join(i, j, record):
        parent[find(j)] = find(i)
        evidence.append((min(i, j), record))

    for i in range(count):
        for j in range(i + 1, count):
            a, b = facts[i], facts[j]
            if a["comparable"] and b["comparable"]:
                shared = _overlap(a["runs"], b["runs"])
                if shared >= overlap:
                    join(i, j, {"type": "shared-text", "documents": [i, j],
                                "overlap": round(shared, 2)})
            if a["site"] and a["site"] == b["site"]:
                join(i, j, {"type": "same-site", "documents": [i, j], "site": sites[a["site"]]})
            if a["wire"] and a["wire"] == b["wire"]:
                join(i, j, {"type": "same-wire", "documents": [i, j], "wire": a["wire"]})
            for x, y in ((i, j), (j, i)):
                target = facts[x]["canonical"]
                if target and target in (facts[y]["site"], facts[y]["canonical"]):
                    join(i, j, {"type": "canonical", "documents": [x, y], "site": sites[target]})
                    break

    groups = {}
    for i in range(count):
        groups.setdefault(find(i), []).append(i)
    origins = []
    for number, members in enumerate(sorted(groups.values()), 1):
        wires = sorted(set(facts[i]["wire"] for i in members if facts[i]["wire"]))
        origins.append({
            "origin": number,
            "documents": members,
            "wire": wires[0] if len(wires) == 1 else None,
            "evidence": [record for first, record in evidence if find(first) == find(members[0])],
        })
    listed = []
    for i, (ident, _, _, _) in enumerate(checked):
        fact = facts[i]
        listed.append({
            "index": i,
            "id": ident,
            "site": sites[fact["site"]],
            "words": fact["words"],
            "comparable": fact["comparable"],
            "truncated": fact["truncated"],
            "wire": fact["wire"],
            "wire_evidence": fact["wire_evidence"],
            "canonical_site": sites[fact["canonical"]],
            "hidden_characters": fact["hidden_characters"],
            "hidden_elements": fact["hidden_elements"],
        })
    return _result(listed, origins, [])


def _result(documents, origins, errors):
    unverified = sum(1 for origin in origins if len(origin["documents"]) == 1
                     and not documents[origin["documents"][0]]["comparable"])
    return {
        "format": FORMAT,
        "tool": {"name": "origin-count", "version": __version__},
        "exit": 2 if errors else (1 if len(origins) < len(documents) else 0),
        "document_count": len(documents),
        "independent_origins": len(origins),
        "unverified_origins": unverified,
        "origins": origins,
        "documents": documents,
        "errors": errors,
    }
