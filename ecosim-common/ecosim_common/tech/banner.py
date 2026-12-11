import sys

from ecosim_common.tech.terminal_style import TerminalStyle

# the eCoSim wordmark of the eASiMOV site in half blocks, each line split into the green e and the rest
WORDMARK = (
    ("              ", "     ▄▄▄▄▄▄▄▄                    ▄▄▄▄▄▄▄    ▄▄▄"),
    ("              ", "  ▄███▀▀▀▀▀███                ▄███▀▀▀▀███▄  ███"),
    ("     ▄▄▄▄▄▄   ", "  ███       ▀      ▄▄▄▄▄▄     ███      ▀▀   ▄▄▄  ▄▄▄ ▄▄▄▄▄  ▄▄▄▄▄"),
    ("  ▄███▀▀▀▀███▄", "  ███           ▄███▀▀▀▀███▄  ▀███▄▄▄▄▄     ███  ████████████████▄"),
    (" ███▄▄▄▄▄▄███ ", "  ███           ███      ███    ▀███████▄   ███  ███    ███    ███"),
    (" ███▀▀▀▀▀▀▀▀▀ ", "  ███           ███      ███          ▀███  ███  ███    ███    ███"),
    (" ███▄    ▄▄▄  ", "  ███▄     ▄█▄  ███▄    ▄███  ▄██▄    ▄███  ███  ███    ███    ███"),
    (" ▀▀██████▀▀   ", "   ▀▀████████▀   ▀▀██████▀▀    ▀███████▀▀   ███  ███    ███    ███"),
)


def print_banner(style: TerminalStyle | None = None) -> None:
    style = style or TerminalStyle.of_stream(stream=sys.stdout)
    try:
        print("\n".join(f"{style.with_code(text=e, code='38;5;29')}{rest}".rstrip() for e, rest in WORDMARK), flush=True)
    except UnicodeEncodeError:
        print("eCoSim", flush=True)
