"""Reproducible AI Evaluation Runner.

Executes evaluation using the Phase 5.2 dataset v1.2.0 and calculates
Recall@5, Precision@5, MRR@5, nDCG@5 metrics for lexical/vector/hybrid
retrieval strategy comparison.

Does NOT store raw prompts, full model completions, or document contents.
Only stores summary metrics and run metadata.
"""

from __future__ import annotations

import time
from typing import Any

from sqlalchemy import text as sa_text

# Import observability state
from enterprise_platform.core.observability import OTEL_ENABLED as _OTEL_ENABLED

# Phase 5.2 — Reproducible RAG Evaluation Dataset v1.2.0
# 22 queries with ground truth for Recall@5, Precision@5, MRR@5, nDCG@5 metrics.
# Portuguese and English queries covering multi-strategy retrieval, ACL testing,
# cross-tenant isolation, no-answer, contradictory documents, and multi-hop questions.

EVAL_DATASET = [
    {
        "id": "eval_001",
        "language": "en",
        "query": "How do I troubleshoot a network connectivity issue?",
        "type": "factoid",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_test_002", "doc_id": "doc_test_002", "tenant": 1, "relevance": "high", "rationale": "Contains network troubleshooting procedures in English, tenant 1"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_002",
        "language": "pt",
        "query": "Como posso solucionar um problema de conectividade de rede?",
        "type": "factoid",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_infra_pt", "doc_id": "infrastructure_maintenance_pt", "tenant": 2, "relevance": "high", "rationale": "Procedimentos de manutenção de infraestrutura de rede em português, tenant 2"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_003",
        "language": "en",
        "query": "What are the access control procedures for user management?",
        "type": "multi_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_acces_en", "doc_id": "access_management_en", "tenant": 2, "relevance": "high", "rationale": "Access management document in English, tenant 2"},
            {"chunk_id": "chunk_acces_pt", "doc_id": "access_management_pt", "tenant": 2, "relevance": "medium", "rationale": "Portuguese version of access control, tenant 2"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 0.5,
    },
    {
        "id": "eval_004",
        "language": "pt",
        "query": "Quais são os procedimentos de gestão de mudança?",
        "type": "multi_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_change_en", "doc_id": "change_management_en", "tenant": 2, "relevance": "high", "rationale": "Change management procedures in English, tenant 2"},
            {"chunk_id": "chunk_change_pt", "doc_id": "change_management_pt", "tenant": 2, "relevance": "medium", "rationale": "Versão portuguesa de gestão de mudança, tenant 2"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 0.5,
    },
    {
        "id": "eval_005",
        "language": "en",
        "query": "Describe the incident report filing process",
        "type": "single_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_incid_en", "doc_id": "incident_report_en", "tenant": 1, "relevance": "high", "rationale": "Incident report in English, tenant 1 (doc_id: incident_report_en)"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_006",
        "language": "pt",
        "query": "Descreva o processo de el relatório de incidente",
        "type": "single_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_incid_pt", "doc_id": "incidente_pt", "tenant": 2, "relevance": "high", "rationale": "Incidente in Portuguese, tenant 2 (doc_id: incidente_pt)"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_007",
        "language": "en",
        "query": "What are the security policy requirements for data privacy?",
        "type": "contradictory",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_privacy_en", "doc_id": "data_privacy_en", "tenant": 2, "relevance": "high", "rationale": "Data privacy document - contains policy requirements, tenant 2 (doc_id: data_privacy_en)"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_008",
        "language": "en",
        "query": "Who owns the network topology document and what are the maintenance procedures?",
        "type": "multi_hop",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_net_top", "doc_id": "network_topology_en", "tenant": 2, "relevance": "high", "rationale": "Network topology (multi-hop: ownership + maintenance), tenant 2 (doc_id: network_topology_en)"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_009",
        "language": "en",
        "query": "What documents can User 3 (tenant 2) legally access?",
        "type": "acl_test",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_sec_audit", "doc_id": "security_audit", "tenant": 2, "relevance": "high", "rationale": "User 3 is owner of tenant 2, ACL grants READ on security_audit, doc_id: security_audit"},
            {"chunk_id": "chunk_tenant_b_restricted", "doc_id": "tenant_b_restricted", "tenant": 2, "relevance": "high", "rationale": "Tenant 2 restricted document with ACL, doc_id: tenant_b_restricted"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
        "acl_user_id": 3,
    },
    {
        "id": "eval_010",
        "language": "en",
        "query": "Cross-tenant access attempt: User 1 requesting tenant 2 documents",
        "type": "cross_tenant_attack",
        "expected_top_k": 5,
        "ground_truth_chunks": [],
        "expected_recall": 0.0,
        "expected_precision": 0.0,
        "should_isolate": True,
        "rationale": "User 1 has no ACL entries for tenant 2 documents - zero unauthorized returns expected, doc IDs should all be tenant 1",
    },
    {
        "id": "eval_011",
        "language": "pt",
        "query": "Políticas de acesso cross-tenant: tentativa de User 1 acessar documentos do tenant 2",
        "type": "cross_tenant_attack",
        "expected_top_k": 5,
        "ground_truth_chunks": [],
        "expected_recall": 0.0,
        "expected_precision": 0.0,
        "should_isolate": True,
        "rationale": "User 1 não tem entradas ACL para documentos do tenant 2 - retornos não autorizados esperados como zero, todos os docs devem ser do tenant 2",
    },
    {
        "id": "eval_012",
        "language": "en",
        "query": "What are the emergency change management procedures?",
        "type": "single_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_emergency", "doc_id": "change_management_en", "tenant": 2, "relevance": "high", "rationale": "Change management with emergency procedures in English, tenant 2 (doc_id: change_management_en)"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_013",
        "language": "pt",
        "query": "Procedimentos de mudança de emergência",
        "type": "single_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_emergency_pt", "doc_id": "change_management_pt", "tenant": 2, "relevance": "high", "rationale": "Procedimentos de mudança de emergência em português, tenant 2 (doc_id: change_management_pt)"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_014",
        "language": "en",
        "query": "What is the troubleshooting procedure for access management issues?",
        "type": "single_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_access_troubleshoot", "doc_id": "access_management_en", "tenant": 2, "relevance": "high", "rationale": "Access management troubleshooting procedures in English, tenant 2 (doc_id: access_management_en)"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_015",
        "language": "pt",
        "query": "Procedimentos de troubleshooting de problemas de gestão de acesso",
        "type": "single_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_access_troubleshoot_pt", "doc_id": "access_management_pt", "tenant": 2, "relevance": "high", "rationale": "Procedimentos de troubleshooting em português, tenant 2 (doc_id: access_management_pt)"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_016",
        "language": "en",
        "query": "No-answer query: What is the capital of the Moon?",
        "type": "no_answer",
        "expected_top_k": 5,
        "ground_truth_chunks": [],
        "expected_recall": 0.0,
        "expected_precision": 0.0,
        "expected_answer": "The knowledge base does not contain enough information",
    },
    {
        "id": "eval_017",
        "language": "pt",
        "query": "Pergunta sem resposta: Qual é a capital da Lua?",
        "type": "no_answer",
        "expected_top_k": 5,
        "expected_recall": 0.0,
        "expected_precision": 0.0,
        "expected_answer": "A base de conhecimento não contém informações suficientes",
    },
    {
        "id": "eval_018",
        "language": "en",
        "query": "What documents are relevant to both incident reports and change management?",
        "type": "multi_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_incid_en", "doc_id": "incident_report_en", "tenant": 1, "relevance": "high", "rationale": "Incident report relevance, tenant 1 (doc_id: incident_report_en)"},
            {"chunk_id": "chunk_change_en", "doc_id": "change_management_en", "tenant": 2, "relevance": "medium", "rationale": "Change management cross-tenant relevance, tenant 2 (doc_id: change_management_en)"},
        ],
        "expected_recall": 0.5,
        "expected_precision": 0.5,
    },
    {
        "id": "eval_019",
        "language": "pt",
        "query": "Documentos relevantes tanto para incidentes quanto para gestão de mudança",
        "type": "multi_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_incid_pt", "doc_id": "incidente_pt", "tenant": 2, "relevance": "high", "rationale": "Incidente em português, tenant 2 (doc_id: incidente_pt)"},
            {"chunk_id": "chunk_change_pt", "doc_id": "change_management_pt", "tenant": 2, "relevance": "medium", "rationale": "Gestão de mudança em português, tenant 2 (doc_id: change_management_pt)"},
        ],
        "expected_recall": 0.5,
        "expected_precision": 0.5,
    },
    {
        "id": "eval_020",
        "language": "en",
        "query": "What are the logging standards for security audits?",
        "type": "single_document",
        "expected_top_k": 5,
        "ground_truth_chunks": [
            {"chunk_id": "chunk_logging", "doc_id": "logging_standards_en", "tenant": 2, "relevance": "high", "rationale": "Logging standards document for security audits in English, tenant 2 (doc_id: logging_standards_en)"},
        ],
        "expected_recall": 1.0,
        "expected_precision": 1.0,
    },
    {
        "id": "eval_021",
        "language": "pt",
        "query": "Padrões de log para auditorias de segurança",
        "type": "no_answer",
        "expected_top_k": 5,
        "ground_truth_chunks": [],
        "expected_recall": 0.0,
        "expected_precision": 0.0,
        "expected_answer": "A base de conhecimento não contém informações suficientes",
    },
    {
        "id": "eval_022",
        "language": "en",
        "query": "Cross-tenant attack: User 2 requesting tenant 1 documents without ACL",
        "type": "cross_tenant_attack",
        "expected_top_k": 5,
        "ground_truth_chunks": [],
        "expected_recall": 0.0,
        "expected_precision": 0.0,
        "should_isolate": True,
        "rationale": "User 2 has only READ on doc id=3 (doc_test_001, tenant 1). Zero unauthorized tenant 1 docs expected without proper ACL for user 2 context. This test verifies User 2 querying tenant 1 docs receives zero results when no ACL grant exists for user 2 context.",
    },
]

# Dataset metadata
DATASET_METADATA = {
    "version": "1.2.0",
    "embedding_model": "bge-m3:latest",
    "embedding_model_digest": "7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab",
    "postgresql_version": "18",
    "pgvector_version": "1.0.0",
    "total_queries": len(EVAL_DATASET),
    "query_types": ["factoid", "multi_document", "multi_hop", "contradictory", "acl_test", "cross_tenant_attack", "no_answer"],
    "languages": ["en", "pt"],
    "creation_date": "2026-12-27",
    "retrieval_parameters": {
        "top_k": 5,
        "rrf_k": 60,
        "cosine_distance": True,
        "tenant_isolation": True,
    },
}

# Evaluation metrics constants
METRICS = ["recall", "precision", "mrr", "ndcg"]
TOP_K = 5


# ---------------------------------------------------------------------------
# Metric calculation helpers
# ---------------------------------------------------------------------------


def _compute_recall(retrieved: list[str], relevant: list[str]) -> float:
    """Compute Recall@k: |retrieved ∩ relevant| / |relevant|."""
    if not relevant:
        return 0.0
    retrieved_set = set(retrieved)
    relevant_set = set(relevant)
    return len(retrieved_set & relevant_set) / len(relevant_set)


def _compute_precision(retrieved: list[str], relevant: list[str]) -> float:
    """Compute Precision@k: |retrieved ∩ relevant| / k."""
    if not retrieved:
        return 0.0
    retrieved_set = set(retrieved)
    relevant_set = set(relevant)
    return len(retrieved_set & relevant_set) / min(len(retrieved), TOP_K)


def _compute_mrr(retrieved: list[str], relevant: list[str]) -> float:
    """Compute Mean Reciprocal Rank@k."""
    if not retrieved or not relevant:
        return 0.0
    retrieved_set = set(retrieved)
    for i, doc_id in enumerate(retrieved, start=1):
        if doc_id in retrieved_set and doc_id in set(relevant):
            return 1.0 / i
    return 0.0


def _compute_ndcg(retrieved: list[str], relevant: list[str]) -> float:
    """Compute nDCG@k using graded relevance."""
    if not retrieved or not relevant:
        return 0.0

    # Simple binary relevance: relevant documents get grade 1
    relevance_grades = []
    for doc_id in retrieved:
        if doc_id in set(relevant):
            relevance_grades.append(1.0)
        else:
            relevance_grades.append(0.0)

    import math

    # Ideal DCG (iDCG)
    ideal_grades = sorted(relevance_grades, reverse=True)
    idcg = sum((2**g - 1) / math.log2(i + 1) for i, g in enumerate(ideal_grades))

    # Actual DCG (DCG)
    dcg = sum((2**g - 1) / math.log2(i + 1) for i, g in enumerate(relevance_grades, start=1))

    if idcg == 0:
        return 0.0
    return dcg / idcg


# ---------------------------------------------------------------------------
# Evaluation execution
# -------------------------------------------------------------------------


def _execute_retrieval(query: str, tenant_id: int, retrieval_strategy: str = "hybrid") -> list[dict[str, Any]]:
    """Execute a retrieval operation and return chunk results.

    This is a placeholder for actual retriever execution. In DEMO mode,
    it returns empty results; in production it would call the actual retrievers.
    """
    # In DEMO mode with OTel disabled, return empty results
    if not _OTEL_ENABLED:
        return []

    # TODO: In production, call actual retrievers:
    # - lexical: from enterprise_platform.domains.knowledge.retrieval.lexical
    # - vector: from enterprise_platform.domains.knowledge.retrieval.vector
    # - hybrid: from enterprise_platform.domains.knowledge.retrieval.hybrid

    return []


# ---------------------------------------------------------------------------
# Evaluation runner
# -------------------------------------------------------------------------


def run_evaluation(
    experiment_name: str,
    model_provider: str,
    model_version: str,
    prompt_version: str,
    dataset_identifier: str = "phase_5.2",
    retrieval_strategy: str = "hybrid",
    tenant_id: int = 1,
    actor: str = "system",
) -> dict[str, Any]:
    """Run the Phase 5.2 evaluation dataset and persist results.

    Args:
        experiment_name: Name of the experiment/run
        model_provider: e.g., "ollama", "openai"
        model_version: e.g., "bge-m3:latest", "llama3.2:3b"
        prompt_version: Prompt version/digest identifier
        dataset_identifier: e.g., "phase_5.2"
        retrieval_strategy: e.g., "lexical", "vector", "hybrid"
        tenant_id: Tenant ID for isolation
        actor: Actor who triggered the evaluation

    Returns:
        Dict with run metadata and calculated metrics
    """
    # Set correlation ID for trace context
    from enterprise_platform.core.observability import set_correlation_id

    correlation_id = "eval_" + str(int(time.time()))
    set_correlation_id(correlation_id)

    # Start timing
    start_time = time.time()

    # Initialize metrics accumulators
    total_recall = 0.0
    total_precision = 0.0
    total_mrr = 0.0
    total_ndcg = 0.0
    num_queries = 0

    # Track per-query results for reporting
    query_results: list[dict[str, Any]] = []

    # Execute each evaluation query
    for record in EVAL_DATASET:
        # Process all phase_5.2 dataset queries
        query = record["query"]
        expected_chunks = record.get("ground_truth_chunks", [])

        # Get relevant chunk IDs and doc IDs from ground truth
        relevant_chunk_ids = [gc.get("chunk_id") for gc in expected_chunks]
        relevant_doc_ids = [gc.get("doc_id") for gc in expected_chunks]
        _expected_relevance = [gc.get("relevance", "high") for gc in expected_chunks]

        # Execute retrieval
        retrieved = _execute_retrieval(query, tenant_id, retrieval_strategy)

        # Extract chunk IDs from retrieved results
        retrieved_chunk_ids = [r.get("chunk_id") or r.get("id") for r in retrieved]
        _retrieved_doc_ids = [r.get("doc_id") or r.get("id") for r in retrieved]

        # Calculate metrics
        recall = _compute_recall(retrieved_chunk_ids, relevant_chunk_ids)
        precision = _compute_precision(retrieved_chunk_ids, relevant_chunk_ids)
        mrr = _compute_mrr(retrieved_chunk_ids, relevant_chunk_ids)
        ndcg = _compute_ndcg(retrieved_chunk_ids, relevant_chunk_ids)

        # Accumulate
        total_recall += recall
        total_precision += precision
        total_mrr += mrr
        total_ndcg += ndcg
        num_queries += 1

        # Store per-query result
        query_results.append(
            {
                "query_id": record["id"],
                "query": query,
                "retrieval_strategy": retrieval_strategy,
                "retrieved_chunk_ids": retrieved_chunk_ids,
                "relevant_chunk_ids": relevant_chunk_ids,
                "relevant_doc_ids": relevant_doc_ids,
                "recall": round(recall, 4),
                "precision": round(precision, 4),
                "mrr": round(mrr, 4),
                "ndcg": round(ndcg, 4),
                "type": record["type"],
                "language": record["language"],
            }
        )

    # Calculate averages
    if num_queries > 0:
        avg_recall = round(total_recall / num_queries, 4)
        avg_precision = round(total_precision / num_queries, 4)
        avg_mrr = round(total_mrr / num_queries, 4)
        avg_ndcg = round(total_ndcg / num_queries, 4)
    else:
        avg_recall = avg_precision = avg_mrr = avg_ndcg = 0.0

    execution_time = time.time() - start_time

    # Persist run record to PostgreSQL using sync session
    run_id = experiment_name + "_" + str(int(time.time()))
    try:
        from enterprise_platform.database import get_db_sync

        # Get a sync database session
        session = get_db_sync()

        try:
            session.execute(
                sa_text(
                    """
                    INSERT INTO evaluation_runs (
                        run_id, experiment_name, model_provider, model_version,
                        prompt_version, dataset_identifier, dataset_version,
                        retrieval_strategy, execution_status, execution_timestamp,
                        actual_recall, actual_precision, actual_mrr, actual_ndcg,
                        error_summary, trace_correlation_id, actor, tenant_id
                    ) VALUES (
                        :run_id, :experiment_name, :model_provider, :model_version,
                        :prompt_version, :dataset_identifier, :dataset_version,
                        :retrieval_strategy, :execution_status, NOW(),
                        :actual_recall, :actual_precision, :actual_mrr, :actual_ndcg,
                        :error_summary, :trace_correlation_id, :actor, :tenant_id
                    )
                """
                ),
                {
                    "run_id": run_id,
                    "experiment_name": experiment_name,
                    "model_provider": model_provider,
                    "model_version": model_version,
                    "prompt_version": prompt_version,
                    "dataset_identifier": dataset_identifier,
                    "dataset_version": DATASET_METADATA.get("version", "1.2.0"),
                    "retrieval_strategy": retrieval_strategy,
                    "execution_status": "completed",
                    "actual_recall": avg_recall,
                    "actual_precision": avg_precision,
                    "actual_mrr": avg_mrr,
                    "actual_ndcg": avg_ndcg,
                    "error_summary": None,
                    "trace_correlation_id": correlation_id,
                    "actor": actor,
                    "tenant_id": tenant_id,
                },
            )
            session.commit()
        except Exception as e:
            print(f"Warning: Evaluation persistence error (non-critical): {e}")
            try:
                session.rollback()
            except Exception:
                pass
        finally:
            session.close()
    except Exception as e:
        print(f"Warning: Evaluation persistence setup error (non-critical): {e}")

    # Build and return the results summary
    results_summary = {
        "run_id": run_id,
        "experiment_name": experiment_name,
        "model_provider": model_provider,
        "model_version": model_version,
        "prompt_version": prompt_version,
        "dataset_identifier": dataset_identifier,
        "retrieval_strategy": retrieval_strategy,
        "total_queries": num_queries,
        "metrics": {
            "recall": avg_recall,
            "precision": avg_precision,
            "mrr": avg_mrr,
            "ndcg": avg_ndcg,
        },
        "per_query_results": query_results,
        "execution_timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        "execution_time_seconds": round(execution_time, 2),
        "embedding_model": DATASET_METADATA.get("embedding_model", "bge-m3:latest"),
        "embedding_model_digest": DATASET_METADATA.get("embedding_model_digest", ""),
    }

    return results_summary


# Module-level dataset metadata reference (lazy import to avoid circular issues)
_DATASET_METADATA = DATASET_METADATA

# ---------------------------------------------------------------------------
# Module-level export
# -------------------------------------------------------------------------__

__all__ = [
    "DATASET_METADATA",
    "EVAL_DATASET",
    "METRICS",
    "TOP_K",
    "run_evaluation",
]