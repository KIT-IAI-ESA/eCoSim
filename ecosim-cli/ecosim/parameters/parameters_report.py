from __future__ import annotations

from dataclasses import dataclass

from ecosim_common.tech.readable_count import readable_count
from ecosim_common_fmpy.config.start_value import unit_of
from fmpy.model_description import ModelVariable

from ecosim.parameters.added_start_values import AddedStartValues


@dataclass(frozen=True)
class ParametersReport:
    shown: list[ModelVariable]
    settable_count: int
    # None for a file or a pipe, which get the whole descriptions
    terminal_width: int | None
    # None without --add
    added: AddedStartValues | None = None

    def lines(self) -> list[str]:
        return [
            *self._table_lines(),
            "",
            self._count_line(),
            *self._input_lines(),
            *(self._example_lines() if self.added is None else self.added.lines()),
        ]

    def _table_lines(self) -> list[str]:
        rows = [("Name", "Type", "Unit", "Start", "Description"), *(self._row_of(variable=variable) for variable in self.shown)]
        widths = [max(len(row[column]) for row in rows) for column in range(4)]
        return [self._line_of(row=row, widths=widths) for row in rows]

    @staticmethod
    def _row_of(variable: ModelVariable) -> tuple[str, str, str, str, str]:
        type_text = f"{variable.type} input" if variable.causality == "input" else variable.type
        return variable.name, type_text, unit_of(variable) or "", variable.start or "", variable.description or ""

    def _line_of(self, row: tuple[str, str, str, str, str], widths: list[int]) -> str:
        *cells, description = row
        columns = "".join(f"{cell:<{width}}  " for cell, width in zip(cells, widths))
        return f"{columns}{self._cut(description=description, used_width=len(columns))}".rstrip()

    def _cut(self, description: str, used_width: int) -> str:
        if self.terminal_width is None:
            return description
        # a line as wide as the terminal wraps in some terminals
        room = self.terminal_width - 1 - used_width
        if len(description) <= room:
            return description
        return f"{description[: room - 3]}..." if room > 3 else ""

    def _count_line(self) -> str:
        settable = readable_count(count=self.settable_count, noun="variable")
        if len(self.shown) == self.settable_count:
            return f"{settable} can get a start value."
        return f"Shown: {len(self.shown):,} of {settable} that can get a start value."

    def _input_lines(self) -> list[str]:
        if not any(variable.causality == "input" for variable in self.shown):
            return []
        return ["An input takes a start value only if it is not in the .fmc file."]

    def _example_lines(self) -> list[str]:
        # an input is most often in the .fmc file
        example = next((variable for variable in self.shown if variable.causality != "input"), self.shown[0])
        return [
            "Set one in the preferences.ini of the simulator:",
            "[fmu]",
            "start_values =",
            f"    {example.name} = {example.start or ''}".rstrip(),
        ]
