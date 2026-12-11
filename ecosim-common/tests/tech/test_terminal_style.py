from ecosim_common.tech.terminal_style import TerminalStyle
from ecosim_test_common.test_data.fake_stream import FakeStream


def styled_texts(style: TerminalStyle) -> list[str]:
    return [style.green("Finished"), style.red("Failed"), style.yellow("Warnings:"), style.bold("Column")]


def test_a_terminal_gets_the_colour_codes_around_the_text() -> None:
    style = TerminalStyle.of_stream(stream=FakeStream(is_a_terminal=True), environment={}, operating_system_name="posix")

    assert styled_texts(style=style) == ["\x1b[32mFinished\x1b[0m", "\x1b[31mFailed\x1b[0m", "\x1b[33mWarnings:\x1b[0m", "\x1b[1mColumn\x1b[0m"]


def test_a_stream_that_is_no_terminal_gets_the_text_unchanged() -> None:
    style = TerminalStyle.of_stream(stream=FakeStream(is_a_terminal=False), environment={}, operating_system_name="posix")

    assert styled_texts(style=style) == ["Finished", "Failed", "Warnings:", "Column"]


def test_no_color_in_the_environment_turns_the_colours_off_in_a_terminal() -> None:
    style = TerminalStyle.of_stream(stream=FakeStream(is_a_terminal=True), environment={"NO_COLOR": "1"}, operating_system_name="posix")

    assert not style.enabled


def test_on_windows_only_windows_terminal_gets_colour_codes() -> None:
    terminal = FakeStream(is_a_terminal=True)

    old_console = TerminalStyle.of_stream(stream=terminal, environment={}, operating_system_name="nt")
    windows_terminal = TerminalStyle.of_stream(stream=terminal, environment={"WT_SESSION": "1"}, operating_system_name="nt")

    assert (old_console.enabled, windows_terminal.enabled) == (False, True)
