# SPDX-License-Identifier: Apache-2.0
"""The documentation says what the command does: examples, arguments, limits and links."""

import io
import os
import re
import unittest

from fixtures import ROOT
from origin_count import cli, document, scan as scanning
from origin_count.mcp import TOOL

PAGES = ("README.md", "CONTRIBUTING.md", "SECURITY.md", "docs/commands.md", "docs/AGENTS.md",
         "docs/limitations-and-security.md")


def page(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as handle:
        return handle.read()


class DocsTest(unittest.TestCase):

    def test_every_console_example_is_what_the_command_prints(self):
        examples = re.findall(r"```console\n\$ origin-count (.*?)\n(?!    )(.*?)```",
                              page("README.md"), re.S)
        self.assertEqual(len(examples), 2)
        here = os.getcwd()
        os.chdir(ROOT)
        try:
            for command, printed in examples:
                out = io.StringIO()
                cli.main(command.replace("\\\n", " ").split(), out, io.StringIO())
                self.assertEqual(out.getvalue(), printed)
        finally:
            os.chdir(here)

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
                if "://" not in target:
                    found = os.path.join(ROOT, os.path.dirname(name), target)
                    self.assertTrue(os.path.exists(found), "%s -> %s" % (name, target))


if __name__ == "__main__":
    unittest.main()
