from ecosim.check.check_report import findings_lines
from ecosim.check.findings import Findings
from ecosim_common.tech.terminal_style import TerminalStyle


def test_the_headings_of_the_problems_and_the_warnings_are_red_and_yellow_when_the_style_is_on() -> None:
    style = TerminalStyle(enabled=True)
    findings = Findings(problems=["simulation.json: no setup"], warnings=["preferences.ini: unknown key"])

    assert findings_lines(findings=findings, style=style) == [
        style.red("Problems:"),
        "  simulation.json: no setup",
        style.yellow("Warnings:"),
        "  preferences.ini: unknown key",
    ]
