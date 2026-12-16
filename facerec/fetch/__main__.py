import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def _reexec_into_venv() -> None:
    if sys.prefix != sys.base_prefix:
        return
    for python in (ROOT / "venv/bin/python", ROOT / "venv/Scripts/python.exe"):
        if python.exists():
            os.execv(str(python), [str(python), *sys.argv])


if __name__ == "__main__":
    _reexec_into_venv()
    from facerec.fetch.pipeline import main

    main()