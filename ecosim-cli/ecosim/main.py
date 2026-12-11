import importlib
import sys
from typing import Sequence

from ecosim_common.config.argument_parser import USAGE_ERROR_EXIT_CODE
from ecosim_common.tech.close_name import did_you_mean
from ecosim_common.tech.deployment.module_version import get_module_version
from ecosim_common.tech.terminal_style import TerminalStyle

from ecosim.command import COMMANDS, Command, wordmark

USAGE = "usage: ecosim [--version] [--help] COMMAND [OPTIONS]"


def main() -> None:
    sys.exit(run_command(arguments=sys.argv[1:]))


def run_command(arguments: Sequence[str]) -> int:
    if not arguments or arguments[0] in ("-h", "--help"):
        print(_help_text(style=TerminalStyle.of_stream(stream=sys.stdout)))
        return 0
    if arguments[0] == "--version":
        print(f"ecosim {get_module_version(name='ecosim-cli')}")
        return 0
    command = next((command for command in COMMANDS if command.name == arguments[0]), None)
    if command is None:
        print(f"{USAGE}\necosim: error: {_unknown_command_message(name=arguments[0])}", file=sys.stderr)
        return USAGE_ERROR_EXIT_CODE
    return _run(command=command, passed_arguments=arguments[1:])


def _run(command: Command, passed_arguments: Sequence[str]) -> int:
    # these imports take a second, ecosim --help needs neither
    from ecosim_common.tech.one_line_errors import exits_with_one_line_errors
    from ecosim_common.tech.shutdown_manager import ShutdownManager

    command_main = exits_with_one_line_errors(program_name=f"ecosim {command.name}")(importlib.import_module(command.module).main)
    try:
        return int(command_main(passed_arguments))
    except KeyboardInterrupt:
        return ShutdownManager.INTERRUPT_EXIT_CODE


def _unknown_command_message(name: str) -> str:
    names = [command.name for command in COMMANDS]
    # short names need a lower cutoff
    hint = did_you_mean(name=name, known_names=names, cutoff=0.6) or f" The commands are {', '.join(names)}."
    return f"'{name}' is not a command.{hint}"


def _help_text(style: TerminalStyle) -> str:
    width = max(len(command.name) for command in COMMANDS)
    return "\n".join(
        [
            USAGE,
            "",
            f"{wordmark(style=style)} couples simulation models and runs them together.",
            "",
            "commands:",
            *(f"  {command.name.ljust(width)}  {command.summary}" for command in COMMANDS),
            "",
            "Run 'ecosim COMMAND --help' for the options of a command.",
        ],
    )


if __name__ == "__main__":
    main()
