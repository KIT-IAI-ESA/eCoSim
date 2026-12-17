import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Mapping, Sequence

from ecosim_common.tech.datetime.readable_duration import readable_duration
from ecosim_common.tech.readable_count import readable_count
from ecosim_server.config.simulation_config import SimulationConfig

from ecosim.check.checked_simulator import CheckedSimulator


def simulator_lines(simulators: Sequence[CheckedSimulator]) -> list[str]:
    rows = [
        (
            simulator.name,
            simulator.client_type.readable_name,
            shown_path(path=simulator.directory.path),
            readable_count(count=simulator.input_count, noun="input"),
            readable_count(count=simulator.output_count, noun="output"),
        )
        for simulator in simulators
    ]
    widths = [max(len(row[column]) for row in rows) for column in range(5)] if rows else []
    return [
        f"  {name:<{widths[0]}}  {kind:<{widths[1]}}  {directory:<{widths[2]}}  {inputs:>{widths[3]}}  {outputs:>{widths[4]}}"
        for name, kind, directory, inputs, outputs in rows
    ]


def length_line(simulation_config: SimulationConfig) -> str:
    steps = readable_count(count=simulation_config.steps, noun="step")
    step_size = readable_duration(seconds=simulation_config.step_size_in_ms / 1000)
    return f"{steps} of {step_size}, from {simulation_config.simulated_period_text(completed_steps=simulation_config.steps)}."


def shown_path(path: Path) -> str:
    """Returns the path relative to the current folder when it is inside it."""
    absolute = path.absolute()
    return os.path.relpath(absolute) if absolute.is_relative_to(Path.cwd()) else str(absolute)


def ecosim_program(environment: Mapping[str, str] = os.environ, prefix: str = sys.prefix, base_prefix: str = sys.base_prefix) -> list[str]:
    # uv run and uvx set UV
    if not environment.get("UV"):
        return ["ecosim"]
    # both put their environment first on the PATH, but only uv run sets VIRTUAL_ENV to it
    own_environment = Path(prefix).resolve()
    is_first_on_path = Path(os.get_exec_path(env=environment)[0]).parent.resolve() == own_environment
    is_active = Path(environment.get("VIRTUAL_ENV", "")).resolve() == own_environment
    is_uvx = prefix != base_prefix and is_first_on_path and not is_active
    return ["uvx", "ecosim"] if is_uvx else ["uv", "run", "ecosim"]


def command_text(arguments: Sequence[str]) -> str:
    # the shells of Windows know no single quotes
    return subprocess.list2cmdline(arguments) if sys.platform == "win32" else shlex.join(arguments)


def with_shown_paths(text: str) -> str:
    """Replaces absolute paths inside the current folder with relative ones."""
    return text.replace(f"{Path.cwd()}{os.sep}", "")


def and_joined(texts: Sequence[str]) -> str:
    return texts[0] if len(texts) == 1 else f"{', '.join(texts[:-1])} and {texts[-1]}"


def it_or_them(count: int) -> str:
    return "it" if count == 1 else "them"
