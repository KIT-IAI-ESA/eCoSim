"""The end of a process only shows from outside, so each test runs a script in its own process."""

import subprocess
import sys

from ecosim_common.tech.shutdown_manager import ShutdownManager

SCRIPT_START = """
import atexit
import signal


def print_ignored_signals():
    signals = (signal.SIGINT, *ShutdownManager.TERMINATE_SIGNALS)
    print([signal_number.name for signal_number in signals if signal.getsignal(signal_number) == signal.SIG_IGN])


# registered first, so it runs last
atexit.register(print_ignored_signals)
"""
ALL_SIGNALS_IGNORED = str(["SIGINT", *(terminate_signal.name for terminate_signal in ShutdownManager.TERMINATE_SIGNALS)])


def _run_script(script: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", SCRIPT_START + script],
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_signals_are_ignored_at_the_very_end_of_a_process() -> None:
    result = _run_script(
        """
from ecosim_common.tech.shutdown_manager import ShutdownManager

ShutdownManager().init()
signal.raise_signal(signal.SIGINT)
""",
    )

    assert result.returncode == ShutdownManager.INTERRUPT_EXIT_CODE, result.stderr
    assert result.stdout.splitlines() == [ALL_SIGNALS_IGNORED]


def test_signals_are_not_ignored_yet_in_the_exit_hook_of_multiprocessing() -> None:
    """A hanging exit hook of Dask or multiprocessing can still be stopped with Ctrl-C."""
    result = _run_script(
        """
# the first import of ecosim-hpc, it imports Dask and multiprocessing before the manager
import ecosim_common.tech.dask.init_dask
from ecosim_common.tech.shutdown_manager import ShutdownManager
from multiprocessing.util import Finalize

# runs in the exit hook of multiprocessing
Finalize(None, print_ignored_signals, exitpriority=0)
""",
    )

    assert result.returncode == ShutdownManager.SUCCESS_EXIT_CODE, result.stderr
    assert result.stdout.splitlines() == ["[]", ALL_SIGNALS_IGNORED]
