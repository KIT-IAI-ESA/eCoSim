from __future__ import annotations

import urllib.error
import urllib.request
from dataclasses import dataclass
from http.client import HTTPException
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile, ZipInfo

from ecosim_common.tech.datetime.readable_duration import readable_duration
from ecosim_common.tech.one_line_errors import one_line_message

RELEASES_ADDRESS = "https://github.com/KIT-IAI-ESA/eCoSim/releases/download"


@dataclass(frozen=True)
class ExampleZip:
    """The zip of an example, attached to the GitHub release of a version."""

    name: str
    version: str
    address: str
    timeout_in_seconds: float = 30

    @staticmethod
    def of_release(name: str, version: str, releases_address: str = RELEASES_ADDRESS) -> ExampleZip:
        return ExampleZip(name=name, version=version, address=f"{releases_address}/v{version}/{name}.zip")

    def download_and_unpack_into(self, target: Path) -> None:
        with self._downloaded() as archive:
            # every entry is checked before the first file is written
            files = [(entry, self._path_of(entry=entry, target=target)) for entry in archive.infolist()]
            for entry, path in files:
                self._write(content=archive.read(entry), entry=entry, path=path)

    def _downloaded(self) -> ZipFile:
        try:
            with urllib.request.urlopen(self.address, timeout=self.timeout_in_seconds) as response:
                return ZipFile(BytesIO(response.read()))
        except (OSError, HTTPException) as error:
            raise ValueError(self._download_message(error=error)) from error
        except BadZipFile as error:
            raise ValueError(f"The download of {self.address} is not a zip file. Download this file by hand and unzip it.") from error

    def _download_message(self, error: Exception) -> str:
        if isinstance(error, urllib.error.HTTPError) and error.code == 404:
            return (
                f"Could not download {self.address}: version {self.version} has no release with this example. "
                + f"In a clone of the repository the example is in examples/{self.name}."
            )
        return f"Could not download {self.address}: {self._reason_of(error=error)}. Download this file by hand and unzip it."

    def _reason_of(self, error: Exception) -> str:
        if isinstance(error, urllib.error.HTTPError):
            return f"the server answered {error.code} {error.reason}"
        reason = error.reason if isinstance(error, urllib.error.URLError) else error
        if isinstance(reason, TimeoutError):
            return f"no answer within {readable_duration(seconds=self.timeout_in_seconds)}"
        return one_line_message(error=reason) if isinstance(reason, Exception) else str(reason)

    def _path_of(self, entry: ZipInfo, target: Path) -> Path:
        parts = PurePosixPath(entry.filename).parts
        path = target.joinpath(*parts[1:])
        # the last check is for a drive letter on Windows
        if parts[:1] != (self.name,) or ".." in parts or not path.is_relative_to(target):
            raise ValueError(
                f"The zip from {self.address} was not unpacked: its entry {entry.filename} is not inside {self.name}/. Nothing was written.",
            )
        return path

    @staticmethod
    def _write(content: bytes, entry: ZipInfo, path: Path) -> None:
        if entry.is_dir():
            path.mkdir(parents=True, exist_ok=True)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        # the upper half of external_attr is the Unix mode
        if entry.external_attr >> 16 & 0o100:
            path.chmod(path.stat().st_mode | 0o111)
