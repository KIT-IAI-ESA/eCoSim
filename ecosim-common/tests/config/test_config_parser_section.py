from pathlib import Path

import pytest
from ecosim_common.config.config_parser import ConfigParser, ConfigParserException


def test_a_section_keeps_the_case_of_its_keys(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[database]\nType = file\nDirectory = results\n", encoding="utf-8")

    assert ConfigParser(file).get_section("database") == {"Type": "file", "Directory": "results"}


def test_the_keys_of_a_section_are_listed_in_lower_case(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[simulator]\nsimulator_name = house\nModelName = house\n", encoding="utf-8")

    assert ConfigParser(file).options("simulator") == ["simulator_name", "modelname"]


def test_a_missing_section_has_no_keys(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[simulator]\nsimulator_name = house\n", encoding="utf-8")

    assert ConfigParser(file).get_section("database") == {}
    assert ConfigParser(file).options("database") == []


def test_two_keys_that_differ_only_in_case_show_the_file_the_key_and_the_line(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[database]\nType = postgres\ntype = file\n", encoding="utf-8")

    with pytest.raises(ConfigParserException) as error:
        ConfigParser(file)

    assert str(error.value) == f"{file} has the key type twice in [database], the second time in line 3. Keys are not case-sensitive."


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
