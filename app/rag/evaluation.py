from typing import List

from app.rag.models import RetrievalResult


def recall_at_k(
    result: RetrievalResult,
    expected_documents: List[str],
    k: int,
) -> float:

    if not expected_documents:
        return 0.0

    retrieved_ids = [
        item.document.document_id
        for item in result.documents[:k]
    ]

    matches = sum(
        1
        for document_id in expected_documents
        if document_id in retrieved_ids
    )

    return matches / len(expected_documents)


def reciprocal_rank(
    result: RetrievalResult,
    expected_documents: List[str],
) -> float:

    retrieved_ids = [
        item.document.document_id
        for item in result.documents
    ]

    for position, document_id in enumerate(
        retrieved_ids,
        start=1,
    ):

        if document_id in expected_documents:
            return 1.0 / position

    return 0.0


def mean_reciprocal_rank(
    results: List[RetrievalResult],
    expected_documents: List[List[str]],
) -> float:

    if not results:
        return 0.0

    reciprocal_ranks = [
        reciprocal_rank(
            result,
            expected,
        )
        for result, expected in zip(
            results,
            expected_documents,
        )
    ]

    return (
        sum(reciprocal_ranks)
        / len(reciprocal_ranks)
    )