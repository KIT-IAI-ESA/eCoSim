import logging
from datetime import UTC, datetime

from ecosim_common.tech.logger.logger import default_log_format
from ecosim_server.config.simulation_config import SimulationConfig
from ecosim_server.simulation.step_progress import StepProgress
from ecosim_test_common.test_data.manual_clock import ManualClock


def log_line(level: str, logger: str, message: str) -> str:
    record = logging.LogRecord(name=logger, level=logging.getLevelName(level), pathname="", lineno=0, msg=message, args=None, exc_info=None)
    return logging.Formatter(fmt=default_log_format).format(record)


def progress_message(completed_steps: int, steps: int) -> str:
    """Returns the progress message of a server that completed these steps in ten seconds."""
    clock = ManualClock()
    start_date = datetime(year=2023, month=1, day=1, tzinfo=UTC)
    simulation_config = SimulationConfig(clients=[], steps=steps, step_size_in_ms=900_000, start_date=start_date, logical_delays=[])
    step_progress = StepProgress(_simulation_config=simulation_config, _clock=clock)
    step_progress.start(first_step=0)
    clock.advance(seconds=10)
    message = step_progress.step_completed(completed_steps=completed_steps)
    assert message is not None
    return message
