from typing import Optional
from uuid import UUID
from pydantic import BaseModel

from app.models.domain.enums import EventStatus, Step


class ProgressEvent(BaseModel):
    scan_id: Optional[UUID] = None
    step: Step 
    status: EventStatus
    message: str = ""
    current: Optional[int] = None
    total: Optional[int] = None
    rag: Optional[bool] = None      # только у шага Advisor: был ли подключён RAG (None = не относится к шагу)

    @classmethod
    def active(cls, step: Step, message: str = "", **kw):
        return cls(step=step, status=EventStatus.ACTIVE, message=message, **kw)

    @classmethod
    def completed(cls, step: Step, message: str = "", **kw):
        return cls(step=step, status=EventStatus.COMPLETED, message=message, **kw)

    @classmethod
    def error(cls, step: Step, message: str):
        return cls(step=step, status=EventStatus.ERROR, message=message)
