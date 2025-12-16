from argparse import ArgumentTypeError
from datetime import datetime
from pathlib import Path
from typing import Any

from ecosim_common.config.config_parser import ConfigParser
from ecosim_common.tech.close_name import closest_name, did_you_mean
from ecosim_common.tech.json.unknown_json_keys import unknown_key_warnings_of_entries, unknown_key_warnings_of_object

DEFAULT_START_DATE = "2024-01-01T00:00:00.000Z"
TOP_LEVEL_KEYS = ("setup", "simulators", "logical_delays")
SETUP_KEYS = ("delta_t", "time_unit", "steps", "start_date")


def missing_key_problems(
    raw_config: dict[str, Any],
    simulation_config_file: Path,
    has_step_size_override: bool,
    has_steps_override: bool,
) -> list[str]:
    file = simulation_config_file
    problems = [_missing_top_level_key(file=file, key=key) for key in TOP_LEVEL_KEYS if key not in raw_config]
    if isinstance(raw_config.get("setup"), dict):
        problems += _setup_problems(
            file=file,
            setup=raw_config["setup"],
            has_step_size_override=has_step_size_override,
            has_steps_override=has_steps_override,
        )
    return problems + _problems_of_simulators(file=file, simulators=raw_config.get("simulators"))


def simulator_key_problems(raw_config: Any, simulation_config_file: Path) -> list[str]:
    file = simulation_config_file
    if not isinstance(raw_config, dict) or "simulators" not in raw_config:
        return [_missing_top_level_key(file=file, key="simulators")]
    return _problems_of_simulators(file=file, simulators=raw_config["simulators"])


def unknown_key_warnings(raw_config: dict[str, Any], simulation_config_file: Path) -> list[str]:
    file = simulation_config_file
    setup = raw_config["setup"] if isinstance(raw_config["setup"], dict) else {}
    return [
        *unknown_key_warnings_of_object(where=str(file), raw_object=raw_config, read_keys=TOP_LEVEL_KEYS),
        *[_setup_warning(file=file, key=key, setup=setup) for key in setup if key not in SETUP_KEYS],
        *_warnings_of_simulators(file=file, simulators=raw_config["simulators"]),
        *_warnings_of_logical_delays(file=file, logical_delays=raw_config["logical_delays"]),
    ]


def _warnings_of_simulators(file: Path, simulators: Any) -> list[str]:
    if not isinstance(simulators, list):
        return []
    return [
        warning
        for index, simulator in enumerate(simulators)
        if isinstance(simulator, dict)
        for warning in _simulator_warnings(where=f"{file}: {_simulator_name_or_index(simulator=simulator, index=index)}", simulator=simulator)
    ]


def _simulator_warnings(where: str, simulator: dict[str, Any]) -> list[str]:
    interfaces = _entries_of(value=simulator.get("interfaces"))
    connections = [connection for interface in interfaces for connection in _entries_of(value=interface.get("connected_to"))]
    return [
        *unknown_key_warnings_of_object(where=where, raw_object=simulator, read_keys=("name", "model", "interfaces")),
        *_entry_warnings(where=where, entries_by_noun={"interface": interfaces, "connection": connections}),
    ]


def _warnings_of_logical_delays(file: Path, logical_delays: Any) -> list[str]:
    delays = _entries_of(value=logical_delays)
    output_connections = [connection for delay in delays for connection in _entries_of(value=delay.get("output_connections"))]
    return _entry_warnings(where=str(file), entries_by_noun={"logical delay": delays, "output connection": output_connections})


def _entry_warnings(where: str, entries_by_noun: dict[str, list[dict[str, Any]]]) -> list[str]:
    read_keys_by_noun = {
        "interface": ("name", "type", "unit", "description", "required", "connected_to"),
        "connection": ("simulator", "interface", "delay_path"),
        "logical delay": ("delay", "output_connections"),
        "output connection": ("destination_simulator_name", "destination_interface_name", "start_value"),
    }
    # older eCoSim versions chose the stored interfaces with report
    hints_by_noun = {"interface": {"report": "Every input and output goes into the results anyway."}}
    return [
        warning
        for noun, entries in entries_by_noun.items()
        for warning in unknown_key_warnings_of_entries(
            where=where,
            noun=noun,
            entries=entries,
            read_keys=read_keys_by_noun[noun],
            hints=hints_by_noun.get(noun),
        )
    ]


def _setup_warning(file: Path, key: str, setup: dict[str, Any]) -> str:
    starts_at_the_default = closest_name(name=key, known_names=SETUP_KEYS) == "start_date" and "start_date" not in setup
    default = f" Without it the run starts at {datetime.fromisoformat(DEFAULT_START_DATE):%Y-%m-%d %H:%M} UTC." if starts_at_the_default else ""
    return f'{file}: setup has the unknown key "{key}".{did_you_mean(name=key, known_names=SETUP_KEYS)}{default}'


def _entries_of(value: Any) -> list[dict[str, Any]]:
    return [entry for entry in value if isinstance(entry, dict)] if isinstance(value, list) else []


def _problems_of_simulators(file: Path, simulators: Any) -> list[str]:
    if not isinstance(simulators, list):
        return []
    return [problem for index, simulator in enumerate(simulators) for problem in _simulator_problems(file=file, simulator=simulator, index=index)]


def _missing_top_level_key(file: Path, key: str) -> str:
    how_to_add = ' Write "logical_delays": [] if the simulation has none.' if key == "logical_delays" else ""
    return f'{file} has no key "{key}".{how_to_add}'


def _setup_problems(file: Path, setup: dict[str, Any], has_step_size_override: bool, has_steps_override: bool) -> list[str]:
    problems: list[str] = []
    if not has_step_size_override:
        how_to_add = "Set it to the step size in milliseconds or pass --step-size."
        problems += _whole_number_problems(file=file, setup=setup, key="delta_t", how_to_add=how_to_add)
    if not has_steps_override:
        how_to_add = "Set it or pass --steps."
        problems += _whole_number_problems(file=file, setup=setup, key="steps", how_to_add=how_to_add)
    return problems


def _whole_number_problems(file: Path, setup: dict[str, Any], key: str, how_to_add: str) -> list[str]:
    if key not in setup:
        return [f'{file}: setup has no key "{key}". {how_to_add}']
    value = setup[key]
    if isinstance(value, float) and value.is_integer() and value >= 1:
        return []
    try:
        ConfigParser.positive_whole_number(str(value))
    except ArgumentTypeError as error:
        return [f"{file}: setup.{key} {error}."]
    return []


def _simulator_problems(file: Path, simulator: Any, index: int) -> list[str]:
    if not isinstance(simulator, dict):
        return []
    where = _simulator_name_or_index(simulator=simulator, index=index)
    problems = [f'{file}: {where} has no key "{key}".' for key in ("name", "model", "interfaces") if key not in simulator]
    interfaces = simulator.get("interfaces")
    if isinstance(interfaces, list):
        problems += [
            f"{file}: {where}, {problem}"
            for interface_index, interface in enumerate(interfaces)
            for problem in _interface_problems(interface=interface, index=interface_index)
        ]
    return problems


def _simulator_name_or_index(simulator: dict[str, Any], index: int) -> str:
    return f"simulator {simulator['name']}" if "name" in simulator else f"the simulator at index {index}"


def _interface_problems(interface: Any, index: int) -> list[str]:
    if not isinstance(interface, dict):
        return []
    where = f"interface {interface['name']}" if "name" in interface else f"the interface at index {index}"
    return [f'{where} has no key "{key}".' for key in ("name", "type") if key not in interface]
