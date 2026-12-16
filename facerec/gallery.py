from __future__ import annotations

import numpy as np


class Gallery:
    def __init__(self) -> None:
        self.labels: list[str] = []
        self._embeddings: list[np.ndarray] = []

    def add(self, name: str, embedding: np.ndarray) -> None:
        self.labels.append(name)
        self._embeddings.append(embedding)

    def counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for label in self.labels:
            counts[label] = counts.get(label, 0) + 1
        return counts

    def match(self, embedding: np.ndarray, threshold: float) -> tuple[str | None, float, str | None]:
        if not self._embeddings:
            return None, 0.0, None
        sims = np.stack(self._embeddings) @ embedding
        best = int(np.argmax(sims))
        score = float(sims[best])
        best_label = self.labels[best]
        return (best_label if score >= threshold else None), score, best_label