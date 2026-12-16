from __future__ import annotations

from facerec.engine import FaceEngine, load_image
from facerec.gallery import Gallery
from facerec.paths import KNOWN_DIR, ROOT, list_images


def enroll_known_faces(engine: FaceEngine, log) -> Gallery:
    gallery = Gallery()
    people = sorted(d for d in KNOWN_DIR.iterdir() if d.is_dir()) if KNOWN_DIR.is_dir() else []
    for person in people:
        enrolled = 0
        for path in list_images(person):
            try:
                faces = engine.extract_faces(load_image(path))
            except ValueError as exc:
                log(f"  WARNING: {exc}")
                continue
            if not faces:
                log(f"  WARNING: no face found in {path.relative_to(ROOT)}, skipped")
                continue
            if len(faces) > 1:
                log(f"  note: {len(faces)} faces in {path.relative_to(ROOT)}, using the largest")
            confident = [f for f in faces if f.score >= 0.5] or faces
            gallery.add(person.name, max(confident, key=lambda f: f.area).embedding)
            enrolled += 1
        log(f"  {person.name}: {enrolled} reference photo(s)")
    if not gallery.labels:
        log("")
        log("  WARNING: nobody is enrolled - every face below will be 'Unknown'.")
        log(f"  Add reference photos as {KNOWN_DIR.name}/<Person Name>/photo.jpg and rerun.")
    return gallery