from datetime import datetime, timezone

from ecosim_common.communication.communication_protocol import CommunicationProtocol
from ecosim_common.tech.port_utils import get_free_port
from ecosim_server.config.server_config import DatabaseConfig

from integration_tests.test_data.server_client.simple_test_client import SimpleTestClient
from integration_tests.test_data.server_client.simple_test_server import SimpleTestServer, SimpleTestServerParameters, generate_simple_test_server
from integration_tests.test_data.test_client_data import TestClientData

# the steps of Dask clients take longer than the writes, so only a TCP run shows the time of the writes
COMMUNICATION_PROTOCOL = CommunicationProtocol.TCP_SOCKET
# a year in steps of an hour
STEPS = 8760
TIMEOUT_IN_SECONDS = 600
OUTPUT_INTERFACE = "Interface_Output"


def run_postgres_writes_for_performance(database_config: DatabaseConfig) -> SimpleTestServer:
    port = get_free_port()
    clients_data = [
        TestClientData.with_output(
            simulator_name=f"PostgresWrites_{number}",
            model_name="PostgresWritesModel",
            output_name=OUTPUT_INTERFACE,
        )
        for number in range(3)
    ]
    server = generate_simple_test_server(
        SimpleTestServerParameters(
            communication_protocol=COMMUNICATION_PROTOCOL,
            host="localhost",
            port=port,
            steps=STEPS,
            step_size_in_ms=3_600_000,
            # without a time zone, a database in local time stores two steps at the same time at the clock change in March
            simulation_start_date=datetime(year=2025, month=1, day=1, tzinfo=timezone.utc),
            clients=[client_data.to_client_simulator_config() for client_data in clients_data],
            database_config=database_config,
        ),
    )
    server.start_in_thread()
    server.wait_until_listening()
    for client_data in clients_data:
        SimpleTestClient.sending_accumulated_step_sizes(
            communication_protocol=COMMUNICATION_PROTOCOL,
            server_host="localhost",
            server_port=port,
            test_client_data=client_data,
            interface_name=OUTPUT_INTERFACE,
        ).start()
    server.assert_finishing_in_time(timeout_in_seconds=TIMEOUT_IN_SECONDS)
    rows = server.read_results().rows
    assert len(rows) == STEPS
    assert all(None not in row for row in rows), "a step of a client is missing"
    return server
