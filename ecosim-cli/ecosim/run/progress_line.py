from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass, field
from typing import Callable

from ecosim_common.tech.terminal_style import TerminalStyle
from ecosim_server.simulation.step_progress import ProgressLineParts, StepProgress


@dataclass
class ProgressLine:
    """Shows the progress messages of the server. With the style on they share one line that is updated in place."""

    style: TerminalStyle
    # asked for every line, the window can change its size during a run
    _terminal_size: Callable[[], os.terminal_size] = field(default=shutil.get_terminal_size)
    _is_open: bool = False

    def show(self, message: str) -> None:
        parts = StepProgress.parts_of_line(line=message) if self.style.enabled else None
        if parts is None:
            self.print_below(line=message)
            return
        # a line that fills the last column wraps in some terminals and cannot be updated in place
        line_width = self._terminal_size().columns - 1
        try:
            self._rewrite(text=self._text(parts=parts, completed="█", remaining="░", line_width=line_width))
        except UnicodeEncodeError:
            self._rewrite(text=self._text(parts=parts, completed="#", remaining="-", line_width=line_width))
        self._is_open = True

    def print_below(self, line: str) -> None:
        if self._is_open:
            self._write_or_discard_the_output(text="\n")
            self._is_open = False
        self._write_or_discard_the_output(text=f"{line}\n")

    def clear(self) -> None:
        """Removes an open progress line, so that the next line takes its place."""
        if self._is_open:
            self._rewrite(text="")
            self._is_open = False

    @staticmethod
    def _rewrite(text: str) -> None:
        # back to the start of the line, the code at the end clears what a longer text left there
        ProgressLine._write_or_discard_the_output(text=f"\r{text}\x1b[K")

    @staticmethod
    def _write_or_discard_the_output(text: str) -> None:
        try:
            print(text, end="", flush=True)
        except BrokenPipeError:
            # a reader like tee in a pipe ends on the same Ctrl-C, the run must still stop normally
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
            os.close(devnull)

    @staticmethod
    def _text(parts: ProgressLineParts, completed: str, remaining: str, line_width: int) -> str:
        bar_width = 20
        completed_width = parts.completed_steps * bar_width // parts.steps
        bar = completed * completed_width + remaining * (bar_width - completed_width)
        text = f"[{bar}] {parts.completed_steps * 100 // parts.steps:>3} %  step {parts.completed_steps:,} of {parts.steps:,}, {parts.time_left_text}"
        return text[:line_width]
