from app.rag.loader import KnowledgeBaseLoader
from app.rag.semantic_retriever import SemanticRetriever


def main():

    loader = KnowledgeBaseLoader()

    documents = loader.load_directory(
        "datasets/knowledge_base"
    )

    print(
        f"Loaded documents: {len(documents)}"
    )

    retriever = SemanticRetriever(
        documents
    )

    queries = [
        (
            "The application cannot obtain "
            "database connections and connection "
            "usage is very high."
        ),
        (
            "The database is overloaded and "
            "queries are timing out because "
            "CPU utilization is extremely high."
        ),
        (
            "The service started failing after "
            "a new application version was deployed."
        ),
    ]

    for query in queries:

        print("\n" + "=" * 60)
        print("QUERY")
        print("=" * 60)

        print(query)

        result = retriever.search(
            query=query,
            top_k=3,
        )

        print("\nRESULTS")

        for item in result.documents:

            print(
                f"\n[{item.score:.4f}] "
                f"{item.document.document_id}"
            )

            print(
                item.document.title
            )


if __name__ == "__main__":
    main()