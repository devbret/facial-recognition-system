from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

import cv2

from facerec.annotate import annotate
from facerec.engine import FaceEngine, load_image
from facerec.enroll import enroll_known_faces
from facerec.metrics import METRIC_FIELDS, face_metrics
from facerec.paths import OUTPUT_DIR


def run(
    images: list[Path], threshold: float, probable_threshold: float, detect_threshold: float
) -> Path:
    run_dir = OUTPUT_DIR / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    annotated_dir = run_dir / "annotated"
    annotated_dir.mkdir(parents=True, exist_ok=True)

    report: list[str] = []

    def log(line: str) -> None:
        print(line)
        report.append(line)

    log(f"Facial recognition run  {datetime.now():%Y-%m-%d %H:%M:%S}")
    log(f"Match threshold: {threshold}  (probable from {probable_threshold})")
    log(f"Detection threshold: {detect_threshold}")
    log("")
    log("Enrolling known faces:")
    engine = FaceEngine(score_threshold=detect_threshold)
    gallery = enroll_known_faces(engine, log)
    log(
        "Known people: "
        + (", ".join(f"{n} ({c})" for n, c in sorted(gallery.counts().items())) or "none")
    )
    log("")

    rows: list[dict] = []
    face_records: list[dict] = []
    matched_total = 0
    probable_total = 0

    for path in images:
        try:
            image = load_image(path)
        except ValueError as exc:
            log(f"WARNING: {exc}, skipped")
            continue
        faces = engine.extract_faces(image)
        log(f"{path.name}: {len(faces)} face(s)")
        for i, face in enumerate(faces, start=1):
            name, score, best_label = gallery.match(face.embedding, threshold)
            if name is not None:
                tier, shown = "matched", name
            elif best_label is not None and score >= probable_threshold:
                tier, shown = "probable", f"{best_label}?"
            else:
                tier, shown = "unknown", "Unknown"
            matched_total += tier == "matched"
            probable_total += tier == "probable"
            x, y, w, h = face.box
            metrics = face_metrics(face, image)
            log(f"  face {i}: {shown} (similarity {score:.3f}) at x={x} y={y} w={w} h={h}")
            rows.append(
                {
                    "image": path.name,
                    "face": i,
                    "name": shown,
                    "tier": tier,
                    "best_match": best_label or "",
                    "similarity": f"{score:.4f}",
                    "x": x,
                    "y": y,
                    "width": w,
                    "height": h,
                    "detector_confidence": f"{face.score:.4f}",
                    **metrics,
                }
            )
            face_records.append(
                {
                    "image": path.name,
                    "image_size": {"width": image.shape[1], "height": image.shape[0]},
                    "face": i,
                    "name": shown,
                    "tier": tier,
                    "best_match": best_label,
                    "matched": tier == "matched",
                    "similarity": round(score, 4),
                    "detector_confidence": round(face.score, 4),
                    "box": {"x": x, "y": y, "width": w, "height": h},
                    "landmarks": {
                        k: [round(px, 1), round(py, 1)] for k, (px, py) in face.landmarks.items()
                    },
                    "metrics": metrics,
                    "embedding": [round(float(v), 6) for v in face.embedding],
                }
            )
            annotate(image, face, f"{shown} ({score:.3f})", tier)
        cv2.imwrite(str(annotated_dir / path.name), image)

    log("")
    log(
        f"Summary: {len(images)} image(s), {len(rows)} face(s), "
        f"{matched_total} matched, {probable_total} probable, "
        f"{len(rows) - matched_total - probable_total} unknown"
    )

    (run_dir / "results.txt").write_text("\n".join(report) + "\n")
    with open(run_dir / "results.csv", "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "image", "face", "name", "tier", "best_match", "similarity",
                "x", "y", "width", "height", "detector_confidence",
                *METRIC_FIELDS,
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    biometrics = {
        "run": f"{datetime.now():%Y-%m-%d %H:%M:%S}",
        "threshold": threshold,
        "probable_threshold": probable_threshold,
        "detection_threshold": detect_threshold,
        "images_analyzed": len(images),
        "faces_found": len(face_records),
        "faces_matched": matched_total,
        "faces_probable": probable_total,
        "known_people": gallery.counts(),
        "faces": face_records,
    }
    (run_dir / "biometrics.json").write_text(json.dumps(biometrics, indent=2) + "\n")
    runs = sorted(
        (d.name for d in OUTPUT_DIR.iterdir() if (d / "biometrics.json").is_file()),
        reverse=True,
    )
    (OUTPUT_DIR / "runs.json").write_text(json.dumps(runs) + "\n")
    return run_dir