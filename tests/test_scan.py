# SPDX-License-Identifier: Apache-2.0
"""What counts as one origin, what does not, and what cannot be scanned."""

import unittest

from fixtures import FILES, data, html
from origin_count.document import MAX_CHARS, MAX_TOTAL, read, site
from origin_count.scan import MAX_DOCUMENTS, scan


def kinds(origin):
    return sorted(set(record["type"] for record in origin["evidence"]))


class OriginsTest(unittest.TestCase):

    def test_a_wire_story_and_its_copies_are_one_origin(self):
        result = scan([html(name) for name in FILES])
        self.assertEqual([o["documents"] for o in result["origins"]], [[0, 1, 2, 5], [3], [4]])
        self.assertEqual((result["document_count"], result["independent_origins"],
                          result["exit"], result["errors"]), (6, 3, 1, []))
        self.assertEqual(result["origins"][0]["wire"], "AP")
        self.assertEqual(kinds(result["origins"][0]), ["same-wire", "shared-text"])
        self.assertEqual(result["format"], "origin-scan/2")

    def test_a_copy_without_any_label_is_joined_by_its_text(self):
        result = scan([html("wire.html"), html("copy-unlabelled.html")])
        (origin,) = result["origins"]
        self.assertEqual(origin["evidence"], [
            {"type": "shared-text", "documents": [0, 1], "overlap": origin["evidence"][0]["overlap"]}])
        self.assertGreaterEqual(origin["evidence"][0]["overlap"], 0.8)
        self.assertIsNone(result["documents"][1]["wire"])

    def test_another_report_of_the_same_event_stays_its_own_origin(self):
        result = scan([html("wire.html"), html("independent.html")])
        self.assertEqual((result["independent_origins"], result["exit"]), (2, 0))
        self.assertEqual([o["evidence"] for o in result["origins"]], [[], []])

    def test_text_and_html_of_one_article_compare_as_the_same(self):
        result = scan([{"text": data("independent.txt")}, html("independent.html")])
        self.assertEqual(result["origins"][0]["evidence"],
                         [{"type": "shared-text", "documents": [0, 1], "overlap": 1.0}])

    def test_two_stories_from_one_wire_are_one_origin(self):
        result = scan([html("wire.html"), html("structured.html")])
        self.assertEqual(result["origins"][0]["evidence"],
                         [{"type": "same-wire", "documents": [0, 1], "wire": "AP"}])
        self.assertEqual([d["wire_evidence"] for d in result["documents"]],
                         ["dateline", "structured-data"])

    def test_two_pages_of_one_site_are_one_origin(self):
        result = scan([html("independent.html", url="https://www.gazette.example/a"),
                       html("unrelated.html", url="https://sport.gazette.example/b")])
        self.assertEqual(result["origins"][0]["evidence"],
                         [{"type": "same-site", "documents": [0, 1], "site": 1}])
        self.assertEqual([d["site"] for d in result["documents"]], [1, 1])

    def test_a_canonical_link_to_another_document_s_site_joins_them(self):
        result = scan([{"text": "Too short to compare.", "url": "https://wire.example/x"},
                       html("copy-labelled.html", url="https://herald.example/y")])
        self.assertEqual(result["origins"][0]["evidence"],
                         [{"type": "canonical", "documents": [1, 0], "site": 1}])
        self.assertEqual([(d["site"], d["canonical_site"]) for d in result["documents"]],
                         [(1, None), (2, 1)])

    def test_without_a_url_the_canonical_address_is_the_page_s_site(self):
        result = scan([html("copy-labelled.html"),
                       {"html": data("unrelated.html").replace(
                           "</head>", '<link rel="canonical" href="https://wire.example/b"></head>')}])
        self.assertEqual([(d["site"], d["canonical_site"]) for d in result["documents"]],
                         [(1, None), (1, None)])
        self.assertEqual(result["origins"][0]["evidence"],
                         [{"type": "same-site", "documents": [0, 1], "site": 1}])

    def test_sites_are_numbered_and_a_site_outside_the_scan_has_a_number_of_its_own(self):
        result = scan([html("copy-labelled.html", url="https://herald.example/y"),
                       html("independent.html", url="https://www.gazette.example/a"),
                       html("unrelated.html", url="https://news.herald.example/b")])
        self.assertEqual([(d["site"], d["canonical_site"]) for d in result["documents"]],
                         [(1, 2), (3, None), (1, None)])
        self.assertEqual(result["origins"][0]["evidence"],
                         [{"type": "same-site", "documents": [0, 2], "site": 1}])

    def test_a_canonical_link_to_the_page_s_own_site_is_no_evidence(self):
        result = scan([html("copy-labelled.html", url="https://wire.example/y")])
        self.assertIsNone(result["documents"][0]["canonical_site"])

    def test_a_higher_overlap_bar_keeps_a_partial_copy_apart(self):
        partial = {"text": "\n".join(data("independent.txt").split("\n\n")[:3])
                   + "\n" + "\n".join(data("wire.html").split("<p>")[2:5])}
        whole = {"text": data("independent.txt")}
        self.assertEqual(scan([whole, partial], 0.5)["independent_origins"], 1)
        self.assertEqual(scan([whole, partial], 1.0)["independent_origins"], 2)

    def test_a_document_too_short_to_compare_is_counted_and_flagged(self):
        result = scan([{"text": "Bridge to close for repairs."}, html("wire.html")])
        self.assertEqual((result["independent_origins"], result["unverified_origins"],
                          result["exit"]), (2, 1, 0))
        self.assertIs(result["documents"][0]["comparable"], False)

    def test_one_document_in_full(self):
        (document,) = scan([html("copy-labelled.html", id="herald-1",
                                 url="https://www.herald.example/news/1")])["documents"]
        self.assertEqual(document, {
            "index": 0, "id": "herald-1", "site": 1, "words": document["words"],
            "comparable": True, "truncated": False, "wire": "AP", "wire_evidence": "dateline",
            "canonical_site": 2, "hidden_characters": 0, "hidden_elements": 0})
        self.assertGreater(document["words"], 100)


class ReadingTest(unittest.TestCase):

    def test_a_saved_page_with_its_images_inside_is_read(self):
        # Reference managers save a page as one file with every image embedded as text.
        image = '<img src="data:image/png;base64,%s">' % ("A" * 3000000)
        page = data("copy-unlabelled.html").replace("<article>", "<article>" + image)
        self.assertGreater(len(page), 3000000)
        result = scan([html("wire.html"), {"html": page}])
        self.assertEqual((result["errors"], result["independent_origins"]), ([], 1))

    def test_page_furniture_is_not_part_of_the_body(self):
        # Every test page has the same navigation and footer; they must not look like shared text.
        result = scan([html("independent.html"), html("unrelated.html")])
        self.assertEqual(result["independent_origins"], 2)

    def test_unclosed_tags_in_the_navigation_do_not_swallow_the_article(self):
        self.assertGreater(read(html=data("wire.html"))["words"], 100)

    CLIPPING = ('---\ntitle: "A made-up title"\nsource: "https://www.gazette.example/news/1"\n'
                'author:\n  - "[[A Writer]]"\ncreated: 2026-01-01\ntags:\n  - "clippings"\n---\n')

    def test_a_clipped_note_is_compared_without_its_properties_and_link_targets(self):
        body = data("independent.txt")
        marked = body.replace("the council", "[the council](https://gazette.example/council)", 1)
        clipped = read(text=self.CLIPPING + "![](https://gazette.example/a.jpg)\n" + marked)
        plain = read(text=body)
        self.assertEqual(clipped["runs"], plain["runs"])
        self.assertEqual((clipped["site"], clipped["words"]), ("gazette.example", plain["words"]))

    def test_a_url_given_by_the_caller_comes_before_a_clipping_s_source(self):
        self.assertEqual(read(text=self.CLIPPING + "x", url="https://herald.example/1")["site"],
                         "herald.example")

    def test_properties_are_only_read_at_the_very_start(self):
        late = read(text="A first line.\n" + self.CLIPPING + data("independent.txt"))
        self.assertIsNone(late["site"])
        self.assertGreater(late["words"], read(text=data("independent.txt"))["words"])

    def test_a_dateline_counts_only_at_the_start(self):
        late = "word " * 400 + "LARKIN (AP) — said the report."
        self.assertIsNone(read(text=late)["wire"])
        self.assertEqual(read(text="LARKIN (AP) — The council voted.")["wire"], "AP")

    def test_a_wire_named_in_passing_is_no_label(self):
        self.assertIsNone(read(text="The mayor told Reuters and the Associated Press "
                                    "that the bridge would close.")["wire"])

    def test_sites(self):
        for url, expected in (("https://www.herald.example/a?b#c", "herald.example"),
                              ("http://news.bbc.co.uk/1", "bbc.co.uk"),
                              ("herald.example", "herald.example"),
                              ("https://HERALD.example./x", "herald.example"),
                              ("ftp://herald.example/x", None), ("javascript:alert(1)", None),
                              ("https://exa mple.com/", None), ("https://[::1]/", None),
                              ("https://localhost/", None), ("", None), (None, None)):
            with self.subTest(url=url):
                self.assertEqual(site(url), expected)


class InputTest(unittest.TestCase):

    def refused(self, documents, message):
        result = scan(documents)
        self.assertEqual((result["exit"], result["origins"], result["documents"]), (2, [], []))
        self.assertEqual(result["errors"], [{"message": message}])

    def test_inputs_that_cannot_be_scanned(self):
        ok = {"text": "x"}
        for documents, message in (
                ([], "documents: a non-empty list is required"),
                ("text", "documents: a non-empty list is required"),
                ([ok] * (MAX_DOCUMENTS + 1), "documents: at most 200 are scanned at once"),
                ([ok, "text"], "document 1: an object is required"),
                ([{"text": "x", "title": "y"}], "document 0: only id, url, text and html are accepted"),
                ([{"url": "https://a.example"}], "document 0: text or html is required"),
                ([{"text": 5}], "document 0: text must be a string"),
                ([{"text": "x" * (MAX_CHARS + 1)}],
                 "document 0: text is longer than 8000000 characters"),
                ([{"text": "x" * MAX_CHARS}] * (MAX_TOTAL // MAX_CHARS) + [{"text": "x"}],
                 "documents: more than 64000000 characters in all"),
                ([{"text": "x", "id": "a b"}], "document 0: id must be 1 to 64 letters, digits or . _ : -"),
                ([{"text": "x", "id": "a"}, {"text": "y", "id": "a"}], "document 1: id is used twice")):
            with self.subTest(message=message):
                self.refused(documents, message)


if __name__ == "__main__":
    unittest.main()
