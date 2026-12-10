import contextlib
import os
import sys
from pathlib import Path
from typing import Iterator
from zipfile import ZipFile

import pytest
from ecosim.check.check_command import main as check_main
from ecosim.example.example_command import main
from ecosim_common.config.argument_parser import USAGE_ERROR_EXIT_CODE
from ecosim_common.tech.shutdown_manager import ShutdownManager
from ecosim_test_common.exit_code_and_error_line import exit_code_and_error_line
from ecosim_test_common.test_data.building_simulation import skip_unless_fmpy_loads_the_building_fmus, write_building_simulation

from tests.example.local_releases import LocalReleases


@pytest.fixture
def releases(tmp_path: Path) -> Iterator[LocalReleases]:
    directory = tmp_path / "releases"
    directory.mkdir()
    with LocalReleases.served_from(directory=directory) as local_releases:
        yield local_releases


@pytest.fixture
def building_example(tmp_path: Path) -> Path:
    return write_building_simulation(directory=tmp_path / "source" / "building")


def file_names_in(directory: Path) -> list[str]:
    return sorted(path.relative_to(directory).as_posix() for path in directory.rglob("*") if path.is_file())


def test_the_example_is_unpacked_into_the_given_folder(releases: LocalReleases, building_example: Path, tmp_path: Path) -> None:
    releases.add_zip_of(example=building_example)
    house_fmu = Path("modules") / "house" / "house.fmu"

    assert main(passed_arguments=["building", str(tmp_path / "my_building")], releases_address=releases.address) == ShutdownManager.SUCCESS_EXIT_CODE

    assert file_names_in(directory=tmp_path / "my_building") == file_names_in(directory=building_example)
    assert (tmp_path / "my_building" / house_fmu).read_bytes() == (building_example / house_fmu).read_bytes()


@skip_unless_fmpy_loads_the_building_fmus()
def test_the_unpacked_example_passes_the_check(
    releases: LocalReleases,
    building_example: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    releases.add_zip_of(example=building_example)
    main(passed_arguments=["building", str(tmp_path / "my_building")], releases_address=releases.address)
    capsys.readouterr()

    assert check_main(passed_arguments=[str(tmp_path / "my_building"), "--steps", "100"]) == ShutdownManager.SUCCESS_EXIT_CODE

    assert capsys.readouterr().out.splitlines()[0] == "Checked my_building: 3 simulators, no problems."


def test_without_a_folder_the_example_goes_into_a_folder_named_like_it(releases: LocalReleases, building_example: Path, tmp_path: Path) -> None:
    releases.add_zip_of(example=building_example)
    working_directory = tmp_path / "work"
    working_directory.mkdir()

    with contextlib.chdir(working_directory):
        main(passed_arguments=["building"], releases_address=releases.address)

    assert (working_directory / "building" / "server" / "simulation.json").is_file()


def test_the_report_ends_with_the_run_command_of_the_written_folder(
    releases: LocalReleases,
    building_example: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    releases.add_zip_of(example=building_example)

    main(passed_arguments=["building", str(tmp_path / "my_building")], releases_address=releases.address)

    lines = capsys.readouterr().out.splitlines()
    assert lines[-2].startswith("Wrote my_building: the building example of eCoSim ")
    assert lines[-1].startswith("Run it with: ")
    assert lines[-1].endswith(f"ecosim run {tmp_path / 'my_building'} --steps 100")


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no executable bit")
def test_an_executable_file_of_the_zip_stays_executable(releases: LocalReleases, building_example: Path, tmp_path: Path) -> None:
    (building_example / "run-server.sh").write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    (building_example / "run-server.sh").chmod(0o755)
    releases.add_zip_of(example=building_example)

    main(passed_arguments=["building", str(tmp_path / "my_building")], releases_address=releases.address)

    assert os.access(path=tmp_path / "my_building" / "run-server.sh", mode=os.X_OK)
    assert not os.access(path=tmp_path / "my_building" / "server" / "simulation.json", mode=os.X_OK)


def test_a_folder_that_is_not_empty_is_left_unchanged(releases: LocalReleases, building_example: Path, tmp_path: Path) -> None:
    releases.add_zip_of(example=building_example)
    (tmp_path / "my_building").mkdir()
    (tmp_path / "my_building" / "notes.txt").write_text("mine", encoding="utf-8")

    with pytest.raises(ValueError, match="my_building already exists and is not empty"):
        main(passed_arguments=["building", str(tmp_path / "my_building")], releases_address=releases.address)

    assert [path.name for path in (tmp_path / "my_building").iterdir()] == ["notes.txt"]


@pytest.mark.parametrize("entry", ["building/../../outside.txt", "/outside.txt", "outside/notes.txt"])
def test_a_zip_with_an_entry_outside_the_example_is_refused_and_nothing_is_written(releases: LocalReleases, tmp_path: Path, entry: str) -> None:
    zip_file = releases.zip_file_of(name="building")
    zip_file.parent.mkdir()
    with ZipFile(zip_file, mode="w") as archive:
        archive.writestr(zinfo_or_arcname="building/server/simulation.json", data="{}")
        archive.writestr(zinfo_or_arcname=entry, data="not mine")

    with pytest.raises(ValueError) as error:
        main(passed_arguments=["building", str(tmp_path / "work" / "my_building")], releases_address=releases.address)

    assert str(error.value) == (
        f"The zip from {releases.address}/{zip_file.relative_to(releases.directory).as_posix()} was not unpacked: "
        + f"its entry {entry} is not inside building/. Nothing was written."
    )
    assert not (tmp_path / "work").exists()
    assert sorted(path.name for path in tmp_path.iterdir()) == ["releases"]


@pytest.mark.parametrize(
    "name, hint",
    [("buildin", "Did you mean building?"), ("house", "The examples are: building.")],
)
def test_an_unknown_example_is_a_usage_error_that_names_the_examples(
    name: str,
    hint: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code, error_line = exit_code_and_error_line(command=lambda: main(passed_arguments=[name], releases_address=tmp_path.as_uri()), capsys=capsys)

    assert exit_code == USAGE_ERROR_EXIT_CODE
    assert error_line == f"ecosim example: error: '{name}' is not an example. {hint}"


def test_without_a_name_the_usage_error_names_the_examples(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    exit_code, error_line = exit_code_and_error_line(command=lambda: main(passed_arguments=[], releases_address=tmp_path.as_uri()), capsys=capsys)

    assert exit_code == USAGE_ERROR_EXIT_CODE
    assert error_line == "ecosim example: error: NAME is missing. The examples are: building."
