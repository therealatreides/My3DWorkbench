"""Safety net for tests that create the real Flask app.

``tests/test_api.py`` creates the app when it is imported and then creates and
deletes records. Run through ``tests/run_tests.py`` that happens in a throwaway
database; imported any other way (for example ``python -c "import test_api"``)
it would silently write to the user's real inventory. This refuses to continue
unless the database path is set and lives under the system temp directory.
"""
import os
import tempfile


def require_throwaway_db(db_path=None):
    """Return the checked database path, or raise RuntimeError."""
    path = os.environ.get("MY3DWORKBENCH_DB") if db_path is None else db_path
    temp_root = os.path.realpath(tempfile.gettempdir())
    if path:
        resolved = os.path.realpath(path)
        if os.path.commonpath([resolved, temp_root]) == temp_root:
            return resolved
    raise RuntimeError(
        "Refusing to run: these tests create and delete records, and "
        f"MY3DWORKBENCH_DB is {path!r}, which is not inside the temp folder "
        f"({temp_root}). Run them with 'python tests/run_tests.py', which uses a "
        "throwaway database.")
