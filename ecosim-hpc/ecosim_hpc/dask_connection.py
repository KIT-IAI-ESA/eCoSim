from pathlib import Path

from dask_mpi import initialize
from distributed import Client
from distributed.scheduler import Scheduler
from distributed.utils import get_ip_interface
from ecosim_hpc.client_manager import client_run
from ecosim_hpc.config.cli_arguments import HPCServerCliArguments


def connect_or_start_dask_cluster(cli_arguments: HPCServerCliArguments) -> Client:
    """In batch mode only MPI rank 1 returns: the scheduler and worker ranks block in 'initialize' and then exit."""
    if cli_arguments.interactive():
        return _connect_to_running_scheduler(cli_arguments.scheduler_file())
    return _start_mpi_cluster(
        network_interface=cli_arguments.network_interface(),
        threads_per_worker=cli_arguments.threads_per_worker(),
    )


def _connect_to_running_scheduler(scheduler_file: Path) -> Client:
    # the Dask client would wait forever for a missing file
    if not scheduler_file.is_file():
        raise SystemExit(f"The scheduler file '{scheduler_file}' does not exist. Start the Dask scheduler first or set --scheduler-file.")
    dask_client = Client(scheduler_file=str(scheduler_file))
    if dask_client.run_on_scheduler(_has_unfinished_clients):
        dask_client.close()
        raise SystemExit(
            "The Dask scheduler still has clients of another run. If that run has not ended yet, wait for it. "
            + "If it was stopped, stop the Dask scheduler and the workers and start them again.",
        )
    return dask_client


def _has_unfinished_clients(dask_scheduler: Scheduler) -> bool:
    """Runs inside the scheduler process, which other programs may use too."""
    return any(task.prefix.name == client_run.__name__ and task.state not in ("memory", "erred") for task in dask_scheduler.tasks.values())


def _start_mpi_cluster(network_interface: str | None, threads_per_worker: int) -> Client:
    _reject_unknown_network_interface(network_interface)
    initialize(interface=network_interface, nthreads=threads_per_worker)
    return Client()


def _reject_unknown_network_interface(network_interface: str | None) -> None:
    # get_ip_interface raises on an unknown interface: fail here, before MPI starts, or the other ranks wait forever
    if network_interface is not None:
        get_ip_interface(network_interface)
