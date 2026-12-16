#!/usr/bin/env python3
"""Write the notes of a version from the release history. release.yml makes them the text of the GitHub release.

Usage: cd dev && python -m release.write_release_notes 1.0.0 [--output release-notes.md]
"""

import argparse
import re
import sys
from pathlib import Path

from config import REPO_ROOT, error_print
from release.release_common import ReleaseError

RELEASE_HISTORY = REPO_ROOT / "docs" / "content" / "development" / "release-history.md"
CODE_FENCE = "```"
# list items, headings, quotes, table rows and code fences
STARTS_A_BLOCK = re.compile(r"\s*([-*+] |\d+\. |#+ |>|\||```)")
# headings, table rows and code fences are never continued on the next line
ENDS_ITS_BLOCK = re.compile(r"\s*(#+ |\||```)")


def release_notes(history: Path, version: str) -> str:
    """The text under the heading "## <version> (<date>)" up to the next "## " heading."""
    section = re.search(
        pattern=rf"^## {re.escape(version)}(?: [^\n]*)?$(?P<notes>.*?)(?=^## |\Z)",
        string=history.read_text(encoding="utf-8"),
        flags=re.MULTILINE | re.DOTALL,
    )
    if section is None:
        raise ReleaseError(f'{history.name} has no notes of {version}, add them under "## {version} (<date>)"')
    notes = section["notes"].strip()
    if not notes:
        raise ReleaseError(f"the notes of {version} in {history.name} are empty")
    return join_wrapped_lines(notes=notes)


def continues_the_line_above(line: str, above: str) -> bool:
    return bool(line.strip() and above.strip()) and not STARTS_A_BLOCK.match(line) and not ENDS_ITS_BLOCK.match(above)


def join_wrapped_lines(notes: str) -> str:
    """GitHub shows every line break of a release text, so each paragraph and list item becomes one line."""
    lines: list[str] = []
    in_code_block = False
    for line in notes.splitlines():
        if not in_code_block and lines and continues_the_line_above(line=line, above=lines[-1]):
            lines[-1] += " " + line.strip()
        else:
            lines.append(line)
        if line.lstrip().startswith(CODE_FENCE):
            in_code_block = not in_code_block
    return "\n".join(lines)


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Write the notes of VERSION from the release history.")
    parser.add_argument("version", help="the released version, e.g. 1.0.0")
    parser.add_argument("--output", type=Path, help="write the notes to this file instead of stdout")
    options = parser.parse_args(arguments)
    try:
        notes = release_notes(history=RELEASE_HISTORY, version=options.version)
    except ReleaseError as error:
        error_print(error)
        return 1
    if options.output is None:
        print(notes)
    else:
        options.output.write_text(notes + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
