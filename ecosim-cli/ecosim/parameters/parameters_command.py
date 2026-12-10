import os
import shutil
import sys
from typing import Sequence

from ecosim_common.config.argument_parser import EcosimArgumentParser
from ecosim_common.config.shared_parameters import DEBUG_PARAMETER
from ecosim_common.tech.shutdown_manager import ShutdownManager

from ecosim.command import command_parser
from ecosim.parameters.parameters_report import ParametersReport
from ecosim.parameters.settable_variables import SettableVariables


def build_parser() -> EcosimArgumentParser:
    parser = command_parser(
        name="parameters",
        description="Lists the variables of an FMU that can get a start value, with their type, their unit and the start value of the FMU. "
        + "With words it lists only the variables that have every word in their name or description.",
        examples=(
            "ecosim parameters house.fmu",
            "ecosim parameters house.fmu wall",
            "ecosim parameters building/modules/house heat capacity",
        ),
    )
    parser.usage = "%(prog)s [options] FMU [WORD ...]"
    parser.add_argument("fmu", metavar="FMU", help="An .fmu file, or a simulator folder whose preferences.ini names the FMU.")
    parser.add_argument(
        "words",
        metavar="WORD",
        nargs="*",
        help="Show only the variables with this word in their name or description. Upper and lower case do not matter.",
    )
    parser.add_parameters(parameters=[DEBUG_PARAMETER], environment_variables=os.environ)
    return parser


def main(passed_arguments: Sequence[str]) -> int:
    options = build_parser().parse_args(passed_arguments)
    settable_variables = SettableVariables.of_argument(argument=options.fmu)
    report = ParametersReport(
        shown=settable_variables.with_words(words=options.words),
        settable_count=len(settable_variables.variables),
        terminal_width=shutil.get_terminal_size().columns if sys.stdout.isatty() else None,
    )
    print("\n".join(report.lines()))
    return ShutdownManager.SUCCESS_EXIT_CODE
