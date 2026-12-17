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
        + "With words it lists only the variables that have every word in their name or description. "
        + "With --add it writes them to start_values in the preferences.ini of a simulator folder.",
        examples=(
            "ecosim parameters house.fmu",
            "ecosim parameters house.fmu wall",
            "ecosim parameters building/modules/house heat capacity",
            "ecosim parameters building/modules/house wall --add",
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
    parser.add_argument(
        "--add",
        action="store_true",
        help="Add the shown variables to start_values in the preferences.ini of the simulator folder, each with the start value of the FMU. "
        + "Lines that are already there stay as they are.",
    )
    parser.add_parameters(parameters=[DEBUG_PARAMETER], environment_variables=os.environ)
    return parser


def main(passed_arguments: Sequence[str]) -> int:
    options = build_parser().parse_args(passed_arguments)
    settable_variables = SettableVariables.of_argument(argument=options.fmu)
    shown = settable_variables.with_words(words=options.words)
    report = ParametersReport(
        shown=shown,
        settable_count=len(settable_variables.variables),
        terminal_width=shutil.get_terminal_size().columns if sys.stdout.isatty() else None,
        added=settable_variables.add_to_ini_file(variables=shown) if options.add else None,
    )
    try:
        # without the flush, a short list fails only when Python exits
        print("\n".join(report.lines()), flush=options.add)
    except (OSError, UnicodeEncodeError):
        # the ini file is already changed, for example with | head -1
        if report.added is not None:
            print("\n".join(report.added.lines()), file=sys.stderr)
        raise
    return ShutdownManager.SUCCESS_EXIT_CODE
