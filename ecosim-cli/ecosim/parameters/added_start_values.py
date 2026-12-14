from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ecosim_common.tech.readable_count import readable_count

from ecosim.report_lines import it_or_them, shown_path


@dataclass(frozen=True)
class AddedStartValues:
    """What --add wrote to the ini file of a simulator and what it left out."""

    ini_file: Path
    added_count: int
    already_there: list[str]
    # the reason for each variable that was left out
    left_out: dict[str, str]

    def lines(self) -> list[str]:
        return [self._added_line(), *self._already_there_lines(), *self._left_out_lines()]

    def _added_line(self) -> str:
        ini_file = shown_path(path=self.ini_file)
        if self.added_count == 0:
            return f"Added nothing to {ini_file}."
        variables = readable_count(count=self.added_count, noun="variable")
        return f"Added the start value of the FMU for {variables} to {ini_file}. Change {it_or_them(count=self.added_count)} there."

    def _already_there_lines(self) -> list[str]:
        return [f"Already in start_values: {', '.join(self.already_there)}"] if self.already_there else []

    def _left_out_lines(self) -> list[str]:
        names_by_reason: dict[str, list[str]] = {}
        for name, reason in self.left_out.items():
            names_by_reason.setdefault(reason, []).append(name)
        return [f"Left out, {reason}: {', '.join(names)}" for reason, names in names_by_reason.items()]
