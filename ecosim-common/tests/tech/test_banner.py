import pytest
from ecosim_common.tech.banner import WORDMARK, print_banner
from ecosim_common.tech.terminal_style import TerminalStyle


def test_the_banner_draws_the_wordmark_without_colour_codes_when_the_output_is_no_terminal(capsys: pytest.CaptureFixture[str]) -> None:
    print_banner()

    output = capsys.readouterr().out
    assert output.splitlines() == [f"{e}{rest}".rstrip() for e, rest in WORDMARK]
    assert "\x1b[" not in output


def test_the_banner_colours_the_e_of_the_wordmark_green_when_the_style_is_on(capsys: pytest.CaptureFixture[str]) -> None:
    print_banner(style=TerminalStyle(enabled=True))

    e, rest = WORDMARK[-1]
    assert capsys.readouterr().out.splitlines()[-1] == f"\x1b[38;5;29m{e}\x1b[0m{rest}"
