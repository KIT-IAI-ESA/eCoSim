from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping, TextIO


@dataclass(frozen=True)
class TerminalStyle:
    """Colours and bold for text in a terminal. When it is off, the text stays unchanged."""

    enabled: bool = False

    @staticmethod
    def of_stream(stream: TextIO, environment: Mapping[str, str] = os.environ, operating_system_name: str = os.name) -> TerminalStyle:
        # the old Windows console prints colour codes as text, Windows Terminal sets WT_SESSION
        shows_colours = operating_system_name != "nt" or "WT_SESSION" in environment
        return TerminalStyle(enabled=stream.isatty() and "NO_COLOR" not in environment and shows_colours)

    def green(self, text: str) -> str:
        return self.with_code(text=text, code="32")

    def red(self, text: str) -> str:
        return self.with_code(text=text, code="31")

    def yellow(self, text: str) -> str:
        return self.with_code(text=text, code="33")

    def bold(self, text: str) -> str:
        return self.with_code(text=text, code="1")

    def with_code(self, text: str, code: str) -> str:
        return f"\x1b[{code}m{text}\x1b[0m" if self.enabled else text
