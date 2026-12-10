from dataclasses import dataclass

from ecosim_common.config.argument_parser import EcosimArgumentParser
from ecosim_common.tech.deployment.module_version import get_module_version
from ecosim_common.tech.terminal_style import TerminalStyle


@dataclass(frozen=True)
class Command:
    name: str
    summary: str
    # has build_parser() and main(passed_arguments)
    module: str


COMMANDS = (
    Command(name="example", summary="Download an example simulation into a new folder", module="ecosim.example.example_command"),
    Command(name="new", summary="Write a simulation folder from FMUs", module="ecosim.new.new_command"),
    Command(name="check", summary="Check a simulation folder before a run", module="ecosim.check.check_command"),
    Command(name="run", summary="Run a simulation locally", module="ecosim.run.run_command"),
    Command(name="results", summary="Show the results of a run, or write them to a CSV file", module="ecosim.results.results_command"),
    Command(name="parameters", summary="List the variables of an FMU that can get a start value", module="ecosim.parameters.parameters_command"),
)


def command_parser(name: str, description: str, examples: tuple[str, ...]) -> EcosimArgumentParser:
    parser = EcosimArgumentParser(
        prog=f"ecosim {name}",
        usage="%(prog)s [options] [SIMULATION] [-- SERVER OPTIONS]",
        description=description,
        epilog="\n".join(["examples:", *(f"  {example}" for example in examples)]),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {get_module_version(name='ecosim-cli')}")
    return parser


def wordmark(style: TerminalStyle) -> str:
    # the green e of the eASiMOV site, 256-colour 29 reads on light and dark backgrounds
    return style.with_code(text="e", code="1;38;5;29") + style.bold(text="CoSim")
