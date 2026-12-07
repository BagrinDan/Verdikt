from pydantic import BaseModel

from app.models.domain.taint_path import TaintPath
from app.models.responses.advisor_result import AdvisorResult
from app.models.responses.detector_result import DetectorResult


class Finding(BaseModel):
    path: TaintPath
    detector: DetectorResult
    advice: AdvisorResult | None = None