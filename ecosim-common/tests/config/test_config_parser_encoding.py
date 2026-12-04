import os
import subprocess
import sys
from pathlib import Path


def test_a_broken_line_with_an_umlaut_is_quoted_as_written_when_python_runs_in_utf_8_mode(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[simulator]\nWärmepumpe 3\n", encoding="utf-8")
    script = """
import sys
from pathlib import Path
from ecosim_common.config.config_parser import ConfigParser, ConfigParserException

try:
    ConfigParser(Path(sys.argv[1]))
except ConfigParserException as error:
    print(error)
"""

    # with LC_ALL=C the locale of Linux is not UTF-8, as on Windows
    result = subprocess.run(
        [sys.executable, "-c", script, str(file)],
        env={**os.environ, "PYTHONUTF8": "1", "LC_ALL": "C"},
        capture_output=True,
        encoding="utf-8",
    )

    assert result.stdout.strip() == f"{file}: line 2 has to be a section like [server] or a key = value, not 'Wärmepumpe 3'", result.stderr
