import logging
from unittest.mock import MagicMock

import pytest
from ecosim_common.client.renderer.simulation_renderer_service import SimulationRendererService
from ecosim_test_common.test_data.generate_client_config import generate_mocked_client_config
from ecosim_test_common.test_data.generate_client_id import generate_random_client_id
from ecosim_test_common.test_data.generate_connection_address import generate_unused_connection_address
from ecosim_test_common.timeouts import SHORT_TIMEOUT_IN_SECONDS

from tests.client.never_started_client import NeverStartedClient


def test_shutdown_of_a_never_connected_client_does_nothing() -> None:
    client = NeverStartedClient(_client_config=generate_mocked_client_config())

    client.on_app_shutdown()

    assert client._channel_or_none is None  # noqa: SLF001


def test_shutdown_closes_the_channel_of_a_connected_client() -> None:
    client = NeverStartedClient(
        _client_config=generate_mocked_client_config(),
        _channel_or_none=MagicMock(),
    )

    client.on_app_shutdown()

    client._channel.close.assert_called_once()  # type: ignore[attr-defined]  # noqa: SLF001


def test_a_subclass_logs_under_its_own_name(caplog: pytest.LogCaptureFixture) -> None:
    client = NeverStartedClient(_client_config=generate_mocked_client_config())

    client.logger.warning("hello")

    assert [record.name for record in caplog.records] == ["NeverStartedClient"]


def test_an_image_renderer_connection_that_is_not_established_in_time_is_warned_about(caplog: pytest.LogCaptureFixture) -> None:
    unused_address = generate_unused_connection_address()
    client = NeverStartedClient(
        _client_config=generate_mocked_client_config(
            server_address=unused_address,
            client_id=generate_random_client_id(),
            image_renderer_port=unused_address.port,
        ),
        _image_renderer_service=MagicMock(spec=SimulationRendererService),
    )

    client._init_image_renderer_connection(timeout_in_seconds=SHORT_TIMEOUT_IN_SECONDS)  # noqa: SLF001

    warnings = [record.getMessage() for record in caplog.records if record.levelno == logging.WARNING]
    assert any("The image renderer connection was not established" in warning for warning in warnings)
