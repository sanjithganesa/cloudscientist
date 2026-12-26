from typing import List

from app.rag.loader import KnowledgeBaseLoader
from app.rag.models import (
    KnowledgeDocument,
    RetrievedDocument,
)
from app.rag.semantic_retriever import SemanticRetriever


class KnowledgeService:

    def __init__(
        self,
        knowledge_base_path: str = "datasets/knowledge_base",
    ):

        loader = KnowledgeBaseLoader()

        self.documents: List[KnowledgeDocument] = (
            loader.load_directory(
                knowledge_base_path
            )
        )

        self.retriever = SemanticRetriever(
            self.documents
        )

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
    ) -> List[RetrievedDocument]:

        result = self.retriever.search(
            query=query,
            top_k=top_k,
        )

        return result.documents
