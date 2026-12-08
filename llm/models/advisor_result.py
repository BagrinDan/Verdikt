from pydantic import BaseModel

from llm.models.llm_metrics import LlmMetrics


class AdvisorResult(BaseModel):
    advice: str
    metrics: LlmMetrics
