from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Tuple, ClassVar, Any

from ecosim_common.config.interface_type import InterfaceType
from ecosim_common.config.model_interface_server import ModelInterfaceServer
from ecosim_common.simulation.model_interface_id import ModelInterfaceId
from ecosim_common.communication.data.model_interface_ids import ModelInterfaceIds
from ecosim_common.communication.data.protocol_interface_value import InterfaceValue
from ecosim_common.communication.data.server_interface_settings import (
    ServerInterfaceSettings,
)
from ecosim_common.simulation.simulator_interface_id import SimulatorInterfaceId
from ecosim_common.tech.datetime.readable_duration import readable_duration
from ecosim_common.tech.datetime.readable_period import readable_period
from ecosim_common.tech.json.read_json_file import read_json_file
from ecosim_common.tech.logger.logger import ESPLogger
from ecosim_common.tech.logger.global_logger import GlobalLogger
from ecosim_common.config.client_id import ClientID
from ecosim_server.config.connection_check import check_connections
from ecosim_server.config.simulation_config_keys import DEFAULT_START_DATE, missing_key_problems, simulator_key_problems, unknown_key_warnings


@dataclass(frozen=True)
class SimulationConfig:
    logger: ClassVar[ESPLogger] = ESPLogger("SimulationConfig")

    clients: List[ClientSimulatorConfig]
    steps: int
    step_size_in_ms: int
    start_date: datetime
    logical_delays: List[LogicalDelay]
    pace: float = 1.0
    restore: bool = False
    config_file: Path | None = None
    step_size_in_us: int | None = None

    @property
    def step_size_in_microseconds(self) -> int:
        """Returns step size in microseconds, converting from milliseconds if needed."""
        if self.step_size_in_us is not None:
            return self.step_size_in_us
        return self.step_size_in_ms * 1000

    @staticmethod
    def of_config_file_and_params(
        simulation_config_file: Path,
        steps: int | None,
        step_size_override: int | None = None,
        time_unit_override: str = "milliseconds",
        pace: float = 1.0,
        restore: bool = False,
    ) -> SimulationConfig:
        config = SimulationConfig._load_config(simulation_config_file)
        problems = missing_key_problems(
            raw_config=config,
            simulation_config_file=simulation_config_file,
            has_step_size_override=step_size_override is not None,
            has_steps_override=steps is not None,
        )
        if problems:
            raise ValueError("\n".join(problems))
        for warning in unknown_key_warnings(raw_config=config, simulation_config_file=simulation_config_file):
            SimulationConfig.logger.warning("%s", warning)
        if steps is not None and "steps" in config["setup"]:
            SimulationConfig.logger.info(
                '--steps %s overrides "steps": %s in the setup of %s.',
                steps,
                config["setup"]["steps"],
                simulation_config_file,
            )
        check_connections(raw_simulators=config["simulators"], raw_logical_delays=config["logical_delays"])
        clients: List[ClientSimulatorConfig] = SimulationConfig._load_all_clients(
            config,
        )
        logical_delays: List[LogicalDelay] = [
            LogicalDelay.of_config(logical_delay, logical_delay_index, clients)
            for logical_delay_index, logical_delay in enumerate(
                config["logical_delays"],
            )
        ]

        # Handle time unit configuration
        setup = config["setup"]

        if step_size_override:
            # CLI override: use time_unit_override to determine interpretation
            time_unit = time_unit_override.lower()
            if time_unit == "microseconds":
                step_size_in_us = step_size_override
                step_size_in_ms = step_size_override // 1000
            elif time_unit == "milliseconds":
                step_size_in_ms = step_size_override
                step_size_in_us = step_size_override * 1000
            else:
                raise ValueError(f"Invalid time_unit_override '{time_unit}'. Must be 'milliseconds' or 'microseconds'")
        elif "delta_t" not in setup:
            raise ValueError("Config must specify 'delta_t' in setup section")
        else:
            # Check time_unit flag (defaults to milliseconds for backward compatibility)
            time_unit = setup.get("time_unit", "milliseconds").lower()
            delta_t = int(setup["delta_t"])

            if time_unit == "microseconds":
                step_size_in_us = delta_t
                step_size_in_ms = delta_t // 1000
            elif time_unit == "milliseconds":
                step_size_in_ms = delta_t
                step_size_in_us = delta_t * 1000
            else:
                raise ValueError(f"Invalid time_unit '{time_unit}'. Must be 'milliseconds' or 'microseconds'")

        return SimulationConfig(
            clients=clients,
            steps=steps if steps is not None else int(config["setup"]["steps"]),
            step_size_in_ms=step_size_in_ms,
            step_size_in_us=step_size_in_us,
            pace=pace,
            start_date=SimulationConfig._parse_start_date(
                config["setup"].get("start_date", DEFAULT_START_DATE),
            ),
            logical_delays=logical_delays,
            restore=restore,
            config_file=simulation_config_file,
        )

    @staticmethod
    def _parse_start_date(value: str) -> datetime:
        start_date = datetime.fromisoformat(value)
        if start_date.utcoffset() is None:
            raise RuntimeError(f"setup.start_date '{value}' has no time zone offset. Add one, like 'Z' or '+01:00' after the time.")
        return start_date

    def __post_init__(self) -> None:
        self._validate_clients(clients=self.clients)

    def _validate_clients(
        self,
        clients: List[ClientSimulatorConfig],
    ) -> None:
        all_client_ids = []
        for client in clients:
            if client.client_id in all_client_ids:
                raise Exception(f"Duplicate simulator id in config: {client.client_id}")
            all_client_ids.append(client.client_id)

    @staticmethod
    def clients_of_file(simulation_config_file: Path) -> List[ClientSimulatorConfig]:
        config = SimulationConfig._load_config(simulation_config_file)
        problems = simulator_key_problems(raw_config=config, simulation_config_file=simulation_config_file)
        if problems:
            raise ValueError("\n".join(problems))
        return SimulationConfig._load_all_clients(config)

    @staticmethod
    def start_date_of_file(simulation_config_file: Path) -> datetime:
        setup = SimulationConfig._load_config(simulation_config_file).get("setup", {})
        return SimulationConfig._parse_start_date(setup.get("start_date", DEFAULT_START_DATE))

    @staticmethod
    def _load_all_clients(server_config: dict[str, Any]) -> List[ClientSimulatorConfig]:
        clients: List[ClientSimulatorConfig] = []
        for block in server_config["simulators"]:
            clients.append(ClientSimulatorConfig.of_configs(block, server_config))
        return clients

    @staticmethod
    def _load_config(simulation_config_file: Path) -> dict[str, Any]:
        return read_json_file(file=simulation_config_file)

    def client_simulator_config_for(
        self,
        client_id: ClientID,
    ) -> ClientSimulatorConfig | None:
        for client in self.clients:
            if client.model_name == client_id.model_name and client.simulator_name == client_id.simulator_name:
                return client
        SimulationConfig.logger.warning("Cannot find simulator config for client %s", client_id)
        return None

    def missing_required_interface_names(
        self,
        client_id: ClientID,
        client_interface_ids: ModelInterfaceIds,
    ) -> List[str]:
        client_simulation_config = self.client_simulator_config_for(client_id)
        if client_simulation_config is None:
            return []
        return [
            interface.name
            for interface in client_simulation_config.interfaces
            if interface.required and interface.model_interface_id not in client_interface_ids.interfaces
        ]

    def date_time_for_step(
        self,
        step: int,
    ) -> datetime:
        # (step + 1) because the first step is step 0 and therefore the simulation time is already start_date + step_size
        return self.start_date + timedelta(microseconds=(step + 1) * self.step_size_in_microseconds)

    def date_time_to_step(
        self,
        date: datetime,
    ) -> int:
        passed_microseconds = date.timestamp() * 1_000_000 - self.start_date.timestamp() * 1_000_000
        plausibility_check = passed_microseconds % self.step_size_in_microseconds == 0
        if not plausibility_check:
            raise RuntimeError(f"Date time {date} is not a plausible step time.")
        # (step - 1) because the first step is step 0
        return int(passed_microseconds / self.step_size_in_microseconds) - 1

    def print_for_start_up(self) -> None:
        GlobalLogger.print_values(
            header="SIMULATION CONFIG",
            value_pairs={
                "Step size": f"{self.step_size_in_ms} ms ({readable_duration(self.step_size_in_ms / 1000)})",
                "Step size (in us)": self.step_size_in_microseconds,
                "Steps": f"{self.steps:,}",
                "Simulated period": self.simulated_period_text(completed_steps=self.steps),
                "Expected clients": [client.client_id for client in self.clients],
            },
        )

    def simulated_period_text(self, completed_steps: int) -> str:
        return readable_period(start=self.start_date, end=self.date_time_for_step(step=completed_steps - 1))

    def client_ids(self) -> Tuple[ClientID, ...]:
        return tuple([client.client_id for client in self.clients])


@dataclass(frozen=True)
class ClientSimulatorConfig:
    simulator_name: str
    model_name: str
    interfaces: List[ModelInterfaceServer]
    client_id: ClientID

    @staticmethod
    def of_configs(
        config: dict[str, Any],
        server_config: dict[str, Any],
    ) -> ClientSimulatorConfig:
        simulator_name = config["name"]
        model_name = config["model"]
        interfaces: List[ModelInterfaceServer] = []
        for interface in config["interfaces"]:
            interfaces.append(
                ModelInterfaceServer.of_config_json(
                    simulator_name=simulator_name,
                    model_name=model_name,
                    raw_interface=interface,
                    raw_simulators=server_config["simulators"],
                ),
            )
        return ClientSimulatorConfig(
            simulator_name=simulator_name,
            model_name=model_name,
            interfaces=interfaces,
            client_id=ClientID(
                model_name,
                simulator_name,
            ),
        )

    def to_server_interface_settings(self) -> ServerInterfaceSettings:
        inputs = [interface.interface_id() for interface in self.interfaces if interface.type == InterfaceType.INPUT]
        outputs = [interface.interface_id() for interface in self.interfaces if interface.type == InterfaceType.OUTPUT]
        return ServerInterfaceSettings(
            inputs=inputs,
            outputs=outputs,
        )

    def output_interfaces(self) -> Tuple[ModelInterfaceServer, ...]:
        return tuple(interface for interface in self.interfaces if interface.type == InterfaceType.OUTPUT)

    def input_interfaces(self) -> Tuple[ModelInterfaceServer, ...]:
        return tuple(interface for interface in self.interfaces if interface.type == InterfaceType.INPUT)


class LogicalDelay:
    @staticmethod
    def of_config(
        logical_delay_block_raw_json: dict[str, Any],
        logical_delay_index: int,
        clients: List[ClientSimulatorConfig],
    ) -> LogicalDelay:
        return LogicalDelay(
            delayed_time_steps=int(logical_delay_block_raw_json["delay"]),
            logical_delay_connections=[
                LogicalDelayConnection.of_config(
                    logical_delay_interface,
                    clients,
                    logical_delay_index,
                )
                for logical_delay_interface in logical_delay_block_raw_json["output_connections"]
            ],
        )

    def __init__(
        self,
        delayed_time_steps: int,
        logical_delay_connections: List[LogicalDelayConnection],
    ):
        if delayed_time_steps < 1:
            raise RuntimeError(f"A logical delay must be at least 1 step long, got {delayed_time_steps}")
        self.delayed_time_steps: int = delayed_time_steps
        self.logical_delay_connections: List[LogicalDelayConnection] = logical_delay_connections

    def __str__(self) -> str:
        return f"LogicalDelay(delayed_time_step: {self.delayed_time_steps}, connections: [{self.logical_delay_connections}])"

    def __repr__(self) -> str:
        return self.__str__()


class LogicalDelayConnection:
    @staticmethod
    def of_config(
        delay_raw_json: dict[str, Any],
        clients: List[ClientSimulatorConfig],
        logical_delay_index: int,
    ) -> LogicalDelayConnection:
        output_interface = LogicalDelayConnection._find_output_interface(
            delay_raw_json,
            clients,
        )
        return LogicalDelayConnection(
            start_value=LogicalDelayConnection._to_floats(delay_raw_json["start_value"]),
            input_interface=LogicalDelayConnection._find_input_interface_for(
                output_interface,
                clients,
                logical_delay_index,
            ),
            output_interface=output_interface,
        )

    @staticmethod
    def _to_floats(raw_value: Any) -> Any:
        if isinstance(raw_value, list):
            return [LogicalDelayConnection._to_floats(item) for item in raw_value]
        return float(raw_value)

    @staticmethod
    def _find_input_interface_for(
        output_simulator_interface_id: SimulatorInterfaceId,
        clients: List[ClientSimulatorConfig],
        logical_delay_index: int,
    ) -> SimulatorInterfaceId:
        output_interface = LogicalDelayConnection.server_model_interface_by_simulator_interface_id(
            clients=clients,
            simulator_interface_id=output_simulator_interface_id,
        )
        if not output_interface:
            raise RuntimeError(
                f"{output_simulator_interface_id} was not found in simulation config",
            )
        input_interface_id: SimulatorInterfaceId | None = None

        for client in clients:
            matching_interfaces = [
                connected_to_data.simulator_interface_id
                for client_interface in client.interfaces
                if output_simulator_interface_id == client_interface.simulator_interface_id
                for connected_to_data in client_interface.connected_to
                if str(logical_delay_index + 1) in connected_to_data.delay_path
            ]
            if len(matching_interfaces) == 1:
                input_interface_id = matching_interfaces[0]
            elif len(matching_interfaces) >= 1:
                SimulationConfig.logger.error(
                    "There are multiple matching input interfaces for %s but there must only be one. "
                    "The first one is used but you need to investigate this issue.",
                    output_simulator_interface_id,
                )
                input_interface_id = matching_interfaces[0]
        if input_interface_id:
            return input_interface_id
        else:
            raise RuntimeError(
                f"No input interface for {output_simulator_interface_id} found.",
            )

    @staticmethod
    def server_model_interface_by_simulator_interface_id(
        clients: List[ClientSimulatorConfig],
        simulator_interface_id: SimulatorInterfaceId,
    ) -> ModelInterfaceServer | None:
        client = next(
            (
                client
                for client in clients
                if client.simulator_name == simulator_interface_id.simulator_name
                and client.model_name == simulator_interface_id.model_interface_id.model_name
            ),
            None,
        )
        if client is None:
            SimulationConfig.logger.warning(
                "Querying the simulation config for simulator interface id '%s' was not successful -> no clients match the criteria",
                simulator_interface_id,
            )
            return None
        for interface in client.interfaces:
            if interface.simulator_interface_id == simulator_interface_id:
                return interface
        SimulationConfig.logger.warning(
            "Querying the simulation config for simulator interface id '%s' was not successful -> "
            "client was found (%s) but does not contain a matching interface",
            simulator_interface_id,
            client.client_id,
        )
        return None

    @staticmethod
    def _find_output_interface(
        delay_raw_json: dict[str, Any],
        clients: List[ClientSimulatorConfig],
    ) -> SimulatorInterfaceId:
        output_simulator_name: str = delay_raw_json["destination_simulator_name"]
        for client in clients:
            if client.simulator_name == output_simulator_name:
                return SimulatorInterfaceId(
                    simulator_name=output_simulator_name,
                    model_interface_id=ModelInterfaceId(
                        model_name=client.model_name,
                        interface=delay_raw_json["destination_interface_name"],
                    ),
                )
        raise RuntimeError(
            f"Cannot parse {delay_raw_json} since there is no simulator '{output_simulator_name}' in the client configs",
        )

    def __init__(
        self,
        start_value: InterfaceValue,
        input_interface: SimulatorInterfaceId,
        output_interface: SimulatorInterfaceId,
    ):
        self.start_value = start_value
        self.input_interface = input_interface
        self.output_interface = output_interface

    def __str__(self) -> str:
        return (
            f"LogicalDelayConnection(start_value={self.start_value}, input_interface='{self.input_interface}', "
            + f"output_interface='{self.output_interface}')"
        )

    def __repr__(self) -> str:
        return self.__str__()
