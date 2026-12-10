import subprocess
import sys
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pytest
import yaml

from config import REPO_ROOT
from release.build_example_zip import EXAMPLE_ZIP, build_example_zip


def create_repository_with_example(directory: Path) -> Path:
    example = directory / "building"
    (example / "server").mkdir(parents=True)
    (example / "server" / "simulation.json").write_text("{}", encoding="utf-8")
    (example / "run-server.sh").write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    (example / "run-server.sh").chmod(0o755)
    subprocess.run(["git", "init", "--quiet"], cwd=directory, check=True)
    subprocess.run(["git", "add", "."], cwd=directory, check=True)
    return example


def test_the_zip_holds_the_tracked_files_and_the_notice_in_a_folder_named_like_the_example(tmp_path: Path) -> None:
    example = create_repository_with_example(directory=tmp_path / "repository")
    (example / "results" / "2026-01-01_00-00-00").mkdir(parents=True)
    (example / "results" / "2026-01-01_00-00-00" / "module_house.jsonl").write_text("{}", encoding="utf-8")

    build_example_zip(example=example, zip_file=tmp_path / "building.zip")

    with ZipFile(tmp_path / "building.zip") as archive:
        assert sorted(archive.namelist()) == ["building/THIRD_PARTY_NOTICES.md", "building/run-server.sh", "building/server/simulation.json"]


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no executable bit")
def test_a_script_stays_executable_in_the_zip(tmp_path: Path) -> None:
    example = create_repository_with_example(directory=tmp_path / "repository")

    build_example_zip(example=example, zip_file=tmp_path / "building.zip")

    with ZipFile(tmp_path / "building.zip") as archive:
        # the upper half of external_attr is the Unix mode
        assert archive.getinfo("building/run-server.sh").external_attr >> 16 & 0o100
        assert not archive.getinfo("building/server/simulation.json").external_attr >> 16 & 0o100


def test_the_zip_of_the_building_example_has_the_files_of_every_simulator(tmp_path: Path) -> None:
    build_example_zip(example=REPO_ROOT / "examples" / "building", zip_file=tmp_path / "building.zip")

    with ZipFile(tmp_path / "building.zip") as archive:
        names = archive.namelist()
    simulator_files = [
        f"building/modules/{name}/{file}" for name in ("house", "occupancy", "weather") for file in (f"{name}.fmu", f"{name}.fmc", "preferences.ini")
    ]
    assert set(names) >= {"building/server/simulation.json", "building/server/preferences.ini", *simulator_files}


def test_the_release_workflow_attaches_the_zip_that_the_script_builds() -> None:
    zip_file = EXAMPLE_ZIP.relative_to(REPO_ROOT).as_posix()
    jobs: dict[str, Any] = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))["jobs"]

    uploaded = [step["with"]["path"] for step in jobs["build"]["steps"] if "upload-artifact" in step.get("uses", "")]
    release_commands = [step["run"] for step in jobs["publish"]["steps"] if "gh release create" in step.get("run", "")]
    assert zip_file in uploaded
    assert [zip_file in command for command in release_commands] == [True]
