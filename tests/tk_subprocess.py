"""Run a Tk test in a fresh interpreter on the current desktop."""
from pathlib import Path
import subprocess
import sys


def run_tk_check(check, *args):
    script = (
        "from importlib import import_module\n"
        "import sys\n"
        "getattr(import_module(sys.argv[1]), sys.argv[2])(*sys.argv[3:])"
    )
    module = f"tests.{Path(check.__code__.co_filename).stem}"
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-B", "-c", script, module, check.__name__, *map(str, args)],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, encoding="utf-8", timeout=20,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    assert result.returncode == 0, result.stdout + result.stderr
