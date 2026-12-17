import os
import shutil
from contextlib import redirect_stdout
from io import BytesIO, TextIOWrapper
from pathlib import Path

import pytest
from ecosim.check.check_command import main as check_main
from ecosim.parameters.parameters_command import main
from ecosim_common.client.config.client_config import SimpleClientConfig
from ecosim_common.config.config_parser import ConfigParser
from ecosim_common.tech.one_line_errors import DEBUG_HINT
from ecosim_common.tech.shutdown_manager import ShutdownManager
from ecosim_common_fmpy.config.fmu_base_config import FMUBaseConfig
from ecosim_common_fmpy.tech.read_model_description import read_model_description
from ecosim_test_common.resources.resource_utils import fmu2_model_path, resource_path_file
from ecosim_test_common.test_data.building_simulation import BUILDING_MODULES, skip_unless_fmpy_loads_the_building_fmus, write_building_simulation
from ecosim_test_common.test_data.generate_changed_fmu import generate_fmu_with_renamed_variable, generate_fmu_without_start_value

from tests.command_errors import error_of
from tests.parameters.shown_lines import shown_lines
from tests.simulation_changes import replace_in_file


def write_house_simulator(directory: Path) -> Path:
    """Returns the ini file, which has no start_values."""
    return write_building_simulation(directory=directory) / "modules" / "house" / "preferences.ini"


def write_feedthrough_simulator(directory: Path) -> Path:
    """Returns the ini file, which has no start_values. Its .fmc file has the two Float64 inputs."""
    shutil.copytree(src=resource_path_file("integration/models/fmu2"), dst=directory)
    return directory / "configs" / "feedthrough.ini"


def test_add_writes_the_shown_variables_with_the_start_values_of_the_fmu(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ini_file = write_house_simulator(directory=tmp_path / "building")
    text = ini_file.read_text(encoding="utf-8")

    lines = shown_lines(passed_arguments=[str(ini_file.parent), "wall", "--add"], capsys=capsys)

    assert ini_file.read_text(encoding="utf-8") == f"{text}start_values =\n    A_wall = 141.2\n    U_wall = 1.2\n"
    assert lines[-1] == f"Added the start value of the FMU for 2 variables to {ini_file}. Change them there."


def test_a_start_value_that_is_already_there_keeps_its_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ini_file = write_house_simulator(directory=tmp_path / "building")
    replace_in_file(file=ini_file, old="[fmu]", new="[fmu]\nstart_values =\n    U_wall = 0.3")
    text = ini_file.read_text(encoding="utf-8")

    lines = shown_lines(passed_arguments=[str(ini_file.parent), "wall", "--add"], capsys=capsys)

    assert ini_file.read_text(encoding="utf-8") == text.replace("    U_wall = 0.3\n", "    U_wall = 0.3\n    A_wall = 141.2\n")
    assert lines[-2:] == [f"Added the start value of the FMU for 1 variable to {ini_file}. Change it there.", "Already in start_values: U_wall"]


def test_a_second_add_changes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ini_file = write_house_simulator(directory=tmp_path / "building")
    shown_lines(passed_arguments=[str(ini_file.parent), "wall", "--add"], capsys=capsys)
    text = ini_file.read_text(encoding="utf-8")

    lines = shown_lines(passed_arguments=[str(ini_file.parent), "wall", "--add"], capsys=capsys)

    assert ini_file.read_text(encoding="utf-8") == text
    assert lines[-2:] == [f"Added nothing to {ini_file}.", "Already in start_values: A_wall, U_wall"]


def test_the_client_reads_the_added_start_values_with_their_types(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ini_file = write_feedthrough_simulator(directory=tmp_path / "fmu2")

    shown_lines(passed_arguments=[str(ini_file.parent), "--add"], capsys=capsys)

    config_parser = ConfigParser(ini_file)
    fmu_config = FMUBaseConfig.of_config_parser(config_parser)
    start_values = fmu_config.start_values(
        model_description=read_model_description(file=fmu_config.fmu_file),
        input_names=SimpleClientConfig.of_config_parser(config_parser=config_parser).interfaces_config().input_interface_names(),
    )
    assert [(start_value.variable.name, type(start_value.value), start_value.value) for start_value in start_values.values] == [
        ("Float64_fixed_parameter", float, 0.0),
        ("Float64_tunable_parameter", float, 0.0),
        ("Int32_input", int, 0),
        ("Boolean_input", bool, False),
    ]


@skip_unless_fmpy_loads_the_building_fmus()
def test_the_check_takes_every_start_value_that_is_added_to_the_house(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    simulation = write_building_simulation(directory=tmp_path / "building")

    shown_lines(passed_arguments=[str(simulation / "modules" / "house"), "--add"], capsys=capsys)

    assert check_main(passed_arguments=[str(simulation), "--steps", "3"]) == ShutdownManager.SUCCESS_EXIT_CODE


def test_an_input_of_the_fmc_file_is_left_out(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ini_file = write_feedthrough_simulator(directory=tmp_path / "fmu2")

    lines = shown_lines(passed_arguments=[str(ini_file.parent), "input", "--add"], capsys=capsys)

    assert ini_file.read_text(encoding="utf-8").endswith("start_values =\n    Int32_input = 0\n    Boolean_input = false\n")
    assert lines[-1] == "Left out, an input in the .fmc file gets a new value every step: Float64_continuous_input, Float64_discrete_input"


def test_a_variable_without_a_start_value_in_the_fmu_is_left_out(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ini_file = write_feedthrough_simulator(directory=tmp_path / "fmu2")
    generate_fmu_without_start_value(fmu_file=fmu2_model_path(), directory=tmp_path / "fmu2", name="Float64_fixed_parameter")

    lines = shown_lines(passed_arguments=[str(ini_file.parent), "parameter", "--add"], capsys=capsys)

    assert ini_file.read_text(encoding="utf-8").endswith("start_values =\n    Float64_tunable_parameter = 0\n")
    assert lines[-1] == "Left out, no start value in the FMU: Float64_fixed_parameter"


@pytest.mark.parametrize("name", ["gain=2", "#gain", ";gain"])
def test_a_name_that_the_client_cannot_read_is_left_out(name: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ini_file = write_feedthrough_simulator(directory=tmp_path / "fmu2")
    generate_fmu_with_renamed_variable(
        fmu_file=fmu2_model_path(),
        directory=tmp_path / "fmu2",
        old_name="Float64_fixed_parameter",
        new_name=name,
    )

    lines = shown_lines(passed_arguments=[str(ini_file.parent), "--add"], capsys=capsys)

    assert name not in ini_file.read_text(encoding="utf-8")
    assert f"Left out, start_values cannot have a name with = in it or with # or ; at its start: {name}" in lines


def test_the_line_ends_and_the_other_bytes_of_the_file_stay(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ini_file = write_feedthrough_simulator(directory=tmp_path / "fmu2")
    content = ("# 20 °C\n".encode("utf-8") + ini_file.read_bytes()).replace(b"\n", b"\r\n")
    ini_file.write_bytes(content)

    shown_lines(passed_arguments=[str(ini_file.parent), "parameter", "--add"], capsys=capsys)

    assert ini_file.read_bytes() == content + b"start_values =\r\n    Float64_fixed_parameter = 0\r\n    Float64_tunable_parameter = 0\r\n"


def test_a_list_that_cannot_be_printed_does_not_hide_what_was_added(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ini_file = write_house_simulator(directory=tmp_path / "building")

    # the description has a degree sign
    with redirect_stdout(TextIOWrapper(BytesIO(), encoding="ascii")), pytest.raises(UnicodeEncodeError):
        main(passed_arguments=[str(ini_file.parent), "surAzi_N", "--add"])

    assert capsys.readouterr().err == f"Added the start value of the FMU for 1 variable to {ini_file}. Change it there.\n"


def test_a_closed_pipe_does_not_hide_what_was_added(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ini_file = write_house_simulator(directory=tmp_path / "building")
    read_end, write_end = os.pipe()
    os.close(read_end)

    with pytest.raises(OSError), open(write_end, mode="w", encoding="utf-8") as closed_pipe, redirect_stdout(closed_pipe):
        main(passed_arguments=[str(ini_file.parent), "surAzi_N", "--add"])

    assert capsys.readouterr().err == f"Added the start value of the FMU for 1 variable to {ini_file}. Change it there.\n"


def test_add_with_an_fmu_file_asks_for_the_simulator_folder(capsys: pytest.CaptureFixture[str]) -> None:
    house_fmu = BUILDING_MODULES / "house" / "house.fmu"

    exit_code, error_line = error_of(arguments=["parameters", str(house_fmu), "wall", "--add"], capsys=capsys)

    assert exit_code == ShutdownManager.FAILED_RUN_EXIT_CODE
    assert error_line == (
        f"ecosim parameters: error: --add writes to the preferences.ini of a simulator, and {house_fmu} is an .fmu file. "
        + f"Pass the simulator folder, like building/modules/house. {DEBUG_HINT}"
    )
