from __future__ import annotations

import os
import re
import socket

GITHUB_CI_MACHINE = "github_ci_default"
DEFAULT_MACHINE_NAME_FOR_FALLBACK_LOCAL_REPOSITORY = "local_tuxedo_infinity_book_pro_15_gen9_amd"

FILE_NAME_DATE_TIME_FORMAT = "%Y-%m-%d_%H%M%S"

CI_TOLERANCE_PRIMARY = 1.7
CI_TOLERANCE_SECONDARY = 5.0
LOCAL_TOLERANCE_PRIMARY = 0.5
LOCAL_TOLERANCE_SECONDARY = 2.2
# short times vary by a few hundredths of a second, so smaller differences never count as slower
MINIMUM_DIFFERENCE_IN_SECONDS = 0.05


def current_machine() -> str:
    machine = os.environ.get("ECOSIM_PERFORMANCE_MACHINE")
    if machine:
        return machine
    return "local_" + re.sub(r"[^a-z0-9]+", "_", socket.gethostname().lower())


def fallback_machine_name_for_local_repository() -> str:
    return os.environ.get("ECOSIM_MACHINE_NAME_FOR_FALLBACK_LOCAL_REPOSITORY", default=DEFAULT_MACHINE_NAME_FOR_FALLBACK_LOCAL_REPOSITORY)


def is_local_machine(machine_name: str) -> bool:
    return machine_name.startswith("local_")


def primary_tolerance_for(machine_name: str) -> float:
    return CI_TOLERANCE_PRIMARY if machine_name == GITHUB_CI_MACHINE else LOCAL_TOLERANCE_PRIMARY


def secondary_tolerance_for(machine_name: str) -> float:
    return CI_TOLERANCE_SECONDARY if machine_name == GITHUB_CI_MACHINE else LOCAL_TOLERANCE_SECONDARY


def format_seconds(
    time: float | None,
) -> str:
    return "-" if time is None else f"{time:.3f}s"
