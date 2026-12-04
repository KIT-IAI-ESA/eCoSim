import logging
import re
from pathlib import Path

import pytest
from ecosim_common.config.config_parser import ConfigParser
from ecosim_test_common.resources.resource_utils import python_counter_config_path, python_room_config_path

from ecosim_client_python.python_config import PythonConfig


def _python_config_of(directory: Path, model: str) -> PythonConfig:
    ini_file = directory / "preferences.ini"
    ini_file.write_text(f"[python]\nmodel = {model}\n", encoding="utf-8")
    return PythonConfig.of(config_parser=ConfigParser(path=ini_file))


def test_the_model_gives_the_module_the_class_and_the_directory_of_the_ini_file(tmp_path: Path) -> None:
    config = _python_config_of(directory=tmp_path, model="room : Room")

    assert (config.module_name, config.class_name, config.directory) == ("room", "Room", tmp_path)


@pytest.mark.parametrize("model", ["room", "room:", ":Room", ".room:Room"])
def test_a_model_without_a_module_and_a_class_says_how_to_write_it(tmp_path: Path, model: str) -> None:
    expected_message = f"{tmp_path / 'preferences.ini'}: model in [python] needs a module and a class like room:Room, not '{model}'"

    with pytest.raises(ValueError, match=re.escape(expected_message)):
        _python_config_of(directory=tmp_path, model=model)


@pytest.mark.parametrize("ini_file", [python_room_config_path(), python_counter_config_path()], ids=lambda file: file.parent.name)
def test_the_python_client_configs_of_the_test_resources_have_no_unknown_key(ini_file: Path) -> None:
    assert PythonConfig.unknown_key_warnings(config_parser=ConfigParser(path=ini_file)) == []


def test_a_misspelled_key_is_logged_as_a_warning_and_the_config_is_read(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    ini_file = tmp_path / "preferences.ini"
    ini_file.write_text("[python]\nmodel = room:Room\nmodle = room:Rom\n", encoding="utf-8")

    config = PythonConfig.of(config_parser=ConfigParser(path=ini_file))

    assert config.model_reference == "room:Room"
    assert [record.getMessage() for record in caplog.records if record.levelno == logging.WARNING] == [
        f'{ini_file}: [python] has the unknown key "modle". Did you mean model?',
    ]
