from pydantic import BaseModel

from app.models.domain.taint_path import TaintPath
from llm.models.advisor_result import AdvisorResult
from llm.models.detector_result import DetectorResult


class Finding(BaseModel):
    path: TaintPath
    detector: DetectorResult
    advice: AdvisorResult | None = None