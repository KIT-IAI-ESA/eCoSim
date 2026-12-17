import sys
from pathlib import Path

import pytest
from ecosim.check.checked_simulator import CheckedSimulator
from ecosim.report_lines import ecosim_program, length_line, simulator_lines
from ecosim_common.client.config.client_type import ClientType
from ecosim_common.client.config.simulator_directory import SimulatorDirectory
from ecosim_server.config.simulation_config import SimulationConfig
from ecosim_test_common.test_data.building_simulation import write_building_simulation


def test_the_simulator_lines_line_up_their_columns(tmp_path: Path) -> None:
    simulation = write_building_simulation(directory=tmp_path / "building")
    simulators = [
        CheckedSimulator(
            directory=SimulatorDirectory.of_ini_file(ini_file=simulation / "modules" / name / "preferences.ini"),
            client_type=ClientType.FMU_2,
            input_count=inputs,
            output_count=outputs,
        )
        for name, inputs, outputs in (("house", 18, 6), ("occupancy", 0, 7))
    ]

    lines = simulator_lines(simulators=simulators)

    modules = Path("building") / "modules"
    assert [line.replace(str(simulation), "building") for line in lines] == [
        f"  house      FMI 2.0  {modules / 'house'}      18 inputs  6 outputs",
        f"  occupancy  FMI 2.0  {modules / 'occupancy'}   0 inputs  7 outputs",
    ]


def test_the_length_line_shows_the_steps_the_step_size_and_the_simulated_period(tmp_path: Path) -> None:
    simulation = write_building_simulation(directory=tmp_path)
    simulation_config = SimulationConfig.of_config_file_and_params(simulation_config_file=simulation / "server" / "simulation.json", steps=35_040)

    assert length_line(simulation_config=simulation_config) == "35,040 steps of 15 min, from 2023-01-01 00:00 to 2024-01-01 00:00 UTC."


def test_a_printed_command_starts_with_ecosim_when_uv_did_not_start_it() -> None:
    assert ecosim_program(environment={}, prefix="/tools/ecosim", base_prefix="/python") == ["ecosim"]


def test_a_printed_command_starts_with_uv_run_when_uv_run_started_ecosim() -> None:
    environment = {"UV": "/usr/bin/uv", "PATH": "/project/.venv/bin", "VIRTUAL_ENV": "/project/.venv"}

    assert ecosim_program(environment=environment, prefix="/project/.venv", base_prefix="/python") == ["uv", "run", "ecosim"]


@pytest.mark.skipif(sys.platform == "win32", reason="Windows creates links only with extra rights")
def test_a_printed_command_starts_with_uv_run_when_the_project_is_reached_over_a_link(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    link = tmp_path / "link"
    link.symlink_to(target=project, target_is_directory=True)
    environment = {"UV": "/usr/bin/uv", "PATH": str(project / ".venv" / "bin"), "VIRTUAL_ENV": str(project / ".venv")}

    assert ecosim_program(environment=environment, prefix=str(link / ".venv"), base_prefix="/python") == ["uv", "run", "ecosim"]


def test_a_printed_command_starts_with_uv_run_when_uv_run_used_a_python_without_a_virtual_environment() -> None:
    environment = {"UV": "/usr/bin/uv", "PATH": "/python/bin"}

    assert ecosim_program(environment=environment, prefix="/python", base_prefix="/python") == ["uv", "run", "ecosim"]


def test_a_printed_command_starts_with_uv_run_when_ecosim_is_not_in_the_environment_of_uv_run() -> None:
    environment = {"UV": "/usr/bin/uv", "PATH": "/cache/with/bin", "VIRTUAL_ENV": "/cache/with"}

    assert ecosim_program(environment=environment, prefix="/project/.venv", base_prefix="/python") == ["uv", "run", "ecosim"]


@pytest.mark.parametrize("active_environment", [{}, {"VIRTUAL_ENV": "/project/.venv"}])
def test_a_printed_command_starts_with_uvx_when_uvx_started_ecosim(active_environment: dict[str, str]) -> None:
    environment = {"UV": "/usr/bin/uv", "PATH": "/cache/ecosim/bin", **active_environment}

    assert ecosim_program(environment=environment, prefix="/cache/ecosim", base_prefix="/python") == ["uvx", "ecosim"]
