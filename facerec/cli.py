from __future__ import annotations

import argparse
import sys
from pathlib import Path

from facerec.dashboard import serve_dashboard
from facerec.engine import (
    DEFAULT_PROBABLE_THRESHOLD,
    DEFAULT_SCORE_THRESHOLD,
    DEFAULT_THRESHOLD,
)
from facerec.models import fetch_models, missing_models
from facerec.paths import INPUT_DIR, KNOWN_DIR, ROOT, list_images
from facerec.pipeline import run


def fetch_reference_photos() -> int:
    KNOWN_DIR.mkdir(exist_ok=True)
    try:
        from facerec.fetch import fetch_reference_faces
    except ImportError as exc:
        sys.exit(
            "The --fetch feature needs extra packages (requests, python-dotenv).\n"
            "Install them with:  venv/bin/pip install -r requirements.txt\n"
            f"({exc})"
        )

    summary = fetch_reference_faces()
    faces_root = Path(summary["faces_root"])
    print(
        f"\nDownloaded {summary['downloaded']} reference photo(s) for "
        f"{len(summary['names'])} name(s) into {faces_root.name}/ "
        f"(skipped {summary['skipped']}, {summary['search_errors']} search error(s))."
    )
    print(
        "Review each folder, remove any photos that show the wrong person, then "
        "add images to analyse in "
        f"{INPUT_DIR.name}/ and run: python3 app.py"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Facial recognition over image files.")
    parser.add_argument(
        "images", nargs="*", help=f"images to analyse (default: everything in {INPUT_DIR.name}/)"
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help=f"cosine similarity needed for a match (default: {DEFAULT_THRESHOLD})",
    )
    parser.add_argument(
        "--probable-threshold",
        type=float,
        default=DEFAULT_PROBABLE_THRESHOLD,
        help=(
            "similarity from which a below-threshold face is labeled as a tentative "
            f"'Name?' match instead of Unknown (default: {DEFAULT_PROBABLE_THRESHOLD})"
        ),
    )
    parser.add_argument(
        "--detect-threshold",
        type=float,
        default=DEFAULT_SCORE_THRESHOLD,
        help=(
            "detector confidence needed to count as a face "
            f"(default: {DEFAULT_SCORE_THRESHOLD}); lower it to find more faces"
        ),
    )
    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="open the visualization dashboard in your browser",
    )
    parser.add_argument(
        "--fetch",
        action="store_true",
        help=(
            "download reference photos for the names listed in .env into "
            f"{KNOWN_DIR.name}/<name>/, then exit (see .env.template)"
        ),
    )
    args = parser.parse_args()

    if args.dashboard:
        return serve_dashboard()

    if args.fetch:
        return fetch_reference_photos()

    KNOWN_DIR.mkdir(exist_ok=True)
    INPUT_DIR.mkdir(exist_ok=True)

    if missing_models():
        print("First run: downloading face models (~340 MB) ...")
        fetch_models()

    images = [Path(p) for p in args.images] or list_images(INPUT_DIR)
    if not images:
        print(
            f"No images to analyse. Drop photos into {INPUT_DIR.name}/ "
            f"(and reference photos into {KNOWN_DIR.name}/<Person Name>/), then rerun."
        )
        return 1

    run_dir = run(images, args.threshold, args.probable_threshold, args.detect_threshold)
    print(
        f"\nResults written to {run_dir.relative_to(ROOT)}/ "
        "(results.txt, results.csv, biometrics.json, annotated/)"
    )
    print("View them with: python3 app.py --dashboard")
    return 0