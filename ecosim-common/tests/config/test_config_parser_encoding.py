import os
import subprocess
import sys
from pathlib import Path


def test_an_umlaut_is_read_as_written_when_python_runs_in_utf_8_mode(tmp_path: Path) -> None:
    file = tmp_path / "config.ini"
    file.write_text("[simulator]\nsimulator_name = Wärmepumpe\n", encoding="utf-8")
    script = """
import sys
from pathlib import Path
from ecosim_common.config.config_parser import ConfigParser

print(ConfigParser(Path(sys.argv[1])).get_string(section="simulator", option="simulator_name"))
"""

    # with LC_ALL=C the locale of Linux is not UTF-8, as on Windows
    result = subprocess.run(
        [sys.executable, "-c", script, str(file)],
        env={**os.environ, "PYTHONUTF8": "1", "LC_ALL": "C"},
        capture_output=True,
        encoding="utf-8",
    )

    assert result.stdout.strip() == "Wärmepumpe", result.stderr
