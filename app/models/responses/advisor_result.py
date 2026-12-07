from pydantic import BaseModel

from app.models.domain.llm_metrics_base import LlmMetrics


class AdvisorResult(BaseModel):
    advice: str
    metrics: LlmMetrics
