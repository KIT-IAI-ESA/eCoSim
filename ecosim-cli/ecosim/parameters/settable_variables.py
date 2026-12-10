from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from ecosim_common.config.config_parser import ConfigParser
from ecosim_common.tech.readable_count import readable_count
from ecosim_common_fmpy.config.fmu_base_config import FMUBaseConfig
from ecosim_common_fmpy.config.start_values import StartValues
from ecosim_common_fmpy.tech.read_model_description import read_model_description
from fmpy.model_description import ModelVariable

from ecosim.new.simulation_model import existing_fmu_file, interfaces_of
from ecosim.report_lines import and_joined


@dataclass(frozen=True)
class SettableVariables:
    """The variables of an FMU that can get a start value."""

    fmu_file: Path
    variables: list[ModelVariable]

    @staticmethod
    def of_argument(argument: str) -> SettableVariables:
        path = Path(argument)
        fmu_file = existing_fmu_file(path=SettableVariables._fmu_file_of_simulator(directory=path) if path.is_dir() else path)
        # raises for a file that is no FMU and for an FMU that no client runs
        interfaces_of(fmu_file=fmu_file)
        # the .fmc file is not read, so every input counts
        variables = StartValues.settable_variables(model_description=read_model_description(file=fmu_file), input_names=[])
        if not variables:
            raise ValueError(f"{fmu_file.name} has no variable that can get a start value.")
        return SettableVariables(fmu_file=fmu_file, variables=variables)

    def with_words(self, words: Sequence[str]) -> list[ModelVariable]:
        """Returns the variables that have every word in their name or description."""
        found = [variable for variable in self.variables if all(SettableVariables._has_word(variable=variable, word=word) for word in words)]
        if not found:
            quoted_words = and_joined(texts=[f"'{word}'" for word in words])
            settable = readable_count(count=len(self.variables), noun="variable")
            raise ValueError(
                f"No variable has {quoted_words} in its name or description. {self.fmu_file.name} has {settable} that can get a start value.",
            )
        return found

    @staticmethod
    def _has_word(variable: ModelVariable, word: str) -> bool:
        return any(word.lower() in text.lower() for text in (variable.name, variable.description or ""))

    @staticmethod
    def _fmu_file_of_simulator(directory: Path) -> Path:
        ini_files = sorted(directory.glob("*.ini"))
        if len(ini_files) != 1:
            raise ValueError(
                f"{directory} has {readable_count(count=len(ini_files), noun='ini file')}, a simulator folder has one. "
                + "Pass an .fmu file or a simulator folder like building/modules/house.",
            )
        return FMUBaseConfig.of_config_parser(ConfigParser(ini_files[0])).fmu_file
