# Contributing

## Tests

```sh
python3 -m unittest discover -s tests
```

The suite runs the real scan, command and MCP server on the made-up articles under `tests/data`:
what is one origin and what is not, the input that is turned away, and documents written to
mislead (hidden characters, hidden elements, injected instructions, oversized and broken
input). It also checks that the examples in the README and in [Commands](docs/commands.md) are
what the command prints. Nothing is mocked and nothing uses a network.

To run it on Python 3.9, with Docker:

```sh
docker run --rm -v "$PWD:/src:ro" -w /src -e PYTHONDONTWRITEBYTECODE=1 \
  python:3.9-slim-bookworm python -m unittest discover -s tests -v
```

## Contributing

Changes reach `main` only through pull requests.

1. Fork the repository and create a branch.
2. Make the change with a test that fails without it, then run `python3 -m unittest discover -s tests`.
3. Open a pull request against `main`. CI runs the tests on Linux, macOS and Windows with Python
   3.9 and 3.13 and builds the package; the required checks must pass before merging. Pull
   requests are merged with a merge commit.

Keep origin-count standard-library-only, keep it offline, and keep document wording out of its output.
