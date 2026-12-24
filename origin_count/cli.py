# SPDX-License-Identifier: Apache-2.0
"""origin-count: count the independent origins among documents, offline."""
import argparse
import json
import sys

from . import __version__
from .scan import MAX_DOCUMENTS, scan

USAGE = """\
origin-count [--json] [--overlap SHARE] FILE...
       origin-count [--json] [--overlap SHARE] --bundle FILE
       origin-count mcp
       origin-count --version"""

MAX_BYTES = 8 * 1024 * 1024          # per file
MAX_BUNDLE = 64 * 1024 * 1024


def _share(text):
    try:
        value = float(text)
    except ValueError:
        value = None
    if value is None or not 0.2 <= value <= 1.0:
        raise argparse.ArgumentTypeError("--overlap must be 0.2 to 1.0")
    return value


def parser():
    p = argparse.ArgumentParser(
        prog="origin-count", usage=USAGE,
        description="Count the independent origins among documents: copies of one report are "
                    "one origin. Reads only the files named; uses no network. Exits 0 when "
                    "every document stands alone, 1 when documents share an origin, 2 on an "
                    "error.")
    p.add_argument("files", metavar="FILE", nargs="*",
                   help="one document each; .html and .htm are read as HTML, anything else as text")
    p.add_argument("--bundle", metavar="FILE",
                   help="a JSON file, or - for standard input, holding "
                        '{"documents": [{"id", "url", "text", "html"}, ...]}')
    p.add_argument("--json", action="store_true", help="print one origin-scan/2 object")
    p.add_argument("--overlap", metavar="SHARE", type=_share, default=0.5,
                   help="share of the shorter document's text another must hold to count as "
                        "a copy (default 0.5)")
    p.add_argument("--version", action="version", version="origin-count %s" % __version__)
    return p


def _read(path, limit, stdin):
    """The bytes of PATH (standard input for -), or a message saying why they cannot be had."""
    try:
        if path == "-":
            data = stdin.buffer.read(limit + 1)
        else:
            with open(path, "rb") as handle:
                data = handle.read(limit + 1)
    except OSError:
        return None, "cannot be read"     # the same words on every system
    if len(data) > limit:
        return None, "input is larger than %d bytes" % limit
    return data.decode("utf-8", "replace"), None


def documents(args, stdin):
    """(documents, error message) from the command line: a bundle or one document per file."""
    if args.bundle is not None:
        text, problem = _read(args.bundle, MAX_BUNDLE, stdin)
        if problem:
            return None, "bundle: " + problem
        try:
            bundle = json.loads(text)
        except (ValueError, RecursionError):
            return None, "bundle: not a JSON document"
        if not isinstance(bundle, dict) or "documents" not in bundle:
            return None, "bundle: an object with a documents list is required"
        return bundle["documents"], None
    if len(args.files) > MAX_DOCUMENTS:
        return None, "documents: at most %d are scanned at once" % MAX_DOCUMENTS
    found = []
    for position, path in enumerate(args.files):
        text, problem = _read(path, MAX_BYTES, stdin)
        if problem:
            return None, "document %d: %s" % (position, problem)
        key = "html" if path.lower().endswith((".html", ".htm")) else "text"
        found.append({key: text})
    return found, None


def line(origin):
    """One origin as TAB-separated text: number, document positions, wire, kinds of evidence."""
    kinds = []
    for record in origin["evidence"]:
        if record["type"] not in kinds:
            kinds.append(record["type"])
    return "\t".join([str(origin["origin"]), ",".join(str(i) for i in origin["documents"]),
                      origin["wire"] or "-", ",".join(kinds) or "-"])


def main(argv=None, out=None, err=None, stdin=None):
    argv = sys.argv[1:] if argv is None else argv
    out, err, stdin = out or sys.stdout, err or sys.stderr, stdin or sys.stdin
    if argv == ["mcp"]:
        from . import mcp
        return mcp.serve(stdin.buffer, out)
    p = parser()
    args = p.parse_args(argv)
    if (args.bundle is None) == (not args.files):
        p.error("give documents as FILE arguments or as --bundle FILE, not both")
    found, problem = documents(args, stdin)
    if problem:
        result = scan([])
        result["errors"] = [{"message": problem}]
    else:
        result = scan(found, args.overlap)
    if args.json:
        json.dump(result, out, indent=2)
        out.write("\n")
    else:
        for origin in result["origins"]:
            out.write(line(origin) + "\n")
        for error in result["errors"]:
            err.write("origin-count: %s\n" % error["message"])
    return result["exit"]


def run():
    sys.exit(main())
