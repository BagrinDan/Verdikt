from typing import Literal

from pydantic import BaseModel, Field

from app.models.domain.enums import Verdict
from app.models.domain.llm_metrics_base import LlmMetrics


class DetectorResult(BaseModel):
    verdict: Verdict
    confidence: float = Field(ge=0, le=1)          
    confidence_source: Literal["logprobs", "verdict"] = "logprobs"
    reasoning: str = ""                            
    metrics: LlmMetrics                            