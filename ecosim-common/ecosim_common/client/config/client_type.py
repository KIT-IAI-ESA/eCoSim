from __future__ import annotations

from enum import Enum
from typing import List, Tuple


class ClientType(Enum):
    FMU_2 = ("fmu_2", ("fmu", "fmu2"), "FMI 2.0", "ecosim_client_fmu_v2", "ecosim-client-fmu-v2")
    FMU_3 = ("fmu_3", ("fmu3",), "FMI 3.0", "ecosim_client_fmu_v3", "ecosim-client-fmu-v3")
    Matlab = ("matlab", (), "MATLAB", "ecosim_client_matlab", "ecosim-client-matlab")
    Pyro5 = ("pyro5", ("pyro",), "Pyro5", "ecosim_client_pyro5", "ecosim-client-pyro5")
    Python = ("python", (), "Python", "ecosim_client_python", "ecosim-client-python")

    def __init__(
        self,
        serialized: str,
        alternatives: Tuple[str, ...],
        readable_name: str,
        package: str,
        console_script: str,
    ):
        self.serialized: str = serialized
        self.readable_name: str = readable_name
        self.package: str = package
        self.console_script: str = console_script
        self._matches_internal: List[str] = [self.serialized]
        for alternative in alternatives:
            self._matches_internal.append(alternative.lower())

    @classmethod
    def of_string(
        cls,
        type: str,
    ) -> ClientType:
        if ClientType.FMU_2.matches_string(type):
            return ClientType.FMU_2
        if ClientType.FMU_3.matches_string(type):
            return ClientType.FMU_3
        if ClientType.Matlab.matches_string(type):
            return ClientType.Matlab
        if ClientType.Pyro5.matches_string(type):
            return ClientType.Pyro5
        if ClientType.Python.matches_string(type):
            return ClientType.Python
        raise TypeError(f"Unknown client type {type}")

    def matches_string(
        self,
        source: str,
    ) -> bool:
        return source.lower() in self._matches_internal
