from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from requests import Response, Session

from facerec.fetch.config import RESULTS_PER_PAGE
from facerec.fetch.net import classify_google_error
from facerec.fetch.paths import normalize_url
from facerec.fetch.records import ImageResult, SearchError


def search_images(
    session: Session,
    logger: logging.Logger,
    api_key: str,
    cx: str,
    api_endpoint: str,
    query: str,
    pages: int,
    delay: float,
    search_timeout: int,
    image_filters: Dict[str, str],
    safe: str,
) -> Tuple[List[ImageResult], List[SearchError]]:
    logger.info("Starting image search for name: %s (pages=%d)", query, pages)
    results: List[ImageResult] = []
    errors: List[SearchError] = []
    start = 1
    rank = 0

    for page in range(1, pages + 1):
        params = {
            "key": api_key,
            "cx": cx,
            "q": query,
            "searchType": "image",
            "num": RESULTS_PER_PAGE,
            "start": start,
            "safe": safe,
        }
        params.update(image_filters)

        logger.info(
            "Requesting Google CSE image page %d for name '%s' (start=%d)",
            page,
            query,
            start,
        )

        response: Optional[Response] = None
        data: Optional[Dict[str, Any]] = None

        try:
            response = session.get(api_endpoint, params=params, timeout=search_timeout)

            try:
                data = response.json()
            except Exception:
                data = None

            if response.status_code != 200:
                err_type, err_msg, http_status = classify_google_error(response, data, None)
                logger.error(
                    "Search failed for name='%s', page=%d, type=%s, status=%s, message=%s",
                    query,
                    page,
                    err_type,
                    http_status,
                    err_msg,
                )
                errors.append(
                    SearchError(
                        query=query,
                        page_number=page,
                        error_type=err_type,
                        message=err_msg,
                        http_status=http_status,
                    )
                )
                break

            items = (data or {}).get("items", [])
            logger.info("Received %d items for name '%s' on page %d", len(items), query, page)

            for idx, item in enumerate(items, start=1):
                rank += 1
                image_info = item.get("image", {}) or {}
                results.append(
                    ImageResult(
                        query=query,
                        title=item.get("title", ""),
                        link=item.get("link", ""),
                        snippet=item.get("snippet", ""),
                        mime=item.get("mime", ""),
                        file_format=item.get("fileFormat", ""),
                        context_link=image_info.get("contextLink", ""),
                        thumbnail_link=image_info.get("thumbnailLink", ""),
                        thumbnail_width=_int_or_none(image_info.get("thumbnailWidth")),
                        thumbnail_height=_int_or_none(image_info.get("thumbnailHeight")),
                        api_width=_int_or_none(image_info.get("width")),
                        api_height=_int_or_none(image_info.get("height")),
                        api_byte_size=_int_or_none(image_info.get("byteSize")),
                        page_number=page,
                        search_rank=rank,
                        source_rank=idx,
                    )
                )

            next_page = (data or {}).get("queries", {}).get("nextPage", [{}])[0].get("startIndex")
            if not next_page:
                logger.info("No more pages for name '%s'", query)
                break

            start = next_page
            if delay:
                time.sleep(delay)

        except Exception as exc:
            err_type, err_msg, http_status = classify_google_error(response, data, exc)
            logger.error(
                "Search exception for name='%s', page=%d, type=%s, message=%s",
                query,
                page,
                err_type,
                err_msg,
            )
            errors.append(
                SearchError(
                    query=query,
                    page_number=page,
                    error_type=err_type,
                    message=err_msg,
                    http_status=http_status,
                )
            )
            break

    logger.info("Finished search for name '%s' with %d total items", query, len(results))
    return results, errors


def _int_or_none(value: Any) -> Optional[int]:
    try:
        return int(value)
    except Exception:
        return None


def dedupe_results(results: List[ImageResult], logger: logging.Logger) -> List[ImageResult]:
    logger.info("Deduplicating %d results by normalized image link", len(results))
    seen: set[str] = set()
    out: List[ImageResult] = []

    for item in results:
        normalized = normalize_url(item.link)
        if normalized not in seen:
            seen.add(normalized)
            item.link = normalized
            out.append(item)

    logger.info("Deduplication complete: %d unique links", len(out))
    return out


def run_searches(
    session: Session,
    logger: logging.Logger,
    config: Dict[str, Any],
) -> Tuple[List[ImageResult], List[SearchError]]:
    all_results: List[ImageResult] = []
    search_errors: List[SearchError] = []

    for q in config["QUERIES"]:
        logger.info("[search] %s", q)

        hits, errs = search_images(
            session=session,
            logger=logger,
            api_key=config["API_KEY"],
            cx=config["CX"],
            api_endpoint=config["API_ENDPOINT"],
            query=q,
            pages=config["PAGES"],
            delay=config["DELAY"],
            search_timeout=config["SEARCH_TIMEOUT"],
            image_filters=config["IMAGE_FILTERS"],
            safe=config["SAFE"],
        )

        all_results.extend(hits)
        search_errors.extend(errs)

        logger.info("  -> %d results", len(hits))
        for err in errs:
            logger.warning("  -> search error [%s]: %s", err.error_type, err.message)

    return all_results, search_errors