#!/usr/bin/env python3
"""Count Markdown checklist markers in local UTF-8 files."""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, Iterator, Optional, Sequence, Tuple

_LIST = r"(?:[-+*]|[0-9]{1,9}[.)])[ \t]+"
_TASK = re.compile(r"^[ \t]*" + _LIST + r"\[([ xX])\](?:[ \t]|$)")
_QUOTE = re.compile(r"^[ \t]*>[ \t]?")
_OPEN = re.compile(r"^[ \t]*(?:" + _LIST + r")?(`{3,}|~{3,})(.*)$")
_CLOSE = re.compile(r"^[ \t]*(`{3,}|~{3,})[ \t]*$")
_EXTENSIONS = {".md", ".markdown"}


def count_tasks(lines: Iterable[str]) -> Tuple[int, int]:
    """Return (checked, unchecked), skipping backtick and tilde code fences."""
    checked = unchecked = 0
    fence = ""
    fence_depth = 0
    for line in lines:
        line = line.rstrip("\r\n")
        quote_depth = 0
        while True:
            quote = _QUOTE.match(line)
            if quote is None:
                break
            quote_depth += 1
            line = line[quote.end():]
        if fence and quote_depth < fence_depth:
            fence = ""  # Leaving a block quote also leaves its fenced block.
        if fence:
            close = _CLOSE.match(line)
            if (
                quote_depth == fence_depth and close
                and close[1][0] == fence[0] and len(close[1]) >= len(fence)
            ):
                fence = ""
            continue
        opening = _OPEN.match(line)
        if opening and not (opening[1][0] == "`" and "`" in opening[2]):
            fence = opening[1]
            fence_depth = quote_depth
            continue
        match = _TASK.match(line)
        if match:
            if match[1] == " ":
                unchecked += 1
            else:
                checked += 1
    return checked, unchecked


def _raise_walk_error(error: OSError) -> None:
    raise error


def markdown_files(path: Path) -> Iterator[Path]:
    """Yield matching regular files without following symbolic links."""
    if path.is_symlink():
        raise ValueError("the input cannot be a symbolic link")
    if path.is_file():
        if path.suffix.lower() not in _EXTENSIONS:
            raise ValueError("the input file must end in .md or .markdown")
        yield path
        return
    if not path.is_dir():
        raise ValueError("the input must be an existing Markdown file or directory")
    for folder, directories, files in os.walk(path, onerror=_raise_walk_error):
        root = Path(folder)
        directories[:] = sorted(
            name for name in directories
            if name != ".git" and not (root / name).is_symlink()
        )
        for name in sorted(files):
            candidate = root / name
            if (
                candidate.suffix.lower() in _EXTENSIONS
                and not candidate.is_symlink()
                and candidate.is_file()
            ):
                yield candidate


def summarize(path: Path) -> Dict[str, object]:
    """Return aggregate counts without retaining source names or content."""
    checked = unchecked = files = 0
    for candidate in markdown_files(path):
        with candidate.open(encoding="utf-8-sig") as source:
            done, todo = count_tasks(source)
        checked += done
        unchecked += todo
        files += 1
    total = checked + unchecked
    return {
        "files": files,
        "checked": checked,
        "unchecked": unchecked,
        "total": total,
        "percent_checked": round(100 * checked / total, 1) if total else None,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Markdown file or directory")
    parser.add_argument("--json", action="store_true", help="print aggregate JSON")
    args = parser.parse_args(argv)
    try:
        result = summarize(args.path)
    except UnicodeError:
        print("Error: a Markdown file was not valid UTF-8.", file=sys.stderr)
        return 2
    except OSError:
        print("Error: could not read the input or a Markdown file.", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"Error: {exc}.", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result))
    else:
        fraction = result["percent_checked"]
        progress = "n/a" if fraction is None else f"{fraction}%"
        print(
            f"{result['checked']}/{result['total']} checked ({progress}); "
            f"{result['unchecked']} open across {result['files']} file(s)."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
