import io
from contextlib import redirect_stdout

import pytest
from ecosim.run.progress_line import ProgressLine
from ecosim_common.tech.terminal_style import TerminalStyle

from tests.run.log_lines import progress_message


def test_a_progress_message_is_a_bar_with_the_percentage_when_the_style_is_on(capsys: pytest.CaptureFixture[str]) -> None:
    progress_line = ProgressLine(style=TerminalStyle(enabled=True))

    progress_line.show(message=progress_message(completed_steps=1_152, steps=2_880))

    assert capsys.readouterr().out == "\r[████████░░░░░░░░░░░░]  40 %  step 1,152 of 2,880, about 15 s left\x1b[K"


def test_the_next_progress_message_replaces_the_one_before_it_on_the_same_line(capsys: pytest.CaptureFixture[str]) -> None:
    progress_line = ProgressLine(style=TerminalStyle(enabled=True))

    progress_line.show(message=progress_message(completed_steps=1_152, steps=2_880))
    progress_line.show(message=progress_message(completed_steps=2_304, steps=2_880))

    first, second = capsys.readouterr().out.split("\x1b[K")[:2]
    assert (first[:4], second) == ("\r[██", "\r[████████████████░░░░]  80 %  step 2,304 of 2,880, about 2.5 s left")


def test_a_line_after_the_progress_line_starts_on_a_new_line(capsys: pytest.CaptureFixture[str]) -> None:
    progress_line = ProgressLine(style=TerminalStyle(enabled=True))

    progress_line.show(message=progress_message(completed_steps=1_152, steps=2_880))
    progress_line.print_below(line="server: slow")
    progress_line.finish()

    assert capsys.readouterr().out.endswith("about 15 s left\x1b[K\nserver: slow\n")


def test_a_progress_message_is_a_line_of_its_own_when_the_style_is_off(capsys: pytest.CaptureFixture[str]) -> None:
    progress_line = ProgressLine(style=TerminalStyle(enabled=False))
    message = progress_message(completed_steps=1_152, steps=2_880)

    progress_line.show(message=message)
    progress_line.print_below(line="server: slow")
    progress_line.finish()

    assert capsys.readouterr().out == f"{message}\nserver: slow\n"


def test_a_message_that_does_not_read_as_progress_stays_a_line_of_its_own(capsys: pytest.CaptureFixture[str]) -> None:
    progress_line = ProgressLine(style=TerminalStyle(enabled=True))

    progress_line.show(message="Step 10 of 100")

    assert capsys.readouterr().out == "Step 10 of 100\n"


def test_an_output_that_cannot_show_the_blocks_gets_a_bar_of_hashes_and_dashes() -> None:
    written = io.BytesIO()
    cp1252_output = io.TextIOWrapper(buffer=written, encoding="cp1252")

    with redirect_stdout(cp1252_output):
        ProgressLine(style=TerminalStyle(enabled=True)).show(message=progress_message(completed_steps=1_152, steps=2_880))

    assert written.getvalue().decode("cp1252") == "\r[########------------]  40 %  step 1,152 of 2,880, about 15 s left\x1b[K"


def test_the_progress_line_of_a_very_long_run_does_not_wrap_in_80_columns(capsys: pytest.CaptureFixture[str]) -> None:
    progress_line = ProgressLine(style=TerminalStyle(enabled=True))

    progress_line.show(message=progress_message(completed_steps=1_234_567, steps=2_000_000_000))

    shown = capsys.readouterr().out.removeprefix("\r").removesuffix("\x1b[K")
    assert shown.startswith("[░░░░░░░░░░░░░░░░░░░░]   0 %  step 1,234,567 of 2,000,000,000, about ")
    assert len(shown) == 79
