# Security

`origin-count` reads the documents it is given and does nothing else: it uses no network,
writes no file and runs no other program. The documents are treated as hostile. No wording from
a document reaches the output, and no host name either. Characters and elements that do not
show are removed before anything is compared, and every input has a size limit. See
[Limitations and security](docs/limitations-and-security.md).

## Reporting a vulnerability

Please report security problems privately, through GitHub's "Report a vulnerability" button on the
repository's Security tab. Please do not open a public issue. You can expect a reply within a week.
