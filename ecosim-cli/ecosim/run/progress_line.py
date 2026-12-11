from __future__ import annotations

from dataclasses import dataclass

from ecosim_common.tech.terminal_style import TerminalStyle
from ecosim_server.simulation.step_progress import ProgressLineParts, StepProgress


@dataclass
class ProgressLine:
    """Shows the progress messages of the server. With the style on they share one line that is updated in place."""

    style: TerminalStyle
    _is_open: bool = False

    def show(self, message: str) -> None:
        parts = StepProgress.parts_of_line(line=message) if self.style.enabled else None
        if parts is None:
            self.print_below(line=message)
            return
        try:
            self._rewrite(text=self._text(parts=parts, completed="█", remaining="░"))
        except UnicodeEncodeError:
            self._rewrite(text=self._text(parts=parts, completed="#", remaining="-"))
        self._is_open = True

    def print_below(self, line: str) -> None:
        self.finish()
        print(line, flush=True)

    def finish(self) -> None:
        """Ends an open progress line, so that the next line does not overwrite it."""
        if self._is_open:
            print(flush=True)
            self._is_open = False

    @staticmethod
    def _rewrite(text: str) -> None:
        # back to the start of the line, the code at the end clears what a longer text left there
        print(f"\r{text}\x1b[K", end="", flush=True)

    @staticmethod
    def _text(parts: ProgressLineParts, completed: str, remaining: str) -> str:
        bar_width = 20
        completed_width = parts.completed_steps * bar_width // parts.steps
        bar = completed * completed_width + remaining * (bar_width - completed_width)
        text = f"[{bar}] {parts.completed_steps * 100 // parts.steps:>3} %  step {parts.completed_steps:,} of {parts.steps:,}, {parts.time_left_text}"
        # a line that wraps in a terminal of 80 columns cannot be updated in place
        return text[:79]
