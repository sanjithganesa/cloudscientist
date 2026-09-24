#creating a unified document model
from typing import List

from pydantic import BaseModel


class KnowledgeDocument(BaseModel):
    document_id: str
    document_type: str
    title: str
    content: str


class RetrievedDocument(BaseModel):
    document: KnowledgeDocument
    score: float


class RetrievalResult(BaseModel):
    query: str
    documents: List[RetrievedDocument]