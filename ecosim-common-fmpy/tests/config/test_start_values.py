import logging
import re
from pathlib import Path

import pytest
from ecosim_common.config.config_parser import ConfigParser
from ecosim_common_fmpy.config.start_values import StartValues
from ecosim_common_fmpy.tech.read_model_description import read_model_description
from ecosim_test_common.resources.resource_utils import fmu2_model_path, fmu3_model_path, resource_path_file

_SUB1 = resource_path_file("fmu_v2/test_fmus/Sub1_Linux.fmu")
_HOUSE = resource_path_file("fmu_v2/models/house/linux/house.fmu")
_INI_FILE = Path("preferences.ini")


def _start_values(fmu_file: Path, texts: dict[str, str], input_names: list[str] | None = None) -> StartValues:
    return StartValues.of_texts(
        texts=texts,
        model_description=read_model_description(file=fmu_file),
        input_names=input_names or [],
        fmu_file=fmu_file,
    )


def _warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.name == "StartValues" and record.levelno == logging.WARNING]


def test_the_values_get_the_type_of_their_variable() -> None:
    texts = {"Float64_tunable_parameter": "2.5", "Int32_input": "-3", "Boolean_input": "yes"}

    start_values = _start_values(fmu_file=fmu2_model_path(), texts=texts)

    assert [(type(start_value.value), start_value.value) for start_value in start_values.values] == [(float, 2.5), (int, -3), (bool, True)]


@pytest.mark.parametrize(
    ("fmu_file", "name", "reason"),
    [
        (_SUB1, "springDamper.s_nominal", "a constant of the FMU cannot be changed"),
        (fmu2_model_path(), "Float64_continuous_output", "a value calculated by the FMU cannot be set"),
        (fmu2_model_path(), "time", "the simulation time cannot be set"),
        (fmu3_model_path(), "n", "eCoSim cannot change a structural parameter"),
        (fmu2_model_path(), "Float64_continuous_input", "an input in the .fmc file gets a new value every step"),
        (fmu3_model_path(), "x0", "an array, but start_values takes single values only"),
        (fmu2_model_path(), "String_input", "start_values does not support the type String"),
    ],
)
def test_a_variable_that_cannot_take_a_start_value_is_rejected(fmu_file: Path, name: str, reason: str) -> None:
    with pytest.raises(ValueError, match=re.escape(f"{name}: {reason}")):
        _start_values(fmu_file=fmu_file, texts={name: "1"}, input_names=["Float64_continuous_input"])


@pytest.mark.parametrize(
    ("name", "text", "reason"),
    [
        ("Float64_tunable_parameter", "abc", "'abc' is not a number"),
        ("Float64_tunable_parameter", "2.5  # in m", "'2.5  # in m' is not a number. Write a comment on its own line"),
        ("Float64_tunable_parameter", "nan", "'nan' is not a finite number"),
        ("Float64_tunable_parameter", "", "no value after the ="),
        ("Int32_input", "2.5", "'2.5' is not a whole number"),
        ("Int32_input", "3000000000", "3000000000 does not fit into Integer (-2147483648 to 2147483647)"),
        ("Boolean_input", "maybe", "'maybe' is not true or false"),
    ],
)
def test_a_value_that_does_not_fit_its_variable_is_rejected(name: str, text: str, reason: str) -> None:
    with pytest.raises(ValueError, match=re.escape(f"{name}: {reason}")):
        _start_values(fmu_file=fmu2_model_path(), texts={name: text})


@pytest.mark.parametrize(
    ("fmu_file", "name", "text", "line", "passed_limit"),
    [
        pytest.param(_SUB1, "mass.m", "-1", "mass.m = -1.0 kg", "below the minimum of the FMU, 0.0 kg", id="minimum of the declared type"),
        pytest.param(
            _HOUSE,
            "vetnilation_valve_control_signal",
            "2",
            "vetnilation_valve_control_signal = 2.0",
            "above the maximum of the FMU, 1.0",
            id="maximum of the variable",
        ),
    ],
)
def test_a_value_outside_the_minimum_or_the_maximum_is_taken_with_a_warning(
    caplog: pytest.LogCaptureFixture,
    fmu_file: Path,
    name: str,
    text: str,
    line: str,
    passed_limit: str,
) -> None:
    caplog.set_level(logging.WARNING, logger="StartValues")

    start_values = _start_values(fmu_file=fmu_file, texts={name: text})

    assert start_values.as_lines() == [line]
    assert _warnings(caplog=caplog) == [f"The start value {line} is {passed_limit}. The client sets it anyway."]


def test_a_value_within_the_minimum_and_the_maximum_gets_no_warning(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger="StartValues")

    _start_values(fmu_file=_HOUSE, texts={"vetnilation_valve_control_signal": "0.5"})

    assert _warnings(caplog=caplog) == []


def test_a_variable_with_initial_approx_takes_a_start_value() -> None:
    start_values = _start_values(fmu_file=resource_path_file("hpc/modules/house/house.fmu"), texts={"traceSubstance_room.C": "0.5"})

    assert start_values.as_lines() == ["traceSubstance_room.C = 0.5"]


def test_an_unknown_name_gets_the_closest_variable_as_a_hint() -> None:
    with pytest.raises(ValueError, match=re.escape("Float64_tunable_paramter: not a variable of the FMU. Did you mean Float64_tunable_parameter?")):
        _start_values(fmu_file=fmu2_model_path(), texts={"Float64_tunable_paramter": "1"})


def test_every_problem_is_listed_at_once() -> None:
    texts = {"unknown": "1", "Float64_tunable_parameter": "abc", "Float64_fixed_parameter": "1", "time": "0"}

    with pytest.raises(ValueError) as error:
        _start_values(fmu_file=fmu2_model_path(), texts=texts)

    assert [line.split(":")[0].strip() for line in str(error.value).splitlines()[1:]] == ["unknown", "Float64_tunable_parameter", "time"]


def test_a_check_gets_the_same_problems_as_a_list() -> None:
    texts = {"Float64_tunable_parameter": "abc", "Float64_fixed_parameter": "1"}

    problems = StartValues.problems_of(texts=texts, model_description=read_model_description(file=fmu2_model_path()), input_names=[])

    assert problems == ["Float64_tunable_parameter: 'abc' is not a number"]


def test_the_settable_variables_are_the_parameters_and_the_inputs_that_are_not_in_the_fmc_file() -> None:
    feedthrough = read_model_description(file=fmu2_model_path())

    settable = StartValues.settable_variables(model_description=feedthrough, input_names=["Float64_continuous_input"])

    assert [variable.name for variable in settable] == [
        "Float64_fixed_parameter",
        "Float64_tunable_parameter",
        "Float64_discrete_input",
        "Int32_input",
        "Boolean_input",
    ]


@pytest.mark.parametrize(
    "fmu_file",
    [resource_path_file("hpc/modules/house/house.fmu"), _SUB1, fmu3_model_path()],
    ids=lambda fmu_file: fmu_file.name,
)
def test_exactly_the_settable_variables_are_taken_as_start_values(fmu_file: Path) -> None:
    model_description = read_model_description(file=fmu_file)

    settable = StartValues.settable_variables(model_description=model_description, input_names=[])

    start_texts = {variable.name: variable.start for variable in settable}
    texts_of_all = {variable.name: variable.start or "1" for variable in model_description.modelVariables}
    assert StartValues.problems_of(texts=start_texts, model_description=model_description, input_names=[]) == []
    assert len(StartValues.problems_of(texts=texts_of_all, model_description=model_description, input_names=[])) == len(texts_of_all) - len(settable)


def test_each_line_gives_a_name_and_the_text_after_the_first_equals_sign() -> None:
    lines = ["U_wall = 0.3", "", "  zon5R1C.capMas.T=291.15  ", "Boolean_input = yes = no"]

    texts = StartValues.texts_of(lines=lines, config_file=_INI_FILE)

    assert texts == {"U_wall": "0.3", "zon5R1C.capMas.T": "291.15", "Boolean_input": "yes = no"}


def test_the_same_name_twice_is_rejected() -> None:
    with pytest.raises(ValueError, match=re.escape("preferences.ini: start_values in [fmu] has the name U_wall twice")):
        StartValues.texts_of(lines=["U_wall = 0.3", "U_wall = 0.4"], config_file=_INI_FILE)


@pytest.mark.parametrize("line", ["U_wall 0.3", "= 0.3"])
def test_a_line_that_is_not_a_name_and_a_value_is_rejected_with_the_line(line: str) -> None:
    with pytest.raises(ValueError, match=re.escape(f"preferences.ini: a line of start_values in [fmu] has to be a name = value, not '{line}'")):
        StartValues.texts_of(lines=["U_floor = 0.2", line], config_file=_INI_FILE)


def test_names_that_differ_only_in_case_are_two_variables_of_the_house_fmu() -> None:
    texts = StartValues.texts_of(lines=["Q_HumApp.k = 1", "q_HumApp.k = 2"], config_file=_INI_FILE)
    house = read_model_description(file=resource_path_file("hpc/modules/house/house.fmu"))

    problems = StartValues.problems_of(texts=texts, model_description=house, input_names=[])

    # Q_HumApp.k is a parameter of the FMU, q_HumApp.k a constant
    assert problems == ["q_HumApp.k: a constant of the FMU cannot be changed"]


def test_a_start_values_section_is_rejected_with_the_way_to_write_it(tmp_path: Path) -> None:
    file = tmp_path / "preferences.ini"
    file.write_text("[fmu]\nfmu_file = [house.fmu]\n[start_values]\nU_wall = 0.3\n", encoding="utf-8")

    with pytest.raises(ValueError) as error:
        StartValues.ensure_not_written_as_a_section(config_parser=ConfigParser(file))

    assert str(error.value) == (
        f"{file} has a [start_values] section. Start values go into [fmu]: "
        + 'write "start_values =" there and put each name = value on an indented line below it.'
    )
