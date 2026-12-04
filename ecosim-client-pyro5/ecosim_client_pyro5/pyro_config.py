from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ecosim_common.client.config.client_config import ClientConfig, SimpleClientConfig
from ecosim_common.config.config_parser import ConfigParser


@dataclass(kw_only=True)
class PyroConfig:
    config_file: Path
    host: str
    port: str
    object_name: str

    @staticmethod
    def of(
        config_parser: ConfigParser,
    ) -> PyroConfig:
        for warning in PyroConfig.unknown_key_warnings(config_parser=config_parser):
            ClientConfig.logger.warning("%s", warning)
        return PyroConfig(
            config_file=config_parser.config_file,
            host=config_parser.get_string("pyro", "pyro_host"),
            port=config_parser.get_string("pyro", "pyro_port"),
            object_name=config_parser.get_string("pyro", "pyro_object_name"),
        )

    @staticmethod
    def unknown_key_warnings(config_parser: ConfigParser) -> list[str]:
        client_type_keys = {"pyro": ("pyro_host", "pyro_port", "pyro_object_name")}
        return SimpleClientConfig.unknown_ini_key_warnings(config_parser=config_parser, client_type_keys=client_type_keys)
