from pathlib import Path

import pytest
from ecosim.check.check_command import main as check_main
from ecosim.parameters.parameters_command import main
from ecosim_common.tech.one_line_errors import DEBUG_HINT
from ecosim_common.tech.shutdown_manager import ShutdownManager
from ecosim_test_common.resources.resource_utils import fmu2_model_path, fmu3_model_path, resource_path_file
from ecosim_test_common.test_data.building_simulation import BUILDING_MODULES, skip_unless_fmpy_loads_the_building_fmus, write_building_simulation

from tests.command_errors import error_of
from tests.simulation_changes import replace_in_file

HOUSE_FMU = BUILDING_MODULES / "house" / "house.fmu"


def shown_lines(passed_arguments: list[str], capsys: pytest.CaptureFixture[str]) -> list[str]:
    main(passed_arguments=passed_arguments)
    return capsys.readouterr().out.splitlines()


def shown_names(lines: list[str]) -> list[str]:
    return [line.split()[0] for line in lines[1 : lines.index("")]]


def test_an_fmi_2_fmu_lists_its_parameters_and_marks_its_inputs(capsys: pytest.CaptureFixture[str]) -> None:
    lines = shown_lines(passed_arguments=[str(fmu2_model_path())], capsys=capsys)

    assert lines == [
        "Name                       Type           Unit  Start  Description",
        "Float64_fixed_parameter    Real                 0",
        "Float64_tunable_parameter  Real                 0",
        "Float64_continuous_input   Real input           0",
        "Float64_discrete_input     Real input           0",
        "Int32_input                Integer input        0",
        "Boolean_input              Boolean input        false",
        "",
        "6 variables can get a start value.",
        "An input takes a start value only if it is not in the .fmc file.",
        "Set one in the preferences.ini of the simulator:",
        "[fmu]",
        "start_values =",
        "    Float64_fixed_parameter = 0",
    ]


def test_a_word_shows_the_variables_with_it_in_their_name_or_description(capsys: pytest.CaptureFixture[str]) -> None:
    lines = shown_lines(passed_arguments=[str(HOUSE_FMU), "WALL"], capsys=capsys)

    assert shown_names(lines=lines) == ["A_wall", "U_wall"]
    assert "Shown: 2 of 964 variables that can get a start value." in lines


def test_several_words_show_the_variables_that_have_all_of_them(capsys: pytest.CaptureFixture[str]) -> None:
    spring_and_mass_fmu = str(resource_path_file("fmu_v2/test_fmus/Sub1_Linux.fmu"))

    with_one_word = shown_lines(passed_arguments=[spring_and_mass_fmu, "mass"], capsys=capsys)
    with_two_words = shown_lines(passed_arguments=[spring_and_mass_fmu, "mass", "velocity"], capsys=capsys)

    assert shown_names(lines=with_one_word) == ["mass.m", "mass.s", "mass.L", "mass.v"]
    assert shown_names(lines=with_two_words) == ["mass.v"]


def test_words_that_no_variable_has_end_with_the_number_of_all_variables(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code, error_line = error_of(arguments=["parameters", str(HOUSE_FMU), "wall", "insulation"], capsys=capsys)

    assert exit_code == ShutdownManager.FAILED_RUN_EXIT_CODE
    assert error_line == (
        "ecosim parameters: error: No variable has 'wall' and 'insulation' in its name or description. "
        + f"house.fmu has 964 variables that can get a start value. {DEBUG_HINT}"
    )


def test_a_simulator_folder_lists_the_fmu_of_its_ini_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    simulation = write_building_simulation(directory=tmp_path / "building")

    lines = shown_lines(passed_arguments=[str(simulation / "modules" / "house"), "wall"], capsys=capsys)

    assert lines == shown_lines(passed_arguments=[str(HOUSE_FMU), "wall"], capsys=capsys)


@skip_unless_fmpy_loads_the_building_fmus()
def test_the_check_takes_the_shown_example_as_a_start_value(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    simulation = write_building_simulation(directory=tmp_path / "building")
    house = simulation / "modules" / "house"
    example_lines = shown_lines(passed_arguments=[str(house), "wall"], capsys=capsys)[-3:]
    replace_in_file(file=house / "preferences.ini", old="[fmu]", new="\n".join(example_lines))

    assert check_main(passed_arguments=[str(simulation), "--steps", "3"]) == ShutdownManager.SUCCESS_EXIT_CODE


def test_a_folder_without_an_ini_file_is_rejected(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    simulation = write_building_simulation(directory=tmp_path / "building")

    _, error_line = error_of(arguments=["parameters", str(simulation)], capsys=capsys)

    assert error_line == (
        f"ecosim parameters: error: {simulation} has 0 ini files, a simulator folder has one. "
        + f"Pass an .fmu file or a simulator folder like building/modules/house. {DEBUG_HINT}"
    )


def test_a_file_that_does_not_exist_suggests_the_closest_fmu_next_to_it(capsys: pytest.CaptureFixture[str]) -> None:
    missing = HOUSE_FMU.with_name("hous.fmu")

    exit_code, error_line = error_of(arguments=["parameters", str(missing)], capsys=capsys)

    assert exit_code == ShutdownManager.FAILED_RUN_EXIT_CODE
    assert error_line == f"ecosim parameters: error: There is no file {missing}. Did you mean house.fmu? {DEBUG_HINT}"


def test_a_file_that_is_no_fmu_is_rejected(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    broken = tmp_path / "broken.fmu"
    broken.write_text("not a zip file", encoding="utf-8")

    exit_code, error_line = error_of(arguments=["parameters", str(broken)], capsys=capsys)

    assert exit_code == ShutdownManager.FAILED_RUN_EXIT_CODE
    assert error_line == f"ecosim parameters: error: {broken} cannot be read as an FMU: File is not a zip file {DEBUG_HINT}"


def test_an_fmu_without_a_variable_that_can_be_set_says_so(capsys: pytest.CaptureFixture[str]) -> None:
    _, error_line = error_of(arguments=["parameters", str(fmu3_model_path())], capsys=capsys)

    assert error_line == f"ecosim parameters: error: StateSpace.fmu has no variable that can get a start value. {DEBUG_HINT}"
