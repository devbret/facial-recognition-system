from __future__ import annotations

import argparse
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from dotenv import find_dotenv, load_dotenv

ROOT = Path(__file__).resolve().parent.parent.parent

env_path = find_dotenv()
if env_path:
    load_dotenv(dotenv_path=env_path)

RESULTS_PER_PAGE = 10
DEFAULT_SEARCH_TIMEOUT = 30
DEFAULT_CONNECT_TIMEOUT = 10
DEFAULT_MAX_FETCH_BYTES = 20 * 1024 * 1024
DEFAULT_DOWNLOAD_DEADLINE = 5.0


def _parse_queries(raw: str) -> List[str]:
    if not raw:
        return []
    raw = raw.strip()
    if raw.startswith("["):
        try:
            arr = json.loads(raw)
            return [str(x).strip() for x in arr if str(x).strip()]
        except Exception:
            pass
    return [q.strip() for q in raw.split(",") if q.strip()]


def _parse_domain_list(raw: str) -> List[str]:
    if not raw:
        return []
    raw = raw.strip()
    if raw.startswith("["):
        try:
            arr = json.loads(raw)
            return [str(x).strip().lower() for x in arr if str(x).strip()]
        except Exception:
            pass
    return [d.strip().lower() for d in raw.split(",") if d.strip()]


def _int_env(name: str, default: int) -> int:
    v = os.getenv(name, "")
    try:
        return int(v) if v.strip() else default
    except Exception:
        return default


def _float_env(name: str, default: float) -> float:
    v = os.getenv(name, "")
    try:
        return float(v) if v.strip() else default
    except Exception:
        return default


def setup_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("face_fetcher")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        file_fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setFormatter(file_fmt)
        logger.addHandler(fh)

        ch = logging.StreamHandler()
        ch.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(ch)

    return logger


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Search Google Custom Search for each named person and download their "
            "photos into known_faces/<name>/ for the recognizer to enroll."
        )
    )
    parser.add_argument(
        "--name",
        "--query",
        action="append",
        dest="queries",
        help="Name of a person to fetch reference photos for. Can be supplied multiple times.",
    )
    parser.add_argument(
        "--known-faces-dir",
        default=None,
        help="Folder that holds one subfolder of reference photos per person.",
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=None,
        help="Maximum number of Google CSE result pages to request per name.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=None,
        help="Delay between requests in seconds.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=None,
        help="Request timeout in seconds for image downloads.",
    )
    parser.add_argument(
        "--search-timeout",
        type=int,
        default=None,
        help="Request timeout in seconds for Google CSE search calls.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Number of concurrent download workers.",
    )
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=None,
        help="Maximum bytes to download per image (0 disables the cap).",
    )
    parser.add_argument(
        "--download-deadline",
        type=float,
        default=None,
        help=(
            "Hard wall-clock limit in seconds for a single image download; the "
            "partial file is discarded when it is hit (0 disables)."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Root folder for run manifests and logs.",
    )
    parser.add_argument(
        "--log-file",
        default=None,
        help="Log file name or absolute path.",
    )
    parser.add_argument(
        "--api-endpoint",
        default=None,
        help="Google CSE JSON API endpoint.",
    )
    parser.add_argument(
        "--user-agent",
        default=None,
        help="User-Agent to use for requests.",
    )
    parser.add_argument(
        "--blocked-domain",
        action="append",
        dest="blocked_domains",
        help="Domain to avoid downloading from. Can be supplied multiple times.",
    )
    parser.add_argument(
        "--img-size",
        default=None,
        help="Google CSE imgSize filter (icon, small, medium, large, xlarge, xxlarge, huge).",
    )
    parser.add_argument(
        "--img-type",
        default=None,
        help="Google CSE imgType filter (clipart, face, lineart, stock, photo, animated).",
    )
    parser.add_argument(
        "--img-color-type",
        default=None,
        help="Google CSE imgColorType filter (color, gray, mono, trans).",
    )
    parser.add_argument(
        "--img-dominant-color",
        default=None,
        help="Google CSE imgDominantColor filter (black, blue, brown, gray, green, ...).",
    )
    parser.add_argument(
        "--file-type",
        default=None,
        help="Google CSE fileType filter (jpg, png, gif, svg, webp, ...).",
    )
    parser.add_argument(
        "--rights",
        default=None,
        help="Google CSE usage-rights filter (cc_publicdomain, cc_attribute, ...).",
    )
    parser.add_argument(
        "--safe",
        default=None,
        help="Google CSE SafeSearch level (off or active).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Search and write manifests without downloading images.",
    )
    return parser


def load_config(args: argparse.Namespace) -> Dict[str, Any]:
    api_key = os.getenv("API_KEY")
    cx = os.getenv("CX")

    if not api_key or not cx:
        raise SystemExit(
            "Missing Google Custom Search credentials. Copy .env.template to .env and set "
            "API_KEY and CX (both are mandatory)."
        )

    env_names = _parse_queries(os.getenv("NAMES", "") or os.getenv("QUERIES", ""))
    cli_names = args.queries or []
    queries = cli_names if cli_names else env_names

    if not queries:
        raise SystemExit(
            "No names provided. Set NAMES in .env (or pass --name) to say whose reference "
            "photos to fetch."
        )

    env_blocked_domains = _parse_domain_list(os.getenv("BLOCKED_DOWNLOAD_DOMAINS", ""))
    cli_blocked_domains = [d.strip().lower() for d in (args.blocked_domains or []) if d.strip()]
    blocked_domains = cli_blocked_domains if cli_blocked_domains else env_blocked_domains

    pages = args.pages if args.pages is not None else _int_env("PAGES", 1)
    delay = args.delay if args.delay is not None else _float_env("DELAY", 0.0)
    timeout = args.timeout if args.timeout is not None else _int_env("TIMEOUT", 30)
    search_timeout = (
        args.search_timeout
        if args.search_timeout is not None
        else _int_env("SEARCH_TIMEOUT", DEFAULT_SEARCH_TIMEOUT)
    )
    workers = max(1, args.workers if args.workers is not None else _int_env("WORKERS", 4))
    max_bytes = (
        args.max_bytes
        if args.max_bytes is not None
        else _int_env("MAX_FETCH_BYTES", DEFAULT_MAX_FETCH_BYTES)
    )
    download_deadline = (
        args.download_deadline
        if args.download_deadline is not None
        else _float_env("DOWNLOAD_DEADLINE", DEFAULT_DOWNLOAD_DEADLINE)
    )

    image_filters = {
        "imgSize": (args.img_size or os.getenv("IMG_SIZE", "")).strip(),
        "imgType": (args.img_type or os.getenv("IMG_TYPE", "") or "face").strip(),
        "imgColorType": (args.img_color_type or os.getenv("IMG_COLOR_TYPE", "")).strip(),
        "imgDominantColor": (args.img_dominant_color or os.getenv("IMG_DOMINANT_COLOR", "")).strip(),
        "fileType": (args.file_type or os.getenv("FILE_TYPE", "")).strip(),
        "rights": (args.rights or os.getenv("RIGHTS", "")).strip(),
    }
    image_filters = {k: v for k, v in image_filters.items() if v}
    safe = (args.safe or os.getenv("SAFE", "active")).strip() or "active"

    api_endpoint = (args.api_endpoint or os.getenv("API_ENDPOINT", "https://www.googleapis.com/customsearch/v1")).strip()

    def _resolve(path_str: str) -> Path:
        path = Path(path_str)
        return path if path.is_absolute() else ROOT / path

    known_faces_dir = _resolve(
        (args.known_faces_dir or os.getenv("KNOWN_FACES_DIR", "known_faces")).strip() or "known_faces"
    )
    output_dir = _resolve((args.output_dir or os.getenv("OUTPUT_DIR", "output")).strip() or "output")
    run_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    manifest_dir = output_dir / f"fetch_{run_stamp}"
    log_file = (args.log_file or os.getenv("LOG_FILE", "face_fetcher.log")).strip() or "face_fetcher.log"
    user_agent = (
        args.user_agent
        or os.getenv(
            "USER_AGENT",
            "facial-recognition-system/1.0 (+https://github.com/devbret/facial-recognition-system)",
        )
    ).strip()

    log_path = Path(log_file)
    if not log_path.is_absolute():
        log_path = output_dir / log_path

    return {
        "API_KEY": api_key,
        "CX": cx,
        "API_ENDPOINT": api_endpoint,
        "OUTPUT_DIR": output_dir,
        "RUN_STAMP": run_stamp,
        "FACES_ROOT": known_faces_dir,
        "IMAGE_DIR": known_faces_dir,
        "MANIFEST_DIR": manifest_dir,
        "LOG_PATH": log_path,
        "USER_AGENT": user_agent,
        "QUERIES": queries,
        "BLOCKED_DOWNLOAD_DOMAINS": blocked_domains,
        "PAGES": pages,
        "DELAY": delay,
        "TIMEOUT": timeout,
        "SEARCH_TIMEOUT": search_timeout,
        "WORKERS": workers,
        "MAX_FETCH_BYTES": max_bytes,
        "DOWNLOAD_DEADLINE": download_deadline,
        "IMAGE_FILTERS": image_filters,
        "SAFE": safe,
        "DRY_RUN": args.dry_run,
    }