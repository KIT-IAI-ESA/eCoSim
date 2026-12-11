import logging
import os
import signal
import socket
import subprocess
import sys
import time
from contextlib import redirect_stdout
from importlib.metadata import version
from pathlib import Path

import pytest
from ecosim_common.config.argument_parser import USAGE_ERROR_EXIT_CODE
from ecosim.command import wordmark
from ecosim.run.run_command import main
from ecosim_common.tech.port_utils import get_free_port
from ecosim_common.tech.shutdown_manager import ShutdownManager
from ecosim_common.tech.terminal_style import TerminalStyle
from ecosim_test_common.test_data.building_simulation import BUILDING_SIMULATORS, skip_unless_fmpy_loads_the_building_fmus, write_building_simulation
from ecosim_test_common.test_data.fake_stream import FakeStream

from tests.command_errors import error_of
from tests.simulation_changes import add_room_simulator, change_json_file, interface_named, rename_simulator, replace_in_file

pytestmark = skip_unless_fmpy_loads_the_building_fmus()


@pytest.fixture
def simulation(tmp_path: Path) -> Path:
    return write_building_simulation(directory=tmp_path / "building")


def run_directories(simulation: Path) -> list[Path]:
    return sorted((simulation / "results").iterdir())


def line_count(file: Path) -> int:
    return len(file.read_text(encoding="utf-8").splitlines())


def log_file_names(run_directory: Path) -> list[str]:
    return sorted(log_file.name for log_file in (run_directory / "logs").iterdir())


def test_the_building_simulation_runs_to_the_end_and_writes_results_and_logs(simulation: Path) -> None:
    assert main(passed_arguments=[str(simulation), "--steps", "10"]) == ShutdownManager.SUCCESS_EXIT_CODE

    [run_directory] = run_directories(simulation=simulation)
    assert [line_count(file=run_directory / f"module_{name}.jsonl") for name in BUILDING_SIMULATORS] == [10, 10, 10]
    assert log_file_names(run_directory=run_directory) == ["house#house.log", "occupancy#occupancy.log", "server.log", "weather#weather.log"]


def test_a_run_in_a_terminal_starts_with_the_name_and_the_version(simulation: Path) -> None:
    terminal = FakeStream(is_a_terminal=True)

    with redirect_stdout(terminal):
        main(passed_arguments=[str(simulation), "--steps", "2"])

    name_and_version = f"{wordmark(style=TerminalStyle.of_stream(stream=terminal))} {version('ecosim-cli')}"
    assert terminal.getvalue().splitlines()[:3] == [name_and_version, "", "Checked building: 3 simulators, no problems."]


def test_a_run_in_a_terminal_ends_with_finished_in_green(simulation: Path) -> None:
    terminal = FakeStream(is_a_terminal=True)

    with redirect_stdout(terminal):
        main(passed_arguments=[str(simulation), "--steps", "2"])

    # the rule of the command, a terminal without colours gets none here either
    style = TerminalStyle.of_stream(stream=terminal)
    assert terminal.getvalue().splitlines()[-2].startswith(f"{style.green('Finished')} after ")


def test_a_run_whose_output_is_no_terminal_starts_with_the_check(simulation: Path, capsys: pytest.CaptureFixture[str]) -> None:
    main(passed_arguments=[str(simulation), "--steps", "2"])

    assert capsys.readouterr().out.splitlines()[0] == "Checked building: 3 simulators, no problems."


def test_the_tmp_directory_of_a_run_is_removed_at_its_end(simulation: Path) -> None:
    main(passed_arguments=[str(simulation), "--steps", "2"])

    [run_directory] = run_directories(simulation=simulation)
    assert not (run_directory / "tmp").exists()


def test_a_tmp_directory_that_was_in_the_results_directory_before_the_run_is_kept(simulation: Path, tmp_path: Path) -> None:
    notes = tmp_path / "out" / "tmp" / "notes.txt"
    notes.parent.mkdir(parents=True)
    notes.write_text("my notes", encoding="utf-8")

    main(passed_arguments=[str(simulation), "--steps", "2", "--results", str(tmp_path / "out")])

    assert notes.read_text(encoding="utf-8") == "my notes"


def test_a_second_run_does_not_append_to_the_first(simulation: Path) -> None:
    main(passed_arguments=[str(simulation), "--steps", "10"])

    main(passed_arguments=[str(simulation), "--steps", "5"])

    assert [line_count(file=run_directory / "module_house.jsonl") for run_directory in run_directories(simulation=simulation)] == [10, 5]


def test_a_misspelled_key_of_the_server_config_is_a_warning_of_the_check_and_the_run_goes_on(
    simulation: Path,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    replace_in_file(file=simulation / "server" / "preferences.ini", old="[database]\n", new="[database]\ntpye=postgres\n")

    assert main(passed_arguments=[str(simulation), "--steps", "2"]) == ShutdownManager.SUCCESS_EXIT_CODE

    lines = capsys.readouterr().out.splitlines()
    assert lines[lines.index("Warnings:") + 1].endswith('[database] has the unknown key "tpye". Did you mean type?')
    # a warning that the command logs itself would be one more line on stderr
    assert [record.getMessage() for record in caplog.records if record.levelno >= logging.WARNING] == []


def test_a_misspelled_input_stops_the_run_within_seconds_and_shows_the_client(simulation: Path, capsys: pytest.CaptureFixture[str]) -> None:
    change_json_file(
        file=simulation / "server" / "simulation.json",
        change=lambda config: interface_named(simulator=config["simulators"][0], name="weatherBus_TDryBul").update(name="weatherBus_TDryBull"),
    )
    started_at = time.monotonic()

    assert main(passed_arguments=[str(simulation), "--steps", "100", "--no-check"]) == ShutdownManager.FAILED_RUN_EXIT_CODE

    assert time.monotonic() - started_at < 20
    assert "house#house stopped with exit code 1." in capsys.readouterr().out


def test_a_run_without_its_length_is_a_usage_error(simulation: Path, capsys: pytest.CaptureFixture[str]) -> None:
    exit_code, error_line = error_of(arguments=["run", str(simulation)], capsys=capsys)

    assert exit_code == USAGE_ERROR_EXIT_CODE
    assert error_line == (
        'ecosim run: error: set the length of the run with --steps or --duration, or add "steps" to setup in '
        + f"{simulation / 'server' / 'simulation.json'}"
    )


def test_a_duration_with_a_wrong_step_size_in_the_setup_is_a_problem_of_delta_t(simulation: Path, capsys: pytest.CaptureFixture[str]) -> None:
    change_json_file(file=simulation / "server" / "simulation.json", change=lambda config: config["setup"].update(delta_t="abc"))

    assert main(passed_arguments=[str(simulation), "--duration", "1d"]) == ShutdownManager.FAILED_RUN_EXIT_CODE

    [problem] = [line for line in capsys.readouterr().out.splitlines() if line.startswith(f"  {simulation}")]
    assert "setup.delta_t" in problem


def test_a_port_in_use_is_a_usage_error(simulation: Path, capsys: pytest.CaptureFixture[str]) -> None:
    port = get_free_port()
    with socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM) as listener:
        listener.bind(("localhost", port))
        listener.listen()

        exit_code, error_line = error_of(arguments=["run", str(simulation), "--steps", "2", "--port", str(port)], capsys=capsys)

    assert exit_code == USAGE_ERROR_EXIT_CODE
    assert error_line == f"ecosim run: error: localhost:{port} is in use. Leave out --port to get a free one"


@pytest.mark.skipif(sys.platform == "win32", reason="Windows may refuse exclusive use of a port right after a connection on it closed")
def test_a_run_takes_a_port_that_a_closed_connection_just_used(simulation: Path) -> None:
    port = get_free_port()
    with socket.create_server(("localhost", port)) as listener, socket.create_connection(listener.getsockname()):
        connection, _ = listener.accept()
        # the end that closes first keeps the port for a while
        connection.close()

    assert main(passed_arguments=[str(simulation), "--steps", "2", "--port", str(port)]) == ShutdownManager.SUCCESS_EXIT_CODE


def test_a_results_directory_with_a_run_is_not_run_into_again(simulation: Path, capsys: pytest.CaptureFixture[str]) -> None:
    results = simulation / "results" / "first"
    results.mkdir(parents=True)
    (results / "simulation_state.jsonl").touch()

    exit_code, error_line = error_of(arguments=["run", str(simulation), "--steps", "2", "--results", str(results)], capsys=capsys)

    assert exit_code == USAGE_ERROR_EXIT_CODE
    assert error_line == (
        f"ecosim run: error: {results} already contains the results of a run. "
        + "Choose another folder with --results, or continue that run with --restore-simulation-run"
    )


def test_a_pyro5_object_that_nothing_listens_on_stops_the_run_before_it_starts(simulation: Path, capsys: pytest.CaptureFixture[str]) -> None:
    room = add_room_simulator(simulation=simulation)
    replace_in_file(
        file=room / "preferences.ini",
        old="[python]\nmodel=room:Room",
        new=f"[pyro]\npyro_host=localhost\npyro_port={get_free_port()}",
    )

    assert main(passed_arguments=[str(simulation), "--steps", "2"]) == ShutdownManager.FAILED_RUN_EXIT_CODE

    assert capsys.readouterr().out.splitlines()[-1] == "Found 1 problem. Nothing was started. Use --no-check to start anyway."
    assert not (simulation / "results").exists()


def test_no_check_is_not_suggested_for_a_simulator_without_its_model(simulation: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (simulation / "modules" / "house" / "house.fmu").unlink()

    assert main(passed_arguments=[str(simulation), "--steps", "2"]) == ShutdownManager.FAILED_RUN_EXIT_CODE

    assert capsys.readouterr().out.splitlines()[-1] == "Found 1 problem. Nothing was started."


def test_no_check_is_not_suggested_for_a_simulation_config_that_is_not_valid_json(simulation: Path, capsys: pytest.CaptureFixture[str]) -> None:
    replace_in_file(file=simulation / "server" / "simulation.json", old='"setup": {', new='"setup" {')

    assert main(passed_arguments=[str(simulation), "--steps", "2"]) == ShutdownManager.FAILED_RUN_EXIT_CODE

    assert capsys.readouterr().out.splitlines()[-1] == "Found 1 problem. Nothing was started."


def test_a_simulator_named_server_has_its_own_log(simulation: Path) -> None:
    rename_simulator(simulation=simulation, name="weather", new_name="server")

    assert main(passed_arguments=[str(simulation), "--steps", "2"]) == ShutdownManager.SUCCESS_EXIT_CODE

    [run_directory] = run_directories(simulation=simulation)
    assert log_file_names(run_directory=run_directory) == ["house#house.log", "occupancy#occupancy.log", "server.log", "weather#server.log"]


def test_two_simulators_with_the_same_name_stop_the_run_before_it_starts(simulation: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rename_simulator(simulation=simulation, name="occupancy", new_name="house")

    assert main(passed_arguments=[str(simulation), "--steps", "2"]) == ShutdownManager.FAILED_RUN_EXIT_CODE

    assert capsys.readouterr().out.splitlines()[-1] == "Found 1 problem. Nothing was started. Use --no-check to start anyway."
    assert not (simulation / "results").exists()


def test_two_simulators_with_the_same_name_have_their_own_logs_in_a_run_without_the_check(simulation: Path) -> None:
    rename_simulator(simulation=simulation, name="occupancy", new_name="house")

    assert main(passed_arguments=[str(simulation), "--steps", "2", "--no-check"]) == ShutdownManager.SUCCESS_EXIT_CODE

    [run_directory] = run_directories(simulation=simulation)
    assert log_file_names(run_directory=run_directory) == ["house#house.log", "occupancy#house.log", "server.log", "weather#weather.log"]


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no SIGINT for another process")
def test_the_restore_command_continues_a_run_that_ctrl_c_stopped(simulation: Path) -> None:
    # without UV the printed command starts with ecosim
    environment = {name: value for name, value in os.environ.items() if name != "UV"}
    command = [sys.executable, "-m", "ecosim.main", "run", str(simulation), "--steps", "1000"]
    run = subprocess.Popen(command, env=environment, stdout=subprocess.PIPE, text=True)
    while run.poll() is None and not any(line_count(file=house) > 20 for house in simulation.glob("results/*/module_house.jsonl")):
        time.sleep(0.1)

    run.send_signal(signal.SIGINT)
    output, _ = run.communicate()

    assert run.returncode == ShutdownManager.INTERRUPT_EXIT_CODE
    restore_command = output.splitlines()[-1].removeprefix("Continue the run with: ecosim run ")
    assert restore_command == f"{simulation} --steps 1000 --restore-simulation-run"

    assert main(passed_arguments=restore_command.split()) == ShutdownManager.SUCCESS_EXIT_CODE

    [run_directory] = run_directories(simulation=simulation)
    assert line_count(file=run_directory / "module_house.jsonl") == 1000
