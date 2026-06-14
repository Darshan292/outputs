from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np


TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+#.]{1,}")


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text or "")]


class TfidfVectorizer:
    def __init__(self) -> None:
        self.vocabulary: dict[str, int] = {}
        self.idf: np.ndarray = np.array([])

    def fit_transform(self, documents: list[str]) -> np.ndarray:
        tokenized = [tokenize(doc) for doc in documents]
        doc_freq: Counter[str] = Counter()
        for tokens in tokenized:
            doc_freq.update(set(tokens))
        self.vocabulary = {term: idx for idx, term in enumerate(sorted(doc_freq))}
        doc_count = max(len(documents), 1)
        self.idf = np.array([
            math.log((1 + doc_count) / (1 + doc_freq[term])) + 1
            for term in self.vocabulary
        ])
        return np.vstack([self._vectorize(tokens) for tokens in tokenized]) if documents else np.zeros((0, 0))

    def transform(self, documents: list[str]) -> np.ndarray:
        return np.vstack([self._vectorize(tokenize(doc)) for doc in documents]) if documents else np.zeros((0, len(self.vocabulary)))

    def _vectorize(self, tokens: list[str]) -> np.ndarray:
        vector = np.zeros(len(self.vocabulary), dtype=float)
        counts = Counter(tokens)
        total = max(sum(counts.values()), 1)
        for token, count in counts.items():
            idx = self.vocabulary.get(token)
            if idx is not None:
                vector[idx] = (count / total) * self.idf[idx]
        norm = np.linalg.norm(vector)
        return vector / norm if norm else vector


def cosine_similarity(matrix: np.ndarray, vector: np.ndarray) -> np.ndarray:
    if matrix.size == 0 or vector.size == 0:
        return np.zeros(matrix.shape[0] if matrix.ndim else 0)
    return matrix @ vector

