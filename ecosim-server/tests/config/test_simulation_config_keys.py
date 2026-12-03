import logging
from pathlib import Path
from typing import Any

import pytest
from ecosim_server.config.simulation_config import SimulationConfig
from ecosim_common.tech.json.read_json_file import read_json_file
from ecosim_server.config.simulation_config_keys import missing_key_problems, simulator_key_problems, unknown_key_warnings
from ecosim_test_common.resources.resource_utils import resource_path
from ecosim_test_common.test_data.generate_simulation_file import config_file, create_input, create_logical_delay, create_output, create_simulator

FILE = Path("server/simulation.json")


def _a_complete_config() -> dict[str, Any]:
    weather = create_simulator("weather", create_output("T_out"))
    house = create_simulator("house", create_input("T_out", simulator="0", interface="T_out"))
    return {"setup": {"delta_t": "900000", "steps": 96}, "simulators": [weather, house], "logical_delays": []}


def test_a_complete_config_has_no_problems() -> None:
    assert (
        missing_key_problems(raw_config=_a_complete_config(), simulation_config_file=FILE, has_step_size_override=False, has_steps_override=False)
        == []
    )


def test_a_simulator_without_a_name_is_named_by_its_index() -> None:
    raw_config = {**_a_complete_config(), "simulators": [{"model": "weather", "interfaces": []}]}

    assert missing_key_problems(raw_config=raw_config, simulation_config_file=FILE, has_step_size_override=False, has_steps_override=False) == [
        f'{FILE}: the simulator at index 0 has no key "name".',
    ]


def test_every_missing_key_is_listed_with_the_file() -> None:
    raw_config: dict[str, Any] = {"simulators": []}

    assert missing_key_problems(raw_config=raw_config, simulation_config_file=FILE, has_step_size_override=False, has_steps_override=True) == [
        f'{FILE} has no key "setup".',
        f'{FILE} has no key "logical_delays". Write "logical_delays": [] if the simulation has none.',
    ]


@pytest.mark.parametrize("key", ["delta_t", "steps"])
def test_a_delta_t_or_a_number_of_steps_below_1_is_a_problem_with_its_value(key: str) -> None:
    raw_config = {**_a_complete_config(), "setup": {"delta_t": "900000", "steps": 96, key: 0}}

    (problem,) = missing_key_problems(raw_config=raw_config, simulation_config_file=FILE, has_step_size_override=False, has_steps_override=False)

    assert problem.startswith(f"{FILE}: setup.{key} ")
    assert "'0'" in problem


def test_a_missing_delta_t_says_how_to_set_the_step_size() -> None:
    raw_config = {**_a_complete_config(), "setup": {}}

    assert missing_key_problems(raw_config=raw_config, simulation_config_file=FILE, has_step_size_override=False, has_steps_override=True) == [
        f'{FILE}: setup has no key "delta_t". Set it to the step size in milliseconds or pass --step-size.',
    ]


def test_a_delta_t_written_with_a_zero_fraction_is_a_whole_number() -> None:
    raw_config = {**_a_complete_config(), "setup": {"delta_t": 900000.0}}

    assert missing_key_problems(raw_config=raw_config, simulation_config_file=FILE, has_step_size_override=False, has_steps_override=True) == []


def test_a_simulator_and_an_interface_with_a_missing_key_are_listed() -> None:
    house = create_simulator("house", {"name": "T_out"})
    del house["model"]
    raw_config = {**_a_complete_config(), "simulators": [house]}

    assert missing_key_problems(raw_config=raw_config, simulation_config_file=FILE, has_step_size_override=False, has_steps_override=True) == [
        f'{FILE}: simulator house has no key "model".',
        f'{FILE}: simulator house, interface T_out has no key "type".',
    ]


def test_the_results_need_only_the_simulators_and_their_interfaces() -> None:
    assert simulator_key_problems(raw_config={"simulators": _a_complete_config()["simulators"]}, simulation_config_file=FILE) == []
    assert simulator_key_problems(raw_config={"setup": {}}, simulation_config_file=FILE) == [f'{FILE} has no key "simulators".']


def test_every_key_that_the_loader_reads_is_known() -> None:
    sender = create_simulator("sender", {**create_output("sent"), "unit": "K", "description": "", "required": "false"})
    receiver = create_simulator("receiver", create_input("delayed", simulator="0", interface="sent", delay_path=["1"]))
    raw_config = {
        "setup": {"delta_t": "900000", "steps": 96, "start_date": "2023-01-01T00:00:00.000Z"},
        "simulators": [sender, receiver],
        "logical_delays": [create_logical_delay("receiver", "delayed")],
    }

    assert unknown_key_warnings(raw_config=raw_config, simulation_config_file=FILE) == []


@pytest.mark.parametrize("file", sorted(resource_path().rglob("simulation*.json")), ids=lambda file: str(file.relative_to(resource_path())))
def test_the_simulation_configs_of_the_test_resources_have_no_unknown_key(file: Path) -> None:
    assert unknown_key_warnings(raw_config=read_json_file(file=file), simulation_config_file=file) == []


def test_a_misspelled_start_date_is_a_warning_with_the_default_start() -> None:
    raw_config = {**_a_complete_config(), "setup": {"delta_t": "900000", "start-date": "2023-01-01T00:00:00.000Z"}}

    assert unknown_key_warnings(raw_config=raw_config, simulation_config_file=FILE) == [
        f'{FILE}: setup has the unknown key "start-date". Did you mean start_date? Without it the run starts at 2024-01-01 00:00 UTC.',
    ]


def test_a_misspelled_start_date_next_to_start_date_gets_no_default_start() -> None:
    raw_config = {
        **_a_complete_config(),
        "setup": {"delta_t": "900000", "start_date": "2023-01-01T00:00:00.000Z", "start-date": "2023-06-01T00:00:00.000Z"},
    }

    (warning,) = unknown_key_warnings(raw_config=raw_config, simulation_config_file=FILE)

    assert warning.endswith("Did you mean start_date?")


def test_an_unknown_key_is_warned_once_per_simulator_with_the_number_of_entries_that_have_it() -> None:
    weather = create_simulator("weather", {**create_output("T_out"), "shortname": "T"}, {**create_output("wind"), "shortname": "v"})
    raw_config = {**_a_complete_config(), "simulators": [weather], "comment": "first try"}

    assert unknown_key_warnings(raw_config=raw_config, simulation_config_file=FILE) == [
        f'{FILE} has the unknown key "comment".',
        f'{FILE}: simulator weather: 2 interfaces have the unknown key "shortname".',
    ]


def test_the_same_unknown_key_in_two_simulators_is_warned_for_each_of_them() -> None:
    weather = create_simulator("weather", {**create_output("T_out"), "shortname": "T"})
    house = create_simulator("house", {**create_input("T_out", simulator="0", interface="T_out", interfce="T_out"), "shortname": "T"})
    raw_config = {**_a_complete_config(), "simulators": [weather, house]}

    assert unknown_key_warnings(raw_config=raw_config, simulation_config_file=FILE) == [
        f'{FILE}: simulator weather: 1 interface has the unknown key "shortname".',
        f'{FILE}: simulator house: 1 interface has the unknown key "shortname".',
        f'{FILE}: simulator house: 1 connection has the unknown key "interfce". Did you mean interface?',
    ]


def test_an_unknown_key_of_a_simulator_is_warned_with_the_name_of_the_simulator() -> None:
    weather = {**create_simulator("weather", create_output("T_out")), "modle": "weather.fmu"}
    raw_config = {**_a_complete_config(), "simulators": [weather]}

    assert unknown_key_warnings(raw_config=raw_config, simulation_config_file=FILE) == [
        f'{FILE}: simulator weather has the unknown key "modle". Did you mean model?',
    ]


@pytest.mark.parametrize("simulators", ["weather", ["weather"]])
def test_simulators_that_are_not_a_list_of_objects_give_no_unknown_key_warning(simulators: Any) -> None:
    raw_config = {**_a_complete_config(), "simulators": simulators}

    assert unknown_key_warnings(raw_config=raw_config, simulation_config_file=FILE) == []


def test_an_unknown_key_of_a_logical_delay_or_its_output_connection_is_warned_with_the_file_only() -> None:
    delay = {**create_logical_delay("house", "T_out"), "dely": "2"}
    delay["output_connections"][0]["start_valu"] = "20.0"
    raw_config = {**_a_complete_config(), "logical_delays": [delay]}

    assert unknown_key_warnings(raw_config=raw_config, simulation_config_file=FILE) == [
        f'{FILE}: 1 logical delay has the unknown key "dely". Did you mean delay?',
        f'{FILE}: 1 output connection has the unknown key "start_valu". Did you mean start_value?',
    ]


def test_report_of_older_versions_is_warned_with_the_note_that_every_interface_is_stored() -> None:
    weather = create_simulator("weather", {**create_output("T_out"), "report": "false"})
    raw_config = {**_a_complete_config(), "simulators": [weather]}

    assert unknown_key_warnings(raw_config=raw_config, simulation_config_file=FILE) == [
        f'{FILE}: simulator weather: 1 interface has the unknown key "report". Every input and output goes into the results anyway.',
    ]


def test_a_misspelled_key_is_warned_also_when_the_config_then_fails_to_load(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    house = create_simulator("house", {"name": "T_out", "type": "Input", "connected-to": [{"simulator": "0", "interface": "T_out"}]})
    file = config_file(tmp_path, create_simulator("weather", create_output("T_out")), house)

    with pytest.raises(RuntimeError, match="the input has no connection in connected_to"):
        SimulationConfig.of_config_file_and_params(simulation_config_file=file, steps=1)

    (warning,) = [record.getMessage() for record in caplog.records if record.name == "SimulationConfig" and record.levelno == logging.WARNING]
    assert '"connected-to"' in warning
