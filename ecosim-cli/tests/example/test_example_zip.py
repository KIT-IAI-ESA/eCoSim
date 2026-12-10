import socket
from pathlib import Path

import pytest
from ecosim.example.example_zip import ExampleZip
from ecosim_common.tech.port_utils import get_free_port
from ecosim_test_common.timeouts import SHORT_TIMEOUT_IN_SECONDS

from tests.example.local_releases import LocalReleases


def test_a_version_without_a_release_names_the_address_and_the_example_in_a_clone(tmp_path: Path) -> None:
    with LocalReleases.served_from(directory=tmp_path) as releases:
        example_zip = ExampleZip.of_release(name="building", version="0.0.1", releases_address=releases.address)

        with pytest.raises(ValueError) as error:
            example_zip.download_and_unpack_into(target=tmp_path / "building")

    assert str(error.value) == (
        f"Could not download {releases.address}/v0.0.1/building.zip: version 0.0.1 has no release with this example. "
        + "In a clone of the repository the example is in examples/building."
    )
    assert list(tmp_path.iterdir()) == []


def test_without_a_connection_the_error_names_the_address_and_what_to_do_by_hand(tmp_path: Path) -> None:
    address = f"http://127.0.0.1:{get_free_port()}/building.zip"

    with pytest.raises(ValueError) as error:
        ExampleZip(name="building", version="1.2.3", address=address).download_and_unpack_into(target=tmp_path / "building")

    # the reason in between is the text of the operating system
    assert str(error.value).startswith(f"Could not download {address}: ")
    assert str(error.value).endswith(". Download this file by hand and unzip it.")


def test_a_server_that_does_not_answer_in_time_ends_the_download(tmp_path: Path) -> None:
    # it takes the connection but never answers
    with socket.create_server(("127.0.0.1", 0)) as silent_server:
        address = f"http://127.0.0.1:{silent_server.getsockname()[1]}/building.zip"
        example_zip = ExampleZip(name="building", version="1.2.3", address=address, timeout_in_seconds=SHORT_TIMEOUT_IN_SECONDS)

        with pytest.raises(ValueError, match="no answer within"):
            example_zip.download_and_unpack_into(target=tmp_path / "building")


def test_a_download_that_is_no_zip_file_is_refused(tmp_path: Path) -> None:
    (tmp_path / "building.zip").write_text("<html>Sign in to the network</html>", encoding="utf-8")
    address = (tmp_path / "building.zip").as_uri()

    with pytest.raises(ValueError) as error:
        ExampleZip(name="building", version="1.2.3", address=address).download_and_unpack_into(target=tmp_path / "building")

    assert str(error.value) == f"The download of {address} is not a zip file. Download this file by hand and unzip it."
