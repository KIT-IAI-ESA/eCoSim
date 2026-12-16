import importlib.util
import shutil
import sys
from pathlib import Path

from ecosim_common.client.config.client_type import ClientType

HOW_TO_INSTALL_THE_PYRO5_CLIENT = (
    'Install it with uv tool install "ecosim-cli[pyro5]", or with pip install "ecosim[pyro5]" in the virtual environment of ecosim.'
)


def server_program() -> list[str]:
    return [sys.executable, "-m", "ecosim_server.main"]


def client_program(client_type: ClientType, simulator_directory_path: Path, search_path: str | None = None) -> list[str]:
    if importlib.util.find_spec(client_type.package) is not None:
        return [sys.executable, "-m", f"{client_type.package}.main"]
    # the MATLAB client needs Python 3.12 and often has its own environment
    found = client_on_the_path(client_type=client_type, search_path=search_path)
    if found is None:
        raise FileNotFoundError(_how_to_install(client_type=client_type, simulator_directory_path=simulator_directory_path))
    return [found]


def client_on_the_path(client_type: ClientType, search_path: str | None = None) -> str | None:
    return shutil.which(client_type.console_script, path=search_path)


def _how_to_install(client_type: ClientType, simulator_directory_path: Path) -> str:
    script = client_type.console_script
    match client_type:
        case ClientType.Matlab:
            return (
                f"{simulator_directory_path} is a MATLAB model, but {script} is not installed. Install the MATLAB client in a Python 3.12 "
                + "environment and put that environment on the PATH. See the MATLAB client guide."
            )
        case ClientType.Pyro5:
            return f"{simulator_directory_path} is a Pyro5 model, but {script} is not installed. {HOW_TO_INSTALL_THE_PYRO5_CLIENT}"
        case _:
            return f"{simulator_directory_path} needs {script}. It is not installed."
