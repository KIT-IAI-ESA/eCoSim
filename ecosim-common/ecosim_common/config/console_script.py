import textwrap
from dataclasses import dataclass

from ecosim_common.tech.deployment.module_version import get_module_version


@dataclass(frozen=True)
class ConsoleScript:
    """An installed command: its name, its description and examples for --help, and its version."""

    name: str
    description: str
    examples: tuple[str, ...] = ()

    def version(self) -> str:
        return get_module_version(name=self.name)

    def examples_text(self) -> str | None:
        if not self.examples:
            return None
        return "\n".join(["examples:", *(textwrap.indent(text=example, prefix="  ") for example in self.examples)])

    def print_name_and_version(self) -> None:
        # keeps this line above the log lines from stderr in a log file
        print(f"{self.name} {self.version()}", flush=True)
