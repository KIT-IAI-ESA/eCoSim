from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from ecosim_common.client.config.client_config import ClientInterfaceConfig, SimulatorConfig
from ecosim_common.config.config_parser import ConfigParser
from ecosim_common.tech.readable_count import readable_count
from ecosim_common_fmpy.config.fmu_base_config import FMUBaseConfig
from ecosim_common_fmpy.config.start_value import StartValue
from fmpy.model_description import ModelVariable

from ecosim.parameters.added_start_values import AddedStartValues
from ecosim.parameters.start_values_in_ini_text import StartValuesInIniText


@dataclass(frozen=True)
class SimulatorIniFile:
    """The ini file of an FMU simulator folder."""

    config_parser: ConfigParser
    fmu_config: FMUBaseConfig

    @staticmethod
    def of_directory(directory: Path) -> SimulatorIniFile:
        ini_files = sorted(directory.glob("*.ini"))
        if len(ini_files) != 1:
            raise ValueError(
                f"{directory} has {readable_count(count=len(ini_files), noun='ini file')}, a simulator folder has one. "
                + "Pass an .fmu file or a simulator folder like building/modules/house.",
            )
        config_parser = ConfigParser(ini_files[0])
        return SimulatorIniFile(config_parser=config_parser, fmu_config=FMUBaseConfig.of_config_parser(config_parser))

    def add_start_values(self, variables: list[ModelVariable]) -> AddedStartValues:
        """Adds each variable with the start value of the FMU, unless it is already there or the client would reject it."""
        new_variables = [variable for variable in variables if variable.name not in self.fmu_config.start_value_texts]
        fmc_inputs = self._fmc_inputs()
        reasons = {variable.name: SimulatorIniFile._reason_to_leave_out(variable=variable, fmc_inputs=fmc_inputs) for variable in new_variables}
        added = [variable for variable in new_variables if reasons[variable.name] is None]
        if added:
            self._add_lines(start_value_lines=[f"{variable.name} = {variable.start.strip()}" for variable in added])
        return AddedStartValues(
            ini_file=self.config_parser.config_file,
            added_count=len(added),
            already_there=[variable.name for variable in variables if variable.name in self.fmu_config.start_value_texts],
            left_out={name: reason for name, reason in reasons.items() if reason is not None},
        )

    def _fmc_inputs(self) -> list[str]:
        return ClientInterfaceConfig.of_simulator_config(
            simulator_config=SimulatorConfig.of_config_parser(self.config_parser),
            config_path=self.config_parser.config_file.parent,
        ).input_interface_names()

    @staticmethod
    def _reason_to_leave_out(variable: ModelVariable, fmc_inputs: list[str]) -> str | None:
        if not variable.start:
            return "no start value in the FMU"
        if "=" in variable.name or variable.name.startswith(("#", ";")):
            return "start_values cannot have a name with = in it or with # or ; at its start"
        try:
            StartValue.of_text(name=variable.name, text=variable.start, variables={variable.name: variable}, input_names=fmc_inputs)
        except ValueError as reason:
            return str(reason)
        return None

    def _add_lines(self, start_value_lines: list[str]) -> None:
        ini_file = self.config_parser.config_file
        # read like ConfigParser reads it, but with the line ends as they are, r+ rejects a write-protected file
        with ini_file.open(mode="r+", newline="") as file:
            text, encoding = file.read(), file.encoding
        content = StartValuesInIniText(text=text).with_added(start_value_lines=start_value_lines).encode(encoding)
        # a symlink stays, the file behind it is replaced
        SimulatorIniFile._replace_file(file=ini_file.resolve(), content=content)

    @staticmethod
    def _replace_file(file: Path, content: bytes) -> None:
        """Writes a new file next to the old one first, so a full disk cannot cut the old one off."""
        new_file = file.with_name(f".{file.name}-{uuid4().hex[:8]}")
        new_file.touch()
        try:
            shutil.copymode(src=file, dst=new_file)
            new_file.write_bytes(content)
            new_file.replace(file)
        finally:
            new_file.unlink(missing_ok=True)
