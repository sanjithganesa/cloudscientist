from app.rag.loader import KnowledgeBaseLoader
from app.rag.retriever import KnowledgeRetriever


def build_retriever():

    loader = KnowledgeBaseLoader()

    documents = loader.load_directory(
        "datasets/knowledge_base"
    )

    return KnowledgeRetriever(documents)


def test_knowledge_base_loads():

    loader = KnowledgeBaseLoader()

    documents = loader.load_directory(
        "datasets/knowledge_base"
    )

    assert len(documents) == 11


def test_connection_pool_retrieval():

    retriever = build_retriever()

    result = retriever.search(
        "database connection pool exhaustion",
        top_k=3,
    )

    assert len(result.documents) > 0

    titles = [
        item.document.title
        for item in result.documents
    ]

    assert any(
        "Connection Pool" in title
        or "Connection Leak" in title
        for title in titles
    )


def test_cpu_retrieval():

    retriever = build_retriever()

    result = retriever.search(
        "database CPU saturation query timeout",
        top_k=3,
    )

    assert len(result.documents) > 0

    titles = [
        item.document.title
        for item in result.documents
    ]

    assert any(
        "CPU" in title
        for title in titles
    )


def test_deployment_retrieval():

    retriever = build_retriever()

    result = retriever.search(
        "deployment configuration error rollback",
        top_k=3,
    )

    assert len(result.documents) > 0

    titles = [
        item.document.title
        for item in result.documents
    ]

    assert any(
        "Deployment" in title
        for title in titles
    )