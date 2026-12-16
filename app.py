import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _reexec_into_venv() -> None:
    if sys.prefix != sys.base_prefix:
        return
    for python in (ROOT / "venv/bin/python", ROOT / "venv/Scripts/python.exe"):
        if python.exists():
            os.execv(str(python), [str(python), *sys.argv])


_reexec_into_venv()

try:
    import cv2
    import numpy as np
except ImportError:
    sys.exit(
        "Dependencies are missing. Set them up with:\n"
        "  python3 -m venv venv\n"
        "  venv/bin/pip install -r requirements.txt"
    )

from facerec.cli import main

if __name__ == "__main__":
    sys.exit(main())