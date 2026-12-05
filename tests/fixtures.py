# SPDX-License-Identifier: Apache-2.0
"""The made-up articles under tests/data, and helpers to scan them.

Nothing is mocked: every test runs the real scan on real input. The articles are invented;
no outlet, person or place in them exists, and the wire labels in them are test data.
"""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "tests", "data")

FILES = ("wire.html", "copy-labelled.html", "copy-unlabelled.html", "independent.html",
         "unrelated.html", "structured.html")


def path(name):
    return os.path.join(DATA, name)


def data(name):
    with open(path(name), encoding="utf-8") as handle:
        return handle.read()


def html(name, **more):
    document = {"html": data(name)}
    document.update(more)
    return document


def strings(value):
    """Every string anywhere in a JSON value, keys included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            for found in strings(item):
                yield found
    elif isinstance(value, list):
        for item in value:
            for found in strings(item):
                yield found
