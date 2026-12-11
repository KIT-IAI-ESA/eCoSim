from ecosim_common.tech.readable_count import readable_count
from ecosim_common.tech.terminal_style import TerminalStyle

from ecosim.check.findings import Findings
from ecosim.check.simulation_check import SimulationCheck
from ecosim.report_lines import it_or_them, length_line, simulator_lines, with_shown_paths
from ecosim.simulation_directory import SimulationDirectory


def report_lines(check: SimulationCheck, simulation: SimulationDirectory, check_command: str, style: TerminalStyle = TerminalStyle()) -> list[str]:
    problems = check.findings.problems
    lines = [summary_line(check=check, simulation=simulation)]
    if check.length_is_known and check.simulation_config is not None:
        lines.append(length_line(simulation_config=check.simulation_config))
    lines += simulator_lines(simulators=check.simulators)
    lines += findings_lines(findings=check.findings, style=style)
    if problems:
        lines.append(fix_line(problems=problems, check_command=check_command))
    return [with_shown_paths(text=line) for line in lines]


def fix_line(problems: list[str], check_command: str) -> str:
    return f"Fix {it_or_them(count=len(problems))} and run the check again: {check_command}"


def summary_line(check: SimulationCheck, simulation: SimulationDirectory) -> str:
    counts = [] if check.simulator_count is None else [readable_count(count=check.simulator_count, noun="simulator")]
    counts.append(readable_count(count=len(check.findings.problems), noun="problem") if check.findings.problems else "no problems")
    if check.findings.warnings:
        counts.append(readable_count(count=len(check.findings.warnings), noun="warning"))
    return f"Checked {simulation.name}: {', '.join(counts)}."


def findings_lines(findings: Findings, style: TerminalStyle = TerminalStyle()) -> list[str]:
    return [
        *_section(title=style.red("Problems:"), findings=findings.problems),
        *_section(title=style.yellow("Warnings:"), findings=findings.warnings),
    ]


def _section(title: str, findings: list[str]) -> list[str]:
    if not findings:
        return []
    return [title, *(f"  {line}" if index == 0 else f"    {line}" for finding in findings for index, line in enumerate(finding.splitlines()))]
