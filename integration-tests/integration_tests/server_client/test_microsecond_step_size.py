from datetime import datetime

import pytest
from ecosim_common.communication.communication_protocol import CommunicationProtocol
from ecosim_common.communication.data.client_sim_step_data import ClientSimStepData
from ecosim_common.communication.data.protocol_interface_value import InterfaceValue
from ecosim_common.simulation.interface_id import InterfaceId
from ecosim_common.tech.port_utils import get_free_port
from integration_tests.test_data.server_client.simple_test_client import SimpleTestClient
from integration_tests.test_data.server_client.simple_test_server import (
    SimpleTestServerParameters,
    generate_simple_test_server,
)


def test_client_server_microsecond_step_size(communication_protocol: CommunicationProtocol) -> None:
    """IT1: verify that a 25 µs step size is correctly transmitted from server to client
    and that the client accumulates the correct total simulated time."""
    server_host = "localhost"
    server_port = get_free_port()
    step_size_in_us = 25
    steps = 4000
    simulation_start_date = datetime(year=2024, month=1, day=1)

    received_step_sizes: list[float] = []

    def record_step_size(
        _client: SimpleTestClient,
        _received_inputs: dict[InterfaceId, InterfaceValue],
        step_size_in_seconds: float,
    ) -> ClientSimStepData:
        received_step_sizes.append(step_size_in_seconds)
        return ClientSimStepData(interface_values=[])

    server = generate_simple_test_server(
        SimpleTestServerParameters(
            communication_protocol=communication_protocol,
            host=server_host,
            port=server_port,
            steps=steps,
            step_size_in_us=step_size_in_us,
            simulation_start_date=simulation_start_date,
        ),
    )
    client = SimpleTestClient.generate(
        communication_protocol=communication_protocol,
        server_host=server_host,
        server_port=server_port,
        on_simulation_step_return=record_step_size,
    )

    server.start_in_thread()
    server.wait_until_listening()
    client.start()
    server.assert_finishing_in_time()

    expected_step_size_in_s = step_size_in_us / 1_000_000
    expected_total_s = steps * expected_step_size_in_s

    assert len(received_step_sizes) == steps, f"Expected {steps} simulation steps, got {len(received_step_sizes)}"
    assert all(s == expected_step_size_in_s for s in received_step_sizes), (
        f"Expected every step_size_in_seconds == {expected_step_size_in_s}, got unique values: {set(received_step_sizes)}"
    )
    assert client.accumulated_step_sizes_in_seconds.value == pytest.approx(expected_total_s, abs=1e-9), (
        f"Expected accumulated time {expected_total_s} s, got {client.accumulated_step_sizes_in_seconds.value} s"
    )
