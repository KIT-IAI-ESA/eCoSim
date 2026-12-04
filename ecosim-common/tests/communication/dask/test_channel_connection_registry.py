from typing import cast
from unittest.mock import MagicMock

import dask.distributed as dd
import pytest

from ecosim_common.communication.dask.channel_connection_registry import ChannelConnectionRegistry
from ecosim_common.tech.structures.esp_queue import ESPQueue
from ecosim_common.tech.structures.esp_structure_type import ESPStructureType


class StartingWorkerClient:
    """The Dask client of a worker that another task still starts, it runs from the fifth status check on."""

    def __init__(self) -> None:
        self._statuses_before_running = iter(["newly-created", "newly-created", "connecting", "connecting"])

    @property
    def status(self) -> str:
        return next(self._statuses_before_running, "running")


def test_the_accept_loop_waits_for_a_worker_client_that_another_task_still_starts() -> None:
    connection_queue: ESPQueue[str] = ESPQueue.of_type(queue_type=ESPStructureType.THREAD, data=["connection id"])

    connection_id = ChannelConnectionRegistry._next_connection_id(  # noqa: SLF001
        dask_client=cast(dd.Client, StartingWorkerClient()),
        connection_queue=connection_queue,
    )

    assert connection_id == "connection id"


@pytest.mark.parametrize("status", ["closing", "closed"])
def test_the_accept_loop_stops_on_a_worker_client_that_is_closing_or_closed(status: str) -> None:
    connection_queue: ESPQueue[str] = ESPQueue.of_type(queue_type=ESPStructureType.THREAD, data=["connection id"])

    with pytest.raises(ConnectionError):
        ChannelConnectionRegistry._next_connection_id(  # noqa: SLF001
            dask_client=MagicMock(spec=dd.Client, status=status),
            connection_queue=connection_queue,
        )
