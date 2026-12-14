from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Iterator

_INDENT_BELOW_THE_KEY = "    "


@dataclass(frozen=True)
class _KeyLine:
    """A line with a key or with a part of its value, as configparser reads it."""

    position: int
    section: str
    key: str
    key_indent: str


@dataclass(frozen=True)
class StartValuesInIniText:
    """Adds lines to start_values in [fmu] and leaves every other line of the ini text as it is."""

    text: str

    def with_added(self, start_value_lines: list[str]) -> str:
        # split like configparser reads the lines, each line keeps its line end
        text_lines = list(io.StringIO(self.text, newline=""))
        # the client config was read before, so [fmu] has fmu_file
        fmu_lines = [line for line in StartValuesInIniText._key_lines(text_lines=text_lines) if line.section == "fmu"]
        lines_of_the_key = [line for line in fmu_lines if line.key == "start_values"]
        if lines_of_the_key:
            return self._added_to_the_key(text_lines=text_lines, last_line=lines_of_the_key[-1], start_value_lines=start_value_lines)
        return self._added_with_a_new_key(text_lines=text_lines, last_line=fmu_lines[-1], start_value_lines=start_value_lines)

    @staticmethod
    def _key_lines(text_lines: list[str]) -> Iterator[_KeyLine]:
        section, key_indent = "", ""
        key: str | None = None
        for position, line in enumerate(text_lines):
            if not line.strip() or StartValuesInIniText._is_comment(line=line):
                continue
            indent = StartValuesInIniText._indent_of(line=line)
            # a line that is indented deeper than its key is a part of the value
            if key is None or len(indent) <= len(key_indent):
                header = re.match(pattern=r"\[(.+)\]", string=line.strip())
                section = header.group(1) if header else section
                key = None if header else re.split(pattern="[=:]", string=line.strip(), maxsplit=1)[0].rstrip().lower()
                key_indent = indent
            if key is not None:
                yield _KeyLine(position=position, section=section, key=key, key_indent=key_indent)

    def _added_to_the_key(self, text_lines: list[str], last_line: _KeyLine, start_value_lines: list[str]) -> str:
        position = last_line.position
        # comments right below that are indented like a value stay above the new lines
        while position + 1 < len(text_lines) and StartValuesInIniText._is_indented_comment(line=text_lines[position + 1], key_line=last_line):
            position += 1
        indent_above = StartValuesInIniText._indent_of(line=text_lines[position])
        indent = indent_above if len(indent_above) > len(last_line.key_indent) else f"{last_line.key_indent}{_INDENT_BELOW_THE_KEY}"
        return self._with_lines_below(text_lines=text_lines, position=position, new_lines=[f"{indent}{line}" for line in start_value_lines])

    def _added_with_a_new_key(self, text_lines: list[str], last_line: _KeyLine, start_value_lines: list[str]) -> str:
        indent = last_line.key_indent
        new_lines = [f"{indent}start_values =", *(f"{indent}{_INDENT_BELOW_THE_KEY}{line}" for line in start_value_lines)]
        return self._with_lines_below(text_lines=text_lines, position=last_line.position, new_lines=new_lines)

    def _with_lines_below(self, text_lines: list[str], position: int, new_lines: list[str]) -> str:
        line = text_lines[position].rstrip("\r\n")
        line_end_above = text_lines[position][len(line) :]
        # the last line of a file can have no line end, then the new last line gets none either
        line_end = line_end_above or ("\r\n" if "\r\n" in self.text else "\n")
        added = "".join(f"{line_end}{new_line}" for new_line in new_lines)
        return "".join([*text_lines[:position], line, added, line_end_above, *text_lines[position + 1 :]])

    @staticmethod
    def _is_indented_comment(line: str, key_line: _KeyLine) -> bool:
        return StartValuesInIniText._is_comment(line=line) and len(StartValuesInIniText._indent_of(line=line)) > len(key_line.key_indent)

    @staticmethod
    def _is_comment(line: str) -> bool:
        return line.strip().startswith(("#", ";"))

    @staticmethod
    def _indent_of(line: str) -> str:
        return line[: len(line) - len(line.lstrip())]
