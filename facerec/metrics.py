from __future__ import annotations

import cv2
import numpy as np

from facerec.engine import Face

METRIC_FIELDS = [
    "interocular_distance", "eye_to_mouth_distance", "nose_to_eye_midpoint",
    "nose_to_mouth_midpoint", "mouth_width", "right_eye_to_nose", "left_eye_to_nose",
    "mouth_right_to_nose", "mouth_left_to_nose", "roll_degrees", "nose_offset_ratio",
    "bilateral_symmetry", "mouth_to_interocular_ratio", "eye_mouth_to_interocular_ratio",
    "nose_position_ratio", "box_aspect_ratio", "interocular_to_face_width",
    "mouth_to_face_width", "face_area", "face_area_ratio", "face_center_x_ratio",
    "face_center_y_ratio", "brightness", "contrast", "sharpness",
]

EPS = 1e-10


def face_metrics(face: Face, image: np.ndarray) -> dict[str, float]:
    lm = {name: np.array(point) for name, point in face.landmarks.items()}
    x, y, w, h = face.box
    img_h, img_w = image.shape[:2]
    eye_mid = (lm["right_eye"] + lm["left_eye"]) / 2
    mouth_mid = (lm["mouth_right"] + lm["mouth_left"]) / 2
    eye_vec = lm["left_eye"] - lm["right_eye"]
    interocular = float(np.linalg.norm(eye_vec))
    eye_to_mouth = float(np.linalg.norm(mouth_mid - eye_mid))
    mouth_width = float(np.linalg.norm(lm["mouth_left"] - lm["mouth_right"]))
    nose_to_eye = float(np.linalg.norm(lm["nose"] - eye_mid))
    right_eye_nose = float(np.linalg.norm(lm["nose"] - lm["right_eye"]))
    left_eye_nose = float(np.linalg.norm(lm["nose"] - lm["left_eye"]))
    mouth_right_nose = float(np.linalg.norm(lm["nose"] - lm["mouth_right"]))
    mouth_left_nose = float(np.linalg.norm(lm["nose"] - lm["mouth_left"]))
    nose_lateral = float(np.dot(lm["nose"] - eye_mid, eye_vec / (interocular + EPS)))
    crop = image[y : y + h, x : x + w]
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.size else np.zeros((1, 1), np.uint8)
    values = {
        "interocular_distance": interocular,
        "eye_to_mouth_distance": eye_to_mouth,
        "nose_to_eye_midpoint": nose_to_eye,
        "nose_to_mouth_midpoint": float(np.linalg.norm(lm["nose"] - mouth_mid)),
        "mouth_width": mouth_width,
        "right_eye_to_nose": right_eye_nose,
        "left_eye_to_nose": left_eye_nose,
        "mouth_right_to_nose": mouth_right_nose,
        "mouth_left_to_nose": mouth_left_nose,
        "roll_degrees": float(np.degrees(np.arctan2(eye_vec[1], eye_vec[0]))),
        "nose_offset_ratio": nose_lateral / (interocular / 2 + EPS),
        "bilateral_symmetry": 1
        - 0.5
        * (
            abs(right_eye_nose - left_eye_nose) / (right_eye_nose + left_eye_nose + EPS)
            + abs(mouth_right_nose - mouth_left_nose) / (mouth_right_nose + mouth_left_nose + EPS)
        ),
        "mouth_to_interocular_ratio": mouth_width / (interocular + EPS),
        "eye_mouth_to_interocular_ratio": eye_to_mouth / (interocular + EPS),
        "nose_position_ratio": nose_to_eye / (eye_to_mouth + EPS),
        "box_aspect_ratio": w / (h + EPS),
        "interocular_to_face_width": interocular / (w + EPS),
        "mouth_to_face_width": mouth_width / (w + EPS),
        "face_area": w * h,
        "face_area_ratio": w * h / (img_w * img_h),
        "face_center_x_ratio": (x + w / 2) / img_w,
        "face_center_y_ratio": (y + h / 2) / img_h,
        "brightness": float(gray.mean()),
        "contrast": float(gray.std()),
        "sharpness": float(cv2.Laplacian(gray, cv2.CV_64F).var()),
    }
    return {k: (v if isinstance(v, int) else round(v, 4)) for k, v in values.items()}