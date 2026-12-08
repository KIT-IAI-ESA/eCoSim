import logging
from pathlib import Path

import pytest
from ecosim_common.config.argument_parser import USAGE_ERROR_EXIT_CODE
from ecosim_common.config.config_parser import ConfigParser, ConfigParserException
from ecosim_common.config.database_type import DatabaseType
from ecosim_server.config.cli_arguments import CLIArguments
from ecosim_server.config.server_config import ServerConfig
from ecosim_test_common.resources.config_files import config_file_path, config_file_path_str
from ecosim_test_common.resources.resource_utils import config_parser_for_resource
from tests.data.generate_server_config import generate_server_config_from_file_and_cli_arguments, write_server_config_file


def test_load_relative_paths() -> None:
    config = ServerConfig.of_cli_args(
        CLIArguments(
            passed_arguments=[
                "--server-config",
                str(config_file_path("server_config.ini")),
                "--simulation-config",
                str(config_file_path("simulation.json")),
                "--steps",
                "100",
                "--pace",
                "1.0",
            ],
        ),
    )

    # SERVER
    assert config.server.port == 1234

    # DATABASE
    assert config.database.host == "localhost"
    assert config.database.port == 5432
    assert config.database.username == "postgres"
    assert config.database.password == "integration_test"
    assert config.database.ssl is False


def test_load_absolute_paths() -> None:
    config = ServerConfig.of_cli_args(
        CLIArguments(
            passed_arguments=[
                "--server-config",
                config_file_path_str("server_config.ini"),
                "--simulation-config",
                config_file_path_str("simulation.json"),
                "--steps",
                "100",
                "--pace",
                "1.0",
            ],
        ),
    )

    # SERVER
    assert config.server.port == 1234

    # DATABASE
    assert config.database.host == "localhost"
    assert config.database.port == 5432
    assert config.database.username == "postgres"
    assert config.database.password == "integration_test"
    assert config.database.ssl is False


@pytest.mark.parametrize("ssl", [True, False])
def test_the_ssl_key_of_the_config_file_is_used_without_the_option(
    tmp_path: Path,
    ssl: bool,
) -> None:
    config_file = write_server_config_file(directory=tmp_path, ssl=ssl)

    config = generate_server_config_from_file_and_cli_arguments(config_file=str(config_file))

    assert config.database.ssl is ssl


def test_the_option_false_overrides_a_config_file_that_says_true(tmp_path: Path) -> None:
    config = generate_server_config_from_file_and_cli_arguments(
        config_file=str(write_server_config_file(directory=tmp_path, ssl=True)),
        database_ssl="false",
    )

    assert config.database.ssl is False


def test_the_option_true_overrides_a_config_file_that_says_false(tmp_path: Path) -> None:
    config = generate_server_config_from_file_and_cli_arguments(
        config_file=str(write_server_config_file(directory=tmp_path, ssl=False)),
        database_ssl="true",
    )

    assert config.database.ssl is True


def test_overwrite_port() -> None:
    config = generate_server_config_from_file_and_cli_arguments(port="999")
    assert config.server.port == 999


def test_the_database_type_of_the_config_file_is_used() -> None:
    assert generate_server_config_from_file_and_cli_arguments().database.type is DatabaseType.POSTGRES


def test_the_database_type_can_be_overwritten_to_file() -> None:
    config = generate_server_config_from_file_and_cli_arguments(database_type=DatabaseType.FILE.serialized)

    assert config.database.type is DatabaseType.FILE


def test_the_database_type_can_be_overwritten_to_postgres() -> None:
    config = generate_server_config_from_file_and_cli_arguments(database_type=DatabaseType.POSTGRES.serialized)

    assert config.database.type is DatabaseType.POSTGRES


def test_an_unknown_database_type_fails() -> None:
    with pytest.raises(SystemExit) as exit_info:
        generate_server_config_from_file_and_cli_arguments(database_type="mysql")

    assert exit_info.value.code == USAGE_ERROR_EXIT_CODE


def test_the_default_results_directory_is_used_if_the_config_file_has_none() -> None:
    config = generate_server_config_from_file_and_cli_arguments(database_type=DatabaseType.FILE.serialized)

    assert config.database.directory == Path("simulation_results")


def test_the_results_directory_can_be_overwritten() -> None:
    config = generate_server_config_from_file_and_cli_arguments(database_type=DatabaseType.FILE.serialized, results_directory="/tmp/ecosim_results")

    assert config.database.directory == Path("/tmp/ecosim_results")


def test_the_database_port_option_overrides_an_empty_port_in_the_config_file(tmp_path: Path) -> None:
    config = generate_server_config_from_file_and_cli_arguments(
        config_file=str(write_server_config_file(directory=tmp_path, port="")),
        database_port="5433",
    )

    assert config.database.port == 5433


@pytest.mark.parametrize(
    "database_options",
    [
        {"database_type": DatabaseType.FILE.serialized, "results_directory": "results"},
        {"database_type": DatabaseType.POSTGRES.serialized},
    ],
)
def test_results_from_the_options_log_no_default_of_the_config_file(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    database_options: dict[str, str],
) -> None:
    caplog.set_level(logging.DEBUG, logger="ConfigParser")

    generate_server_config_from_file_and_cli_arguments(config_file=str(write_server_config_file(directory=tmp_path)), **database_options)

    assert [message for message in caplog.messages if "'database." in message] == []


def test_results_as_files_need_no_database_section(tmp_path: Path) -> None:
    server_config_file = tmp_path / "preferences.ini"
    server_config_file.write_text("[server]\nport=1234\n", encoding="utf-8")

    config = generate_server_config_from_file_and_cli_arguments(config_file=str(server_config_file), database_type=DatabaseType.FILE.serialized)

    assert config.database.type is DatabaseType.FILE


def test_results_as_files_do_not_read_the_postgres_keys(tmp_path: Path) -> None:
    server_config_file = tmp_path / "preferences.ini"
    server_config_file.write_text("[server]\nport=1234\n[database]\ntype=file\ndirectory=results\nport=abc\n", encoding="utf-8")

    config = ServerConfig.of_file(file=server_config_file)

    assert config.database.directory == Path("results")


def test_postgres_results_without_a_database_section_show_the_file_and_the_way_to_files(tmp_path: Path) -> None:
    server_config_file = tmp_path / "preferences.ini"
    server_config_file.write_text("[server]\nport=1234\n", encoding="utf-8")

    with pytest.raises(ConfigParserException) as error_info:
        ServerConfig.of_file(file=server_config_file)

    message = str(error_info.value)
    assert message.startswith(f"{server_config_file} ")
    assert message.endswith(". PostgreSQL results need it. To write the results as files, pass --database-type file")


def test_a_missing_postgres_key_keeps_its_section_and_key_for_a_hint(tmp_path: Path) -> None:
    server_config_file = tmp_path / "preferences.ini"
    server_config_file.write_text("[server]\nport=1234\n[database]\nserver=localhost\nport=5432\nssl=false\n", encoding="utf-8")

    with pytest.raises(ConfigParserException) as error_info:
        ServerConfig.of_file(file=server_config_file)

    assert (error_info.value.section, error_info.value.option) == ("database", "username")


def test_a_database_port_that_is_not_a_whole_number_is_not_called_missing(tmp_path: Path) -> None:
    server_config_file = tmp_path / "preferences.ini"
    server_config_file.write_text("[server]\nport=1234\n[database]\nserver=localhost\nport=abc\nssl=false\nusername=x\n", encoding="utf-8")

    with pytest.raises(ConfigParserException) as error_info:
        ServerConfig.of_file(file=server_config_file)

    assert "PostgreSQL results need it" not in str(error_info.value)


def test_a_file_with_every_key_the_reference_lists_for_the_server_gives_no_warning(tmp_path: Path) -> None:
    server_config_file = tmp_path / "preferences.ini"
    server_config_file.write_text(
        "[server]\nhost=localhost\nport=1234\ncommunication_protocol=DASK\n"
        + "[database]\ntype=postgres\ndirectory=results\nserver=localhost\nport=5432\nssl=false\nusername=postgres\npassword=\n",
        encoding="utf-8",
    )

    assert ServerConfig.unknown_key_warnings(config_parser=ConfigParser(server_config_file)) == []


@pytest.mark.parametrize("server_config", ["configs/server_config.ini", "hpc/modules/preferences.ini"])
def test_the_server_configs_of_the_test_resources_have_no_unknown_key(server_config: str) -> None:
    assert ServerConfig.unknown_key_warnings(config_parser=config_parser_for_resource(server_config)) == []


def test_a_misspelled_key_and_a_misspelled_section_are_warned_with_the_name_they_are_close_to(tmp_path: Path) -> None:
    server_config_file = tmp_path / "preferences.ini"
    server_config_file.write_text("[server]\nport=1234\ncomunication_protocol=DASK\n[databse]\ntype=file\n", encoding="utf-8")

    assert ServerConfig.unknown_key_warnings(config_parser=ConfigParser(server_config_file)) == [
        f'{server_config_file}: [server] has the unknown key "comunication_protocol". Did you mean communication_protocol?',
        f"{server_config_file} has the unknown section [databse]. Did you mean [database]?",
    ]


def test_a_misspelled_key_is_logged_as_a_warning_and_the_config_still_loads(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    server_config_file = tmp_path / "preferences.ini"
    server_config_file.write_text("[server]\nport=1234\n[database]\ntype=file\ndirecotry=results\n", encoding="utf-8")

    config = ServerConfig.of_file(file=server_config_file)

    assert config.database.directory == Path("simulation_results")
    assert [record.getMessage() for record in caplog.records if record.name == "ServerConfig" and record.levelno == logging.WARNING] == [
        f'{server_config_file}: [database] has the unknown key "direcotry". Did you mean directory?',
    ]
