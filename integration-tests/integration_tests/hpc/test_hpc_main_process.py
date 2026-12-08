import shutil
import signal
import subprocess
import sys
import time
from dataclasses import replace
from functools import partial
from pathlib import Path

import dask.distributed as distributed
import pytest
from ecosim_common.communication.communication_protocol import CommunicationProtocol
from ecosim_common.config.client_id import ClientID
from ecosim_common.tech.shutdown_manager import SIGNAL_GRACE_IN_SECONDS, ShutdownManager
from ecosim_hpc.client_manager_config import ClientManagerConfig
from ecosim_hpc.hpc_main_process import hpc_main_process
from ecosim_server.simulation.state.simulation_state import SimulationState
from ecosim_test_common.resources.resource_utils import python_counter_config_path
from ecosim_test_common.test_data.building_simulation import skip_unless_fmpy_loads_the_building_fmus
from ecosim_test_common.test_data.error_recording_thread import ErrorRecordingThread
from ecosim_test_common.timeouts import WAIT_TIMEOUT_IN_SECONDS
from integration_tests.hpc.hpc_client_modules import (
    ClientKind,
    write_client_module,
    write_python_module_that_never_loads,
    write_python_module_without_its_model,
)
from integration_tests.hpc.hpc_data import client_manager_config, server_config, simulation_config, single_client_simulation_config
from integration_tests.hpc.hpc_run_in_a_subprocess import start_hpc_run_in_a_subprocess
from integration_tests.tech.db.repositories_in_memory import RepositoriesInMemory
from integration_tests.test_data.test_client_data import TestClientData

# a thread that dies in the main process would otherwise only be a warning
pytestmark = pytest.mark.filterwarnings("error::pytest.PytestUnhandledThreadExceptionWarning")


@skip_unless_fmpy_loads_the_building_fmus()
def test_hpc_main_process(dask_client: distributed.Client) -> None:
    hpc_main_process(
        dask_client=dask_client,
        server_config=server_config(),
        simulation_config=simulation_config(),
        client_manager_config=client_manager_config(),
        repositories=RepositoriesInMemory.for_communication_protocol(CommunicationProtocol.DASK),
    )


def test_failed_server_run_leaves_the_dask_client_open_and_fails_the_main_process(dask_client: distributed.Client, tmp_path: Path) -> None:
    # without a Pyro5 daemon the client fails when the simulation starts
    client_id = write_client_module(simulator_dir=tmp_path, kind=ClientKind.PYRO5)

    with pytest.raises(RuntimeError, match=str(client_id)):
        hpc_main_process(
            dask_client=dask_client,
            server_config=server_config(),
            simulation_config=single_client_simulation_config(client_id=client_id),
            client_manager_config=ClientManagerConfig(host="localhost", port=9090, simulator_dir=tmp_path),
            repositories=RepositoriesInMemory.for_communication_protocol(CommunicationProtocol.DASK),
        )

    assert dask_client.status == "running"


def test_a_client_start_that_fails_stops_the_server_and_fails_the_main_process(dask_client: distributed.Client, tmp_path: Path) -> None:
    repositories = RepositoriesInMemory()

    # tmp_path has no simulator folders
    with pytest.raises(RuntimeError, match="house#house"):
        hpc_main_process(
            dask_client=dask_client,
            server_config=server_config(),
            simulation_config=simulation_config(),
            client_manager_config=ClientManagerConfig(host="localhost", port=9090, simulator_dir=tmp_path),
            repositories=repositories,
        )

    assert repositories.simulation_state_repository.current() is SimulationState.FAILED


def test_a_client_task_that_fails_before_it_connects_ends_the_run_as_failed(dask_client: distributed.Client, tmp_path: Path) -> None:
    repositories = RepositoriesInMemory()
    client_id = write_python_module_without_its_model(simulator_dir=tmp_path)
    run = ErrorRecordingThread(
        target=partial(
            hpc_main_process,
            dask_client=dask_client,
            server_config=server_config(),
            simulation_config=single_client_simulation_config(client_id=client_id),
            client_manager_config=ClientManagerConfig(host="localhost", port=9090, simulator_dir=tmp_path),
            repositories=repositories,
        ),
    )

    run.start()

    run.assert_ends_within(timeout_in_seconds=WAIT_TIMEOUT_IN_SECONDS)
    assert str(client_id) in str(run.error)
    assert repositories.simulation_state_repository.current() is SimulationState.FAILED


def test_a_client_the_server_rejects_ends_the_run_as_failed(dask_client: distributed.Client, tmp_path: Path) -> None:
    repositories = RepositoriesInMemory()
    client_id = write_client_module(simulator_dir=tmp_path, kind=ClientKind.PYTHON)
    # the .fmc file of the module does not list this output
    client_data = TestClientData.with_output(simulator_name=client_id.simulator_name, model_name=client_id.model_name, output_name="missing")
    run = ErrorRecordingThread(
        target=partial(
            hpc_main_process,
            dask_client=dask_client,
            server_config=server_config(),
            simulation_config=replace(single_client_simulation_config(client_id=client_id), clients=[client_data.to_client_simulator_config()]),
            client_manager_config=ClientManagerConfig(host="localhost", port=9090, simulator_dir=tmp_path),
            repositories=repositories,
        ),
    )

    run.start()

    run.assert_ends_within(timeout_in_seconds=WAIT_TIMEOUT_IN_SECONDS)
    assert f"Client {client_id} failed: the server rejected the interfaces of this client" in str(run.error)
    assert repositories.simulation_state_repository.current() is SimulationState.FAILED


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no SIGINT for another process")
def test_ctrl_c_while_the_server_waits_for_a_client_ends_the_run_as_stopped(tmp_path: Path) -> None:
    output_file = tmp_path / "output.log"
    client_id = write_python_module_that_never_loads(simulator_dir=tmp_path)
    run = start_hpc_run_in_a_subprocess(simulator_dir=tmp_path, client_id=client_id, output_file=output_file)
    try:
        wait_until_the_output_contains(text="Server: Waiting for 1 client to connect", run=run, output_file=output_file)

        run.send_signal(signal.SIGINT)

        assert run.wait(timeout=WAIT_TIMEOUT_IN_SECONDS) == ShutdownManager.INTERRUPT_EXIT_CODE
    finally:
        run.kill()
    assert "Reason: stopped by Ctrl-C or a kill signal" in output_file.read_text(encoding="utf-8")


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no SIGINT for another process")
def test_ctrl_c_in_the_last_seconds_of_a_finished_run_ends_with_the_interrupt_exit_code(tmp_path: Path) -> None:
    # the counter model runs without inputs
    shutil.copytree(src=python_counter_config_path().parent, dst=tmp_path / "counter")
    output_file = tmp_path / "output.log"
    client_id = ClientID(model_name="counter", simulator_name="counter")
    run = start_hpc_run_in_a_subprocess(simulator_dir=tmp_path, client_id=client_id, output_file=output_file)
    try:
        wait_until_the_output_contains(text="SIMULATION FINISHED", run=run, output_file=output_file)
        # a signal in the first seconds after the shutdown at the end of a run is ignored
        time.sleep(SIGNAL_GRACE_IN_SECONDS)

        send_ctrl_c_until_the_run_reacts(run=run, output_file=output_file)

        assert run.wait(timeout=WAIT_TIMEOUT_IN_SECONDS) == ShutdownManager.INTERRUPT_EXIT_CODE
    finally:
        run.kill()


def wait_until_the_output_contains(text: str, run: subprocess.Popen[bytes], output_file: Path) -> None:
    deadline = time.monotonic() + WAIT_TIMEOUT_IN_SECONDS
    while text not in output_file.read_text(encoding="utf-8"):
        if run.poll() is not None or time.monotonic() > deadline:
            raise TimeoutError(f"the output never had '{text}':\n{output_file.read_text(encoding='utf-8')}")
        time.sleep(0.1)


def send_ctrl_c_until_the_run_reacts(run: subprocess.Popen[bytes], output_file: Path) -> None:
    while run.poll() is None and "Interrupt signal received" not in output_file.read_text(encoding="utf-8"):
        run.send_signal(signal.SIGINT)
        time.sleep(0.5)


def test_a_second_run_on_the_same_dask_scheduler_finishes(dask_client: distributed.Client, tmp_path: Path) -> None:
    # the counter model runs without inputs
    shutil.copytree(src=python_counter_config_path().parent, dst=tmp_path / "counter")
    client_id = ClientID(model_name="counter", simulator_name="counter")
    scheduler_address = dask_client.scheduler_info()["address"]

    exit_codes = [
        exit_code_of_a_run_on_the_scheduler(scheduler_address=scheduler_address, simulator_dir=tmp_path, client_id=client_id) for _ in range(2)
    ]

    assert exit_codes == [ShutdownManager.SUCCESS_EXIT_CODE, ShutdownManager.SUCCESS_EXIT_CODE]


def exit_code_of_a_run_on_the_scheduler(scheduler_address: str, simulator_dir: Path, client_id: ClientID) -> int:
    output_file = simulator_dir / "output.log"
    run = start_hpc_run_in_a_subprocess(
        simulator_dir=simulator_dir,
        client_id=client_id,
        output_file=output_file,
        scheduler_address=scheduler_address,
    )
    try:
        # twice the usual wait, a run takes 5 s to close its Dask client at the end
        return run.wait(timeout=2 * WAIT_TIMEOUT_IN_SECONDS)
    except subprocess.TimeoutExpired as error:
        raise TimeoutError(f"the run did not end:\n{output_file.read_text(encoding='utf-8')}") from error
    finally:
        run.kill()
