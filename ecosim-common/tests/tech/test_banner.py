import pytest
from ecosim_common.tech.banner import WORDMARK, print_banner


def test_the_banner_draws_the_wordmark_without_colour_codes_when_the_output_is_no_terminal(capsys: pytest.CaptureFixture[str]) -> None:
    print_banner()

    output = capsys.readouterr().out
    assert output.splitlines() == [f"{e}{rest}".rstrip() for e, rest in WORDMARK]
    assert "\x1b[" not in output
