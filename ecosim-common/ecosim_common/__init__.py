import atexit

from ecosim_common.tech.shutdown_manager import ShutdownManager

# registered before Dask and multiprocessing are imported, so it runs after their exit hooks
atexit.register(ShutdownManager.ignore_signals_while_exiting)
