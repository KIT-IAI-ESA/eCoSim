from ecosim.parameters.parameters_report import ParametersReport
from ecosim.parameters.settable_variables import SettableVariables
from ecosim_test_common.resources.resource_utils import fmu2_model_path, resource_path_file


def test_a_long_description_is_cut_at_the_width_of_the_terminal() -> None:
    settable_variables = SettableVariables.of_argument(argument=str(resource_path_file("fmu_v2/test_fmus/Sub1_Linux.fmu")))
    shown = settable_variables.with_words(words=["mass."])

    lines = ParametersReport(shown=shown, settable_count=len(settable_variables.variables), terminal_width=60).lines()

    assert lines[:5] == [
        "Name    Type  Unit  Start  Description",
        "mass.m  Real  kg    20     Mass of the sliding mass",
        "mass.s  Real  m     0.5    Absolute position of center o...",
        "mass.L  Real  m     0      Length of component, from lef...",
        "mass.v  Real  m/s   0      Absolute velocity of component",
    ]


def test_the_example_is_the_first_shown_variable_that_is_no_input() -> None:
    settable_variables = SettableVariables.of_argument(argument=str(fmu2_model_path()))
    inputs_first = sorted(settable_variables.variables, key=lambda variable: variable.causality != "input")

    lines = ParametersReport(shown=inputs_first, settable_count=len(inputs_first), terminal_width=None).lines()

    assert lines[1].startswith("Float64_continuous_input ")
    assert lines[-1] == "    Float64_fixed_parameter = 0"
