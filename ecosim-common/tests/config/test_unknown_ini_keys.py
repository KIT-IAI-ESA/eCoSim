from pathlib import Path

from ecosim_common.config.config_parser import ConfigParser
from ecosim_common.config.unknown_ini_keys import unknown_key_warnings_of_ini_file

READ_KEYS = {"server": ("host", "port"), "database": ("type", "directory"), "start_values": None}


def _config_parser_of(directory: Path, text: str) -> ConfigParser:
    file = directory / "preferences.ini"
    file.write_text(text, encoding="utf-8")
    return ConfigParser(file)


def test_the_sections_and_keys_that_are_read_give_no_warning(tmp_path: Path) -> None:
    config_parser = _config_parser_of(directory=tmp_path, text="[server]\nport = 1234\n[database]\ntype = file\ndirectory = results\n")

    assert unknown_key_warnings_of_ini_file(config_parser=config_parser, read_keys=READ_KEYS) == []


def test_a_key_written_in_another_case_gives_no_warning(tmp_path: Path) -> None:
    config_parser = _config_parser_of(directory=tmp_path, text="[server]\nPort = 1234\n")

    assert unknown_key_warnings_of_ini_file(config_parser=config_parser, read_keys=READ_KEYS) == []


def test_an_unknown_key_is_warned_with_its_section_and_the_key_it_is_close_to(tmp_path: Path) -> None:
    config_parser = _config_parser_of(directory=tmp_path, text="[server]\nport = 1234\n[database]\ntpye = postgres\nschema = run_2\n")

    assert unknown_key_warnings_of_ini_file(config_parser=config_parser, read_keys=READ_KEYS) == [
        f'{config_parser.config_file}: [database] has the unknown key "tpye". Did you mean type?',
        f'{config_parser.config_file}: [database] has the unknown key "schema".',
    ]


def test_an_unknown_section_is_warned_once_with_the_section_it_is_close_to(tmp_path: Path) -> None:
    config_parser = _config_parser_of(directory=tmp_path, text="[server]\nport = 1234\n[databse]\ntype = file\ndirectory = results\n[notes]\n")

    assert unknown_key_warnings_of_ini_file(config_parser=config_parser, read_keys=READ_KEYS) == [
        f"{config_parser.config_file} has the unknown section [databse]. Did you mean [database]?",
        f"{config_parser.config_file} has the unknown section [notes].",
    ]


def test_a_section_that_takes_any_key_gives_no_warning(tmp_path: Path) -> None:
    config_parser = _config_parser_of(directory=tmp_path, text="[start_values]\nU_wall = 0.3\nzon5R1C.capMas.T = 291.15\n")

    assert unknown_key_warnings_of_ini_file(config_parser=config_parser, read_keys=READ_KEYS) == []
