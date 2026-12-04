from typing import Collection, Mapping

from ecosim_common.config.config_parser import ConfigParser
from ecosim_common.tech.close_name import closest_name, did_you_mean


def unknown_key_warnings_of_ini_file(config_parser: ConfigParser, read_keys: Mapping[str, Collection[str] | None]) -> list[str]:
    """read_keys maps each section to the keys that are read, or to None if it takes any key."""
    return [
        warning
        for section in config_parser.sections()
        for warning in _warnings_of_section(config_parser=config_parser, section=section, read_keys=read_keys)
    ]


def _warnings_of_section(config_parser: ConfigParser, section: str, read_keys: Mapping[str, Collection[str] | None]) -> list[str]:
    file = config_parser.config_file
    if section not in read_keys:
        closest = closest_name(name=section, known_names=read_keys)
        return [f"{file} has the unknown section [{section}]." + ("" if closest is None else f" Did you mean [{closest}]?")]
    keys = read_keys[section]
    if keys is None:
        return []
    return [
        f'{file}: [{section}] has the unknown key "{key}".{did_you_mean(name=key, known_names=keys)}'
        for key in config_parser.options(section)
        if key not in keys
    ]
