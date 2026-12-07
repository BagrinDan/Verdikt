from typing import Literal

from pydantic import BaseModel, Field

from llm.models.verdict import Verdict
from llm.models.llm_metrics import LlmMetrics


class DetectorResult(BaseModel):
    verdict: Verdict
    confidence: float = Field(ge=0, le=1)          
    confidence_source: Literal["logprobs", "verdict"] = "logprobs"
    reasoning: str = ""                            
    metrics: LlmMetrics                            