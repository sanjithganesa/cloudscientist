from typing import List

from pydantic import BaseModel


class HypothesisChallenge(BaseModel):

    hypothesis_id: str

    challenge: str

    weaknesses: List[str]

    alternative_explanations: List[str]

    required_evidence: List[str]