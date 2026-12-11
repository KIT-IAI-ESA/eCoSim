import io
from dataclasses import dataclass
from typing import override


@dataclass
class FakeStream(io.StringIO):
    """Keeps the written text and says whether it is a terminal."""

    is_a_terminal: bool

    def __post_init__(self) -> None:
        super().__init__()

    @override
    def isatty(self) -> bool:
        return self.is_a_terminal
