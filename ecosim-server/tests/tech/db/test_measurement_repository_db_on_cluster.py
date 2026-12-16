from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from ecosim_common.communication.data.protocol_interface_value import ProtocolInterfaceValue
from ecosim_common.config.interface_type import InterfaceType
from ecosim_common.tech.one_line_errors import one_line_message
from ecosim_server.config.server_config import ServerConfig
from ecosim_server.data.repositories import create_repositories
from ecosim_server.data.repositories_db import RepositoriesDB
from ecosim_server.measurement.measurement_entry import MeasurementEntry
from ecosim_server.measurement.postgres_name_check import MAXIMUM_INTERFACE_NAME_IN_BYTES
from ecosim_server.results import read_database_results
from ecosim_server.simulation.interface_value_history import InterfaceValueHistory
from ecosim_server.tech.db.postgres_tech import PostgresTech
from psycopg import sql
from sqlalchemy.exc import IntegrityError
from tests.data.generate_postgres_name_config import generate_client_simulator_config, generate_simulation_config
from tests.tech.db.postgres_test_cluster import PostgresTestCluster


def test_remove_starting_at_keeps_only_the_earlier_measurements(plain_cluster: PostgresTestCluster) -> None:
    simulator = generate_client_simulator_config(simulator_name="removal_test", interfaces=[("T_room", InterfaceType.OUTPUT)])
    config = generate_simulation_config(clients=[simulator])
    server_config = plain_cluster.server_config(database_name=f"test_{uuid4().hex}")
    repositories = RepositoriesDB.create(server_config=server_config, simulation_config=config)
    repository = repositories.measurement_repository(client_id=simulator.client_id)
    for step in range(4):
        entry = MeasurementEntry(values=(ProtocolInterfaceValue(name="T_room", value=293.15),), timestamp=config.date_time_for_step(step))
        repository.add(entries=[entry])

    repository.remove_starting_at(timestamp=config.date_time_for_step(2))

    assert [config.date_time_to_step(entry.timestamp) for entry in repository.all()] == [0, 1]


def test_measurements_added_together_are_stored_in_one_transaction(plain_cluster: PostgresTestCluster) -> None:
    simulator = generate_client_simulator_config(simulator_name="transaction_test", interfaces=[("T_room", InterfaceType.OUTPUT)])
    config = generate_simulation_config(clients=[simulator])
    server_config = plain_cluster.server_config(database_name=f"test_{uuid4().hex}")
    repository = RepositoriesDB.create(server_config=server_config, simulation_config=config).measurement_repository(client_id=simulator.client_id)
    entries = [
        MeasurementEntry(values=(ProtocolInterfaceValue(name="T_room", value=293.15 + step),), timestamp=config.date_time_for_step(step))
        for step in range(4)
    ]
    repository.add(entries=entries[:3])

    # step 2 is stored already, so the transaction with the new step 3 fails
    with pytest.raises(IntegrityError):
        repository.add(entries=[entries[3], entries[2]])

    assert [(config.date_time_to_step(entry.timestamp), entry.values) for entry in repository.all()] == [
        (step, entry.values) for step, entry in enumerate(entries[:3])
    ]


def test_all_gives_every_measurement_of_the_night_the_clocks_go_back(plain_cluster: PostgresTestCluster) -> None:
    simulator = generate_client_simulator_config(simulator_name="clocks_go_back_test", interfaces=[("T_room", InterfaceType.OUTPUT)])
    server_config = _server_config_of_a_database_with_berlin_time(cluster=plain_cluster)
    repositories = RepositoriesDB.create(server_config=server_config, simulation_config=generate_simulation_config(clients=[simulator]))
    repository = repositories.measurement_repository(client_id=simulator.client_id)
    # in Berlin 00:00 and 01:00 UTC of this night are both 02:00
    times = [datetime(year=2025, month=10, day=25, hour=23, tzinfo=timezone.utc) + timedelta(hours=hours) for hours in range(3)]
    for time in times:
        repository.add(entries=[MeasurementEntry(values=(ProtocolInterfaceValue(name="T_room", value=293.15),), timestamp=time)])

    assert [entry.timestamp.isoformat() for entry in repository.all()] == [time.isoformat() for time in times]


def test_all_gives_the_times_in_the_time_zone_of_the_start_date(plain_cluster: PostgresTestCluster) -> None:
    simulator = generate_client_simulator_config(simulator_name="start_date_time_zone_test", interfaces=[("T_room", InterfaceType.OUTPUT)])
    start_date = datetime(year=2023, month=1, day=1, tzinfo=timezone(timedelta(hours=5)))
    config = replace(generate_simulation_config(clients=[simulator], step_size_in_ms=900_000), start_date=start_date)
    server_config = _server_config_of_a_database_with_berlin_time(cluster=plain_cluster)
    repository = RepositoriesDB.create(server_config=server_config, simulation_config=config).measurement_repository(client_id=simulator.client_id)

    repository.add(entries=[MeasurementEntry(values=(ProtocolInterfaceValue(name="T_room", value=293.15),), timestamp=config.date_time_for_step(0))])

    assert [entry.timestamp.isoformat() for entry in repository.all()] == ["2023-01-01T00:15:00+05:00"]


def test_a_restore_replays_every_step_of_the_night_the_clocks_go_back(plain_cluster: PostgresTestCluster) -> None:
    simulator = generate_client_simulator_config(simulator_name="clocks_go_back_restore_test", interfaces=[("T_room", InterfaceType.OUTPUT)])
    # the steps 1 and 2 end at 00:00 and 01:00 UTC, in Berlin both at 02:00
    start_date = datetime(year=2025, month=10, day=25, hour=22, tzinfo=timezone.utc)
    config = replace(generate_simulation_config(clients=[simulator], steps=5, step_size_in_ms=3_600_000), start_date=start_date)
    server_config = _server_config_of_a_database_with_berlin_time(cluster=plain_cluster)
    repositories = RepositoriesDB.create(server_config=server_config, simulation_config=config)
    repository = repositories.measurement_repository(client_id=simulator.client_id)
    for step in range(4):
        entry = MeasurementEntry(values=(ProtocolInterfaceValue(name="T_room", value=293.15),), timestamp=config.date_time_for_step(step))
        repository.add(entries=[entry])
    value_history = InterfaceValueHistory.for_config(repositories=repositories, server_config=server_config, simulation_config=config)
    value_history.init_from_repositories()

    restore_data = value_history.calculate_restore_data_or_exception()
    value_history.close()

    assert sorted(config.date_time_to_step(time) for time in restore_data.client_restore_data[simulator.client_id]) == [0, 1, 2, 3]


def test_a_measurement_table_that_cannot_be_created_stops_the_start_with_a_one_line_error(plain_cluster: PostgresTestCluster) -> None:
    simulator = generate_client_simulator_config(simulator_name="blocked_table_test")
    server_config = plain_cluster.server_config(database_name=f"test_{uuid4().hex}")
    PostgresTech(server_config).init_db()
    # PostgreSQL creates no table that has the name of a type
    plain_cluster.execute(
        statement=sql.SQL("CREATE TYPE {}.module_blocked_table_test AS ENUM ()").format(sql.Identifier(server_config.database.schema)),
        database=server_config.database.name,
    )

    with pytest.raises(RuntimeError) as error_info:
        create_repositories(server_config=server_config, simulation_config=generate_simulation_config(clients=[simulator], restore=True))

    message = one_line_message(error=error_info.value)
    assert message.startswith(f"Cannot create the PostgreSQL table {server_config.database.schema}.module_blocked_table_test: ")
    assert "\n" not in message


def test_a_run_with_only_numbers_has_no_json_column(plain_cluster: PostgresTestCluster) -> None:
    simulator = generate_client_simulator_config(
        simulator_name="numbers_test",
        interfaces=[("T_room", InterfaceType.OUTPUT), ("T_out", InterfaceType.INPUT)],
    )
    config = generate_simulation_config(clients=[simulator])
    server_config = plain_cluster.server_config(database_name=f"test_{uuid4().hex}")
    repository = RepositoriesDB.create(server_config=server_config, simulation_config=config).measurement_repository(client_id=simulator.client_id)
    values = (ProtocolInterfaceValue(name="T_room", value=293.15), ProtocolInterfaceValue(name="T_out", value=273.15))

    repository.add(entries=[MeasurementEntry(values=values, timestamp=config.date_time_for_step(0))])

    column_names = plain_cluster.column_names(database=server_config.database.name, schema=server_config.database.schema, table="module_numbers_test")
    assert column_names == ["timestamp", "o_t_room", "i_t_out"]


def test_the_first_array_of_an_interface_adds_its_json_column(plain_cluster: PostgresTestCluster) -> None:
    simulator = generate_client_simulator_config(
        simulator_name="array_test",
        interfaces=[("T_room", InterfaceType.OUTPUT), ("profile", InterfaceType.OUTPUT)],
    )
    config = generate_simulation_config(clients=[simulator], steps=3)
    server_config = plain_cluster.server_config(database_name=f"test_{uuid4().hex}")
    repository = RepositoriesDB.create(server_config=server_config, simulation_config=config).measurement_repository(client_id=simulator.client_id)
    # the first step has no array, so its row is built before the column exists
    entries = [
        MeasurementEntry(values=(ProtocolInterfaceValue(name="T_room", value=293.15),), timestamp=config.date_time_for_step(0)),
        *(
            MeasurementEntry(
                values=(ProtocolInterfaceValue(name="T_room", value=293.15 + step), ProtocolInterfaceValue(name="profile", value=[1.0, 2.0 + step])),
                timestamp=config.date_time_for_step(step),
            )
            for step in (1, 2)
        ),
    ]

    repository.add(entries=entries[:2])
    repository.add(entries=entries[2:])

    column_names = plain_cluster.column_names(database=server_config.database.name, schema=server_config.database.schema, table="module_array_test")
    assert column_names == ["timestamp", "o_t_room", "o_profile", "o_profile_json"]
    assert [entry.values for entry in repository.all()] == [entry.values for entry in entries]


def test_a_restore_reads_a_table_with_a_json_column_for_every_interface(plain_cluster: PostgresTestCluster) -> None:
    # older versions created both columns for every interface
    simulator = generate_client_simulator_config(
        simulator_name="older_table_test",
        interfaces=[("T_room", InterfaceType.OUTPUT), ("profile", InterfaceType.OUTPUT)],
    )
    config = generate_simulation_config(clients=[simulator], restore=True)
    server_config = plain_cluster.server_config(database_name=f"test_{uuid4().hex}")
    PostgresTech(server_config).init_db()
    database, table = server_config.database.name, sql.Identifier(server_config.database.schema, "module_older_table_test")
    columns = "timestamp timestamptz PRIMARY KEY, o_t_room float, o_t_room_json json, o_profile float, o_profile_json json"
    create_table = sql.SQL("CREATE TABLE {} ({})").format(table, sql.SQL(columns))
    plain_cluster.execute(statement=create_table, database=database)
    insert_row = sql.SQL("INSERT INTO {} (timestamp, o_t_room, o_profile_json) VALUES ({}, 293.15, '[1.0, 2.0]')")
    plain_cluster.execute(statement=insert_row.format(table, sql.Literal(config.date_time_for_step(0))), database=database)

    repository = RepositoriesDB.create(server_config=server_config, simulation_config=config).measurement_repository(client_id=simulator.client_id)

    assert [entry.values for entry in repository.all()] == [
        (ProtocolInterfaceValue(name="T_room", value=293.15), ProtocolInterfaceValue(name="profile", value=[1.0, 2.0])),
    ]


def test_a_restore_reads_an_array_whose_column_name_postgres_cuts(plain_cluster: PostgresTestCluster) -> None:
    name = "p" * MAXIMUM_INTERFACE_NAME_IN_BYTES
    simulator = generate_client_simulator_config(simulator_name="long_name_test", interfaces=[(name, InterfaceType.OUTPUT)])
    config = generate_simulation_config(clients=[simulator], restore=True)
    server_config = plain_cluster.server_config(database_name=f"test_{uuid4().hex}")
    PostgresTech(server_config).init_db()
    database, table = server_config.database.name, sql.Identifier(server_config.database.schema, "module_long_name_test")
    create_table = sql.SQL("CREATE TABLE {} (timestamp timestamptz PRIMARY KEY, {} float, {} json)")
    plain_cluster.execute(
        statement=create_table.format(table, sql.Identifier(f"o_{name}"), sql.Identifier(f"o_{name}_json")),
        database=database,
    )
    insert_row = sql.SQL("INSERT INTO {} VALUES ({}, NULL, '[1.0, 2.0]')")
    plain_cluster.execute(statement=insert_row.format(table, sql.Literal(config.date_time_for_step(0))), database=database)

    repository = RepositoriesDB.create(server_config=server_config, simulation_config=config).measurement_repository(client_id=simulator.client_id)

    assert [entry.values for entry in repository.all()] == [(ProtocolInterfaceValue(name=name, value=[1.0, 2.0]),)]
    assert read_database_results(database=server_config.database).rows == ((1.0, 2.0),)


def _server_config_of_a_database_with_berlin_time(cluster: PostgresTestCluster) -> ServerConfig:
    database_name = f"test_{uuid4().hex}"
    cluster.create_database(name=database_name)
    cluster.execute(sql.SQL("ALTER DATABASE {} SET timezone TO 'Europe/Berlin'").format(sql.Identifier(database_name)))
    return cluster.server_config(database_name=database_name)
