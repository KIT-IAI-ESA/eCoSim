#!/usr/bin/env python3
"""Build `examples/building.zip` from the building example. It is attached to the GitHub release, where
`ecosim example building` downloads it.

Usage: cd dev && python -m release.build_example_zip
"""

import argparse
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from config import REPO_ROOT

EXAMPLE_ZIP = REPO_ROOT / "examples" / "building.zip"


def tracked_files(directory: Path) -> list[str]:
    """Only what git tracks, so no results of a run and no caches."""
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=directory, capture_output=True, text=True, check=True).stdout
    return [name for name in listed.split("\0") if name]


def build_example_zip(example: Path, zip_file: Path) -> None:
    with ZipFile(zip_file, mode="w", compression=ZIP_DEFLATED) as archive:
        for name in tracked_files(directory=example):
            archive.write(example / name, arcname=f"{example.name}/{name}")
        # the licences of the model libraries ask that their notice comes along with the models
        archive.write(REPO_ROOT / "THIRD_PARTY_NOTICES.md", arcname=f"{example.name}/THIRD_PARTY_NOTICES.md")


def main(arguments: list[str]) -> int:
    argparse.ArgumentParser(description="Build `examples/building.zip` from the tracked files of the building example.").parse_args(arguments)
    build_example_zip(example=REPO_ROOT / "examples" / "building", zip_file=EXAMPLE_ZIP)
    print(f"Built {EXAMPLE_ZIP}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
