"""The throwaway-database guard used by tests/test_api.py (tests/_guard.py)."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from _guard import require_throwaway_db    # noqa: E402


def _raises(path):
    try:
        require_throwaway_db(path)
    except RuntimeError as err:
        return str(err)
    return None


def test_01_accepts_only_paths_inside_the_temp_folder():
    inside = os.path.join(tempfile.gettempdir(), "spool-test-x", "test.db")
    assert require_throwaway_db(inside) == os.path.realpath(inside)
    real = os.path.join(os.path.dirname(HERE), "my3d_workbench", "My3DWorkbench.db")
    for bad in (real, "", None, os.path.join(tempfile.gettempdir(), "..", "elsewhere.db")):
        message = _raises(bad) if bad is not None else None
        if bad is not None:
            assert message and "run_tests.py" in message, bad


def test_02_unset_environment_is_refused():
    saved = os.environ.pop("MY3DWORKBENCH_DB", None)
    try:
        assert "not inside the temp folder" in (_raises(None) or "")
    finally:
        if saved is not None:
            os.environ["MY3DWORKBENCH_DB"] = saved


def test_03_importing_the_api_tests_against_a_real_database_fails_fast():
    real = os.path.join(os.path.dirname(HERE), "my3d_workbench", "My3DWorkbench.db")
    env = dict(os.environ, MY3DWORKBENCH_DB=real)
    before = os.path.getmtime(real) if os.path.exists(real) else None
    result = subprocess.run([sys.executable, "-c", "import test_api"], cwd=HERE, env=env,
                            capture_output=True, text=True, timeout=60)
    assert result.returncode != 0 and "Refusing to run" in result.stderr, result.stderr[-400:]
    assert (os.path.getmtime(real) if os.path.exists(real) else None) == before   # untouched
