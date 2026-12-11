import os
from pathlib import Path
from typing import Sequence

from ecosim_common.config.argument_parser import EcosimArgumentParser
from ecosim_common.config.shared_parameters import DEBUG_PARAMETER
from ecosim_common.tech.close_name import did_you_mean
from ecosim_common.tech.deployment.module_version import get_module_version
from ecosim_common.tech.shutdown_manager import ShutdownManager

from ecosim.command import command_parser
from ecosim.example.example_zip import RELEASES_ADDRESS, ExampleZip
from ecosim.report_lines import command_text, ecosim_program, with_shown_paths
from ecosim.simulation_directory import SimulationDirectory, ensure_the_directory_is_new

EXAMPLES = ("building",)


def build_parser() -> EcosimArgumentParser:
    parser = command_parser(
        name="example",
        description="Downloads an example simulation from the GitHub release of the installed version and unpacks it into a new folder.",
        examples=("ecosim example building", "ecosim example building my_building"),
    )
    parser.usage = "%(prog)s [options] NAME [FOLDER]"
    parser.add_argument("name", metavar="NAME", nargs="?", help=f"The example: {', '.join(EXAMPLES)}.")
    parser.add_argument(
        "folder",
        metavar="FOLDER",
        nargs="?",
        help="The new folder for the example. Must be empty or not exist yet. Default: a folder named like the example.",
    )
    parser.add_parameters(parameters=[DEBUG_PARAMETER], environment_variables=os.environ)
    return parser


def main(passed_arguments: Sequence[str], releases_address: str = RELEASES_ADDRESS) -> int:
    parser = build_parser()
    options = parser.parse_args(passed_arguments)
    if options.name not in EXAMPLES:
        parser.error(_reason_it_is_no_example(name=options.name))
    simulation = SimulationDirectory.of_path(path=Path(options.folder or options.name))
    ensure_the_directory_is_new(simulation=simulation)
    example_zip = ExampleZip.of_release(name=options.name, version=get_module_version(name="ecosim-cli"), releases_address=releases_address)
    print(f"Downloading {example_zip.address}", flush=True)
    example_zip.download_and_unpack_into(target=simulation.path)
    print("\n".join(with_shown_paths(text=line) for line in _report_lines(example_zip=example_zip, simulation=simulation)))
    return ShutdownManager.SUCCESS_EXIT_CODE


def _reason_it_is_no_example(name: str | None) -> str:
    examples = f" The examples are: {', '.join(EXAMPLES)}."
    if name is None:
        return f"NAME is missing.{examples}"
    return f"'{name}' is not an example.{did_you_mean(name=name, known_names=EXAMPLES) or examples}"


def _report_lines(example_zip: ExampleZip, simulation: SimulationDirectory) -> list[str]:
    # the simulation config of the examples sets no length
    run_command = command_text(arguments=[*ecosim_program(), "run", str(simulation.path), "--steps", "100"])
    return [f"Wrote {simulation.name}: the {example_zip.name} example of eCoSim {example_zip.version}.", f"Run it with: {run_command}"]
