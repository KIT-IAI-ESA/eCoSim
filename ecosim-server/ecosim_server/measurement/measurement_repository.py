import datetime
from abc import abstractmethod, ABC
from typing import Tuple, List, Sequence

from ecosim_common.communication.data.protocol_interface_value import ProtocolInterfaceValue
from ecosim_server.measurement.measurement_entry import MeasurementEntry

MODULE_PREFIX = "module_"


class MeasurementRepository(ABC):
    @abstractmethod
    def add(
        self,
        values: Tuple[ProtocolInterfaceValue, ...],
        timestamp: datetime.datetime,
    ) -> None:
        pass

    def add_all(self, entries: Sequence[MeasurementEntry]) -> None:
        for entry in entries:
            self.add(values=entry.values, timestamp=entry.timestamp)

    @abstractmethod
    def all(self) -> List[MeasurementEntry]:
        pass

    @abstractmethod
    def remove_starting_at(self, timestamp: datetime.datetime) -> None:
        """Removes the measurements at and after the timestamp."""
