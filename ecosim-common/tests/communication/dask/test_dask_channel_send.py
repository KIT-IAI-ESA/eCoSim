from unittest.mock import Mock

import dask.distributed as dd
import pytest

from ecosim_common.communication.dask.dask_channel import DaskChannel
from ecosim_common.tech.parallel.parallel_event import ParallelEvent
from tests.communication.channel_test_setup import ADDRESS, simple_message


def _create_channel_with_failing_queue(dask_client_status: str) -> DaskChannel:
    return DaskChannel(
        _connection_address=ADDRESS,
        _connected=ParallelEvent.thread(init_set=True),
        _internal_dask_client=Mock(spec=dd.Client, status=dask_client_status),
        _peer_inbox_queue=Mock(spec=dd.Queue, put=Mock(side_effect=ConnectionError("the queue failed"))),
    )


def test_a_send_that_fails_raises() -> None:
    channel = _create_channel_with_failing_queue(dask_client_status="running")

    with pytest.raises(ConnectionError, match="the queue failed"):
        channel.send(message=simple_message())


def test_a_send_that_the_closing_dask_client_stops_does_not_raise() -> None:
    channel = _create_channel_with_failing_queue(dask_client_status="closing")

    channel.send(message=simple_message())
