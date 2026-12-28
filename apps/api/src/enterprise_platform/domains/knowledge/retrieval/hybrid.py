"""Reciprocal Rank Fusion of lexical and vector rankings."""

from __future__ import annotations

RRF_K = 60


def reciprocal_rank_fusion(*rankings: list[tuple], limit: int) -> list[tuple]:
    """Fuse ranked (chunk, document) lists. Returns (chunk, document, score)."""
    scores: dict[int, float] = {}
    rows: dict[int, tuple] = {}
    for ranking in rankings:
        for rank, (chunk, document) in enumerate(ranking, 1):
            scores[chunk.id] = scores.get(chunk.id, 0.0) + 1.0 / (RRF_K + rank)
            rows[chunk.id] = (chunk, document)
    best = sorted(scores, key=lambda key: (-scores[key], key))[:limit]
    return [(*rows[key], scores[key]) for key in best]
