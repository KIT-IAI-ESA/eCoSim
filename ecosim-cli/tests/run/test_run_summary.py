import pytest
from ecosim.run.local_run import RunOutcome
from ecosim.run.run_summary import summary_lines
from ecosim.run.run_watch import RunEnd
from ecosim_common.tech.terminal_style import TerminalStyle


def first_summary_line(end: RunEnd, style: TerminalStyle) -> str:
    outcome = RunOutcome(end=end, exit_code=0, run_time_in_seconds=2.5)
    return summary_lines(outcome=outcome, results_location="results", restore_command="ecosim run", read_command="ecosim results", style=style)[0]


def test_finished_is_green_and_failed_is_red_when_the_style_is_on() -> None:
    style = TerminalStyle(enabled=True)

    assert first_summary_line(end=RunEnd.FINISHED, style=style) == f"{style.green('Finished')} after 2.5 s. Results: results"
    assert first_summary_line(end=RunEnd.FAILED, style=style) == f"{style.red('Failed')} after 2.5 s. The results so far: results"


@pytest.mark.parametrize("end", [RunEnd.INTERRUPTED, RunEnd.TERMINATED])
def test_a_stopped_run_reads_stopped_without_colour_when_the_style_is_on(end: RunEnd) -> None:
    assert first_summary_line(end=end, style=TerminalStyle(enabled=True)) == "Stopped after 2.5 s. The results so far: results"


def test_the_summary_is_plain_text_when_the_style_is_off() -> None:
    style = TerminalStyle(enabled=False)

    assert first_summary_line(end=RunEnd.FINISHED, style=style) == "Finished after 2.5 s. Results: results"
    assert first_summary_line(end=RunEnd.FAILED, style=style) == "Failed after 2.5 s. The results so far: results"
