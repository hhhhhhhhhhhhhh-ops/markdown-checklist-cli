# Markdown Checklist

Count checked and open tasks in a Markdown file or a directory of Markdown files. The tool runs offline, uses only the Python standard library, and prints aggregate counts rather than filenames or task text. It never writes to the input.

Requires Python 3.9 or later.

```sh
python md_checklist.py notes.md
python md_checklist.py notes --json
```

For example, a document with these lines:

```markdown
- [x] Read the overview
- [ ] Try the example
```

Produces:

```text
1/2 checked (50.0%); 1 open across 1 file(s).
```

With `--json`, standard output contains a single JSON object with `files`, `checked`, `unchecked`, `total`, and `percent_checked`. If there are no tasks, the percent is `null` in JSON and `n/a` in text. Invalid inputs and unreadable files produce an error on standard error and exit status 2.

## Scope

- Supports unordered and numbered task items, including those indented or inside block quotes. Recognizes `[x]`, `[X]`, and `[ ]` immediately after the list marker.
- Ignores backtick and tilde fenced code blocks. Ordinary inline code does not become a checklist marker.
- Recursively reads UTF-8 `.md` and `.markdown` files, including those with a UTF-8 byte order mark. Skips symbolic links and `.git` directories.
- This is a line-based tool, not a full CommonMark parser. It does not interpret HTML or distinguish an indented code block from a nested list; fence code examples if you need them excluded.

## Tests

```sh
python -m unittest -v
```

MIT licensed. See [LICENSE](LICENSE).
