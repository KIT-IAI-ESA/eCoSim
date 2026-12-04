from pathlib import Path

import pytest
from ecosim_common.config.config_parser import ConfigParser, ConfigParserException


def test_a_section_keeps_the_case_of_its_keys(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[start_values]\nU_wall = 0.3\nzon5R1C.capMas.T = 291.15\n", encoding="utf-8")

    assert ConfigParser(file).get_section("start_values") == {"U_wall": "0.3", "zon5R1C.capMas.T": "291.15"}


def test_the_keys_of_a_section_are_listed_in_lower_case(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[simulator]\nsimulator_name = house\nModelName = house\n", encoding="utf-8")

    assert ConfigParser(file).options("simulator") == ["simulator_name", "modelname"]


def test_a_missing_section_has_no_keys(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[simulator]\nsimulator_name = house\n", encoding="utf-8")

    assert ConfigParser(file).get_section("start_values") == {}
    assert ConfigParser(file).options("start_values") == []


@pytest.mark.parametrize(
    ("start_values", "line"),
    [
        pytest.param("", 3, id="no start values"),
        pytest.param("[start_values]\nU_wall = 0.3\nu_wall = 0.4\nU_WALL = 0.5\n", 7, id="start values that differ only in case"),
    ],
)
def test_two_keys_that_differ_only_in_case_show_the_file_the_key_and_the_line(tmp_path: Path, start_values: str, line: int) -> None:
    file = tmp_path / "config.ini"
    file.write_text(start_values + "[database]\nType = postgres\ntype = file\n", encoding="utf-8")

    with pytest.raises(ConfigParserException) as error:
        ConfigParser(file)

    assert str(error.value) == f"{file} has the key type twice in [database], the second time in line {line}. Keys are not case-sensitive."


@pytest.mark.parametrize(
    "start_values",
    [
        pytest.param("", id="no start values"),
        pytest.param("[start_values]\nU_wall = 0.3\nu_wall = 0.4\nU_WALL = 0.5\n", id="start values that differ only in case"),
    ],
)
def test_a_key_written_in_another_case_is_found(tmp_path: Path, start_values: str) -> None:
    file = tmp_path / "config.ini"
    file.write_text(start_values + "[database]\nType = postgres\n", encoding="utf-8")

    assert ConfigParser(file).get_string(section="database", option="type") == "postgres"


def test_start_values_that_differ_only_in_case_are_both_kept(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[start_values]\nU_wall = 0.3\nu_wall = 0.4\n", encoding="utf-8")

    assert ConfigParser(file).get_section("start_values") == {"U_wall": "0.3", "u_wall": "0.4"}


def test_the_same_start_value_twice_shows_the_file_the_name_and_the_line(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[start_values]\nU_wall = 0.3\nU_wall = 0.4\n", encoding="utf-8")

    with pytest.raises(ConfigParserException) as error:
        ConfigParser(file).get_section("start_values")

    assert str(error.value) == f"{file} has the key U_wall twice in [start_values], the second time in line 3"


def test_the_error_of_a_missing_key_has_its_section_and_key(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[simulator]\nsimulator_name = house\n", encoding="utf-8")

    with pytest.raises(ConfigParserException) as error:
        ConfigParser(file).get_string(section="simulator", option="model_name")

    assert error.value.section == "simulator"
    assert error.value.option == "model_name"


def test_the_error_of_a_missing_section_has_the_section_and_no_key(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[Simulator]\nsimulator_name = house\n", encoding="utf-8")

    with pytest.raises(ConfigParserException) as error:
        ConfigParser(file).get_string(section="simulator", option="simulator_name")

    assert error.value.section == "simulator"
    assert error.value.option is None
