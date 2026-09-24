from app.rag.service import KnowledgeService


def test_knowledge_service_loads_documents():

    service = KnowledgeService()

    assert len(service.documents) == 11


def test_knowledge_service_retrieves_documents():

    service = KnowledgeService()

    results = service.retrieve(
        query=(
            "database connections increased "
            "connection acquisition failures"
        ),
        top_k=3,
    )

    assert len(results) == 3


def test_retrieved_documents_have_scores():

    service = KnowledgeService()

    results = service.retrieve(
        query="database CPU saturation",
        top_k=3,
    )

    assert len(results) == 3

    for result in results:

        assert result.score >= 0.0
        assert result.score <= 1.0
