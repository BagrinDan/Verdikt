

from pydantic import BaseModel
from llm.models.llm_metrics import LlmMetrics



class LlmReply(BaseModel):
    text: str
    metrics: LlmMetrics
    top_logprobs: list[tuple[str, float]] = []