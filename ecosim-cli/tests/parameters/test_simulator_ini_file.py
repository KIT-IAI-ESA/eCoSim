import os
import stat
import sys
from pathlib import Path

import pytest
from ecosim.parameters.parameters_command import main
from ecosim_test_common.test_data.building_simulation import write_building_simulation


@pytest.fixture
def ini_file(tmp_path: Path) -> Path:
    return write_building_simulation(directory=tmp_path / "building") / "modules" / "house" / "preferences.ini"


@pytest.mark.skipif(sys.platform == "win32", reason="Windows cannot limit the size of a file")
def test_a_write_that_fails_halfway_leaves_the_folder_as_it_was(ini_file: Path) -> None:
    import resource

    content, files = ini_file.read_bytes(), sorted(ini_file.parent.iterdir())
    soft_limit, hard_limit = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (len(content) // 2, hard_limit))
    try:
        with pytest.raises(OSError):
            main(passed_arguments=[str(ini_file.parent), "--add"])
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, (soft_limit, hard_limit))

    assert ini_file.read_bytes() == content
    assert sorted(ini_file.parent.iterdir()) == files


@pytest.mark.skipif(sys.platform == "win32", reason="Windows allows symlinks only with extra rights")
def test_a_symlink_stays_and_its_target_gets_the_start_values(ini_file: Path, tmp_path: Path) -> None:
    target = ini_file.rename(tmp_path / "shared.ini")
    ini_file.symlink_to(target)

    main(passed_arguments=[str(ini_file.parent), "wall", "--add"])

    assert ini_file.is_symlink()
    assert "    A_wall = 141.2\n" in target.read_text(encoding="utf-8")


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no file modes")
def test_the_ini_file_keeps_its_mode(ini_file: Path) -> None:
    ini_file.chmod(0o600)

    main(passed_arguments=[str(ini_file.parent), "wall", "--add"])

    assert stat.S_IMODE(ini_file.stat().st_mode) == 0o600


@pytest.mark.skipif(sys.platform != "win32" and os.geteuid() == 0, reason="chmod does not stop root from writing")
def test_a_write_protected_ini_file_is_not_replaced(ini_file: Path) -> None:
    content = ini_file.read_bytes()
    ini_file.chmod(0o444)

    with pytest.raises(PermissionError) as raised:
        main(passed_arguments=[str(ini_file.parent), "wall", "--add"])

    assert raised.value.filename == str(ini_file)
    assert ini_file.read_bytes() == content
