# Selection contract

Schema version 1 has a single-line `title`, named `roots`, explicit `files`, optional
`exclude`, `max_file_bytes` and `max_total_bytes`. Roots may be absolute trusted paths
or relative to the manifest. Output uses aliases and relative names. Do not place a
private manifest with personal root paths in this reusable repository.

```json
{
  "schema_version": 1,
  "title": "Selected implementation review",
  "roots": {"project": "../project"},
  "files": [
    {"root": "project", "path": "README.md"},
    {"root": "project", "path": "src/example.py"}
  ],
  "exclude": ["project/private/*"],
  "max_file_bytes": 2000000,
  "max_total_bytes": 20000000
}
```

The selection supports 1 through 1000 entries and common code/text extensions;
unsupported formats fail explicitly. Files must be UTF-8 without NUL bytes.
Missing, binary, oversized, duplicate and linked files are refused. Relative paths
cannot escape their configured root. Common `.git`, `.env` and key/certificate
paths are blocked; `.env.example` is allowed as selected text. Other sensitive
filenames and confidential content are not automatically recognized.

Exclusions match full `alias/relative-path` strings using Python fnmatch semantics,
not Git ignore rules. Explicitly excluded selections are recorded without reading
them; a missing unexcluded selection fails. An exclusion that matches no selected
file is not evidence that the whole project was scanned. Budgets measure selected
source bytes; Markdown framing/receipt overhead is additional. No truncation occurs.

Files are presented in manifest order. Exact source hashes include original line
endings. A Markdown closing fence may need a separator newline, so reconstruct
original bytes from the source record rather than treating rendered text as an
archive format. The packet contains visible scope and source identity, not hidden
metadata or an invented reviewer/author identity.

`verify` fails when manifest bytes, selected sources or bundle bytes differ from
the supplied receipt. It reads only the declared selection. It is not a signature,
an adversarial filesystem sandbox, a test runner, a completeness census or a
substitute for the owning project's governed exporter. A source containing a prior
green test result is historical evidence, not a fresh test executed by the bundler.
