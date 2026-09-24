from abc import ABC, abstractmethod
from typing import Any, Dict


class LLMClient(ABC):

    @abstractmethod
    def generate(
        self,
        prompt: str,
        max_tokens: int = 1000,
        output_schema: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        pass