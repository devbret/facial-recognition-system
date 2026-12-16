from __future__ import annotations

import hashlib
import logging
import os
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from requests import Session

from facerec.fetch.config import DEFAULT_CONNECT_TIMEOUT
from facerec.fetch.imaging import (
    CONTENT_TYPE_FORMATS,
    IMAGE_EXTENSIONS,
    image_dimensions,
    sniff_image_format,
)
from facerec.fetch.net import _response_socket
from facerec.fetch.paths import (
    choose_output_path,
    extract_hostname,
    is_blocked_domain,
    person_dirname,
    utc_now_iso,
)
from facerec.fetch.records import ImageResult


def _download_result(
    error: str = "",
    http_status: Optional[int] = None,
    content_type: str = "",
    content_length: Optional[int] = None,
    final_url: str = "",
    sha256: str = "",
    format: str = "",
    width: Optional[int] = None,
    height: Optional[int] = None,
    byte_size: Optional[int] = None,
    data: Optional[bytes] = None,
) -> Dict[str, Any]:
    return {
        "error": error,
        "http_status": http_status,
        "content_type": content_type,
        "content_length": content_length,
        "final_url": final_url,
        "sha256": sha256,
        "format": format,
        "width": width,
        "height": height,
        "byte_size": byte_size,
        "data": data,
    }


def download_image(
    session: Session,
    logger: logging.Logger,
    timeout: int,
    max_bytes: int,
    url: str,
    deadline: float = 0.0,
) -> Tuple[bool, Dict[str, Any]]:
    logger.info("Fetching image: url=%s", url)
    use_deadline = deadline is not None and deadline > 0
    if not use_deadline:
        return _download_blocking(session, logger, timeout, max_bytes, url, deadline=0.0)

    holder: Dict[str, Any] = {}

    def _work() -> None:
        try:
            holder["result"] = _download_blocking(
                session, logger, timeout, max_bytes, url, deadline=deadline, holder=holder
            )
        except BaseException as exc:
            holder["error"] = exc

    worker = threading.Thread(target=_work, name="img-download", daemon=True)
    worker.start()
    worker.join(deadline)

    if worker.is_alive():
        response = holder.get("response")
        sock = _response_socket(response) if response is not None else None
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            worker.join(1.0)
        elif response is None:
            logger.warning(
                "Deadline hit during connect/headers; url=%s (helper unwinds on its capped timeout)",
                url,
            )
        else:
            logger.warning("Deadline hit but the socket was not reachable to interrupt; url=%s", url)
        msg = f"Download exceeded time limit of {deadline:g}s"
        logger.warning("Fetch aborted: %s; url=%s", msg, url)
        return False, _download_result(error=msg)

    if "error" in holder:
        exc = holder["error"]
        logger.error("Exception while fetching url=%s: %s", url, exc)
        return False, _download_result(error=str(exc))

    return holder.get("result", (False, _download_result(error="Download produced no result")))


def _download_blocking(
    session: Session,
    logger: logging.Logger,
    timeout: int,
    max_bytes: int,
    url: str,
    deadline: float = 0.0,
    holder: Optional[Dict[str, Any]] = None,
) -> Tuple[bool, Dict[str, Any]]:
    connect_timeout = min(DEFAULT_CONNECT_TIMEOUT, timeout)
    read_timeout = timeout
    if deadline and deadline > 0:
        connect_timeout = min(connect_timeout, deadline)
        read_timeout = min(read_timeout, deadline)
    request_timeout = (connect_timeout, read_timeout)

    response = None
    try:
        response = session.get(url, stream=True, timeout=request_timeout, allow_redirects=True)
        if holder is not None:
            holder["response"] = response

        final_url = response.url
        http_status = response.status_code
        content_type = response.headers.get("Content-Type", "")
        content_length_raw = response.headers.get("Content-Length")
        content_length = int(content_length_raw) if content_length_raw and content_length_raw.isdigit() else None

        meta = dict(
            http_status=http_status,
            content_type=content_type,
            content_length=content_length,
            final_url=final_url,
        )

        if http_status != 200:
            msg = f"HTTP {http_status}"
            logger.warning("Fetch failed (%s) for url=%s", msg, url)
            return False, _download_result(error=msg, **meta)

        if max_bytes and content_length and content_length > max_bytes:
            msg = f"Too large ({content_length} bytes exceeds cap of {max_bytes})"
            logger.warning("Fetch skipped: %s; url=%s", msg, url)
            return False, _download_result(error=msg, **meta)

        chunks: List[bytes] = []
        total = 0
        truncated = False
        for chunk in response.iter_content(chunk_size=8192):
            if not chunk:
                continue
            chunks.append(chunk)
            total += len(chunk)
            if max_bytes and total > max_bytes:
                truncated = True
                break

        raw = b"".join(chunks)
        if not raw:
            msg = "Empty response body"
            logger.warning("Fetch failed (%s) for url=%s", msg, url)
            return False, _download_result(error=msg, **meta)

        if truncated:
            msg = f"Too large (exceeds cap of {max_bytes} bytes)"
            logger.warning("Fetch skipped: %s; url=%s", msg, url)
            return False, _download_result(error=msg, **meta)

        sniffed = sniff_image_format(raw)
        declared = CONTENT_TYPE_FORMATS.get((content_type or "").split(";")[0].strip().lower(), "")
        fmt = sniffed or declared

        if not fmt:
            base_type = (content_type or "unknown").split(";")[0].strip()
            msg = f"Not an image (Content-Type={base_type or 'unknown'})"
            logger.warning("Fetch skipped: %s; url=%s", msg, url)
            return False, _download_result(error=msg, **meta)

        sha256_hex = hashlib.sha256(raw).hexdigest()
        dims = image_dimensions(raw, fmt)
        width, height = dims if dims else (None, None)

        logger.info(
            "Fetch succeeded: url=%s (%s, %d bytes%s)",
            url,
            fmt,
            total,
            f", {width}x{height}" if width else "",
        )
        return True, _download_result(
            sha256=sha256_hex,
            format=fmt,
            width=width,
            height=height,
            byte_size=total,
            data=raw,
            **meta,
        )

    except Exception as exc:
        logger.error("Exception while fetching url=%s: %s", url, exc)
        return False, _download_result(error=str(exc))
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass


def write_image_file(out_dir: Path, item: ImageResult, data: bytes) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    extension = IMAGE_EXTENSIONS.get(item.format, ".img")
    path = choose_output_path(out_dir, item.title, item.link, extension)

    tmp = path.with_name(path.name + ".part")
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise

    return path


def run_downloads(
    session: Session,
    logger: logging.Logger,
    config: Dict[str, Any],
    all_results: List[ImageResult],
) -> None:
    total = len(all_results)
    faces_root = config["FACES_ROOT"]
    timeout = config["TIMEOUT"]
    delay = config["DELAY"]
    workers = config["WORKERS"]
    max_bytes = config["MAX_FETCH_BYTES"]
    deadline = config["DOWNLOAD_DEADLINE"]
    blocked_domains = config["BLOCKED_DOWNLOAD_DOMAINS"]

    def process(item: ImageResult) -> None:
        if is_blocked_domain(item.link, blocked_domains):
            blocked_host = extract_hostname(item.link)
            item.status = "skipped"
            item.error = f"Blocked domain: {blocked_host}"
            item.fetched_at = utc_now_iso()
            logger.info("Skipped blocked domain: url=%s, hostname=%s", item.link, blocked_host)
            return

        if delay:
            time.sleep(delay)

        ok, info = download_image(
            session=session,
            logger=logger,
            timeout=timeout,
            max_bytes=max_bytes,
            url=item.link,
            deadline=deadline,
        )

        item.http_status = info.get("http_status")
        item.content_type = info.get("content_type", "")
        item.content_length = info.get("content_length")
        item.final_url = info.get("final_url", "")
        item.sha256 = info.get("sha256", "")
        item.format = info.get("format", "")
        item.width = info.get("width")
        item.height = info.get("height")
        item.byte_size = info.get("byte_size")
        item.fetched_at = utc_now_iso()

        if item.width is None and item.api_width is not None:
            item.width = item.api_width
            item.height = item.api_height

        if ok:
            person_dir = faces_root / person_dirname(item.query)
            item.status = "downloaded"
            item.saved_as = str(write_image_file(person_dir, item, info["data"]))
        else:
            item.status = "skipped"
            item.error = info.get("error", "")

    def log_progress(done: int, item: ImageResult) -> None:
        detail = item.saved_as if item.status == "downloaded" else item.error
        logger.info("[%d/%d] %s: %s (%s)", done, total, item.status, item.link, detail)

    if workers > 1 and total > 1:
        logger.info("Downloading with %d concurrent workers", workers)
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(process, item): item for item in all_results}
            for done, future in enumerate(as_completed(futures), start=1):
                item = futures[future]
                try:
                    future.result()
                except Exception as exc:
                    item.status = "skipped"
                    item.error = str(exc)
                    item.fetched_at = utc_now_iso()
                    logger.error("Download task error: url=%s: %s", item.link, exc)
                log_progress(done, item)
    else:
        for done, item in enumerate(all_results, start=1):
            process(item)
            log_progress(done, item)