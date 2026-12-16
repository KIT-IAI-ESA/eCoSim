from pathlib import Path
from typing import Any

import pytest
import yaml

from config import REPO_ROOT
from release import write_release_notes
from release.release_common import ReleaseError
from release.write_release_notes import join_wrapped_lines, main, release_notes

HISTORY = """# Release History

## 1.1.0 (2027-02-01)

- **Faster runs**: the server
  waits less.

### Fixes

- a client no longer hangs

## 1.0.0 (2027-01-01)

The first release.
"""


def write_history(directory: Path, text: str) -> Path:
    history = directory / "release-history.md"
    history.write_text(text, encoding="utf-8")
    return history


def test_the_notes_are_the_section_of_the_version_without_its_heading(tmp_path: Path) -> None:
    history = write_history(directory=tmp_path, text=HISTORY)

    assert release_notes(history=history, version="1.0.0") == "The first release."


def test_the_notes_keep_their_subheadings_and_end_before_the_next_version(tmp_path: Path) -> None:
    history = write_history(directory=tmp_path, text=HISTORY)

    notes = release_notes(history=history, version="1.1.0")

    assert notes == "- **Faster runs**: the server waits less.\n\n### Fixes\n\n- a client no longer hangs"


@pytest.mark.parametrize("version", ["1.2.0", "1.0", "1.1"])
def test_a_version_without_a_section_fails(tmp_path: Path, version: str) -> None:
    history = write_history(directory=tmp_path, text=HISTORY)

    with pytest.raises(ReleaseError, match=f"release-history.md has no notes of {version}"):
        release_notes(history=history, version=version)


def test_a_section_without_notes_fails(tmp_path: Path) -> None:
    history = write_history(directory=tmp_path, text="# Release History\n\n## 1.2.0 (2027-03-01)\n\n## 1.1.0 (2027-02-01)\n\nFaster.\n")

    with pytest.raises(ReleaseError, match="the notes of 1.2.0 in release-history.md are empty"):
        release_notes(history=history, version="1.2.0")


def test_the_wrapped_lines_of_a_paragraph_become_one_line() -> None:
    notes = "The first public release,\nunder the Apache-2.0 license.\n\nA second paragraph."

    assert join_wrapped_lines(notes=notes) == "The first public release, under the Apache-2.0 license.\n\nA second paragraph."


def test_the_wrapped_lines_of_a_list_item_become_one_line_without_their_indent() -> None:
    notes = "### Fixes\n- **Faster runs**: the server\n  waits less.\n  - a detail\n    that goes on\n- a client no longer hangs"

    joined = join_wrapped_lines(notes=notes)

    assert joined == "### Fixes\n- **Faster runs**: the server waits less.\n  - a detail that goes on\n- a client no longer hangs"


def test_a_code_block_stays_as_it_is() -> None:
    notes = "Run it with\n```shell\necosim run\n  --config-file simulation.json\n```\nand read the results."

    assert join_wrapped_lines(notes=notes) == notes


def test_main_writes_the_notes_to_the_output_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(target=write_release_notes, name="RELEASE_HISTORY", value=write_history(directory=tmp_path, text=HISTORY))

    assert main(arguments=["1.0.0", "--output", str(tmp_path / "notes.md")]) == 0
    assert (tmp_path / "notes.md").read_text(encoding="utf-8") == "The first release.\n"


def test_main_fails_with_one_line_when_the_notes_are_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(target=write_release_notes, name="RELEASE_HISTORY", value=write_history(directory=tmp_path, text=HISTORY))

    assert main(arguments=["1.2.0"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == 'release-history.md has no notes of 1.2.0, add them under "## 1.2.0 (<date>)"\n'


def test_the_release_workflow_creates_the_release_with_the_notes_that_the_script_writes() -> None:
    jobs: dict[str, Any] = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))["jobs"]

    build_commands = [step["run"] for step in jobs["build"]["steps"] if "run" in step]
    release_commands = [step["run"] for step in jobs["publish"]["steps"] if "gh release create" in step.get("run", "")]
    assert any("release.write_release_notes" in command for command in build_commands)
    assert ["--notes-file" in command and "--generate-notes" not in command for command in release_commands] == [True]
