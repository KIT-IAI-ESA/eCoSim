from __future__ import annotations

import datetime
import pickle
import shutil
from pathlib import Path

import distributed
import pytest
from ecosim_common.communication.communication_protocol import CommunicationProtocol
from ecosim_common.communication.data.protocol_interface_value import ProtocolInterfaceValue
from ecosim_common.config.database_type import DatabaseType
from ecosim_server.data.repositories_file_based import RepositoriesFileBased
from ecosim_server.measurement.measurement_entry import MeasurementEntry
from ecosim_server.measurement.measurement_repository_file import MeasurementRepositoryFile
from ecosim_server.simulation.state.simulation_state_repository_file import SimulationStateRepositoryFile
from ecosim_server.tech.db.server_time_measurement_repository_file import ServerTimeMeasurementRepositoryFile
from ecosim_test_common.resources.config_files import config_file_path
from tests.data.generate_server_config import generate_server_config
from tests.data.generate_simulation_config import HOUSE, WEATHER, generate_simulation_config_from_file

TIMESTAMP = datetime.datetime(2026, 8, 26, 10, 0, 0, tzinfo=datetime.timezone.utc)


def generate_file_based_repositories(
    directory: Path,
    communication_protocol: CommunicationProtocol = CommunicationProtocol.TCP_SOCKET,
) -> RepositoriesFileBased:
    return RepositoriesFileBased.create(
        server_config=generate_server_config(
            communication_protocol=communication_protocol,
            database_type=DatabaseType.FILE,
            results_directory=directory,
        ),
    )


def create_values(temperature: float = 293.15) -> tuple[ProtocolInterfaceValue, ...]:
    return (ProtocolInterfaceValue(name="T_room", value=temperature),)


def test_the_repositories_are_the_file_based_ones(tmp_path: Path) -> None:
    repositories = generate_file_based_repositories(tmp_path)

    assert isinstance(repositories.simulation_state_repository, SimulationStateRepositoryFile)
    assert isinstance(repositories.server_time_measurement_repository, ServerTimeMeasurementRepositoryFile)
    assert isinstance(repositories.measurement_repository(HOUSE), MeasurementRepositoryFile)


def test_all_files_are_written_into_the_configured_directory(tmp_path: Path) -> None:
    repositories = generate_file_based_repositories(tmp_path)

    assert repositories.simulation_state_repository.file_path().parent == tmp_path
    assert repositories.server_time_measurement_repository.file_path().parent == tmp_path
    assert repositories.measurement_repository(HOUSE).file_path().parent == tmp_path


def test_every_client_gets_its_own_measurement_repository(tmp_path: Path) -> None:
    repositories = generate_file_based_repositories(tmp_path)

    assert repositories.measurement_repository(HOUSE) is not repositories.measurement_repository(WEATHER)


def test_the_measurement_repository_of_a_client_is_created_only_once(tmp_path: Path) -> None:
    repositories = generate_file_based_repositories(tmp_path)

    assert repositories.measurement_repository(HOUSE) is repositories.measurement_repository(HOUSE)


def test_the_measurement_file_is_named_after_the_simulator(tmp_path: Path) -> None:
    repositories = generate_file_based_repositories(tmp_path)

    assert repositories.measurement_repository(HOUSE).file_path().name == "module_house.jsonl"


@pytest.mark.parametrize("config_file_name", ["simulation.json", "simulation_bergwald.json"])
def test_a_simulation_json_next_to_the_config_of_the_run_is_not_replaced(tmp_path: Path, config_file_name: str) -> None:
    for name in ("simulation.json", config_file_name):
        shutil.copyfile(src=config_file_path(name), dst=tmp_path / name)

    generate_file_based_repositories(tmp_path).copy_simulation_config(
        simulation_config=generate_simulation_config_from_file(simulation_json=tmp_path / config_file_name),
    )

    assert (tmp_path / "simulation.json").read_bytes() == config_file_path("simulation.json").read_bytes()


def test_the_repositories_survive_a_pickle_round_trip(
    tmp_path: Path,
    dask_client: distributed.Client,
) -> None:
    repositories = generate_file_based_repositories(tmp_path, communication_protocol=CommunicationProtocol.DASK)
    repositories.measurement_repository(HOUSE).add(entries=[MeasurementEntry(values=create_values(), timestamp=TIMESTAMP)])

    restored = pickle.loads(pickle.dumps(repositories))

    assert restored.measurement_repository(HOUSE).all() == [MeasurementEntry(values=create_values(), timestamp=TIMESTAMP)]
