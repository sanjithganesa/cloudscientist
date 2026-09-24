#gives us one consistent interface regardless of whether the knowledge 
# comes from historical incidents, runbooks, or architecture documents

import json
from pathlib import Path
from typing import List

from app.rag.models import KnowledgeDocument


class KnowledgeBaseLoader:

    def load_file(self, path: str) -> List[KnowledgeDocument]:

        file_path = Path(path)

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        return [
            KnowledgeDocument(**document)
            for document in data
        ]

    def load_directory(self, directory: str) -> List[KnowledgeDocument]:

        directory_path = Path(directory)

        documents = []

        for path in sorted(directory_path.glob("*.json")):
            documents.extend(
                self.load_file(str(path))
            )

        return documents