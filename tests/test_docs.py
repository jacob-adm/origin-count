# SPDX-License-Identifier: Apache-2.0
"""The documentation says what the command does: examples, arguments, limits and links."""

import html
import io
import os
import re
import unittest

from fixtures import ROOT
from origin_count import cli, document, scan as scanning
from origin_count.mcp import TOOL

PAGES = ("README.md", "CONTRIBUTING.md", "SECURITY.md", "docs/commands.md", "docs/AGENTS.md",
         "docs/limitations-and-security.md", "docs/other-tools.md")
BLOB = "https://github.com/jacob-adm/origin-count/blob/main/"
RAW = "https://raw.githubusercontent.com/jacob-adm/origin-count/main/"
FILES = ["tests/data/" + name for name in ("wire.html", "copy-labelled.html",
                                           "copy-unlabelled.html", "independent.html",
                                           "unrelated.html")]


def page(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as handle:
        return handle.read()


class DocsTest(unittest.TestCase):

    def scan_text(self, *argv):
        here = os.getcwd()
        os.chdir(ROOT)
        try:
            out = io.StringIO()
            cli.main(list(argv), out, io.StringIO())
            return out.getvalue()
        finally:
            os.chdir(here)

    def test_the_readme_example_is_what_the_command_prints(self):
        (printed,) = re.findall(r"As text:\n\n```text\n(.*?)```", page("README.md"), re.S)
        self.assertEqual(printed, self.scan_text(*FILES))

    def shown(self, name):
        text = html.unescape(re.sub(r"<[^>]+>", "\n", page("docs/screenshots/" + name)))
        return [" ".join(line.split()) for line in text.replace("\u00a0", " ").splitlines()
                if line.strip()]

    def test_the_screenshots_show_what_the_command_prints(self):
        shown = self.shown("origin-count.svg")
        for line in self.scan_text(*FILES).splitlines():
            self.assertIn(" ".join(line.split()), shown)
        self.assertIn("# exit status 1", shown)
        shown = self.shown("origin-count-json.svg")
        for line in self.scan_text("--json", FILES[0], FILES[2]).splitlines()[:27]:
            self.assertIn(" ".join(line.split()), shown)

    def test_the_usage_in_the_readme_is_the_usage(self):
        readme = " ".join(page("README.md").split())
        for line in cli.USAGE.splitlines()[:3]:
            self.assertIn(line.strip(), readme)

    def test_usage_and_every_option_are_in_the_commands_page(self):
        commands = page("docs/commands.md")
        for line in cli.USAGE.splitlines():
            self.assertIn(line.strip(), commands)
        for option in re.findall(r"--[a-z-]+", cli.parser().format_help()):
            self.assertIn("`%s" % option, commands)

    def test_the_limits_in_the_docs_are_the_limits_in_the_code(self):
        text = page("docs/commands.md") + page("docs/limitations-and-security.md")
        for phrase in ("most %d " % scanning.MAX_DOCUMENTS,
                       "{:,} characters".format(document.MAX_CHARS),
                       "{:,} characters in all".format(document.MAX_TOTAL),
                       "{:,} words".format(document.MAX_WORDS),
                       "%d runs of eight words" % document.MIN_RUNS,
                       "%d structured-data blocks" % document.MAX_LD_BLOCKS,
                       "%d MiB each" % (cli.MAX_BYTES // 2 ** 20),
                       "%d MiB." % (cli.MAX_BUNDLE // 2 ** 20)):
            self.assertIn(phrase, " ".join(text.split()), phrase)
        self.assertEqual(document.RUN, 8)
        self.assertEqual(sorted(document.WIRES), ["AFP", "AP", "Reuters", "UPI"])

    def test_every_result_field_is_documented(self):
        commands = page("docs/commands.md")
        result = scanning.scan([{"text": "x", "url": "https://a.example"}])
        for key in list(result) + list(result["documents"][0]) + list(result["origins"][0]):
            self.assertTrue("`%s`" % key in commands or "`%s[]`" % key in commands, key)
        for kind in ("shared-text", "same-wire", "canonical", "same-site"):
            self.assertIn("`%s`" % kind, page("README.md"))
            self.assertIn(kind, TOOL["description"])

    def test_relative_links_lead_to_files(self):
        for name in PAGES:
            for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", page(name)):
                if target.startswith(BLOB):
                    found = os.path.join(ROOT, target[len(BLOB):])
                elif "://" not in target:
                    found = os.path.join(ROOT, os.path.dirname(name), target)
                else:
                    continue
                self.assertTrue(os.path.exists(found), "%s -> %s" % (name, target))
        for target in re.findall(r'src="([^"]+)"', page("README.md")):
            self.assertTrue(target.startswith(RAW), target)
            self.assertTrue(os.path.exists(os.path.join(ROOT, target[len(RAW):])), target)


if __name__ == "__main__":
    unittest.main()
