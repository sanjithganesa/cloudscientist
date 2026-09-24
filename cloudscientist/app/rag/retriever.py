#lexical retrival base : will be replaced with embedding
import re
from typing import List, Set

from app.rag.models import (
    KnowledgeDocument,
    RetrievedDocument,
    RetrievalResult,
)


class KnowledgeRetriever:

    def __init__(
        self,
        documents: List[KnowledgeDocument],
    ):
        self.documents = documents

    def _tokenize(self, text: str) -> Set[str]:

        return set(
            re.findall(
                r"\b[a-zA-Z0-9_-]+\b",
                text.lower(),
            )
        )

    def _score(
        self,
        query_tokens: Set[str],
        document: KnowledgeDocument,
    ) -> float:

        document_tokens = self._tokenize(
            f"{document.title} {document.content}"
        )

        if not query_tokens:
            return 0.0

        overlap = query_tokens.intersection(
            document_tokens
        )

        return len(overlap) / len(query_tokens)

    def search(
        self,
        query: str,
        top_k: int = 3,
    ) -> RetrievalResult:

        query_tokens = self._tokenize(query)

        scored_documents = []

        for document in self.documents:

            score = self._score(
                query_tokens,
                document,
            )

            if score > 0:
                scored_documents.append(
                    RetrievedDocument(
                        document=document,
                        score=round(score, 4),
                    )
                )

        scored_documents.sort(
            key=lambda item: item.score,
            reverse=True,
        )

        return RetrievalResult(
            query=query,
            documents=scored_documents[:top_k],
        )