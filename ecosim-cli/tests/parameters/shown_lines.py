import pytest
from ecosim.parameters.parameters_command import main


def shown_lines(passed_arguments: list[str], capsys: pytest.CaptureFixture[str]) -> list[str]:
    main(passed_arguments=passed_arguments)
    return capsys.readouterr().out.splitlines()
