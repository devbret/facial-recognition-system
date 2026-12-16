from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from facerec.fetch.config import build_arg_parser, load_config, setup_logger
from facerec.fetch.download import run_downloads
from facerec.fetch.manifests import save_manifest
from facerec.fetch.net import build_session
from facerec.fetch.records import ImageResult, SearchError
from facerec.fetch.search import dedupe_results, run_searches


def print_summary(
    logger: logging.Logger,
    config: Dict[str, Any],
    all_results: List[ImageResult],
    search_errors: List[SearchError],
) -> None:
    downloaded_count = sum(1 for x in all_results if x.status == "downloaded")
    skipped_count = sum(1 for x in all_results if x.status == "skipped")

    logger.info(
        "Summary: total=%d downloaded=%d skipped=%d search_errors=%d",
        len(all_results),
        downloaded_count,
        skipped_count,
        len(search_errors),
    )
    logger.info("Reference photos saved under: %s", config["FACES_ROOT"].resolve())
    logger.info("=== Fetch finished ===\n")


def execute(config: Dict[str, Any]) -> Dict[str, Any]:
    logger = setup_logger(config["LOG_PATH"])
    session = build_session(config["USER_AGENT"])
    download_session = build_session(config["USER_AGENT"], retries=0)

    logger.info("=== Fetch started ===")
    logger.info("Names: %s", config["QUERIES"])
    logger.info("Blocked download domains: %s", config["BLOCKED_DOWNLOAD_DOMAINS"])
    logger.info("Image filters: %s", config["IMAGE_FILTERS"])
    logger.info("Reference photo directory: %s", config["FACES_ROOT"].resolve())
    logger.info("Manifest directory: %s", config["MANIFEST_DIR"].resolve())
    logger.info("Log file: %s", config["LOG_PATH"].resolve())
    logger.info("Workers: %d", config["WORKERS"])
    logger.info(
        "Download deadline: %s",
        f"{config['DOWNLOAD_DEADLINE']:g}s" if config["DOWNLOAD_DEADLINE"] > 0 else "disabled",
    )
    logger.info("Dry run: %s", config["DRY_RUN"])

    all_results, search_errors = run_searches(session, logger, config)

    all_results = dedupe_results(all_results, logger)
    logger.info("[dedupe] %d unique links", len(all_results))

    if not config["DRY_RUN"]:
        run_downloads(download_session, logger, config, all_results)
    else:
        logger.info("Dry run enabled; skipping image downloads.")
        for item in all_results:
            item.status = "not_downloaded"

    save_manifest(
        logger=logger,
        config=config,
        data=all_results,
        search_errors=search_errors,
    )

    print_summary(logger, config, all_results, search_errors)

    return {
        "total": len(all_results),
        "downloaded": sum(1 for x in all_results if x.status == "downloaded"),
        "skipped": sum(1 for x in all_results if x.status == "skipped"),
        "search_errors": len(search_errors),
        "faces_root": config["FACES_ROOT"],
        "names": list(config["QUERIES"]),
    }


def fetch_reference_faces(
    names: Optional[List[str]] = None, argv: Optional[List[str]] = None
) -> Dict[str, Any]:
    parser = build_arg_parser()
    args = parser.parse_args(argv or [])
    if names:
        args.queries = list(names)
    config = load_config(args)
    return execute(config)


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()
    config = load_config(args)
    execute(config)