from __future__ import annotations

import cv2
import numpy as np

from facerec.engine import Face

RED = (0, 0, 220)
ORANGE = (0, 140, 230)
GRAY = (140, 140, 140)


def annotate(image: np.ndarray, face: Face, label: str, tier: str) -> None:
    x, y, w, h = face.box
    color = {"matched": RED, "probable": ORANGE}.get(tier, GRAY)
    cv2.rectangle(image, (x, y), (x + w, y + h), color, 2)
    (tw, th), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
    ty = y - 8 if y - th - baseline - 8 >= 0 else y + h + th + 8
    cv2.rectangle(image, (x, ty - th - baseline), (x + tw + 4, ty + baseline), color, -1)
    cv2.putText(image, label, (x + 2, ty), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)