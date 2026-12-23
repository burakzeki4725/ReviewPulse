"""Original command entry point for the authenticated relational runner."""

import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(
        str(Path(__file__).with_name("run_relational_load.py")), run_name="__main__"
    )
