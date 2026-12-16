from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

KNOWN_DIR = ROOT / "known_faces"
INPUT_DIR = ROOT / "input"
OUTPUT_DIR = ROOT / "output"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def list_images(directory: Path) -> list[Path]:
    return sorted(p for p in directory.iterdir() if p.suffix.lower() in IMAGE_EXTS)