from __future__ import annotations

from pathlib import Path

from dataclasses import dataclass, field
from typing import ClassVar

from sqlalchemy import URL

from ecosim_common.communication.channel.connection_address import ConnectionAddress
from ecosim_common.communication.communication_protocol import CommunicationProtocol
from ecosim_common.config.config_parser import ConfigParser, ConfigParserException, MissingSectionOrKeyException
from ecosim_common.config.db_config_overwrite import DbConfigOverwrite
from ecosim_common.config.unknown_ini_keys import unknown_key_warnings_of_ini_file
from ecosim_common.tech.logger.global_logger import GlobalLogger
from ecosim_common.tech.logger.logger import ESPLogger
from ecosim_common.tech.optional_access import if_exists
from ecosim_server.config.cli_arguments import CLIArguments, ServerConfigOverride
from ecosim_common.config.database_type import DatabaseType


@dataclass(frozen=True)
class ServerConfig:
    _protocol_version: ClassVar[str] = "2.0"
    logger: ClassVar[ESPLogger] = ESPLogger("ServerConfig")

    server: MainConfig
    database: DatabaseConfig

    @staticmethod
    def of_cli_args(args: CLIArguments) -> ServerConfig:
        return ServerConfig.of_file(
            file=args.server_config(),
            config_override=args.config_overrides(),
            image_renderer_port=args.image_renderer_port(),
            image_renderer_interval=args.image_renderer_interval(),
            db_config_overwrite=args.db_config_overwrite(),
        )

    @staticmethod
    def of_file(
        file: Path,
        config_override: ServerConfigOverride = ServerConfigOverride(
            server_host=None,
            server_port=None,
            communication_protocol=None,
        ),
        image_renderer_port: int | None = None,
        image_renderer_interval: int | None = None,
        db_config_overwrite: DbConfigOverwrite = DbConfigOverwrite(),
    ) -> ServerConfig:
        config = ConfigParser(file)
        for warning in ServerConfig.unknown_key_warnings(config_parser=config):
            ServerConfig.logger.warning("%s", warning)
        return ServerConfig(
            server=MainConfig.of_config_parser(
                config_parser=config,
                config_override=config_override,
                image_renderer_port=image_renderer_port,
                image_renderer_interval=image_renderer_interval,
            ),
            database=DatabaseConfig.from_config(config, db_config_overwrite),
        )

    @staticmethod
    def unknown_key_warnings(config_parser: ConfigParser) -> list[str]:
        read_keys = {
            "server": ("host", "port", "communication_protocol"),
            "database": ("type", "directory", "server", "port", "ssl", "username", "password"),
        }
        return unknown_key_warnings_of_ini_file(config_parser=config_parser, read_keys=read_keys)

    def print_config_for_start_up(self) -> None:
        GlobalLogger.print_values(
            header="SERVER CONFIG",
            value_pairs={
                "Server address": f"{self.server.host}:{self.server.port}",
                **self.server.image_renderer_start_up_values(),
                **self.database.start_up_values(),
            },
        )


@dataclass(frozen=True)
class MainConfig:
    host: str
    port: int
    communication_protocol: CommunicationProtocol
    image_renderer_port: int | None = None
    image_renderer_interval: int | None = None

    @staticmethod
    def of_config_parser(
        config_parser: ConfigParser,
        config_override: ServerConfigOverride = ServerConfigOverride(
            server_host=None,
            server_port=None,
            communication_protocol=None,
        ),
        image_renderer_port: int | None = None,
        image_renderer_interval: int | None = None,
    ) -> MainConfig:
        return MainConfig(
            port=MainConfig._get_port(config_parser, config_override),
            host=config_override.server_host or config_parser.get_string("server", "host", default="localhost"),
            communication_protocol=(
                if_exists(config_override).communication_protocol
                or config_parser.get_enum(CommunicationProtocol, "server", "communication_protocol", CommunicationProtocol.TCP_SOCKET)
            ),
            image_renderer_port=image_renderer_port,
            image_renderer_interval=image_renderer_interval,
        )

    @staticmethod
    def _get_port(
        config: ConfigParser,
        config_override: ServerConfigOverride,
    ) -> int:
        # This method is mainly responsible for getting a meaningful info log if the port is overridden
        if config.contains("server", "port") and config_override.server_port is not None:
            config_port = config.get_int("server", "port")
            ServerConfig.logger.debug(
                "Port was passed as an CLI argument. The port in the config file (%s) is therefore overridden with %s",
                config_port,
                config_override.server_port,
            )
            return config_override.server_port
        if config_override.server_port is not None:
            return config_override.server_port
        if config.contains("server", "port"):
            return config.get_int("server", "port")
        raise Exception(
            "Server port is neither provided by CLI args nor by config file.",
        )

    def connection_address(self) -> ConnectionAddress:
        return ConnectionAddress(
            ip=self.host,
            port=self.port,
        )

    def image_renderer_start_up_values(self) -> dict[str, str]:
        if self.image_renderer_port is None and self.image_renderer_interval is None:
            return {}
        return {
            "Image renderer socket": f"{self.host}:{self.image_renderer_port}" if self.image_renderer_port is not None else "not set",
            "Image renderer interval": f"{self.image_renderer_interval}" if self.image_renderer_interval is not None else "not set",
        }


@dataclass(frozen=True)
class DatabaseConfig:
    _default_directory: ClassVar[Path] = Path("simulation_results")
    _maintenance_database: ClassVar[str] = "postgres"

    host: str
    port: int
    ssl: bool
    drop_existing_schema: bool
    username: str
    password: str = field(repr=False)
    schema: str
    name: str = "sim_control"
    type: DatabaseType = DatabaseType.POSTGRES
    directory: Path = _default_directory

    @classmethod
    def from_config(
        cls,
        config: ConfigParser,
        db_overwrite: DbConfigOverwrite = DbConfigOverwrite(),
    ) -> DatabaseConfig:
        database_type = db_overwrite.type(read_default=lambda: DatabaseType.of(config.get_string("database", "type", DatabaseType.POSTGRES.value)))
        if database_type is DatabaseType.FILE:
            directory = db_overwrite.directory(
                read_default=lambda: Path(config.get_string("database", "directory", DatabaseConfig._default_directory.name)),
            )
            return cls.for_files(directory=directory, drop_existing_schema=db_overwrite.drop_existing_schema(False))
        try:
            return cls._for_postgres(config=config, db_overwrite=db_overwrite)
        except MissingSectionOrKeyException as error:
            raise ConfigParserException(
                f"{error}. PostgreSQL results need it. To write the results as files, pass --database-type file",
                section=error.section,
                option=error.option,
            ) from error

    @classmethod
    def for_files(cls, directory: Path, drop_existing_schema: bool = False) -> DatabaseConfig:
        return cls(
            host="",
            port=0,
            ssl=False,
            drop_existing_schema=drop_existing_schema,
            username="",
            password="",
            schema="sim_control",
            type=DatabaseType.FILE,
            directory=directory,
        )

    @classmethod
    def _for_postgres(cls, config: ConfigParser, db_overwrite: DbConfigOverwrite) -> DatabaseConfig:
        return cls(
            host=db_overwrite.host(default=config.get_string("database", "server")),
            port=db_overwrite.port(read_default=lambda: config.get_int("database", "port")),
            ssl=db_overwrite.ssl(default=config.get_bool("database", "ssl")),
            name=db_overwrite.name(default="sim_control"),
            schema=db_overwrite.schema(default="sim_control"),
            username=db_overwrite.user(
                default=config.get_string("database", "username"),
            ),
            password=db_overwrite.user_password(
                default=config.get_string("database", "password", default=""),
            ),
            drop_existing_schema=db_overwrite.drop_existing_schema(False),
            type=DatabaseType.POSTGRES,
            directory=db_overwrite.directory(read_default=lambda: DatabaseConfig._default_directory),
        )

    def generate_sqlalchemy_db_url(self) -> URL:
        return self._url_of(self.name)

    def generate_sqlalchemy_root_url(self) -> URL:
        return self._url_of(DatabaseConfig._maintenance_database)

    def _url_of(self, database: str) -> URL:
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.username,
            # without a password, libpq looks in PGPASSWORD and the password file
            password=self.password or None,
            host=self.host,
            port=self.port,
            database=database,
            # without it a host that drops packets, or a closed port on Windows, keeps the start waiting
            query={"sslmode": "require" if self.ssl else "disable", "connect_timeout": "10"},
        )

    def start_up_values(self) -> dict[str, str]:
        if self.type == DatabaseType.FILE:
            return {"Results directory": f"{self.directory.absolute()}"}
        return {"Database server": self.server_location(), "Database name": self.name, "Database schema": self.schema}

    def results_location(self) -> str:
        if self.type == DatabaseType.FILE:
            return f"files in {self.directory.absolute()}"
        return f"PostgreSQL database {self.name} on {self.server_location()}, schema {self.schema}"

    def server_location(self) -> str:
        # libpq connects to the local socket for an empty host
        return f"{self.host}:{self.port}" if self.host else f"local port {self.port}"
