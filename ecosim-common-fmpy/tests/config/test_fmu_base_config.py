import logging
from pathlib import Path

import pytest
from ecosim_common.config.config_parser import ConfigParser
from ecosim_common_fmpy.config.fmu_base_config import FMUBaseConfig
from ecosim_common_fmpy.tech.read_model_description import read_model_description
from ecosim_test_common.resources.resource_utils import fmu2_model_path, resource_path
from ecosim_test_common.test_data.generate_changed_fmu import generate_fmu_with_renamed_variable
from ecosim_test_common.test_data.spy_fmu_instance import SpyFMUInstance


def test_the_written_fmu_section_reads_back_the_same_fmu_file(tmp_path: Path) -> None:
    fmu_config = FMUBaseConfig(fmu_file=tmp_path / "house.fmu")
    (tmp_path / "preferences.ini").write_text(fmu_config.as_string())

    assert FMUBaseConfig.of_config_parser(config_parser=ConfigParser(tmp_path / "preferences.ini")) == fmu_config


def test_the_missing_interfaces_are_the_inputs_and_outputs_the_fmu_does_not_have() -> None:
    missing = FMUBaseConfig.missing_interfaces(
        model_description=read_model_description(file=fmu2_model_path()),
        input_names=["Float64_continuous_input", "missing_input"],
        output_names=["Float64_continuous_output", "missing_output"],
    )

    assert missing == (["missing_input"], ["missing_output"])


@pytest.mark.parametrize(
    "ini_file",
    [file for file in sorted(resource_path().rglob("*.ini")) if "fmu" in ConfigParser(file).sections()],
    ids=lambda file: str(file.relative_to(resource_path())),
)
def test_the_fmu_client_configs_of_the_test_resources_have_no_unknown_key(ini_file: Path) -> None:
    assert FMUBaseConfig.unknown_key_warnings(config_parser=ConfigParser(ini_file)) == []


def test_the_start_values_are_the_indented_lines_below_their_key(tmp_path: Path) -> None:
    ini_file = tmp_path / "preferences.ini"
    start_values = "start_values =\n    U_wall = 0.3\n\n    # the temperature of the thermal mass\n    zon5R1C.capMas.T = 291.15\n"
    ini_file.write_text(f"[fmu]\nfmu_file = [house.fmu]\n{start_values}", encoding="utf-8")

    fmu_config = FMUBaseConfig.of_config_parser(config_parser=ConfigParser(ini_file))

    assert fmu_config.start_value_texts == {"U_wall": "0.3", "zon5R1C.capMas.T": "291.15"}


def test_the_start_values_key_gives_no_warning(tmp_path: Path) -> None:
    ini_file = tmp_path / "preferences.ini"
    ini_file.write_text("[fmu]\nfmu_file = [house.fmu]\nstart_values =\n    U_wall = 0.3\n", encoding="utf-8")

    assert FMUBaseConfig.unknown_key_warnings(config_parser=ConfigParser(ini_file)) == []


def test_start_values_that_differ_only_in_case_reach_the_fmu_under_their_own_names(tmp_path: Path) -> None:
    fmu_file = generate_fmu_with_renamed_variable(
        fmu_file=fmu2_model_path(),
        directory=tmp_path,
        old_name="Float64_fixed_parameter",
        new_name="float64_tunable_parameter",
    )
    ini_file = tmp_path / "preferences.ini"
    start_values = "start_values =\n    Float64_tunable_parameter = 2.5\n    float64_tunable_parameter = 1.5\n"
    ini_file.write_text(f"[fmu]\nfmu_file = [{fmu_file.name}]\n{start_values}", encoding="utf-8")
    fmu_instance = SpyFMUInstance()

    fmu_config = FMUBaseConfig.of_config_parser(config_parser=ConfigParser(ini_file))
    fmu_config.start_values(model_description=read_model_description(file=fmu_file), input_names=[]).set_on(fmu_instance)

    # Float64_tunable_parameter has the value reference 6, the renamed parameter 5
    assert fmu_instance.start_calls == ["setReal [6] [2.5]", "setReal [5] [1.5]"]


def test_a_start_value_without_the_indent_stops_the_client(tmp_path: Path) -> None:
    ini_file = tmp_path / "preferences.ini"
    ini_file.write_text("[fmu]\nfmu_file = [house.fmu]\nstart_values =\nU_wall = 0.3\n", encoding="utf-8")

    expected = r'\[fmu\] has the unknown key "u_wall"\. A key that is supposed to be a start value has to be indented below start_values\.$'
    with pytest.raises(ValueError, match=expected):
        FMUBaseConfig.of_config_parser(config_parser=ConfigParser(ini_file))


def test_every_start_value_without_the_indent_is_named(tmp_path: Path) -> None:
    ini_file = tmp_path / "preferences.ini"
    ini_file.write_text("[fmu]\nfmu_file = [house.fmu]\nstart_values =\nU_wall = 0.3\nT_start = 291.15\n", encoding="utf-8")

    with pytest.raises(ValueError, match=r'\[fmu\] has the unknown keys "u_wall", "t_start"\. A key that is supposed'):
        FMUBaseConfig.of_config_parser(config_parser=ConfigParser(ini_file))


def test_an_empty_start_values_key_gives_no_start_values(tmp_path: Path) -> None:
    ini_file = tmp_path / "preferences.ini"
    ini_file.write_text("[fmu]\nfmu_file = [house.fmu]\nstart_values =\n", encoding="utf-8")

    assert FMUBaseConfig.of_config_parser(config_parser=ConfigParser(ini_file)).start_value_texts == {}


def test_a_misspelled_key_is_logged_as_a_warning_and_the_config_is_read(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    ini_file = tmp_path / "preferences.ini"
    ini_file.write_text("[server]\nprot = 1234\n[fmu]\nfmu_file = [house.fmu]\n", encoding="utf-8")

    fmu_config = FMUBaseConfig.of_config_parser(config_parser=ConfigParser(ini_file))

    assert fmu_config.fmu_file == tmp_path / "house.fmu"
    assert [record.getMessage() for record in caplog.records if record.levelno == logging.WARNING] == [
        f'{ini_file}: [server] has the unknown key "prot". Did you mean port?',
    ]
