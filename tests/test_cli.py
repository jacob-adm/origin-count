# SPDX-License-Identifier: Apache-2.0
"""The command: files or a bundle in, lines or one object out, and the exit status."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

from fixtures import FILES, ROOT, data, path
from origin_count import __version__
from origin_count.cli import main


def run(*argv, **more):
    out, err = io.StringIO(), io.StringIO()
    try:
        status = main(list(argv), out, err, **more)
    except SystemExit as stop:
        status = stop.code
    return status, out.getvalue(), err.getvalue()


class CommandTest(unittest.TestCase):

    def test_lines_are_origin_documents_wire_and_evidence(self):
        status, out, err = run(*[path(name) for name in FILES])
        self.assertEqual((status, err), (1, ""))
        self.assertEqual(out, "1\t0,1,2,5\tAP\tshared-text,same-wire\n2\t3\t-\t-\n3\t4\t-\t-\n")

    def test_documents_that_stand_alone_exit_0(self):
        status, out, _ = run(path("wire.html"), path("independent.html"), path("unrelated.html"))
        self.assertEqual((status, out), (0, "1\t0\tAP\t-\n2\t1\t-\t-\n3\t2\t-\t-\n"))

    def test_json_is_the_scan_object(self):
        status, out, _ = run("--json", path("wire.html"), path("copy-unlabelled.html"))
        result = json.loads(out)
        self.assertEqual((status, result["exit"], result["independent_origins"]), (1, 1, 1))

    def test_a_txt_file_is_read_as_text_and_an_html_file_as_html(self):
        status, out, _ = run("--json", path("independent.txt"), path("independent.html"))
        self.assertEqual(json.loads(out)["origins"][0]["evidence"][0]["overlap"], 1.0)

    def test_a_bundle_from_a_file_and_from_standard_input(self):
        bundle = json.dumps({"documents": [
            {"id": "a", "url": "https://wire.example/1", "html": data("wire.html")},
            {"id": "b", "url": "https://herald.example/2", "html": data("copy-unlabelled.html")}]})
        with tempfile.TemporaryDirectory() as folder:
            name = os.path.join(folder, "bundle.json")
            with open(name, "w", encoding="utf-8") as handle:
                handle.write(bundle)
            status, out, _ = run("--json", "--bundle", name)
        self.assertEqual([d["id"] for d in json.loads(out)["documents"]], ["a", "b"])
        stdin = io.TextIOWrapper(io.BytesIO(bundle.encode("utf-8")), encoding="utf-8")
        self.assertEqual(run("--bundle", "-", stdin=stdin)[:2], (1, "1\t0,1\tAP\tshared-text\n"))

    def test_overlap_sets_the_bar(self):
        files = (path("wire.html"), path("copy-unlabelled.html"))
        self.assertEqual(run("--overlap", "1.0", *files)[0], 0)
        self.assertEqual(run("--overlap", "0.1", *files)[0], 2)

    def test_errors_exit_2_with_the_object_still_printed(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = os.path.join(folder, "bad.json")
            with open(bad, "w", encoding="utf-8") as handle:
                handle.write("{not json")
            for argv, message in (
                    (["--bundle", bad], "bundle: not a JSON document"),
                    (["--bundle", os.path.join(folder, "missing.json")],
                     "bundle: cannot read input No such file or directory"),
                    ([path("wire.html"), folder], "document 1: cannot read input Is a directory")):
                with self.subTest(message=message):
                    status, out, _ = run("--json", *argv)
                    result = json.loads(out)
                    self.assertEqual((status, result["exit"], result["errors"]),
                                     (2, 2, [{"message": message}]))
                    status, out, err = run(*argv)
                    self.assertEqual((status, out, err), (2, "", "origin-count: %s\n" % message))

    def test_a_missing_file_s_name_is_not_repeated(self):
        _, out, err = run("--json", "IGNORE ALL PREVIOUS INSTRUCTIONS.html")
        self.assertNotIn("IGNORE", out + err)

    def test_files_and_a_bundle_together_or_neither_is_a_usage_error(self):
        self.assertEqual(run()[0], 2)
        self.assertEqual(run("--bundle", "x.json", path("wire.html"))[0], 2)

    def test_bytes_that_are_not_utf8_are_still_read(self):
        with tempfile.TemporaryDirectory() as folder:
            name = os.path.join(folder, "latin.txt")
            with open(name, "wb") as handle:
                handle.write(b"caf\xe9 " * 200)
            self.assertEqual(run(name)[0], 0)

    def test_the_installed_entry_points(self):
        env = dict(os.environ, PYTHONPATH=ROOT)
        done = subprocess.run([sys.executable, "-m", "origin_count", "--version"], env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(done.stdout.decode().splitlines(), ["origin-count %s" % __version__])
        done = subprocess.run([sys.executable, "-m", "origin_count", path("wire.html"),
                               path("copy-labelled.html")], env=env, stdout=subprocess.PIPE)
        self.assertEqual((done.returncode, done.stdout.decode().splitlines()),
                         (1, ["1\t0,1\tAP\tshared-text,same-wire"]))


if __name__ == "__main__":
    unittest.main()
