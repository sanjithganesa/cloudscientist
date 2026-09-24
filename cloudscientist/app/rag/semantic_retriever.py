#Here we are normalising the embedding to make sure
#they are universal

from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer

from app.rag.models import (
    KnowledgeDocument,
    RetrievedDocument,
    RetrievalResult,
)


class SemanticRetriever:

    def __init__(
        self,
        documents: List[KnowledgeDocument],
        model_name: str = "all-MiniLM-L6-v2",
    ):

        self.documents = documents

        self.model = SentenceTransformer(
            model_name
        )

        self.document_embeddings = (
            self.model.encode(
                [
                    f"{document.title}. {document.content}"
                    for document in documents
                ],
                normalize_embeddings=True,
            )
        )

    def search(
        self,
        query: str,
        top_k: int = 3,
    ) -> RetrievalResult:

        query_embedding = self.model.encode(
            query,
            normalize_embeddings=True,
        )

        scores = np.dot(
            self.document_embeddings,
            query_embedding,
        )

        ranked_indices = np.argsort(
            scores
        )[::-1][:top_k]

        documents = []

        for index in ranked_indices:

            documents.append(
                RetrievedDocument(
                    document=self.documents[index],
                    score=round(
                        float(scores[index]),
                        4,
                    ),
                )
            )

        return RetrievalResult(
            query=query,
            documents=documents,
        )