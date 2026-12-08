from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from ecosim_common.tech.logger.logger import ESPLogger
from ecosim_server.measurement.server_time_measurement import ServerTimeMeasurement


class ServerTimeMeasurementRepository(ABC):
    _logger: ClassVar[ESPLogger] = ESPLogger("ServerTimeMeasurementRepository")

    @abstractmethod
    def put(
        self,
        server_time_measurement: ServerTimeMeasurement,
    ) -> None:
        pass
