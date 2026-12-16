from __future__ import annotations

import datetime
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, List, override

from ecosim_common.communication.data.protocol_interface_value import ProtocolInterfaceValue
from ecosim_common.config.client_id import ClientID
from ecosim_common.config.interface_type import InterfaceType
from ecosim_common.config.model_interface_server import ModelInterfaceServer
from ecosim_common.tech.logger.logger import ESPLogger
from sqlalchemy import FLOAT, JSON, Column, DateTime
from sqlalchemy.exc import DBAPIError

from ecosim_server.config.simulation_config import ClientSimulatorConfig, SimulationConfig
from ecosim_server.measurement.measurement_entry import MeasurementEntry
from ecosim_server.measurement.measurement_repository import MODULE_PREFIX, MeasurementRepository
from ecosim_server.tech.db.db_connection import DBConnection
from ecosim_server.tech.db.sqlalchemy_base import SimControlDB_Base

IDENTIFIER_LIMIT_IN_BYTES = 63


@dataclass(frozen=True)
class MeasurementRepositoryDB(MeasurementRepository):
    _logger: ClassVar[ESPLogger] = ESPLogger("MeasurementRepositoryDB")

    _db_connection: DBConnection = field()
    _dynamic_table: type = field()
    _interface_name_to_column_name: dict[str, str] = field()
    _interface_name_to_json_column_name: dict[str, str] = field()
    # the JSON columns that the table has, each one comes with the first array of its interface
    _json_column_names: set[str] = field()
    _start_date: datetime.datetime = field()

    @staticmethod
    def create(
        simulation_config: SimulationConfig,
        client_id: ClientID,
        db_connection: DBConnection,
    ) -> MeasurementRepositoryDB:
        client_config = simulation_config.client_simulator_config_for(client_id)
        if client_config is None:
            raise RuntimeError(f"No config for clientID {client_id} found.")
        interface_name_to_column_name = MeasurementRepositoryDB._create_interface_name_to_column_name(client_config)
        interface_name_to_json_column_name = MeasurementRepositoryDB._create_interface_name_to_json_column_name(client_config)
        table_name = MeasurementRepositoryDB.table_name_of(simulator_name=client_config.simulator_name)
        # a restored run keeps the JSON columns of its table
        json_column_names = set(interface_name_to_json_column_name.values()).intersection(db_connection.column_names(table_name=table_name))
        dynamic_table = MeasurementRepositoryDB._create_dynamic_class(
            client_config=client_config,
            interface_name_to_column_name=interface_name_to_column_name,
            json_column_names=json_column_names,
        )
        try:
            db_connection.create_measurement_table(dynamic_table)
        except DBAPIError as error:
            table = f"{db_connection.default_schema}.{table_name}"
            raise RuntimeError(f"Cannot create the PostgreSQL table {table}: {str(error.orig).splitlines()[0]}") from error
        return MeasurementRepositoryDB(
            _db_connection=db_connection,
            _dynamic_table=dynamic_table,
            _interface_name_to_column_name=interface_name_to_column_name,
            _interface_name_to_json_column_name=interface_name_to_json_column_name,
            _json_column_names=json_column_names,
            _start_date=simulation_config.start_date,
        )

    @staticmethod
    def _create_dynamic_class(
        client_config: ClientSimulatorConfig,
        interface_name_to_column_name: dict[str, str],
        json_column_names: set[str],
    ) -> type:
        table_name = MeasurementRepositoryDB.table_name_of(simulator_name=client_config.simulator_name)

        attributes = {
            "__tablename__": table_name,
            "timestamp": Column(DateTime(timezone=True), primary_key=True),
        }
        for column_name in interface_name_to_column_name.values():
            attributes[column_name] = Column(FLOAT)
        for column_name in json_column_names:
            attributes[column_name] = Column(JSON)

        dynamic_class = type(table_name, (SimControlDB_Base,), attributes)
        return dynamic_class

    @staticmethod
    def _create_interface_name_to_column_name(
        client_config: ClientSimulatorConfig,
    ) -> dict[str, str]:
        interface_name_to_column_name: dict[str, str] = {}
        for interface in client_config.interfaces:
            column_name = MeasurementRepositoryDB.column_name_of_server_interface(interface)
            interface_name_to_column_name[interface.name] = column_name
        return interface_name_to_column_name

    @staticmethod
    def _create_interface_name_to_json_column_name(
        client_config: ClientSimulatorConfig,
    ) -> dict[str, str]:
        interface_name_to_json_column_name: dict[str, str] = {}
        for interface in client_config.interfaces:
            column_name = MeasurementRepositoryDB.json_column_name_of_server_interface(interface)
            interface_name_to_json_column_name[interface.name] = column_name
        return interface_name_to_json_column_name

    @staticmethod
    def table_name_of(simulator_name: str) -> str:
        return f"{MODULE_PREFIX}{simulator_name.lower()}"

    @staticmethod
    def column_name_of_server_interface(interface: ModelInterfaceServer) -> str:
        return f"{'i' if interface.type == InterfaceType.INPUT else 'o'}_{interface.name.lower()}"

    @staticmethod
    def json_column_name_of_server_interface(interface: ModelInterfaceServer) -> str:
        return MeasurementRepositoryDB.json_column_name_of(number_column_name=MeasurementRepositoryDB.column_name_of_server_interface(interface))

    @staticmethod
    def json_column_name_of(number_column_name: str) -> str:
        # cut like PostgreSQL does it, so that the name is the one in the table
        return f"{number_column_name}_json".encode()[:IDENTIFIER_LIMIT_IN_BYTES].decode(errors="ignore")

    def _select_column(
        self,
        value: ProtocolInterfaceValue,
    ) -> str:
        if isinstance(value.value, float):
            return self._interface_name_to_column_name[value.name]
        elif isinstance(value.value, Sequence) and not isinstance(value.value, (str, bytes)):  # type: ignore
            # ignore match on str or bytes -> the exclusion is implemented as a failsafe if at any time str or bytes is a valid value type
            return self._json_column_of(interface_name=value.name)
        self._logger.error("Unknown value type: %s -> handling it as json, but you need to fix this.", type(value.value))
        return self._json_column_of(interface_name=value.name)

    def _json_column_of(self, interface_name: str) -> str:
        """Adds the JSON column to the table the first time the interface needs it."""
        column_name = self._interface_name_to_json_column_name[interface_name]
        if column_name not in self._json_column_names:
            self._db_connection.add_column(table=self._dynamic_table, column=Column(column_name, JSON))
            self._json_column_names.add(column_name)
        return column_name

    @override
    def add(self, entries: Sequence[MeasurementEntry]) -> None:
        """Stores the entries in one transaction."""
        with self._db_connection.session() as session:
            session.add_all(
                self._dynamic_table(
                    timestamp=entry.timestamp,
                    **{self._select_column(value): value.value for value in entry.values},
                )
                for entry in entries
            )
            session.commit()

    @override
    def all(self) -> List[MeasurementEntry]:
        result: List[MeasurementEntry] = []
        with self._db_connection.session() as session:
            ts_col = getattr(self._dynamic_table, "timestamp")
            # plain rows, because the session keeps only one object for two times with the same clock time
            rows: List[Any] = session.query(getattr(self._dynamic_table, "__table__")).order_by(ts_col.asc()).all()
            for row in rows:
                values_list: List[ProtocolInterfaceValue] = []
                # First, collect scalar (float) values
                for interface_name, column_name in self._interface_name_to_column_name.items():
                    val = getattr(row, column_name)
                    if val is not None:
                        values_list.append(ProtocolInterfaceValue(name=interface_name, value=val))
                # Then, collect JSON (sequence) values
                for interface_name, json_column_name in self._interface_name_to_json_column_name.items():
                    val = getattr(row, json_column_name) if json_column_name in self._json_column_names else None
                    if val is not None:
                        values_list.append(ProtocolInterfaceValue(name=interface_name, value=val))
                # Deterministic order by interface name
                values_list.sort(key=lambda v: str(v.name))
                # PostgreSQL stores no time zone, the files have the one of the start date
                result.append(MeasurementEntry(values=tuple(values_list), timestamp=row.timestamp.astimezone(self._start_date.tzinfo)))
        return result

    @override
    def remove_starting_at(self, timestamp: datetime.datetime) -> None:
        with self._db_connection.session() as session:
            timestamp_column = getattr(self._dynamic_table, "timestamp")
            session.query(self._dynamic_table).filter(timestamp_column >= timestamp).delete()
            session.commit()
