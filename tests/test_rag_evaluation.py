from app.rag.evaluation import (
    mean_reciprocal_rank,
    recall_at_k,
)
from app.rag.models import (
    KnowledgeDocument,
    RetrievedDocument,
    RetrievalResult,
)


def make_result(document_ids):

    documents = []

    for index, document_id in enumerate(
        document_ids
    ):

        document = KnowledgeDocument(
            document_id=document_id,
            document_type="test",
            title=document_id,
            content="test content",
        )

        documents.append(
            RetrievedDocument(
                document=document,
                score=1.0 - (index * 0.1),
            )
        )

    return RetrievalResult(
        query="test",
        documents=documents,
    )


def test_recall_at_one():

    result = make_result(
        ["HIST-001", "HIST-002", "HIST-003"]
    )

    score = recall_at_k(
        result,
        ["HIST-001"],
        k=1,
    )

    assert score == 1.0


def test_recall_at_three():

    result = make_result(
        ["HIST-001", "HIST-002", "HIST-003"]
    )

    score = recall_at_k(
        result,
        ["HIST-002", "HIST-003"],
        k=3,
    )

    assert score == 1.0


def test_reciprocal_rank():

    result = make_result(
        ["HIST-001", "HIST-002", "HIST-003"]
    )

    scores = mean_reciprocal_rank(
        [result],
        [["HIST-002"]],
    )

    assert scores == 0.5