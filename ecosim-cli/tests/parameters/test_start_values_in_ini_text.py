import pytest
from ecosim.parameters.start_values_in_ini_text import StartValuesInIniText

_SIMULATOR_SECTION = "[simulator]\nsimulator_name=house\n"
_NEW_LINES = ["A_wall = 141.2", "U_wall = 1.2"]


def with_added(text: str) -> str:
    return StartValuesInIniText(text=text).with_added(start_value_lines=_NEW_LINES)


@pytest.mark.parametrize(
    ("lines_of_the_key", "expected_lines_of_the_key"),
    [
        pytest.param("start_values =\n", "start_values =\n    A_wall = 141.2\n    U_wall = 1.2\n", id="empty key"),
        pytest.param(
            "start_values =\n  # the walls\n  # U_wall = 0.3\n",
            "start_values =\n  # the walls\n  # U_wall = 0.3\n  A_wall = 141.2\n  U_wall = 1.2\n",
            id="only comment lines",
        ),
        pytest.param(
            "start_values =\n\tU_floor = 0.2\n\n# the roof\n\tU_roof = 0.1\n",
            "start_values =\n\tU_floor = 0.2\n\n# the roof\n\tU_roof = 0.1\n\tA_wall = 141.2\n\tU_wall = 1.2\n",
            id="entries",
        ),
        pytest.param(
            "START_VALUES: U_floor = 0.2\n",
            "START_VALUES: U_floor = 0.2\n    A_wall = 141.2\n    U_wall = 1.2\n",
            id="entry in the line of the key",
        ),
    ],
)
def test_the_new_lines_go_below_the_last_line_of_start_values(lines_of_the_key: str, expected_lines_of_the_key: str) -> None:
    before, after = f"{_SIMULATOR_SECTION}[fmu]\n", "fmu_file=[house.fmu]\n\n# the server\n[server]\nport=1234\n"

    text = with_added(text=f"{before}{lines_of_the_key}{after}")

    assert text == f"{before}{expected_lines_of_the_key}{after}"


def test_a_missing_key_is_added_below_the_last_key_of_the_fmu_section() -> None:
    before, after = f"{_SIMULATOR_SECTION}[fmu]\nfmu_file=[\n    house.fmu]\n", "\n# the server\n[server]\nstart_values = of another section\n"

    text = with_added(text=f"{before}{after}")

    assert text == f"{before}start_values =\n    A_wall = 141.2\n    U_wall = 1.2\n{after}"


def test_a_section_that_is_indented_as_a_whole_gets_the_key_with_the_same_indent() -> None:
    text = with_added(text="  [fmu]\n  fmu_file=[house.fmu]\n  [server]\n  port=1234\n")

    assert text == "  [fmu]\n  fmu_file=[house.fmu]\n  start_values =\n      A_wall = 141.2\n      U_wall = 1.2\n  [server]\n  port=1234\n"


def test_the_new_lines_end_like_the_line_above_them() -> None:
    text = with_added(text="[fmu]\r\nfmu_file=[house.fmu]\r\nstart_values =\n[server]\r\n")

    assert text == "[fmu]\r\nfmu_file=[house.fmu]\r\nstart_values =\n    A_wall = 141.2\n    U_wall = 1.2\n[server]\r\n"


def test_a_file_without_a_line_end_at_its_end_stays_without_one() -> None:
    text = with_added(text="[fmu]\r\nfmu_file=[house.fmu]")

    assert text == "[fmu]\r\nfmu_file=[house.fmu]\r\nstart_values =\r\n    A_wall = 141.2\r\n    U_wall = 1.2"
