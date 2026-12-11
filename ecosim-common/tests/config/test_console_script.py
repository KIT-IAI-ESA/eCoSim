from importlib.metadata import version

import pytest

from tests.config.console_script_test_setup import CONSOLE_SCRIPT


def test_the_printed_line_is_the_name_and_the_version_of_the_command(capsys: pytest.CaptureFixture[str]) -> None:
    CONSOLE_SCRIPT.print_name_and_version()

    assert capsys.readouterr().out == f"ecosim-common {version('ecosim-common')}\n"
