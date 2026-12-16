from __future__ import annotations

import csv
import json
import logging
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List

from facerec.fetch.paths import utc_now_iso
from facerec.fetch.records import ImageResult, SearchError


def update_runs_index(output_dir: Path, logger: logging.Logger) -> None:
    runs: List[Dict[str, Any]] = []

    for info_path in output_dir.glob("*/run_info.json"):
        try:
            with open(info_path, encoding="utf-8") as f:
                info = json.load(f)
            info["dir"] = info_path.parent.name
            runs.append(info)
        except Exception as exc:
            logger.warning("Skipping unreadable run info %s: %s", info_path, exc)

    runs.sort(key=lambda r: r.get("generated_at", ""), reverse=True)

    index_path = output_dir / "fetch_runs.json"
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(
            {"generated_at": utc_now_iso(), "runs": runs},
            f,
            indent=2,
            ensure_ascii=False,
        )

    logger.info("Saved fetch runs index: %s", index_path)


def save_manifest(
    logger: logging.Logger,
    config: Dict[str, Any],
    data: List[ImageResult],
    search_errors: List[SearchError],
) -> None:
    manifest_dir = config["MANIFEST_DIR"]
    run_stamp = config["RUN_STAMP"]
    manifest_dir.mkdir(parents=True, exist_ok=True)

    json_path = manifest_dir / f"image_results_{run_stamp}.json"
    csv_path = manifest_dir / f"image_results_{run_stamp}.csv"
    text_path = manifest_dir / f"image_results_{run_stamp}.txt"
    errors_path = manifest_dir / f"search_errors_{run_stamp}.json"

    summary = {
        "generated_at": utc_now_iso(),
        "total_results": len(data),
        "downloaded": sum(1 for x in data if x.status == "downloaded"),
        "skipped": sum(1 for x in data if x.status == "skipped"),
        "total_bytes": sum(x.byte_size or 0 for x in data),
        "search_error_count": len(search_errors),
    }

    payload = {
        "summary": summary,
        "results": [asdict(row) for row in data],
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    run_info = {
        "id": manifest_dir.name,
        "generated_at": summary["generated_at"],
        "manifest": json_path.name,
        "errors": errors_path.name,
        "names": list(config["QUERIES"]),
        "summary": summary,
    }
    run_info_path = manifest_dir / "run_info.json"
    with open(run_info_path, "w", encoding="utf-8") as f:
        json.dump(run_info, f, indent=2, ensure_ascii=False)

    fields = [
        "query",
        "title",
        "link",
        "snippet",
        "mime",
        "file_format",
        "context_link",
        "thumbnail_link",
        "api_width",
        "api_height",
        "api_byte_size",
        "page_number",
        "search_rank",
        "source_rank",
        "status",
        "saved_as",
        "error",
        "http_status",
        "content_type",
        "content_length",
        "fetched_at",
        "sha256",
        "final_url",
        "format",
        "width",
        "height",
        "byte_size",
    ]

    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in data:
            writer.writerow({k: getattr(row, k) for k in fields})

    with open(errors_path, "w", encoding="utf-8") as f:
        json.dump([asdict(err) for err in search_errors], f, indent=2, ensure_ascii=False)

    downloaded_rows = [row for row in data if row.status == "downloaded"]
    with open(text_path, "w", encoding="utf-8") as f:
        f.write("Downloaded reference photos\n")
        f.write(f"Generated: {summary['generated_at']}\n")
        f.write(
            f"Images: {len(downloaded_rows)}  Total bytes: {sum(r.byte_size or 0 for r in downloaded_rows)}\n"
        )
        for row in downloaded_rows:
            f.write("\n")
            f.write("=" * 80 + "\n")
            f.write(f"Name: {row.query}\n")
            f.write(f"Title: {row.title}\n")
            f.write(f"Image URL: {row.link}\n")
            f.write(f"Page URL: {row.context_link}\n")
            f.write(
                f"Format: {row.format}  Dimensions: {row.width or '?'}x{row.height or '?'}  "
                f"Bytes: {row.byte_size or 0}\n"
            )
            f.write(f"Saved as: {row.saved_as}\n")

    logger.info("Saved manifest JSON: %s", json_path)
    logger.info("Saved manifest CSV: %s", csv_path)
    logger.info("Saved image listing: %s", text_path)
    logger.info("Saved search errors JSON: %s", errors_path)
    logger.info("Saved run info: %s", run_info_path)

    update_runs_index(config["OUTPUT_DIR"], logger)