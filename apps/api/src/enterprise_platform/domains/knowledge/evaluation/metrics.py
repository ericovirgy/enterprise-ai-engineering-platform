"""Evaluation metrics for Knowledge domain RAG system.

Implements Recall@k, Precision@k, MRR, nDCG@k, citation validity, etc.
"""

import math


def recall_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Calculate Recall@k.
    
    Proportion of relevant items that are in top-k retrieved.
    """
    if not relevant:
        return 0.0
    top_k = retrieved[:k]
    hits = len(set(top_k) & relevant)
    return hits / len(relevant)


def precision_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Calculate Precision@k.
    
    Proportion of top-k retrieved that are relevant.
    """
    if k == 0:
        return 0.0
    top_k = retrieved[:k]
    hits = len(set(top_k) & relevant)
    return hits / k


def mean_reciprocal_rank(retrieved: list[str], relevant: set[str]) -> float:
    """Calculate Mean Reciprocal Rank.
    
    1/rank of first relevant item.
    """
    for rank, item in enumerate(retrieved, 1):
        if item in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Calculate Normalized Discounted Cumulative Gain at k.
    
    DCG@k = sum_{i=1}^k (rel_i / log2(i+1))
    nDCG@k = DCG@k / IDCG@k
    """
    if not relevant:
        return 0.0
    
    def dcg(items: list[str], rel_set: set[str], k: int) -> float:
        score = 0.0
        for i, item in enumerate(items[:k], 1):
            if item in rel_set:
                score += 1.0 / math.log2(i + 1)
        return score
    
    dcg_score = dcg(retrieved, relevant, k)
    
    # Ideal ranking: all relevant items first
    ideal = list(relevant) + [item for item in retrieved if item not in relevant]
    idcg_score = dcg(ideal, relevant, k)
    
    if idcg_score == 0:
        return 0.0
    
    return dcg_score / idcg_score


def citation_validity(citations: list[dict], retrieved_chunks: list[str]) -> float:
    """Calculate citation validity.
    
    Proportion of citations that refer to actual retrieved chunks.
    """
    if not citations:
        return 1.0  # No citations = vacuously valid
    
    valid = 0
    for citation in citations:
        chunk_id = citation.get("chunk_id")
        if chunk_id in retrieved_chunks:
            valid += 1
    
    return valid / len(citations)


def unauthorized_retrieval_count(retrieved: list[dict], user_tenant: int) -> int:
    """Count unauthorized documents in retrieval results.
    
    Returns number of documents that don't belong to user's tenant.
    """
    count = 0
    for result in retrieved:
        if result.get("tenant_id") != user_tenant:
            count += 1
    return count


def evaluate_retrieval(
    query_id: str,
    retrieved: list[str],
    relevant: set[str],
    k_values: list[int] | None = None,
) -> dict[str, float]:
    """Evaluate a single query's retrieval results.
    
    Returns dict with metrics for each k value.
    """
    k_values = k_values or [1, 5, 10]
    metrics = {}
    for k in k_values:
        metrics[f"recall@{k}"] = recall_at_k(retrieved, relevant, k)
        metrics[f"precision@{k}"] = precision_at_k(retrieved, relevant, k)
        metrics[f"ndcg@{k}"] = ndcg_at_k(retrieved, relevant, k)
    metrics["mrr"] = mean_reciprocal_rank(retrieved, relevant)
    return metrics


def aggregate_metrics(all_results: list[dict]) -> dict[str, float]:
    """Aggregate metrics across multiple queries.
    
    Returns average of each metric.
    """
    if not all_results:
        return {}
    
    aggregated = {}
    keys = all_results[0].keys()
    for key in keys:
        values = [r[key] for r in all_results if key in r]
        aggregated[key] = sum(values) / len(values) if values else 0.0
    
    return aggregated