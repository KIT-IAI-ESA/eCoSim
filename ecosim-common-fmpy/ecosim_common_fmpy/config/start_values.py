from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

from ecosim_common.config.config_parser import ConfigParser
from ecosim_common.tech.logger.logger import ESPLogger
from fmpy.model_description import ModelDescription, ModelVariable

from ecosim_common_fmpy.config.start_value import StartValue


@dataclass(frozen=True)
class StartValues:
    _logger: ClassVar[ESPLogger] = ESPLogger("StartValues")

    values: list[StartValue]

    @staticmethod
    def ensure_not_written_as_a_section(config_parser: ConfigParser) -> None:
        if "start_values" in config_parser.sections():
            raise ValueError(
                f"{config_parser.config_file} has a [start_values] section. Start values go into [fmu]: "
                + 'write "start_values =" there and put each name = value on an indented line below it.',
            )

    @staticmethod
    def texts_of(lines: list[str], config_file: Path) -> dict[str, str]:
        texts: dict[str, str] = {}
        for line in filter(None, map(str.strip, lines)):
            name, separator, text = map(str.strip, line.partition("="))
            if not name or not separator:
                raise ValueError(f"{config_file}: a line of start_values in [fmu] has to be a name = value, not '{line}'")
            if name in texts:
                raise ValueError(f"{config_file}: start_values in [fmu] has the name {name} twice")
            texts[name] = text
        return texts

    @staticmethod
    def of_texts(texts: dict[str, str], model_description: ModelDescription, input_names: list[str], fmu_file: Path) -> StartValues:
        results = StartValues._start_values_or_problems(texts=texts, model_description=model_description, input_names=input_names)
        problems = [f"  {name}: {result}" for name, result in results.items() if isinstance(result, str)]
        if problems:
            raise ValueError("\n".join([f"The FMU {fmu_file} cannot take these start values:", *problems]))
        values = [result for result in results.values() if isinstance(result, StartValue)]
        for warning in filter(None, (value.limit_warning() for value in values)):
            StartValues._logger.warning(warning)
        return StartValues(values=values)

    @staticmethod
    def problems_of(texts: dict[str, str], model_description: ModelDescription, input_names: list[str]) -> list[str]:
        results = StartValues._start_values_or_problems(texts=texts, model_description=model_description, input_names=input_names)
        return [f"{name}: {result}" for name, result in results.items() if isinstance(result, str)]

    @staticmethod
    def settable_variables(model_description: ModelDescription, input_names: list[str]) -> list[ModelVariable]:
        return [variable for variable in model_description.modelVariables if StartValue.can_be_set(variable=variable, input_names=input_names)]

    def set_on(self, fmu_instance: Any) -> None:
        for start_value in self.values:
            start_value.set_on(fmu_instance)

    def as_lines(self) -> list[str]:
        return [start_value.as_line() for start_value in self.values]

    @staticmethod
    def _start_values_or_problems(texts: dict[str, str], model_description: ModelDescription, input_names: list[str]) -> dict[str, StartValue | str]:
        variables = {variable.name: variable for variable in model_description.modelVariables}
        return {
            name: StartValues._start_value_or_problem(name=name, text=text, variables=variables, input_names=input_names)
            for name, text in texts.items()
        }

    @staticmethod
    def _start_value_or_problem(name: str, text: str, variables: dict[str, ModelVariable], input_names: list[str]) -> StartValue | str:
        try:
            return StartValue.of_text(name=name, text=text, variables=variables, input_names=input_names)
        except ValueError as problem:
            return str(problem)
