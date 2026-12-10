from __future__ import annotations

import shutil
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from typing import Iterator

from ecosim_common.tech.deployment.module_version import get_module_version
from ecosim_test_common.timeouts import WAIT_TIMEOUT_IN_SECONDS


@dataclass(frozen=True)
class LocalReleases:
    """A folder laid out like the GitHub releases, served over HTTP on a free local port."""

    directory: Path
    address: str

    @staticmethod
    @contextmanager
    def served_from(directory: Path) -> Iterator[LocalReleases]:
        request_handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
        server = ThreadingHTTPServer(server_address=("127.0.0.1", 0), RequestHandlerClass=request_handler)
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
        thread.start()
        try:
            yield LocalReleases(directory=directory, address=f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=WAIT_TIMEOUT_IN_SECONDS)

    def zip_file_of(self, name: str) -> Path:
        """Where the zip of an example of the installed version belongs."""
        return self.directory / f"v{get_module_version(name='ecosim-cli')}" / f"{name}.zip"

    def add_zip_of(self, example: Path) -> None:
        zip_file = self.zip_file_of(name=example.name)
        shutil.make_archive(base_name=str(zip_file.with_suffix("")), format="zip", root_dir=example.parent, base_dir=example.name)
