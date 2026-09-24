from app.rag.loader import KnowledgeBaseLoader
from app.rag.retriever import KnowledgeRetriever


def main():

    loader = KnowledgeBaseLoader()

    documents = loader.load_directory(
        "datasets/knowledge_base"
    )

    print(f"Loaded documents: {len(documents)}")

    retriever = KnowledgeRetriever(documents)

    query = (
        "database connections increased "
        "connection acquisition failures "
        "database CPU moderate"
    )

    result = retriever.search(
        query=query,
        top_k=3,
    )

    print("\nQuery:")
    print(result.query)

    print("\nRetrieved documents:")

    for item in result.documents:

        print(
            f"\n[{item.score:.4f}] "
            f"{item.document.document_id}"
        )

        print(item.document.title)

        print(item.document.content)


if __name__ == "__main__":
    main()