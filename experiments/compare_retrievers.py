import json

from app.rag.evaluation import (
    mean_reciprocal_rank,
    recall_at_k,
)
from app.rag.loader import KnowledgeBaseLoader
from app.rag.retriever import KnowledgeRetriever
from app.rag.semantic_retriever import SemanticRetriever


def evaluate_retriever(
    name,
    retriever,
    queries,
):

    results = []
    expected_documents = []

    print("\n" + "=" * 60)
    print(name)
    print("=" * 60)

    for case in queries:

        result = retriever.search(
            query=case["query"],
            top_k=3,
        )

        results.append(result)

        expected_documents.append(
            case["expected_documents"]
        )

        recall_1 = recall_at_k(
            result,
            case["expected_documents"],
            k=1,
        )

        recall_3 = recall_at_k(
            result,
            case["expected_documents"],
            k=3,
        )

        print(
            f"\n{case['query_id']}"
        )

        print(
            f"Expected: "
            f"{case['expected_documents']}"
        )

        print(
            "Retrieved: "
            f"{[
                item.document.document_id
                for item in result.documents
            ]}"
        )

        print(
            f"Recall@1: {recall_1:.2f}"
        )

        print(
            f"Recall@3: {recall_3:.2f}"
        )

    average_recall_1 = sum(
        recall_at_k(
            result,
            case["expected_documents"],
            k=1,
        )
        for result, case in zip(
            results,
            queries,
        )
    ) / len(results)

    average_recall_3 = sum(
        recall_at_k(
            result,
            case["expected_documents"],
            k=3,
        )
        for result, case in zip(
            results,
            queries,
        )
    ) / len(results)

    mrr = mean_reciprocal_rank(
        results,
        expected_documents,
    )

    print("\nSummary")

    print(
        f"Average Recall@1: "
        f"{average_recall_1:.2f}"
    )

    print(
        f"Average Recall@3: "
        f"{average_recall_3:.2f}"
    )

    print(
        f"MRR: "
        f"{mrr:.2f}"
    )

    return {
        "recall_at_1": average_recall_1,
        "recall_at_3": average_recall_3,
        "mrr": mrr,
    }


def main():

    loader = KnowledgeBaseLoader()

    documents = loader.load_directory(
        "datasets/knowledge_base"
    )

    lexical_retriever = KnowledgeRetriever(
        documents
    )

    semantic_retriever = SemanticRetriever(
        documents
    )

    with open(
        "datasets/evaluation/rag_queries.json",
        "r",
        encoding="utf-8",
    ) as file:

        queries = json.load(file)

    lexical_results = evaluate_retriever(
        "LEXICAL RETRIEVER",
        lexical_retriever,
        queries,
    )

    semantic_results = evaluate_retriever(
        "SEMANTIC RETRIEVER",
        semantic_retriever,
        queries,
    )

    print("\n" + "=" * 60)
    print("FINAL COMPARISON")
    print("=" * 60)

    print(
        f"\n{'Metric':<20}"
        f"{'Lexical':<15}"
        f"{'Semantic':<15}"
    )

    print("-" * 50)

    print(
        f"{'Recall@1':<20}"
        f"{lexical_results['recall_at_1']:<15.2f}"
        f"{semantic_results['recall_at_1']:<15.2f}"
    )

    print(
        f"{'Recall@3':<20}"
        f"{lexical_results['recall_at_3']:<15.2f}"
        f"{semantic_results['recall_at_3']:<15.2f}"
    )

    print(
        f"{'MRR':<20}"
        f"{lexical_results['mrr']:<15.2f}"
        f"{semantic_results['mrr']:<15.2f}"
    )


if __name__ == "__main__":
    main()