import json

from app.rag.evaluation import recall_at_k
from app.rag.loader import KnowledgeBaseLoader
from app.rag.semantic_retriever import SemanticRetriever


def main():

    loader = KnowledgeBaseLoader()

    documents = loader.load_directory(
        "datasets/knowledge_base"
    )

    retriever = SemanticRetriever(
        documents
    )

    with open(
        "datasets/evaluation/rag_queries.json",
        "r",
        encoding="utf-8",
    ) as file:

        queries = json.load(file)

    scores = []

    print("=" * 60)
    print("Semantic RAG Evaluation")
    print("=" * 60)

    for case in queries:

        result = retriever.search(
            query=case["query"],
            top_k=3,
        )

        score = recall_at_k(
            result,
            case["expected_documents"],
        )

        scores.append(score)

        retrieved = [
            item.document.document_id
            for item in result.documents
        ]

        print(
            f"\n{case['query_id']}"
        )

        print(
            f"Expected: "
            f"{case['expected_documents']}"
        )

        print(
            f"Retrieved: "
            f"{retrieved}"
        )

        print(
            f"Recall@3: {score:.2f}"
        )

    average_recall = (
        sum(scores) / len(scores)
        if scores
        else 0.0
    )

    print("\n" + "=" * 60)

    print(
        f"Average Recall@3: "
        f"{average_recall:.2f}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()
