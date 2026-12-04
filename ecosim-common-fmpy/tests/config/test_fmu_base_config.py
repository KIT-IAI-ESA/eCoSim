import logging
from pathlib import Path

import pytest
from ecosim_common.config.config_parser import ConfigParser
from ecosim_common_fmpy.config.fmu_base_config import FMUBaseConfig
from ecosim_common_fmpy.tech.read_model_description import read_model_description
from ecosim_test_common.resources.resource_utils import fmu2_model_path, resource_path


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


def test_the_start_values_section_takes_any_name(tmp_path: Path) -> None:
    ini_file = tmp_path / "preferences.ini"
    ini_file.write_text("[fmu]\nfmu_file = [house.fmu]\n[start_values]\nU_wall = 0.3\nzon5R1C.capMas.T = 291.15\n", encoding="utf-8")

    assert FMUBaseConfig.unknown_key_warnings(config_parser=ConfigParser(ini_file)) == []


def test_a_misspelled_key_is_logged_as_a_warning_and_the_config_is_read(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    ini_file = tmp_path / "preferences.ini"
    ini_file.write_text("[server]\nprot = 1234\n[fmu]\nfmu_file = [house.fmu]\n", encoding="utf-8")

    fmu_config = FMUBaseConfig.of_config_parser(config_parser=ConfigParser(ini_file))

    assert fmu_config.fmu_file == tmp_path / "house.fmu"
    assert [record.getMessage() for record in caplog.records if record.levelno == logging.WARNING] == [
        f'{ini_file}: [server] has the unknown key "prot". Did you mean port?',
    ]
